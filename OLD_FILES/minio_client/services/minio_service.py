import os 
from minio import Minio #основной класс клиента MinIO
from minio.error import S3Error
from datetime import timedelta 

class MinIOService:
    def __init__(self): 
        self.client = Minio( #экземпляр клиента MinIO
            os.getenv("MINIO_ENDPOINT", "localhost:9000"), #URL сервера MinIO
            access_key=os.getenv("MINIO_ACCESS_KEY", "minioadmin"),
            secret_key=os.getenv("MINIO_SECRET_KEY", "minioadmin"),
            secure=False #используем HTTP а не HTTPS
        )
        self.bucket_name = "videos"
        self._ensure_bucket_exists()
    
    def _ensure_bucket_exists(self):
        """Создаёт бакет если он не существует"""
        try:
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name)
        except S3Error as e:
            print(f"Ошибка при создании бакета: {e}")
    
    def generate_upload_url(self, filename: str, expires_minutes: int = 60) -> str: #ссылка будет действовать 60 минут
        """Генерирует presigned URL для загрузки видео"""
        try:
            return self.client.presigned_put_object(
                self.bucket_name,
                filename,
                expires=timedelta(minutes=expires_minutes)
            )
        except S3Error as e:
            print(f"Ошибка при генерации ссылки для загрузки: {e}")
            raise
    
    def generate_download_url(self, filename: str, expires_minutes: int = 60) -> str:
        """Генерирует presigned URL для скачивания видео"""
        try:
            return self.client.presigned_get_object(
                self.bucket_name,
                filename,
                expires=timedelta(minutes=expires_minutes)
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

# Синглтон экземпляр
minio_service = MinIOService() #экземпляр сервиса MinIO