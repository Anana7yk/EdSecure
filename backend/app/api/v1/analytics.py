from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID

from app.db.session import get_db
from app.models.user import User
from app.models.video import Video
from app.models.analytics import ViewingSession, ViewingEvent
from app.schemas.analytics import (
    ViewingSessionCreate,
    ViewingSessionResponse,
    ViewingEventCreate,
    ViewingEventResponse,
)
from app.services.analytics_service import AnalyticsService
from app.api.v1.dependencies import get_current_user

router = APIRouter()


@router.post(
    "/sessions/start",
    response_model=ViewingSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def start_viewing_session(
    session_data: ViewingSessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Начать новую сессию просмотра видео.

    - **video_id**: ID видео
    - **total_video_duration**: Общая длительность видео в секундах
    - **device_type**: Тип устройства (опционально)
    - **browser**: Браузер (опционально)
    - **ip_address**: IP адрес (опционально)
    """

    try:
        """
        # Проверяем права доступа к видео
        has_permission = any(
            perm.video_id == session_data.video_id and perm.can_view
            for perm in current_user.permissions
        )

        if not has_permission:
            # Проверяем, является ли пользователь владельцем видео
            video = db.query(Video).filter(
                Video.id == session_data.video_id,
                Video.owner_id == current_user.id
            ).first()

            if not video:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="No permission to view this video"
                )
        """

        session = AnalyticsService.create_viewing_session(
            db=db, user_id=current_user.id, session_data=session_data
        )
        return session
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create viewing session: {str(e)}",
        )


@router.post(
    "/events", response_model=ViewingEventResponse, status_code=status.HTTP_201_CREATED
)
async def track_viewing_event(
    event_data: ViewingEventCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Трекать событие просмотра видео.

    Доступные типы событий: play, pause, seek, complete, buffer, quality_change

    Для seek события в event_data можно передать:
    ```json
    {
        "from_time": 10,
        "to_time": 30
    }
    ```
    """
    try:
        # Проверяем, принадлежит ли сессия текущему пользователю
        from sqlalchemy import select

        session = (
            db.execute(
                select(ViewingSession).where(
                    ViewingSession.id == event_data.session_id,
                    ViewingSession.user_id == current_user.id,
                )
            )
            .scalars()
            .first()
        )

        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Viewing session not found or access denied",
            )

        event = AnalyticsService.track_viewing_event(db=db, event_data=event_data)
        return event
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to track event: {str(e)}",
        )


@router.get("/sessions", response_model=List[ViewingSessionResponse])
async def get_my_sessions(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Получить мои сессии просмотра"""
    from sqlalchemy import select

    sessions = (
        db.execute(
            select(ViewingSession)
            .where(ViewingSession.user_id == current_user.id)
            .order_by(ViewingSession.start_time.desc())
            .offset(skip)
            .limit(limit)
        )
        .scalars()
        .all()
    )

    return list(sessions)


@router.get("/sessions/{session_id}/events", response_model=List[ViewingEventResponse])
async def get_session_events(
    session_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Получить события конкретной сессии"""
    from sqlalchemy import select

    # Проверяем права доступа
    session = (
        db.execute(
            select(ViewingSession).where(
                ViewingSession.id == session_id,
                ViewingSession.user_id == current_user.id,
            )
        )
        .scalars()
        .first()
    )

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Viewing session not found or access denied",
        )

    events = (
        db.execute(
            select(ViewingEvent)
            .where(ViewingEvent.session_id == session_id)
            .order_by(ViewingEvent.timestamp)
        )
        .scalars()
        .all()
    )

    return list(events)
