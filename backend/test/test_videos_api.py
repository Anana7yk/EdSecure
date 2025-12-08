# backend/test/test_videos_api.py

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.db.session import get_db
from app.models.base import Base
from app.models import User, Video, VideoStatus, UserRole
from app.schemas.video import VideoCreate
from uuid import uuid4

# Используем in-memory SQLite для тестов
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(name="session")
def session_fixture():
    Base.metadata.create_all(bind=engine)
    with TestingSessionLocal() as session:
        yield session
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(name="client")
def client_fixture(session):
    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db

    # Удаляем AuthMiddleware для тестов, чтобы она не мешала мокать get_current_user
    # Находим индекс AuthMiddleware в списке middleware
    auth_middleware_index = -1
    for i, middleware in enumerate(app.user_middleware):
        if "AuthMiddleware" in str(middleware.cls):
            auth_middleware_index = i
            break

    # Если AuthMiddleware найдена, временно удаляем её
    if auth_middleware_index != -1:
        auth_middleware = app.user_middleware.pop(auth_middleware_index)
    else:
        auth_middleware = None

    yield TestClient(app)

    # Возвращаем AuthMiddleware обратно после тестов
    if auth_middleware:
        app.user_middleware.insert(auth_middleware_index, auth_middleware)
    app.dependency_overrides.clear()


@pytest.fixture
def auth_header(client, session):
    user = User(
        id=uuid4(),
        first_name="Test",
        last_name="User",
        email="test@example.com",
        pass_hash="hashedpassword",
        role=UserRole.user,
    )
    session.add(user)
    session.commit()
    # Это заглушка. В реальном тесте нужно получить токен аутентификации.
    return {"Authorization": "Bearer fake-token"}


@pytest.fixture
def admin_auth_header(client, session):
    admin_user = User(
        id=uuid4(),
        first_name="Admin",
        last_name="User",
        email="admin@example.com",
        pass_hash="hashedadminpassword",
        role=UserRole.admin,
    )
    session.add(admin_user)
    session.commit()
    # Это заглушка. В реальном тесте нужно получить токен аутентификации.
    return {"Authorization": "Bearer fake-admin-token"}


