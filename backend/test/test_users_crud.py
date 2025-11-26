import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.main import app
from app.models import Base
from app.db.session import get_db
from app.core.config import settings
from app.core.security import verify_password

# Настройка in-memory тестовой БД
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


@pytest.fixture(scope="module")
def auth_token(test_client: TestClient):
    """Создает пользователя и возвращает токен для авторизации"""
    # Регистрируем пользователя
    register_response = test_client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Test",
            "last_name": "User",
            "email": "test@example.com",
            "password": "testpassword123",
        },
    )
    assert register_response.status_code == 201

    # Получаем токен
    token_response = test_client.post(
        "/api/v1/auth/token",
        data={"username": "test@example.com", "password": "testpassword123"},
    )
    assert token_response.status_code == 200
    return token_response.json()["access_token"]


def get_auth_headers(token: str):
    """Возвращает заголовки с токеном авторизации"""
    return {"Authorization": f"Bearer {token}"}


def unique_email(prefix: str = "user") -> str:
    """Генерирует уникальный email, чтобы тесты не конфликтовали между собой."""
    return f"{prefix}_{uuid.uuid4()}@example.com"


class TestCreateUser:
    """Тесты для POST /users"""

    def test_create_user_success(self, test_client: TestClient, auth_token: str):
        """Успешное создание пользователя"""
        response = test_client.post(
            "/api/v1/users",
            json={
                "first_name": "John",
                "last_name": "Doe",
                "email": "john@example.com",
                "password": "securepass123",
            },
            headers=get_auth_headers(auth_token),
        )
        assert response.status_code == 201
        data = response.json()
        assert data["first_name"] == "John"
        assert data["last_name"] == "Doe"
        assert data["email"] == "john@example.com"
        assert "id" in data
        assert "pass_hash" not in data  # Пароль не должен быть в ответе

    def test_create_user_duplicate_email(
        self, test_client: TestClient, auth_token: str
    ):
        """Попытка создать пользователя с существующим email"""
        # Создаем первого пользователя
        test_client.post(
            "/api/v1/users",
            json={
                "first_name": "Jane",
                "last_name": "Smith",
                "email": "jane@example.com",
                "password": "password123",
            },
            headers=get_auth_headers(auth_token),
        )

        # Пытаемся создать второго с тем же email
        response = test_client.post(
            "/api/v1/users",
            json={
                "first_name": "Jane2",
                "last_name": "Smith2",
                "email": "jane@example.com",
                "password": "password123",
            },
            headers=get_auth_headers(auth_token),
        )
        assert response.status_code == 400
        assert "уже существует" in response.json()["detail"]

    def test_create_user_without_token(self, test_client: TestClient):
        """Попытка создать пользователя без токена"""
        response = test_client.post(
            "/api/v1/users",
            json={
                "first_name": "John",
                "last_name": "Doe",
                "email": "john2@example.com",
                "password": "securepass123",
            },
        )
        assert response.status_code == 401

    def test_create_user_invalid_token(self, test_client: TestClient):
        """Попытка создать пользователя с невалидным токеном"""
        response = test_client.post(
            "/api/v1/users",
            json={
                "first_name": "John",
                "last_name": "Doe",
                "email": "john3@example.com",
                "password": "securepass123",
            },
            headers={"Authorization": "Bearer invalid_token"},
        )
        assert response.status_code == 401

    def test_create_user_short_password(self, test_client: TestClient, auth_token: str):
        """Попытка создать пользователя с коротким паролем"""
        response = test_client.post(
            "/api/v1/users",
            json={
                "first_name": "John",
                "last_name": "Doe",
                "email": "john4@example.com",
                "password": "short",  # Меньше 8 символов
            },
            headers=get_auth_headers(auth_token),
        )
        assert response.status_code == 422  # Validation error


