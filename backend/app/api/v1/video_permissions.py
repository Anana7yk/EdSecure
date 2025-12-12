from typing import List, Optional
from uuid import UUID
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.v1.dependencies import get_current_user, require_roles
from app.models import VideoPermission, Video, UserRole, User
from app.schemas import CreateVideoPermission, VideoPermissionResponse

router = APIRouter(tags=["video_permissions"])


def _is_owner_or_admin(user, video: Video) -> bool:
    """
    Возвращает True, если user — admin, либо пользователь является владельцем видео и имеет роль teacher.
    (Это предотвращает ситуацию, когда, например, student, случайно являющийся owner, получает права.)
    """
    role_val = getattr(user.role, "value", user.role)
    if role_val == UserRole.admin.value:
        return True
    # владелец может управлять правами только если он teacher
    return (video.owner_id == user.id) and (role_val == UserRole.teacher.value)


@router.post(
    "/{video_id}/permissions",
    response_model=VideoPermissionResponse,
)
def grant_permission(
    video_id: UUID,
    request: CreateVideoPermission,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("teacher", "admin")),
):
    """
    Создаёт или обновляет права доступа к видео.
    - Только владелец видео или admin может выдавать права.
    - Возвращает 201 при создании, 200 при обновлении.
    """
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    target_user = db.query(User).filter(User.id == request.user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="Target user not found")

    if (
        request.valid_from
        and request.valid_until
        and request.valid_from > request.valid_until
    ):
        raise HTTPException(status_code=400, detail="valid_from must be <= valid_until")

    # выдаёт права только владелец видео или admin
    if not _is_owner_or_admin(current_user, video):
        raise HTTPException(
            status_code=403, detail="Not allowed (only for admin and video owner)"
        )

    # обновляем или создаём
    current = (
        db.query(VideoPermission)
        .filter_by(user_id=request.user_id, video_id=video_id)
        .first()
    )
    if current:
        current.can_view = request.can_view
        current.can_download = request.can_download
        if request.valid_from is not None:
            current.valid_from = request.valid_from
        if request.valid_until is not None:
            current.valid_until = request.valid_until
        return_status = status.HTTP_200_OK
    else:
        new = {
            "user_id": request.user_id,
            "video_id": video_id,
            "can_view": request.can_view,
            "can_download": request.can_download,
        }
        if request.valid_from is not None:
            new["valid_from"] = request.valid_from
        if request.valid_until is not None:
            new["valid_until"] = request.valid_until

        current = VideoPermission(**new)
        db.add(current)
        return_status = status.HTTP_201_CREATED

    db.commit()
    db.refresh(current)
    pyd = VideoPermissionResponse.model_validate(current)  # получаем Pydantic-модель
    json_str = pyd.model_dump_json()
    return Response(
        content=json_str, media_type="application/json", status_code=return_status
    )


@router.get("/{video_id}/permissions", response_model=List[VideoPermissionResponse])
def list_permissions(
    video_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("teacher", "admin")),
):
    """
    Возвращает список всех прав доступа для видео.
    - Доступен только владельцу видео или admin.
    """
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    # просматривает права только владелец видео или admin
    if not _is_owner_or_admin(current_user, video):
        raise HTTPException(
            status_code=403, detail="Not allowed (only for admin and video owner)"
        )

    return db.query(VideoPermission).filter(VideoPermission.video_id == video_id).all()


@router.delete(
    "/{video_id}/permissions/{user_id}", status_code=status.HTTP_204_NO_CONTENT
)
def revoke_permission(
    video_id: UUID,
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("teacher", "admin")),
):
    """
    Удаляет права доступа пользователя к видео.
    - Доступен только владельцу видео или admin.
    - Возвращает 204 при успешном удалении.
    """
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if not _is_owner_or_admin(current_user, video):
        raise HTTPException(
            status_code=403, detail="Not allowed (only for admin and video owner)"
        )

    permissions = (
        db.query(VideoPermission).filter_by(user_id=user_id, video_id=video_id).first()
    )
    if not permissions:
        raise HTTPException(status_code=404, detail="Permission not found")

    db.delete(permissions)
    db.commit()
    return


@router.get("/{video_id}/check-access")
def check_access(
    video_id: UUID,
    user_id: Optional[UUID] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Проверяет, есть ли у пользователя доступ к видео.
    - По умолчанию проверяет текущего пользователя.
    - Возвращает can_view и can_download.
    """
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    # кто проверяется
    target_user = current_user
    if user_id:
        target_user = db.query(User).filter(User.id == user_id).first()
        if not target_user:
            raise HTTPException(status_code=404, detail="User not found")

    if _is_owner_or_admin(target_user, video):
        return {"can_view": True, "can_download": True}

    perm = (
        db.query(VideoPermission)
        .filter_by(user_id=target_user.id, video_id=video_id)
        .first()
    )

    if not perm:
        return {"can_view": False, "can_download": False}

    now = datetime.now(timezone.utc)
    valid_time = True
    # приведение к UTC для совместимости с SQLite и Postgres (в тестах разные бд)
    perm_from = perm.valid_from
    perm_until = perm.valid_until
    if perm_from and perm_from.tzinfo is None:
        perm_from = perm_from.replace(tzinfo=timezone.utc)
    if perm_until and perm_until.tzinfo is None:
        perm_until = perm_until.replace(tzinfo=timezone.utc)

    if perm_from and perm_from > now:
        valid_time = False
    if perm_until and perm_until < now:
        valid_time = False

    can_view = bool(perm.can_view and valid_time)
    can_download = bool(perm.can_download and valid_time)

    return {"can_view": can_view, "can_download": can_download}
