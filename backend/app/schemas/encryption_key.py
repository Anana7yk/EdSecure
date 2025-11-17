from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field


class CreateEncryptionKeyRequest(BaseModel):
    """Схема для создания ключа шифрования"""

    key_value: str = Field(..., description="Значение ключа шифрования")
    init_vector: str = Field(..., description="Инициализационный вектор")
    video_id: UUID = Field(..., description="UUID видео, к которому привязан ключ")

    model_config = {
        "extra": "forbid",
    }


class UpdateEncryptionKeyRequest(BaseModel):
    """Схема для обновления ключа шифрования"""

    key_value: Optional[str] = Field(
        None, description="Новое значение ключа шифрования"
    )
    init_vector: Optional[str] = Field(
        None, description="Новый инициализационный вектор"
    )

    model_config = {
        "extra": "forbid",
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
