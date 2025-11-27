import pytest
from unittest.mock import Mock, patch
from uuid import uuid4

from app.models.video import VideoStatus


class TestPlaybackFinal:

    @pytest.fixture(autouse=True)
    def mock_auth(self):
        with patch("app.services.jwt_handler.jwt_handler.read_user") as mock:
            mock.return_value = {"user_id": uuid4(), "role": "user"}
            yield

    @pytest.fixture
    def headers(self):
        return {"Authorization": "Bearer test-token"}

    @pytest.fixture
    def mock_db(self):
        return Mock()

    @pytest.fixture
    def mock_minio(self):
        with patch("app.services.minio_service.minio_service") as mock:
            mock.generate_download_url.return_value = "http://minio.test/file"
            yield mock

    def test_manifest_success(self, client, mock_db, mock_minio, headers):
        """Успешное получение manifest"""
        video_id = uuid4()
        mock_video = Mock()
        mock_video.id = video_id
        mock_video.status = VideoStatus.ready

        with patch("app.db.session.get_db", return_value=iter([mock_db])):
            with patch(
                "app.services.playback_service.PlaybackService.get_video_by_id",
                return_value=mock_video,
            ):
                with patch(
                    "app.services.playback_service.PlaybackService.get_manifest_url",
                    return_value="http://test-manifest.url",
                ):
                    response = client.get(
                        f"/api/v1/play/{video_id}/manifest", headers=headers
                    )

                    assert response.status_code == 200
                    data = response.json()
                    assert data["status"] == "success"
                    assert data["video_id"] == str(video_id)
                    assert data["manifest_url"] == "http://test-manifest.url"

    def test_manifest_not_found(self, client, mock_db, headers):
        """Видео не найдено"""
        video_id = uuid4()

        with patch("app.db.session.get_db", return_value=iter([mock_db])):
            with patch(
                "app.services.playback_service.PlaybackService.get_video_by_id",
                return_value=None,
            ):
                response = client.get(
                    f"/api/v1/play/{video_id}/manifest", headers=headers
                )

                assert response.status_code == 404
                assert response.json()["detail"]["error"] == "VIDEO_NOT_FOUND"

    def test_manifest_not_ready(self, client, mock_db, headers):
        """Видео не готово"""
        video_id = uuid4()
        mock_video = Mock()
        mock_video.id = video_id
        mock_video.status = VideoStatus.processing

        with patch("app.db.session.get_db", return_value=iter([mock_db])):
            with patch(
                "app.services.playback_service.PlaybackService.get_video_by_id",
                return_value=mock_video,
            ):
                response = client.get(
                    f"/api/v1/play/{video_id}/manifest", headers=headers
                )

                assert response.status_code == 403
                assert response.json()["detail"]["error"] == "VIDEO_NOT_READY"

    def test_thumbnail_success(self, client, mock_db, mock_minio, headers):
        """Успешное получение thumbnail"""
        video_id = uuid4()
        mock_video = Mock()
        mock_video.id = video_id
        mock_video.status = VideoStatus.ready

        with patch("app.db.session.get_db", return_value=iter([mock_db])):
            with patch(
                "app.services.playback_service.PlaybackService.get_video_by_id",
                return_value=mock_video,
            ):
                with patch(
                    "app.services.playback_service.PlaybackService.get_thumbnail_url",
                    return_value="http://test-thumbnail.url",
                ):
                    response = client.get(
                        f"/api/v1/thumbnails/{video_id}", headers=headers
                    )

                    assert response.status_code == 200
                    data = response.json()
                    assert data["status"] == "success"
                    assert data["video_id"] == str(video_id)
                    assert data["thumbnail_url"] == "http://test-thumbnail.url"

    def test_thumbnail_not_found(self, client, mock_db, headers):
        """Видео для thumbnail не найдено"""
        video_id = uuid4()

        with patch("app.db.session.get_db", return_value=iter([mock_db])):
            with patch(
                "app.services.playback_service.PlaybackService.get_video_by_id",
                return_value=None,
            ):
                response = client.get(f"/api/v1/thumbnails/{video_id}", headers=headers)

                assert response.status_code == 404
                assert response.json()["detail"]["error"] == "VIDEO_NOT_FOUND"


# aboba otherwise I can't pass black lint
