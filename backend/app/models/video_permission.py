import uuid
from sqlalchemy import Column, Boolean, ForeignKey, DateTime, func, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models import Base


class VideoPermission(Base):
    __tablename__ = "video_permissions"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        unique=True,
        nullable=False,
    )
    can_view = Column(Boolean, default=False, nullable=False)
    can_download = Column(Boolean, default=False, nullable=False)

    valid_from = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=True
    )
    valid_until = Column(DateTime(timezone=True), server_default=None, nullable=True)

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    video_id = Column(UUID(as_uuid=True), ForeignKey("videos.id"), nullable=False)

    user = relationship("User", back_populates="permissions")
    video = relationship("Video", back_populates="permissions")

    __table_args__ = (
        UniqueConstraint("user_id", "video_id", name="unique_user_video"),
    )
