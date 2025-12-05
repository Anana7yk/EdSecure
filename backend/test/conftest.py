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
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from uuid import uuid4
import datetime
import jwt

from app.main import app
from app.db.session import get_db
from app.models import Base
from app.core.config import settings


# Фикстура для тестовой базы данных
@pytest.fixture(scope="session")
def engine():
    # Используем SQLite in-memory для тестов
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return engine


@pytest.fixture
def db(engine):
    """Фикстура для сессии базы данных"""
    connection = engine.connect()
    transaction = connection.begin()
    session = sessionmaker(bind=connection)()

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db):
    """Фикстура для тестового клиента"""
    # Переопределяем зависимость get_db для тестов
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    # Очищаем переопределения после теста
    app.dependency_overrides.clear()


# Фикстура для тестового пользователя
@pytest.fixture
def test_user(db: Session):
    from app.models.user import User, UserRole
    from app.core.security import get_password_hash
    
    user = User(
        id=uuid4(),
        first_name="Test",
        last_name="User",
        email=f"test_{uuid4().hex[:8]}@example.com",
        pass_hash=get_password_hash("testpassword123"),
        role=UserRole.user
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


# Фикстура для тестового видео
@pytest.fixture
def test_video(db: Session, test_user):
    from app.models.video import Video, VideoStatus
    from app.models.video_permission import VideoPermission
    
    video = Video(
        id=uuid4(),
        title="Test Video",
        status=VideoStatus.ready,
        path="/test/video.mp4",
        owner_id=test_user.id
    )
    db.add(video)
    db.commit()
    db.refresh(video)
    
    # Добавляем разрешение для пользователя
    permission = VideoPermission(
        id=uuid4(),
        can_view=True,
        can_download=False,
        user_id=test_user.id,
        video_id=video.id
    )
    db.add(permission)
    db.commit()
    
    return video


@pytest.fixture
def test_user_with_token(db: Session):
    """Создает пользователя и возвращает его с валидным токеном"""
    from app.models.user import User, UserRole
    from app.core.security import get_password_hash
    
    # Создаем пользователя
    user = User(
        id=uuid4(),
        first_name="Test",
        last_name="User",
        email=f"test_{uuid4().hex[:8]}@example.com",
        pass_hash=get_password_hash("testpassword123"),
        role=UserRole.user
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    from app.services.jwt_handler import jwt_handler
    
    token = jwt_handler.generate_token(
        user_id=user.id,
        role=user.role.value,
        email=user.email
    )
    
    return user, token


# Фикстура для заголовков с токеном
@pytest.fixture
def auth_headers(test_user_with_token):
    """Возвращает заголовки с токеном авторизации"""
    _, token = test_user_with_token
    return {"Authorization": f"Bearer {token}"}
