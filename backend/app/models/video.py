import uuid
from sqlalchemy import Column, String, ForeignKey, Enum, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models import Base
import enum


class VideoStatus(str, enum.Enum):
    # можно добавить варианты статусов
    pending = "pending"
    processing = "processing"
    ready = "ready"
    failed = "failed"


class Video(Base):
    __tablename__ = "videos"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        unique=True,
        nullable=False,
    )
    title = Column(String(200), nullable=False)
    status = Column(Enum(VideoStatus), default=VideoStatus.pending, nullable=False)
    path = Column(String(200), nullable=False)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    owner = relationship("User", back_populates="videos")

    encryption_key = relationship(
        "EncryptionKey", uselist=False, back_populates="video"
    )
    permissions = relationship("VideoPermission", back_populates="video")
