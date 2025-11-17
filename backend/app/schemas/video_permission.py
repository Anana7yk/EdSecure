from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field


class CreateVideoPermissionRequest(BaseModel):
    """Схема для создания прав доступа к видео"""

    user_id: UUID = Field(..., description="UUID пользователя, которому выдаются права")
    video_id: UUID = Field(..., description="UUID видео, на которое выдаются права")
    can_view: bool = Field(
        False, description="Можно ли просматривать видео", example=True
    )
    can_download: bool = Field(
        False, description="Можно ли скачивать видео", example=False
    )

    model_config = {
        "extra": "forbid",
    }


class UpdateVideoPermissionRequest(BaseModel):
    """Схема для обновления прав доступа к видео"""

    can_view: Optional[bool] = Field(
        None, description="Можно ли просматривать видео", example=True
    )
    can_download: Optional[bool] = Field(
        None, description="Можно ли скачивать видео", example=False
    )

    model_config = {
        "extra": "forbid",
    }


class VideoPermissionResponse(BaseModel):
    """Схема ответа с данными о правах доступа"""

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
