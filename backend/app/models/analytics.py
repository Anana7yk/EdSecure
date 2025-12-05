import uuid
from datetime import datetime
from sqlalchemy import Column, String, ForeignKey, Enum, Float, DateTime, JSON, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models import Base
import enum


class ViewingEventType(str, enum.Enum):
    PLAY = "play"
    PAUSE = "pause"
    SEEK = "seek"
    COMPLETE = "complete"
    BUFFER = "buffer"
    QUALITY_CHANGE = "quality_change"


class ViewingSession(Base):
    __tablename__ = "viewing_sessions"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        unique=True,
        nullable=False,
    )
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    video_id = Column(UUID(as_uuid=True), ForeignKey("videos.id"), nullable=False)

    # Метаданные сессии
    device_type = Column(String(100), nullable=True)
    browser = Column(String(100), nullable=True)
    ip_address = Column(String(45), nullable=True)  # IPv4 или IPv6

    # Временные метки
    start_time = Column(DateTime, default=datetime.now, nullable=False)
    end_time = Column(DateTime, nullable=True)

    # Прогресс просмотра
    total_video_duration = Column(Float, nullable=False)  # в секундах
    max_watched_time = Column(
        Float, default=0.0
    )  # максимальное достигнутое время в секундах
    progress_percentage = Column(Float, default=0.0)  # процент просмотра 0-100

    # Статус
    status = Column(
        Enum("active", "completed", "abandoned", name="session_status"),
        default="active",
        nullable=False,
    )

    # Связи
    user = relationship("User")
    video = relationship("Video")
    events = relationship(
        "ViewingEvent", back_populates="session", cascade="all, delete-orphan"
    )


class ViewingEvent(Base):
    __tablename__ = "viewing_events"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        unique=True,
        nullable=False,
    )
    session_id = Column(
        UUID(as_uuid=True), ForeignKey("viewing_sessions.id"), nullable=False
    )

    # Тип события и данные
    event_type = Column(Enum(ViewingEventType), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Позиция в видео (в секундах)
    video_time = Column(Float, nullable=False)

    # Дополнительные данные для разных типов событий
    event_data = Column(
        JSON, nullable=True
    )  # Пример: {"from_time": 10, "to_time": 30} для seek

    # Контекст
    playback_rate = Column(Float, default=1.0)  # скорость воспроизведения
    quality = Column(String(50), nullable=True)  # качество видео

    # Связи
    session = relationship("ViewingSession", back_populates="events")
