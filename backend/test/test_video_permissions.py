import uuid
from datetime import datetime, timedelta, timezone
import pytest

from uuid import UUID

from app.models import Base, User, Video, VideoPermission, UserRole
from app.db.session import engine, SessionLocal
from app.api.v1.video_permissions import (
    grant_permission,
    revoke_permission,
    check_access,
    list_permissions,
)
from app.schemas.video_permission import CreateVideoPermission
from sqlalchemy.orm import Session


@pytest.fixture(scope="module")
def db():
    """
    Создаёт временную ДБ (sqlite:///:memory:) на уровне модуля,
    создаёт все таблицы, отдаёт сессию и удаляет таблицы в teardown.
    """
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


def _create_user(db: Session, role: UserRole = UserRole.student) -> User:
    user = User(
        first_name="Test",
        last_name="User",
        email=f"{uuid.uuid4().hex}@example.local",
        pass_hash="x",
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _create_video(db: Session, owner: User) -> Video:
    video = Video(title="t", path="/p", owner_id=owner.id, status="pending")
    db.add(video)
    db.commit()
    db.refresh(video)
    return video


def _get_permission(db: Session, user_id: UUID, video_id: UUID):
    return (
        db.query(VideoPermission).filter_by(user_id=user_id, video_id=video_id).first()
    )


def test_grant_permission_create(db: Session):
    owner = _create_user(db, role=UserRole.teacher)
    target = _create_user(db, role=UserRole.student)
    video = _create_video(db, owner=owner)

    req = CreateVideoPermission(
        user_id=target.id,
        video_id=video.id,
        can_view=True,
        can_download=False,
    )

    # вызываем функцию напрямую, current_user = владелец
    resp = grant_permission(video.id, req, db=db, current_user=owner)

    # убедимся, что запись в ДБ появилась
    perm = _get_permission(db, target.id, video.id)
    assert perm is not None
    assert perm.user_id == target.id
    assert perm.video_id == video.id
    assert perm.can_view is True
    assert perm.can_download is False


def test_grant_permission_update(db: Session):
    owner = _create_user(db, role=UserRole.teacher)
    target = _create_user(db)
    video = _create_video(db, owner=owner)

    # создаём первоначальную запись
    initial = CreateVideoPermission(
        user_id=target.id, video_id=video.id, can_view=False, can_download=False
    )
    grant_permission(video.id, initial, db=db, current_user=owner)

    # обновляем - ставим can_view=True
    update = CreateVideoPermission(
        user_id=target.id, video_id=video.id, can_view=True, can_download=False
    )
    grant_permission(video.id, update, db=db, current_user=owner)

    perm = _get_permission(db, target.id, video.id)
    assert perm is not None
    assert perm.can_view is True
    assert perm.can_download is False


def test_revoke_permission(db: Session):
    owner = _create_user(db, role=UserRole.teacher)
    target = _create_user(db)
    video = _create_video(db, owner=owner)

    req = CreateVideoPermission(
        user_id=target.id, video_id=video.id, can_view=True, can_download=True
    )
    grant_permission(video.id, req, db=db, current_user=owner)

    # убедимся, что есть
    perm = _get_permission(db, target.id, video.id)
    assert perm is not None

    # вызываем revoke
    revoke_permission(video.id, target.id, db=db, current_user=owner)

    perm_after = _get_permission(db, target.id, video.id)
    assert perm_after is None


def test_check_access_time_window(db: Session):
    owner = _create_user(db, role=UserRole.teacher)
    target = _create_user(db)
    video = _create_video(db, owner=owner)

    # даём право, но только с завтрашней даты (т.е. сейчас ещё не действительно)
    tomorrow = datetime.now(timezone.utc) + timedelta(days=1)
    req = CreateVideoPermission(
        user_id=target.id,
        video_id=video.id,
        can_view=True,
        can_download=False,
        valid_from=tomorrow,
        valid_until=None,
    )
    grant_permission(video.id, req, db=db, current_user=owner)

    # проверяем доступ сейчас — ожидаем False
    result = check_access(video.id, user_id=target.id, db=db, current_user=owner)
    assert result["can_view"] is False
    assert result["can_download"] is False

    # уменьшим valid_from, сделаем его в прошлом — и доступ появится
    past = datetime.now() - timedelta(days=1)
    update_req = CreateVideoPermission(
        user_id=target.id,
        video_id=video.id,
        can_view=True,
        can_download=False,
        valid_from=past,
    )
    grant_permission(video.id, update_req, db=db, current_user=owner)

    result2 = check_access(video.id, user_id=target.id, db=db, current_user=owner)
    assert result2["can_view"] is True
    assert result2["can_download"] is False


def test_list_permissions_only_owner_or_admin(db: Session):
    owner = _create_user(db, role=UserRole.teacher)
    other = _create_user(db)
    admin = _create_user(db, role=UserRole.admin)
    target = _create_user(db)
    video = _create_video(db, owner=owner)

    # создаём пару прав
    req = CreateVideoPermission(
        user_id=target.id, video_id=video.id, can_view=True, can_download=False
    )
    grant_permission(video.id, req, db=db, current_user=owner)

    # владелец видит
    perms_owner = list_permissions(video.id, db=db, current_user=owner)
    assert isinstance(perms_owner, list)
    assert len(perms_owner) >= 1

    # админ видит
    perms_admin = list_permissions(video.id, db=db, current_user=admin)
    assert isinstance(perms_admin, list)
    assert len(perms_admin) >= 1

    # другой пользователь не может — ожидаем HTTPException (403)
    with pytest.raises(Exception) as exc:
        list_permissions(video.id, db=db, current_user=other)
    # убедимся, что это HTTPException с кодом 403
    assert getattr(exc.value, "status_code", None) == 403


def test_grant_permission_invalid_dates(db: Session):
    owner = _create_user(db, role=UserRole.teacher)
    target = _create_user(db)
    video = _create_video(db, owner=owner)

    invalid_req = CreateVideoPermission(
        user_id=target.id,
        video_id=video.id,
        can_view=True,
        can_download=True,
        valid_from=datetime.now(timezone.utc) + timedelta(days=1),
        valid_until=datetime.now(timezone.utc),  # valid_from > valid_until
    )

    # Ожидаем HTTPException с кодом 400
    import pytest
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc:
        grant_permission(video.id, invalid_req, db=db, current_user=owner)

    assert exc.value.status_code == 400
    assert "valid_from must be <=" in exc.value.detail
