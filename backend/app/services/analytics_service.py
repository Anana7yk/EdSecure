from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import select, update
from uuid import UUID

from app.models.analytics import ViewingSession, ViewingEvent, ViewingEventType
from app.schemas.analytics import ViewingSessionCreate, ViewingEventCreate


class AnalyticsService:
    @staticmethod
    def calculate_progress_percentage(
        max_watched_time: float, total_duration: float
    ) -> float:
        """Вычисляет процент просмотра видео"""
        if total_duration <= 0:
            return 0.0
        percentage = (max_watched_time / total_duration) * 100
        return min(100.0, round(percentage, 2))

    @staticmethod
    def create_viewing_session(
        db: Session, user_id: UUID, session_data: ViewingSessionCreate
    ) -> ViewingSession:
        """Создает новую сессию просмотра"""
        session = ViewingSession(
            user_id=user_id,
            video_id=session_data.video_id,
            device_type=session_data.device_type,
            browser=session_data.browser,
            ip_address=session_data.ip_address,
            total_video_duration=session_data.total_video_duration,
            start_time=datetime.utcnow(),
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        return session

    @staticmethod
    def track_viewing_event(
        db: Session, event_data: ViewingEventCreate
    ) -> ViewingEvent:
        """Трекает событие просмотра и обновляет прогресс сессии"""
        # Создаем событие
        event = ViewingEvent(
            session_id=event_data.session_id,
            event_type=event_data.event_type,
            video_time=event_data.video_time,
            event_data=event_data.event_data,
            playback_rate=event_data.playback_rate,
            quality=event_data.quality,
            timestamp=datetime.utcnow(),
        )
        db.add(event)

        # Получаем сессию и обновляем прогресс
        session = (
            db.execute(
                select(ViewingSession).where(ViewingSession.id == event_data.session_id)
            )
            .scalars()
            .first()
        )

        if session:
            # Обновляем максимальное просмотренное время
            if event_data.video_time > session.max_watched_time:
                session.max_watched_time = event_data.video_time

            # Обновляем процент просмотра
            session.progress_percentage = (
                AnalyticsService.calculate_progress_percentage(
                    session.max_watched_time, session.total_video_duration
                )
            )

            # Обновляем статус для события complete
            if event_data.event_type == ViewingEventType.COMPLETE:
                session.status = "completed"
                session.end_time = datetime.utcnow()
                session.progress_percentage = 100.0

        db.commit()
        db.refresh(event)
        return event
