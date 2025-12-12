import uuid
from sqlalchemy import Column, String, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models import Base
import enum


class UserRole(str, enum.Enum):
    # роли пользователя
    admin = "admin"
    user = "user"  # legacy: раньше в БД использовалось значение "user" — пока оставляем для совместимости
    teacher = "teacher"
    student = "student"


class User(Base):
    __tablename__ = "users"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        unique=True,
        nullable=False,
    )
    first_name = Column(String(200), nullable=False)
    last_name = Column(String(200), nullable=False)
    email = Column(String(200), nullable=False, unique=True)
    pass_hash = Column(String(200), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.student, nullable=False)

    videos = relationship("Video", back_populates="owner")
    permissions = relationship("VideoPermission", back_populates="user")
