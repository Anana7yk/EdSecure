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
from app.core.security import verify_password

# Настройка in-memory тестовой БД (общая для TestClient)
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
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

    # переопределяем зависимость get_db на тестовую сессию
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


def register_user(
    client: TestClient,
    first="Alice",
    last="Smith",
    email="alice@example.com",
    password="s3cretPassw0rd",
    role=None,
):
    payload = {
        "first_name": first,
        "last_name": last,
        "email": email,
        "password": password,
    }
    if role:
        payload["role"] = role
    return client.post("/api/v1/auth/register", json=payload)


def get_token_via_get(client: TestClient, username, password):
    return client.get(
        "/api/v1/auth/token", params={"username": username, "password": password}
    )


def get_token_via_post(client: TestClient, username, password):
    return client.post(
        "/api/v1/auth/token", data={"username": username, "password": password}
    )


def test_register_creates_user_and_hashes_password(test_client: TestClient):
    resp = register_user(test_client)
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["email"] == "alice@example.com"
    assert "id" in data

    # Проверим, что пароль не сохраняется в открытом виде (pass_hash поле)
    # Подключаемся к БД напрямую через dependency override
    db = next(app.dependency_overrides[get_db]())
    user = (
        db.execute(
            __import__("sqlalchemy")
            .select(__import__("app").models.User)
            .where(__import__("app").models.User.email == "alice@example.com")
        )
        .scalars()
        .first()
    )
    assert user is not None
    assert not user.pass_hash == "s3cretPassw0rd"
    assert verify_password("s3cretPassw0rd", user.pass_hash)


def test_register_duplicate_returns_400(test_client: TestClient):
    # попытка зарегистрировать того же пользователя снова -> 400
    resp = register_user(test_client)
    assert resp.status_code == 400


def test_get_token_returns_jwt_and_contains_user_id_and_role_get(
    test_client: TestClient,
):
    resp = get_token_via_get(test_client, "alice@example.com", "s3cretPassw0rd")
    assert resp.status_code == 200, resp.text
    token = resp.json().get("access_token")
    assert token, "access_token missing"

    secret = getattr(settings, "JWT_SECRET_KEY", None) or getattr(
        settings, "SECRET_KEY", None
    )
    alg = getattr(settings, "JWT_ALGORITHM", None) or getattr(
        settings, "ALGORITHM", "HS256"
    )
    payload = jwt.decode(token, secret, algorithms=[alg])
    assert ("user_id" in payload) or ("sub" in payload)
    assert payload.get("role") is not None


def test_get_token_invalid_credentials_returns_401_get(test_client: TestClient):
    resp = get_token_via_get(test_client, "alice@example.com", "wrong")
    assert resp.status_code == 401


def test_post_token_oauth_flow_and_user_info(test_client: TestClient):
    # Получаем токен через POST (OAuth2 form)
    resp = get_token_via_post(test_client, "alice@example.com", "s3cretPassw0rd")
    assert resp.status_code == 200, resp.text
    token = resp.json().get("access_token")
    assert token

    # Доступ к защищённому маршруту с валидным токеном
    headers = {"Authorization": f"Bearer {token}"}
    resp = test_client.get("/api/v1/auth/user_info", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["email"] == "alice@example.com"
    assert "id" in data

    # Некорректный/модифицированный токен -> 401
    bad_headers = {"Authorization": "Bearer bad.token.value"}
    resp2 = test_client.get("/api/v1/auth/user_info", headers=bad_headers)
    assert resp2.status_code == 401
