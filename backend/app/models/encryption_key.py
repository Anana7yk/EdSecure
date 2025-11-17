import uuid
from sqlalchemy import Column, String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models import Base


class EncryptionKey(Base):
    __tablename__ = "encryption_keys"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        unique=True,
        nullable=False,
    )
    key_value = Column(String(500), nullable=False)
    init_vector = Column(String(100), nullable=False)

    video_id = Column(
        UUID(as_uuid=True), ForeignKey("videos.id"), nullable=False, unique=True
    )
    video = relationship("Video", back_populates="encryption_key")
