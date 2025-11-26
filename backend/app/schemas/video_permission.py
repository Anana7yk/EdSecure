from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field
from datetime import datetime


class CreateVideoPermission(BaseModel):
    """Схема для создания прав доступа к видео"""

    user_id: UUID = Field(..., description="UUID пользователя, которому выдаются права")
    video_id: UUID = Field(..., description="UUID видео, на которое выдаются права")
    can_view: bool = Field(
        False,
        description="Можно ли просматривать видео",
        json_schema_extra={"example": "True"},
    )
    can_download: bool = Field(
        False,
        description="Можно ли скачивать видео",
        json_schema_extra={"example": "False"},
    )
    valid_from: Optional[datetime] = Field(
        None, description="Дата и время начала действия права"
    )
    valid_until: Optional[datetime] = Field(
        None, description="Дата и время окончания действия права"
    )

    model_config = {
        "extra": "forbid",
    }


class UpdateVideoPermission(BaseModel):
    """Схема для обновления прав доступа к видео"""

    can_view: Optional[bool] = Field(
        None,
        description="Можно ли просматривать видео",
        json_schema_extra={"example": "True"},
    )
    can_download: Optional[bool] = Field(
        None,
        description="Можно ли скачивать видео",
        json_schema_extra={"example": "False"},
    )
    valid_from: Optional[datetime] = Field(
        None, description="Дата и время начала действия права"
    )
    valid_until: Optional[datetime] = Field(
        None, description="Дата и время окончания действия права"
    )

    model_config = {
        "extra": "forbid",
    }


class VideoPermissionResponse(BaseModel):
    """Схема ответа с данными о правах доступа"""

    id: UUID = Field(..., description="UUID записи прав доступа")
    can_view: bool = Field(
        ...,
        description="Можно ли просматривать видео",
        json_schema_extra={"example": "True"},
    )
    can_download: bool = Field(
        ...,
        description="Можно ли скачивать видео",
        json_schema_extra={"example": "False"},
    )
    user_id: UUID = Field(..., description="UUID пользователя")
    video_id: UUID = Field(..., description="UUID видео")
    valid_from: Optional[datetime] = Field(
        None, description="Дата и время начала действия права"
    )
    valid_until: Optional[datetime] = Field(
        None, description="Дата и время окончания действия права"
    )

    model_config = {
        "from_attributes": True,
        "extra": "ignore",
    }
