import pytest
from unittest.mock import Mock, patch, MagicMock
from uuid import uuid4
from fastapi.testclient import TestClient

from app.main import app
from app.models.video import Video, VideoStatus


class TestPlaybackAPI:
    
    @pytest.fixture
    def client(self):
        """Test client"""
        return TestClient(app)
    
    @pytest.fixture
    def mock_db_session(self):
        """Mock сессии базы данных"""
        return Mock()
    
    @pytest.fixture
    def mock_minio_service(self):
        """Mock MinIO сервиса"""
        with patch('app.services.minio_service.minio_service') as mock:
            mock.generate_download_url.return_value = "http://minio.test/test_url"
            yield mock

    def test_get_video_manifest_success(self, client, mock_db_session, mock_minio_service):
        """Test successful manifest retrieval"""
        # Создаем mock видео
        video_id = uuid4()
        mock_video = Mock()
        mock_video.id = video_id
        mock_video.status = VideoStatus.ready
        
        # Настраиваем mock сессии
        mock_db_session.query.return_value.filter.return_value.first.return_value = mock_video
        
        with patch('app.db.session.get_db', return_value=iter([mock_db_session])):
            response = client.get(f"/api/v1/play/{video_id}/manifest")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            assert data["video_id"] == str(video_id)
            assert "manifest_url" in data

    def test_get_video_manifest_not_found(self, client, mock_db_session):
        """Test manifest retrieval for non-existent video"""
        # Настраиваем mock сессии для возврата None
        mock_db_session.query.return_value.filter.return_value.first.return_value = None
        
        with patch('app.db.session.get_db', return_value=iter([mock_db_session])):
            video_id = uuid4()
            response = client.get(f"/api/v1/play/{video_id}/manifest")
            
            assert response.status_code == 404
            data = response.json()
            assert data["error"] == "VIDEO_NOT_FOUND"

    def test_get_video_manifest_not_ready(self, client, mock_db_session):
        """Test manifest retrieval for not ready video"""
        video_id = uuid4()
        mock_video = Mock()
        mock_video.id = video_id
        mock_video.status = VideoStatus.processing
        
        mock_db_session.query.return_value.filter.return_value.first.return_value = mock_video
        
        with patch('app.db.session.get_db', return_value=iter([mock_db_session])):
            response = client.get(f"/api/v1/play/{video_id}/manifest")
            
            assert response.status_code == 403
            data = response.json()
            assert data["error"] == "VIDEO_NOT_READY"

    def test_get_thumbnail_success(self, client, mock_db_session, mock_minio_service):
        """Test successful thumbnail retrieval"""
        video_id = uuid4()
        mock_video = Mock()
        mock_video.id = video_id
        mock_video.status = VideoStatus.ready
        
        mock_db_session.query.return_value.filter.return_value.first.return_value = mock_video
        
        with patch('app.db.session.get_db', return_value=iter([mock_db_session])):
            response = client.get(f"/api/v1/thumbnails/{video_id}")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            assert data["video_id"] == str(video_id)
            assert "thumbnail_url" in data

    def test_get_thumbnail_not_found(self, client, mock_db_session):
        """Test thumbnail retrieval for non-existent video"""
        mock_db_session.query.return_value.filter.return_value.first.return_value = None
        
        with patch('app.db.session.get_db', return_value=iter([mock_db_session])):
            video_id = uuid4()
            response = client.get(f"/api/v1/thumbnails/{video_id}")
            
            assert response.status_code == 404
            data = response.json()
            assert data["error"] == "VIDEO_NOT_FOUND"

    def test_storage_error_handling(self, client, mock_db_session):
        """Test error handling when MinIO fails"""
        video_id = uuid4()
        mock_video = Mock()
        mock_video.id = video_id
        mock_video.status = VideoStatus.ready
        
        mock_db_session.query.return_value.filter.return_value.first.return_value = mock_video
        
        with patch('app.db.session.get_db', return_value=iter([mock_db_session])), \
             patch('app.services.minio_service.minio_service') as mock_minio:
            
            mock_minio.generate_download_url.side_effect = Exception("MinIO error")
            
            response = client.get(f"/api/v1/play/{video_id}/manifest")
            
            assert response.status_code == 500
            data = response.json()
            assert data["error"] == "STORAGE_ERROR"

    @pytest.mark.parametrize("status", [VideoStatus.pending, VideoStatus.processing, VideoStatus.failed])
    def test_all_not_ready_statuses(self, client, mock_db_session, status):
        """Test all non-ready statuses return 403"""
        video_id = uuid4()
        mock_video = Mock()
        mock_video.id = video_id
        mock_video.status = status
        
        mock_db_session.query.return_value.filter.return_value.first.return_value = mock_video
        
        with patch('app.db.session.get_db', return_value=iter([mock_db_session])):
            response = client.get(f"/api/v1/play/{video_id}/manifest")
            assert response.status_code == 403