@pytest.fixture
def test_user(session):
    user = User(
        id=uuid4(),
        first_name="Test",
        last_name="User",
        email="test@example.com",
        pass_hash="hashedpassword",
        role=UserRole.user,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@pytest.fixture
def test_admin_user(session):
    admin_user = User(
        id=uuid4(),
        first_name="Admin",
        last_name="User",
        email="admin@example.com",
        pass_hash="hashedadminpassword",
        role=UserRole.admin,
    )
    session.add(admin_user)
    session.commit()
    session.refresh(admin_user)
    return admin_user


@pytest.fixture
def test_video(session, test_user):
    video_create = VideoCreate(
        title="My Test Video",
        path="/videos/test.mp4",
        owner_id=test_user.id,
    )
    video = Video(
        title=video_create.title,
        path=video_create.path,
        owner_id=test_user.id,
        status=VideoStatus.pending,
    )
    session.add(video)
    session.commit()
    session.refresh(video)
    return video


def test_create_video(client, session, test_user):
    # Заглушка для get_current_user, возвращающая test_user
    from app.api.v1.dependencies import get_current_user

    app.dependency_overrides[get_current_user] = lambda: test_user

    video_data = {
        "title": "New Video Title",
        "path": "/new/video.mp4",
        "owner_id": str(test_user.id),
    }
    response = client.post("/api/v1/videos/", json=video_data)

    assert response.status_code == 201
    assert response.json()["title"] == "New Video Title"
    assert response.json()["owner_id"] == str(test_user.id)

    # Очищаем заглушку
    app.dependency_overrides.clear()


def test_get_video(client, session, test_user, test_video):
    # Заглушка для get_current_user, возвращающая test_user
    from app.api.v1.dependencies import get_current_user

    app.dependency_overrides[get_current_user] = lambda: test_user

    response = client.get(f"/api/v1/videos/{test_video.id}/")

    assert response.status_code == 200
    assert response.json()["id"] == str(test_video.id)
    assert response.json()["title"] == test_video.title

    # Очищаем заглушку
    app.dependency_overrides.clear()


def test_get_video_not_found(client, session, test_user):
    # Заглушка для get_current_user, возвращающая test_user
    from app.api.v1.dependencies import get_current_user

    app.dependency_overrides[get_current_user] = lambda: test_user

    response = client.get(f"/api/v1/videos/{uuid4()}/")
    assert response.status_code == 404

    # Очищаем заглушку
    app.dependency_overrides.clear()


def test_get_video_unauthorized(client, session, test_admin_user, test_video):
    # Заглушка для get_current_user, возвращающая другого пользователя
    from app.api.v1.dependencies import get_current_user

    # Создаём совершенно другого пользователя, который не является владельцем или админом
    unauthorized_user = User(
        id=uuid4(),
        first_name="Unauthorized",
        last_name="User",
        email="unauthorized@example.com",
        pass_hash="unauthpass",
        role=UserRole.user,
    )
    session.add(unauthorized_user)
    session.commit()
    session.refresh(unauthorized_user)

    app.dependency_overrides[get_current_user] = lambda: unauthorized_user

    response = client.get(f"/api/v1/videos/{test_video.id}/")

    assert response.status_code == 403

    # Очищаем заглушку
    app.dependency_overrides.clear()


def test_list_videos(client, session, test_user, test_video):
    # Заглушка для get_current_user, возвращающая test_user
    from app.api.v1.dependencies import get_current_user

    app.dependency_overrides[get_current_user] = lambda: test_user

    # Создаём ещё одно видео для того же пользователя
    video_create_2 = VideoCreate(
        title="Another Test Video",
        path="/videos/another.mp4",
        owner_id=test_user.id,
    )
    video_2 = Video(
        id=uuid4(),
        title=video_create_2.title,
        path=video_create_2.path,
        owner_id=video_create_2.owner_id,
        status=VideoStatus.ready,
    )
    session.add(video_2)
    session.commit()
    session.refresh(video_2)

    response = client.get("/api/v1/videos/")

    assert response.status_code == 200
    assert len(response.json()) == 2
    assert any(v["id"] == str(test_video.id) for v in response.json())
    assert any(v["id"] == str(video_2.id) for v in response.json())

    # Очищаем заглушку
    app.dependency_overrides.clear()


def test_list_videos_filter_by_status(client, session, test_user, test_video):
    # Заглушка для get_current_user, возвращающая test_user
    from app.api.v1.dependencies import get_current_user

    app.dependency_overrides[get_current_user] = lambda: test_user

    # Создаём ещё одно видео с другим статусом
    video_create_2 = VideoCreate(
        title="Video with Ready Status",
        path="/videos/ready.mp4",
        owner_id=test_user.id,
    )
    video_2 = Video(
        id=uuid4(),
        title=video_create_2.title,
        path=video_create_2.path,
        owner_id=video_create_2.owner_id,
        status=VideoStatus.ready,
    )
    session.add(video_2)
    session.commit()
    session.refresh(video_2)

    response = client.get(f"/api/v1/videos/?video_status={VideoStatus.ready.value}")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == str(video_2.id)

    # Очищаем заглушку
    app.dependency_overrides.clear()


def test_list_videos_admin_can_filter_by_owner(
    client, session, test_admin_user, test_user, test_video
):
    # Заглушка для get_current_user, возвращающая test_admin_user
    from app.api.v1.dependencies import get_current_user

    app.dependency_overrides[get_current_user] = lambda: test_admin_user

    # Создаём видео для другого пользователя
    other_user = User(
        id=uuid4(),
        first_name="Other",
        last_name="User",
        email="other@example.com",
        pass_hash="otherpass",
        role=UserRole.user,
    )
    session.add(other_user)
    session.commit()
    session.refresh(other_user)

    video_for_other_user = VideoCreate(
        title="Video for Other User",
        path="/videos/other.mp4",
        owner_id=other_user.id,
    )
    video_other = Video(
        id=uuid4(),
        title=video_for_other_user.title,
        path=video_for_other_user.path,
        owner_id=video_for_other_user.owner_id,
        status=VideoStatus.pending,
    )
    session.add(video_other)
    session.commit()
    session.refresh(video_other)

    response = client.get(f"/api/v1/videos/?owner_id={str(test_user.id)}")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == str(test_video.id)

    # Очищаем заглушку
    app.dependency_overrides.clear()


def test_update_video(client, session, test_user, test_video):
    # Заглушка для get_current_user, возвращающая test_user
    from app.api.v1.dependencies import get_current_user

    app.dependency_overrides[get_current_user] = lambda: test_user

    update_data = {"title": "Updated Video Title"}
    response = client.put(f"/api/v1/videos/{test_video.id}/", json=update_data)

    assert response.status_code == 200
    assert response.json()["title"] == "Updated Video Title"
    session.refresh(
        test_video
    )  # Обновляем объект видео, чтобы получить актуальные данные
    assert test_video.title == "Updated Video Title"

    # Очищаем заглушку
    app.dependency_overrides.clear()


def test_update_video_unauthorized(client, session, test_admin_user, test_video):
    # Заглушка для get_current_user, возвращающая другого пользователя
    from app.api.v1.dependencies import get_current_user

    # Создаём совершенно другого пользователя, который не является владельцем или админом
    unauthorized_user = User(
        id=uuid4(),
        first_name="Unauthorized",
        last_name="User",
        email="unauthorized@example.com",
        pass_hash="unauthpass",
        role=UserRole.user,
    )
    session.add(unauthorized_user)
    session.commit()
    session.refresh(unauthorized_user)

    app.dependency_overrides[get_current_user] = lambda: unauthorized_user

    update_data = {"title": "Attempted Unauthorized Update"}
    response = client.put(f"/api/v1/videos/{test_video.id}/", json=update_data)

    assert response.status_code == 403

    # Очищаем заглушку
    app.dependency_overrides.clear()


def test_delete_video(client, session, test_user, test_video):
    # Заглушка для get_current_user, возвращающая test_user
    from app.api.v1.dependencies import get_current_user

    app.dependency_overrides[get_current_user] = lambda: test_user

    # Сохраняем ID видео до удаления
    video_id = test_video.id

    response = client.delete(f"/api/v1/videos/{video_id}/")

    assert response.status_code == 204
    # Проверяем, что видео действительно удалено из базы данных
    deleted_video = session.query(Video).filter(Video.id == video_id).first()
    assert deleted_video is None

    # Очищаем заглушку
    app.dependency_overrides.clear()


def test_delete_video_unauthorized(client, session, test_admin_user, test_video):
    # Заглушка для get_current_user, возвращающая другого пользователя
    from app.api.v1.dependencies import get_current_user

    # Создаём совершенно другого пользователя, который не является владельцем или админом
    unauthorized_user = User(
        id=uuid4(),
        first_name="Unauthorized",
        last_name="User",
        email="unauthorized@example.com",
        pass_hash="unauthpass",
        role=UserRole.user,
    )
    session.add(unauthorized_user)
    session.commit()
    session.refresh(unauthorized_user)

    app.dependency_overrides[get_current_user] = lambda: unauthorized_user

    response = client.delete(f"/api/v1/videos/{test_video.id}/")

    assert response.status_code == 403

    # Очищаем заглушку
    app.dependency_overrides.clear()