class TestGetUser:
    """Тесты для GET /users/{user_id}"""

    def test_get_user_success(self, test_client: TestClient, auth_token: str):
        """Успешное получение пользователя"""
        # Создаем пользователя
        create_response = test_client.post(
            "/api/v1/users",
            json={
                "first_name": "Alice",
                "last_name": "Wonder",
                "email": "alice@example.com",
                "password": "password123",
            },
            headers=get_auth_headers(auth_token),
        )
        assert create_response.status_code == 201
        user_id = create_response.json()["id"]

        # Получаем пользователя
        response = test_client.get(
            f"/api/v1/users/{user_id}",
            headers=get_auth_headers(auth_token),
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == user_id
        assert data["email"] == "alice@example.com"

    def test_get_user_not_found(self, test_client: TestClient, auth_token: str):
        """Попытка получить несуществующего пользователя"""
        import uuid

        fake_id = str(uuid.uuid4())
        response = test_client.get(
            f"/api/v1/users/{fake_id}",
            headers=get_auth_headers(auth_token),
        )
        assert response.status_code == 404
        assert "не найден" in response.json()["detail"]

    def test_get_user_without_token(self, test_client: TestClient, auth_token: str):
        """Попытка получить пользователя без токена"""
        # Создаем пользователя
        create_response = test_client.post(
            "/api/v1/users",
            json={
                "first_name": "Bob",
                "last_name": "Builder",
                "email": "bob@example.com",
                "password": "password123",
            },
            headers=get_auth_headers(auth_token),
        )
        user_id = create_response.json()["id"]

        # Пытаемся получить без токена
        response = test_client.get(f"/api/v1/users/{user_id}")
        assert response.status_code == 401


class TestListUsers:
    """Тесты для GET /users"""

    def test_list_users_success(self, test_client: TestClient, auth_token: str):
        """Успешное получение списка пользователей"""
        # Создаем несколько пользователей
        for i in range(3):
            test_client.post(
                "/api/v1/users",
                json={
                    "first_name": f"User{i}",
                    "last_name": f"Last{i}",
                    "email": f"user{i}@example.com",
                    "password": "password123",
                },
                headers=get_auth_headers(auth_token),
            )

        # Получаем список
        response = test_client.get(
            "/api/v1/users",
            headers=get_auth_headers(auth_token),
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 3  # Минимум 3 созданных + тестовый пользователь

    def test_list_users_without_token(self, test_client: TestClient):
        """Попытка получить список пользователей без токена"""
        response = test_client.get("/api/v1/users")
        assert response.status_code == 401


class TestUpdateUser:
    """Тесты для PUT /users/{user_id}"""

    def test_update_user_success(self, test_client: TestClient, auth_token: str):
        """Успешное обновление пользователя"""
        # Создаем пользователя
        create_response = test_client.post(
            "/api/v1/users",
            json={
                "first_name": "Charlie",
                "last_name": "Brown",
                "email": "charlie@example.com",
                "password": "password123",
            },
            headers=get_auth_headers(auth_token),
        )
        user_id = create_response.json()["id"]

        # Обновляем пользователя
        response = test_client.put(
            f"/api/v1/users/{user_id}",
            json={
                "first_name": "CharlieUpdated",
                "last_name": "BrownUpdated",
            },
            headers=get_auth_headers(auth_token),
        )
        assert response.status_code == 200
        data = response.json()
        assert data["first_name"] == "CharlieUpdated"
        assert data["last_name"] == "BrownUpdated"
        assert data["email"] == "charlie@example.com"  # Email не менялся

    def test_update_user_password(self, test_client: TestClient, auth_token: str):
        """Обновление пароля пользователя"""
        # Создаем пользователя
        create_response = test_client.post(
            "/api/v1/users",
            json={
                "first_name": "David",
                "last_name": "Wilson",
                "email": "david@example.com",
                "password": "oldpassword123",
            },
            headers=get_auth_headers(auth_token),
        )
        user_id = create_response.json()["id"]

        # Обновляем пароль
        response = test_client.put(
            f"/api/v1/users/{user_id}",
            json={"password": "newpassword123"},
            headers=get_auth_headers(auth_token),
        )
        assert response.status_code == 200

        # Проверяем, что пароль изменился (через прямую проверку в БД)
        db = next(app.dependency_overrides[get_db]())
        from app.models import User
        from sqlalchemy import select

        user_uuid = uuid.UUID(user_id)
        user = db.execute(select(User).where(User.id == user_uuid)).scalars().first()
        assert user is not None
        assert verify_password("newpassword123", user.pass_hash)

    def test_update_user_not_found(self, test_client: TestClient, auth_token: str):
        """Попытка обновить несуществующего пользователя"""
        import uuid

        fake_id = str(uuid.uuid4())
        response = test_client.put(
            f"/api/v1/users/{fake_id}",
            json={"first_name": "Updated"},
            headers=get_auth_headers(auth_token),
        )
        assert response.status_code == 404

    def test_update_user_duplicate_email(
        self, test_client: TestClient, auth_token: str
    ):
        """Попытка обновить email на уже существующий"""
        # Создаем двух пользователей
        user1_email = unique_email("user1")
        user1_response = test_client.post(
            "/api/v1/users",
            json={
                "first_name": "User1",
                "last_name": "Last1",
                "email": user1_email,
                "password": "password123",
            },
            headers=get_auth_headers(auth_token),
        )
        assert user1_response.status_code == 201, user1_response.text
        user1_id = user1_response.json()["id"]

        user2_response = test_client.post(
            "/api/v1/users",
            json={
                "first_name": "User2",
                "last_name": "Last2",
                "email": unique_email("user2"),
                "password": "password123",
            },
            headers=get_auth_headers(auth_token),
        )
        assert user2_response.status_code == 201, user2_response.text
        user2_id = user2_response.json()["id"]

        # Пытаемся изменить email второго пользователя на email первого
        response = test_client.put(
            f"/api/v1/users/{user2_id}",
            json={"email": user1_email},
            headers=get_auth_headers(auth_token),
        )
        assert response.status_code == 400
        assert "уже существует" in response.json()["detail"]

    def test_update_user_without_token(self, test_client: TestClient, auth_token: str):
        """Попытка обновить пользователя без токена"""
        # Создаем пользователя
        create_response = test_client.post(
            "/api/v1/users",
            json={
                "first_name": "Eve",
                "last_name": "Adams",
                "email": "eve@example.com",
                "password": "password123",
            },
            headers=get_auth_headers(auth_token),
        )
        user_id = create_response.json()["id"]

        # Пытаемся обновить без токена
        response = test_client.put(
            f"/api/v1/users/{user_id}",
            json={"first_name": "Updated"},
        )
        assert response.status_code == 401


class TestDeleteUser:
    """Тесты для DELETE /users/{user_id}"""

    def test_delete_user_success(self, test_client: TestClient, auth_token: str):
        """Успешное удаление пользователя"""
        # Создаем пользователя
        create_response = test_client.post(
            "/api/v1/users",
            json={
                "first_name": "Frank",
                "last_name": "Miller",
                "email": "frank@example.com",
                "password": "password123",
            },
            headers=get_auth_headers(auth_token),
        )
        user_id = create_response.json()["id"]

        # Удаляем пользователя
        response = test_client.delete(
            f"/api/v1/users/{user_id}",
            headers=get_auth_headers(auth_token),
        )
        assert response.status_code == 204

        # Проверяем, что пользователь удален
        get_response = test_client.get(
            f"/api/v1/users/{user_id}",
            headers=get_auth_headers(auth_token),
        )
        assert get_response.status_code == 404

    def test_delete_user_not_found(self, test_client: TestClient, auth_token: str):
        """Попытка удалить несуществующего пользователя"""
        import uuid

        fake_id = str(uuid.uuid4())
        response = test_client.delete(
            f"/api/v1/users/{fake_id}",
            headers=get_auth_headers(auth_token),
        )
        assert response.status_code == 404

    def test_delete_user_without_token(self, test_client: TestClient, auth_token: str):
        """Попытка удалить пользователя без токена"""
        # Создаем пользователя
        create_response = test_client.post(
            "/api/v1/users",
            json={
                "first_name": "Grace",
                "last_name": "Hopper",
                "email": "grace@example.com",
                "password": "password123",
            },
            headers=get_auth_headers(auth_token),
        )
        user_id = create_response.json()["id"]

        # Пытаемся удалить без токена
        response = test_client.delete(f"/api/v1/users/{user_id}")
        assert response.status_code == 401


class TestEdgeCases:
    """Тесты для edge cases"""

    def test_create_user_with_role(self, test_client: TestClient, auth_token: str):
        """Создание пользователя с указанием роли"""
        response = test_client.post(
            "/api/v1/users",
            json={
                "first_name": "Admin",
                "last_name": "User",
                "email": "admin@example.com",
                "password": "password123",
                "role": "admin",
            },
            headers=get_auth_headers(auth_token),
        )
        assert response.status_code == 201
        data = response.json()
        assert data["role"] == "admin"

    def test_update_user_partial(self, test_client: TestClient, auth_token: str):
        """Частичное обновление пользователя (только одно поле)"""
        # Создаем пользователя
        create_response = test_client.post(
            "/api/v1/users",
            json={
                "first_name": "Henry",
                "last_name": "Ford",
                "email": "henry@example.com",
                "password": "password123",
            },
            headers=get_auth_headers(auth_token),
        )
        user_id = create_response.json()["id"]
        original_email = create_response.json()["email"]

        # Обновляем только имя
        response = test_client.put(
            f"/api/v1/users/{user_id}",
            json={"first_name": "HenryUpdated"},
            headers=get_auth_headers(auth_token),
        )
        assert response.status_code == 200
        data = response.json()
        assert data["first_name"] == "HenryUpdated"
        assert data["last_name"] == "Ford"  # Не изменилось
        assert data["email"] == original_email  # Не изменилось

    def test_update_user_same_email(self, test_client: TestClient, auth_token: str):
        """Обновление пользователя с тем же email (должно работать)"""
        # Создаем пользователя
        create_response = test_client.post(
            "/api/v1/users",
            json={
                "first_name": "Ivan",
                "last_name": "Ivanov",
                "email": "ivan@example.com",
                "password": "password123",
            },
            headers=get_auth_headers(auth_token),
        )
        user_id = create_response.json()["id"]

        # Обновляем с тем же email
        response = test_client.put(
            f"/api/v1/users/{user_id}",
            json={"email": "ivan@example.com", "first_name": "IvanUpdated"},
            headers=get_auth_headers(auth_token),
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "ivan@example.com"
        assert data["first_name"] == "IvanUpdated"
