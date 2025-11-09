from uuid import UUID
from pydantic import BaseModel, Field


class CreateVideoRequest(BaseModel):
    title: str = Field(..., description="Название видео", example="My awesome video")
    path: str = Field(..., description="Путь к файлу", example="/videos/original.mp4")
    owner_id: UUID = Field(..., description="UUID владельца", example="3fa85f64-5717-4562-b3fc-2c963f66afa6")

    model_config = {
        "extra": "forbid",
    }

class EncryptionKeyResponse(BaseModel):
    id: UUID = Field(..., description="UUID ключа шифрования", example="d9b1f1e6-3b9f-4d8a-9c2f-4a3f8f9d1234")
    key_value: str = Field(..., description="Значение ключа", example="base64-encoded-key")
    init_vector: str = Field(..., description="Инициализационный вектор для шифрования", example="base64-iv")
    video_id: UUID = Field(..., description="UUID видео, к которому привязан ключ", example="3fa85f64-5717-4562-b3fc-2c963f66afa6")

    model_config = {
        "from_attributes": True,
        "extra": "ignore",
    }


class VideoPermissionResponse(BaseModel):
    id: UUID = Field(..., description="UUID записи прав", example="a1b2c3d4-...")
    can_view: bool = Field(..., description="Можно ли просматривать видео", example=True)
    can_download: bool = Field(..., description="Можно ли скачивать видео", example=False)
    user_id: UUID = Field(..., description="UUID пользователя, которому предоставлены права", example="3fa85f64-5717-4562-b3fc-2c963f66afa6")
    video_id: UUID = Field(..., description="UUID видео", example="d9b1f1e6-3b9f-4d8a-9c2f-4a3f8f9d1234")

    model_config = {
        "from_attributes": True,
        "extra": "ignore",
    }

