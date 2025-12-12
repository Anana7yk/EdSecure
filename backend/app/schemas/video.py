from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field
from app.models import VideoStatus


class VideoCreate(BaseModel):
    """Схема для создания видео"""

    title: str = Field(
        ...,
        description="Название видео",
        json_schema_extra={"example": "My awesome video"},
    )
    path: str = Field(
        ...,
        description="Путь к файлу видео",
        json_schema_extra={"example": "/videos/original.mp4"},
    )
    owner_id: Optional[UUID] = Field(
        None,
        description="UUID владельца видео (опционально, будет установлен текущим пользователем)",
    )

    model_config = {
        "extra": "forbid",
    }


class VideoUpdate(BaseModel):
    """Схема для обновления видео"""

    title: Optional[str] = Field(
        None,
        description="Название видео",
        json_schema_extra={"example": "Updated video title"},
    )
    path: Optional[str] = Field(
        None,
        description="Путь к файлу видео",
        json_schema_extra={"example": "/videos/new_path.mp4"},
    )
    status: Optional[VideoStatus] = Field(
        None, description="Статус видео", json_schema_extra={"example": "ready"}
    )

    model_config = {
        "extra": "forbid",
    }


class VideoResponse(BaseModel):
    """Схема ответа с информацией о видео"""

    id: UUID = Field(..., description="UUID видео")
    title: str = Field(
        ...,
        description="Название видео",
        json_schema_extra={"example": "My awesome video"},
    )
    status: VideoStatus = Field(
        ..., description="Статус видео", json_schema_extra={"example": "ready"}
    )
    path: str = Field(
        ...,
        description="Путь к файлу видео",
        json_schema_extra={"example": "/videos/original.mp4"},
    )
    owner_id: Optional[UUID] = Field(
        None, description="UUID владельца видео"
    )

    model_config = {
        "from_attributes": True,
        "extra": "ignore",
    }
