from minio import Minio  # основной класс клиента MinIO
from minio.error import S3Error
from datetime import timedelta
from app.core.config import settings
import os
from urllib.parse import urlparse, urlunparse


class MinIOService:
    def __init__(self, client=None):
        if client is not None:
            self.client = client
        else:
            self.client = Minio(
                settings.MINIO_ENDPOINT,
                access_key=settings.MINIO_ROOT_USER,
                secret_key=settings.MINIO_ROOT_PASSWORD,
                secure=False,
            )
        self.bucket_name = settings.MINIO_BUCKET_NAME
        self._ensure_bucket_exists()

    def _ensure_bucket_exists(self):
        """Создаёт бакет если он не существует"""
        try:
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name)
        except S3Error as e:
            print(f"Ошибка при создании бакета: {e}")

    def generate_upload_url(self, filename: str, expires_minutes: int = 60) -> str:
        """Генерирует presigned PUT URL и возвращает проксированный публичный URL
        вида: http://{PUBLIC_MINIO_HOST_WITH_PORT}/minio-proxy/{bucket}/{...}
        """
        try:
            # сгенерировать исходный presigned URL (он будет ссылаться на internal host)
            url = self.client.presigned_put_object(
                self.bucket_name, filename, expires=timedelta(minutes=expires_minutes)
            )

            # разобрать URL и собрать новый, который использует nginx-прокси
            parsed = urlparse(url)
            public_host = settings.PUBLIC_MINIO_HOST_WITH_PORT.rstrip("/")

            new_path = f"/minio-proxy{parsed.path}"
            new_url = urlunparse(
                (
                    "http",
                    public_host,
                    new_path,
                    parsed.params,
                    parsed.query,
                    parsed.fragment,
                )
            )

            return new_url

        except S3Error as e:
            print(f"Ошибка при генерации ссылки для загрузки: {e}")
            raise

    def generate_download_url(self, filename: str, expires_minutes: int = 60) -> str:
        """Генерирует presigned URL для скачивания видео"""
        try:
            return self.client.presigned_get_object(
                self.bucket_name, filename, expires=timedelta(minutes=expires_minutes)
            )
        except S3Error as e:
            print(f"Ошибка при генерации ссылки для скачивания: {e}")
            raise

    def file_exists(self, filename: str) -> bool:
        """Проверяет существует ли файл"""
        try:
            self.client.stat_object(self.bucket_name, filename)
            return True
        except S3Error:
            return False

    def upload_file(
        self, object_name: str, data, length: int, content_type: str
    ) -> None:
        """Загружает файл в MinIO через бэкэнд"""
        try:
            self.client.put_object(
                self.bucket_name, object_name, data, length, content_type=content_type
            )
        except S3Error as e:
            print(f"Ошибка при загрузке файла через бэкэнд: {e}")
            raise

    def get_object(self, object_name: str):
        """Получает объект из MinIO через бэкэнд"""
        try:
            return self.client.get_object(self.bucket_name, object_name)
        except S3Error as e:
            print(f"Ошибка при получении объекта через бэкэнд: {e}")
            raise

    def create_bucket(self, bucket_name: str, make_public: bool = False) -> bool:
        """Создает новый бакет в MinIO. Возвращает True, если бакет был создан, False если уже существовал."""
        try:
            if not self.client.bucket_exists(bucket_name):
                self.client.make_bucket(bucket_name)
                return True  # Бакет был создан
            else:
                print(f"Бакет {bucket_name} уже существует.")
                return False  # Бакет уже существовал
        except S3Error as e:
            print(f"Ошибка при создании бакета '{bucket_name}': {e}")
            raise

    def get_hls_stream_url(self, object_name: str, expires_minutes: int = 15) -> str:
        """
        Генерирует presigned URL и заменяет внутренний адрес MinIO
        на внешний через nginx-прокси: http://{PUBLIC_MINIO_HOST_WITH_PORT}/minio-proxy/{bucket}/...
        """
        try:
            url = self.client.presigned_get_object(
                self.bucket_name,
                object_name,
                expires=timedelta(minutes=expires_minutes),
                response_headers={
                    "response-content-type": "application/vnd.apple.mpegurl",
                },
            )
            parsed = urlparse(url)
            public_host = settings.PUBLIC_MINIO_HOST_WITH_PORT.rstrip("/")
            new_path = f"/minio-proxy{parsed.path}"
            new_url = urlunparse(
                (
                    "http",
                    public_host,
                    new_path,
                    parsed.params,
                    parsed.query,
                    parsed.fragment,
                )
            )

            return new_url

        except S3Error as e:
            print(f"Ошибка S3 при генерации ссылки для HLS: {e}")
            raise


# Синглтон экземпляр создаётся только если не тестовая среда
if not os.environ.get(
    "PYTEST_RUNNING"
):  # эту переменную можно установить в conftest.py для pytest
    minio_service = MinIOService()  # экземпляр сервиса MinIO
