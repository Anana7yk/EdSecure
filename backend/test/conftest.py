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
    "MINIO_ROOT_USER": "minioadmin",
    "MINIO_ROOT_PASSWORD": "minioadmin",
    "MINIO_BUCKET_NAME": "mybucket",
    "PUBLIC_MINIO_HOST_WITH_PORT": "localhost",
    # JWT / security
    "JWT_SECRET_KEY": "test-jwt-secret",
    "JWT_ALGORITHM": "HS256",
    "BCRYPT_ROUNDS": "4",
    # временно для тестового фронта
    "VIDEOS_PATH_HOST": "./videos",
    "VIDEOS_PATH_CONTAINER": "/videos",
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
