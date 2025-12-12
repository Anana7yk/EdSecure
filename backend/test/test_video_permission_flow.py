import pytest
from fastapi.testclient import TestClient
from uuid import uuid4

from app.main import app
from app.models import User, Video, UserRole, VideoStatus


def test_owner_can_grant_and_revoke_permission(client, session):
    # Создаём владельца и целевого пользователя
    owner = User(
        id=uuid4(),
        first_name="Owner",
        last_name="User",
        email="owner@example.com",
        pass_hash="ownerpass",
        role=UserRole.user,
    )
    target = User(
        id=uuid4(),
        first_name="Target",
        last_name="User",
        email="target@example.com",
        pass_hash="targetpass",
        role=UserRole.user,
    )
    session.add_all([owner, target])
    session.commit()

    # Создаём видео, принадлежащее owner
    video = Video(
        id=uuid4(),
        title="Perm test video",
        path="/videos/perm_test.mp4",
        owner_id=owner.id,
        status=VideoStatus.ready,
    )
    session.add(video)
    session.commit()

    # Заглушка get_current_user -> owner для операции выдачи прав
    from app.api.v1.dependencies import get_current_user

    app.dependency_overrides[get_current_user] = lambda: owner

    # Выдаём права target пользователю
    payload = {
        "user_id": str(target.id),
        "video_id": str(video.id),
        "can_view": True,
        "can_download": True,
    }

    resp = client.post(
        f"/api/v1/video_permissions/{video.id}/permissions", json=payload
    )
    assert resp.status_code in (200, 201)

    # Проверяем доступ через check-access
    check = client.get(
        f"/api/v1/video_permissions/{video.id}/check-access?user_id={target.id}"
    )
    assert check.status_code == 200
    data = check.json()
    assert data.get("can_view") is True
    assert data.get("can_download") is True

    # Теперь удаляем права (revocation)
    del_resp = client.delete(
        f"/api/v1/video_permissions/{video.id}/permissions/{target.id}"
    )
    assert del_resp.status_code == 204

    # После удаления доступ должен отсутствовать
    check2 = client.get(
        f"/api/v1/video_permissions/{video.id}/check-access?user_id={target.id}"
    )
    assert check2.status_code == 200
    data2 = check2.json()
    assert data2.get("can_view") is False
    assert data2.get("can_download") is False

    app.dependency_overrides.clear()
