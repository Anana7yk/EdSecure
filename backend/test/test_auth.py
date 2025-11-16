import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.models.base import Base
from app.db.session import get_db
from app.core.config import settings

# Настройка in-memory тестовой БД
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
# Используйте StaticPool, чтобы база данных в памяти была общей для подключений, используемых TestClient
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="module")
def test_client():
    # создать таблицы
    Base.metadata.create_all(bind=engine)

    # переопределяем зависимость get_db
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()


def test_register_creates_user(test_client: TestClient):
    payload = {
        "first_name": "Alice",
        "last_name": "Smith",
        "email": "alice@example.com",
        "password": "s3cretPassw0rd",
    }
    resp = test_client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["email"] == payload["email"]
    assert "id" in data


def test_get_token_returns_jwt_and_contains_user_id_and_role(test_client: TestClient):
    email = "alice@example.com"
    password = "s3cretPassw0rd"

    # Получаем токен (GET endpoint)
    resp = test_client.get("/api/v1/auth/token", params={"username": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json().get("access_token")
    assert token, "access_token missing"

    # Декодируем токен и проверяем claims
    secret = getattr(settings, "SECRET_KEY", None) or getattr(settings, "JWT_SECRET_KEY", None)
    payload = jwt.decode(token, secret, algorithms=[settings.ALGORITHM])
    assert "user_id" in payload or "sub" in payload
    assert payload.get("role") == "admin"


def test_invalid_credentials_return_401(test_client: TestClient):
    resp = test_client.get("/api/v1/auth/token", params={"username": "alice@example.com", "password": "wrong"})
    assert resp.status_code == 401


def test_user_info_requires_auth_and_returns_user(test_client: TestClient):
    email = "alice@example.com"
    password = "s3cretPassw0rd"

    # Получаем токен
    resp = test_client.post("/api/v1/auth/token", data={"username": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]

    # Доступ к защищённому маршруту
    headers = {"Authorization": f"Bearer {token}"}
    resp = test_client.get("/api/v1/auth/user_info", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["email"] == email
    assert "id" in data