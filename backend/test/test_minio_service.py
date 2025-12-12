# backend/test/test_minio_service.py

import sys
import os

sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app", "services"))
)
import pytest
from unittest.mock import MagicMock, patch
from minio import Minio
from minio.error import S3Error
from minio_service import MinIOService
from app.core.config import settings
import io


@pytest.fixture
def mock_minio_client():
    return MagicMock(spec=Minio)


@pytest.fixture
def minio_service_instance(mock_minio_client):
    # Экземпляр MinIOService тестируется только с мокнутым клиентом
    return MinIOService(client=mock_minio_client)


class TestMinIOService:

    # тесты стартового бакета
    def test_ensure_bucket_exists_creates_bucket(self, mock_minio_client):
        mock_minio_client.bucket_exists.return_value = False
        service = MinIOService(client=mock_minio_client)
        mock_minio_client.make_bucket.assert_called_once_with(
            settings.MINIO_BUCKET_NAME
        )

    def test_ensure_bucket_exists_does_not_create_if_exists(self, mock_minio_client):
        mock_minio_client.bucket_exists.return_value = True
        service = MinIOService(client=mock_minio_client)
        mock_minio_client.make_bucket.assert_not_called()

    # тесты доп бакетов

    def test_create_bucket_new_bucket(self, mock_minio_client, minio_service_instance):
        mock_minio_client.bucket_exists.return_value = False
        result = minio_service_instance.create_bucket("new-test-bucket")
        mock_minio_client.make_bucket.assert_called_once_with("new-test-bucket")
        assert result is True

    def test_create_bucket_existing_bucket(
        self, mock_minio_client, minio_service_instance
    ):
        mock_minio_client.bucket_exists.return_value = True
        result = minio_service_instance.create_bucket("existing-test-bucket")
        mock_minio_client.make_bucket.assert_not_called()
        assert result is False

    def test_generate_upload_url(self, mock_minio_client):
        # мокируем метод, чтобы он возвращал строку URL
        mock_minio_client.presigned_put_object.return_value = (
            "http://internal-minio/test_file.txt"
        )
        service = MinIOService(client=mock_minio_client)
        url = service.generate_upload_url("test_file.txt")
        assert url.startswith("http://localhost/minio-proxy/")
        assert "test_file.txt" in url

    def test_generate_download_url(self, mock_minio_client, minio_service_instance):
        mock_minio_client.presigned_get_object.return_value = (
            "http://presigned_download_url"
        )
        url = minio_service_instance.generate_download_url("test_file.txt")
        assert url == "http://presigned_download_url"
        mock_minio_client.presigned_get_object.assert_called_once()

    # тесты наличия обьектов в бакетах

    def test_file_exists_true(self, mock_minio_client, minio_service_instance):
        mock_minio_client.stat_object.return_value = MagicMock()
        assert minio_service_instance.file_exists("existing_file.txt") is True

    def test_file_exists_false(self, mock_minio_client, minio_service_instance):
        mock_minio_client.stat_object.side_effect = S3Error(
            "NoSuchKey",
            "Object does not exist",
            "/bucket/object",
            "request_id",
            "host_id",
            "mybucket",
        )
        assert minio_service_instance.file_exists("non_existing_file.txt") is False

    # тесты прямой загрузки и скачивания через бэкенд

    def test_upload_file(self, mock_minio_client, minio_service_instance):
        data = io.BytesIO(b"test data")  # исправлено: теперь файловый-лайк объект
        length = data.getbuffer().nbytes
        content_type = "text/plain"
        minio_service_instance.upload_file(
            "upload_test.txt", data, length, content_type
        )
        mock_minio_client.put_object.assert_called_once_with(
            settings.MINIO_BUCKET_NAME,
            "upload_test.txt",
            data,
            length,
            content_type=content_type,
        )

    def test_get_object(self, mock_minio_client, minio_service_instance):
        mock_response = MagicMock()
        mock_response.read.return_value = b"downloaded data"
        mock_minio_client.get_object.return_value = mock_response

        response = minio_service_instance.get_object("download_test.txt")
        assert response.read() == b"downloaded data"
        mock_minio_client.get_object.assert_called_once_with(
            settings.MINIO_BUCKET_NAME, "download_test.txt"
        )
