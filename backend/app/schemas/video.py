from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field
from app.models.video import VideoStatus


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


class EncryptionKeyResponse(BaseModel):
    """Схема ответа с данными ключа шифрования"""

    id: UUID = Field(..., description="UUID ключа шифрования")
    key_value: str = Field(..., description="Значение ключа шифрования")
    init_vector: str = Field(..., description="Инициализационный вектор")
    video_id: UUID = Field(..., description="UUID видео, к которому привязан ключ")

    model_config = {
        "from_attributes": True,
        "extra": "ignore",
    }


class VideoPermissionResponse(BaseModel):
    """Схема ответа с информацией о правах доступа к видео"""

    id: UUID = Field(..., description="UUID записи прав доступа")
    can_view: bool = Field(
        ..., description="Можно ли просматривать видео", example=True
    )
    can_download: bool = Field(
        ..., description="Можно ли скачивать видео", example=False
    )
    user_id: UUID = Field(..., description="UUID пользователя")
    video_id: UUID = Field(..., description="UUID видео")

    model_config = {
        "from_attributes": True,
        "extra": "ignore",
    }
