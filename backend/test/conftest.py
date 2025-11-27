import os
import sys
import types

# Установить значения по умолчанию для Settings до импорта app
DEFAULT_ENV = {
    # Database / запуск
    "DATABASE_URL": "sqlite:///:memory:",
    "DATABASE_URL_LOCAL": "sqlite:///:memory:",
    "START": "local",
    # SQLAdmin
    "ADMIN_LOGIN": "admin",
    "ADMIN_PASSWORD": "admin_pass",
    "ADMIN_SECRET_KEY": "test_admin_key",
    # MinIO (заглушки в тестах)
    "MINIO_ENDPOINT": "localhost:9000",
    "MINIO_ACCESS_KEY": "minioadmin",
    "MINIO_SECRET_KEY": "minioadmin",
    "MINIO_BUCKET_NAME": "mybucket",
    # JWT / security
    "JWT_SECRET_KEY": "test-jwt-secret",
    "JWT_ALGORITHM": "HS256",
    "BCRYPT_ROUNDS": "4",
    # Доп. переменные, если проект ожидает их
    "SECRET_KEY": "test-jwt-secret",
    "ALGORITHM": "HS256",
    "ACCESS_TOKEN_EXPIRE_MINUTES": "60",
}
for k, v in DEFAULT_ENV.items():
    os.environ.setdefault(k, v)

os.environ["PYTEST_RUNNING"] = "1"


# --- Подмена MinIO-сервиса, чтобы при импорте приложения не происходили сетевые обращения ---
class _DummyMinioClient:
    def bucket_exists(self, bucket):
        return True

    def make_bucket(self, bucket):
        return None

    def presigned_put_object(self, bucket, filename, expires=None):
        return f"http://example.local/{bucket}/{filename}"

    def presigned_get_object(self, bucket, filename, expires=None):
        return f"http://example.local/{bucket}/{filename}"

    def stat_object(self, bucket, filename):
        # симулируем отсутствие файла через исключение аналогично MinIO SDK
        class DummyError(Exception):
            pass

        raise DummyError


_fake_mod = types.ModuleType("app.services.minio_service")
_fake_mod.minio_service = types.SimpleNamespace(
    client=_DummyMinioClient(),
    bucket_name=os.environ.get("MINIO_BUCKET_NAME", "mybucket"),
)
sys.modules["app.services.minio_service"] = _fake_mod
# --- конец заглушки ---

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db.session import get_db
from app.models import Base

# In-memory SQLite для тестов
TEST_DATABASE_URL = "sqlite:///:memory:"

@pytest.fixture(scope="function")
def client():
    """Test client с изолированной in-memory БД"""
    # Создаем движок для тестов
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    
    # Создаем таблицы
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Переопределяем зависимость БД
    def override_get_db():
        try:
            db = TestingSessionLocal()
            yield db
        finally:
            db.close()
    
    app.dependency_overrides[get_db] = override_get_db
    
    # Создаем клиент
    with TestClient(app) as test_client:
        yield test_client
    
    # Восстанавливаем оригинальную зависимость
    app.dependency_overrides.clear()
