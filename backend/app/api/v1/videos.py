from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session
from app.schemas.video import VideoCreate, VideoResponse, VideoUpdate
from app.api.v1.dependencies import get_db, get_current_user
from app.services.video_service import video_service
from app.models import User
from uuid import UUID
from app.models import UserRole
from app.schemas.video import VideoStatus

router = APIRouter(tags=["videos"])


@router.post("/", response_model=VideoResponse, status_code=status.HTTP_201_CREATED)
async def create_video(
    video_create: VideoCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Создаёт метаданные нового видео."""
    return video_service.create_video(db, video_create, current_user.id)


@router.get("/{video_id}/", response_model=VideoResponse)
async def get_video(
    video_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Получает метаданные видео по его UUID. Доступно владельцу или администратору."""
    video = video_service.get_video_by_id(db, video_id)
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Video not found"
        )

    if not (current_user.id == video.owner_id or current_user.role == UserRole.admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this video",
        )

    return video


@router.get("/", response_model=list[VideoResponse])
async def list_videos(
    owner_id: UUID | None = None,
    video_status: VideoStatus | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Получает список видео с возможностью фильтрации по владельцу и статусу. Доступно только администраторам или владельцам для их собственных видео."""
    # Только администратор может просматривать видео других пользователей
    if owner_id and current_user.role != UserRole.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view other users' videos",
        )

    # Если не указан owner_id и пользователь не админ, показываем только его видео
    if not owner_id and current_user.role != UserRole.admin:
        owner_id = current_user.id

    videos = video_service.list_videos(db, owner_id=owner_id, video_status=video_status)

    # Если пользователь не админ, убедимся, что он видит только свои видео
    if current_user.role != UserRole.admin:
        videos = [video for video in videos if video.owner_id == current_user.id]

    return videos


@router.put("/{video_id}/", response_model=VideoResponse)
async def update_video(
    video_id: UUID,
    video_update: VideoUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Обновляет метаданные видео по его UUID. Доступно владельцу или администратору."""
    video = video_service.get_video_by_id(db, video_id)
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Video not found"
        )

    # Проверка прав доступа
    if not (current_user.id == video.owner_id or current_user.role == UserRole.admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this video",
        )

    updated_video = video_service.update_video(db, video_id, video_update)
    if not updated_video:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update video",
        )

    return updated_video


@router.delete("/{video_id}/", status_code=status.HTTP_204_NO_CONTENT)
async def delete_video(
    video_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Удаляет видео по его UUID. Доступно владельцу или администратору."""
    video = video_service.get_video_by_id(db, video_id)
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Video not found"
        )

    # Проверка прав доступа
    if not (current_user.id == video.owner_id or current_user.role == UserRole.admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this video",
        )

    if not video_service.delete_video(db, video_id):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete video",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
