from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field
from app.models import VideoStatus


class CreateVideoRequest(BaseModel):
    """Схема для создания видео"""

    title: str = Field(..., description="Название видео", example="My awesome video")
    path: str = Field(
        ..., description="Путь к файлу видео", example="/videos/original.mp4"
    )
    owner_id: UUID = Field(..., description="UUID владельца видео")

    model_config = {
        "extra": "forbid",
    }


class UpdateVideoRequest(BaseModel):
    """Схема для обновления видео"""

    title: Optional[str] = Field(
        None, description="Название видео", example="Updated video title"
    )
    path: Optional[str] = Field(
        None, description="Путь к файлу видео", example="/videos/new_path.mp4"
    )
    status: Optional[VideoStatus] = Field(
        None, description="Статус видео", example="ready"
    )

    model_config = {
        "extra": "forbid",
    }


class VideoResponse(BaseModel):
    """Схема ответа с информацией о видео"""

    id: UUID = Field(..., description="UUID видео")
    title: str = Field(..., description="Название видео", example="My awesome video")
    status: VideoStatus = Field(..., description="Статус видео", example="ready")
    path: str = Field(
        ..., description="Путь к файлу видео", example="/videos/original.mp4"
    )
    owner_id: UUID = Field(..., description="UUID владельца видео")

    model_config = {
        "from_attributes": True,
        "extra": "ignore",
    }
