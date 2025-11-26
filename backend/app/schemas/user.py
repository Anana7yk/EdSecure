from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from app.models import UserRole


class UserCreate(BaseModel):
    """Схема для создания нового пользователя"""

    first_name: str = Field(
        ..., description="Имя пользователя", json_schema_extra={"example": "Ivan"}
    )
    last_name: str = Field(
        ..., description="Фамилия пользователя", json_schema_extra={"example": "Ivanov"}
    )
    email: EmailStr = Field(
        ...,
        description="Email пользователя",
        json_schema_extra={"example": "ivan@example.com"},
    )
    password: str = Field(
        ...,
        description="Пароль пользователя (8–72 символа)",
        min_length=8,
        max_length=72,
        json_schema_extra={"example": "strong_password_123"},
    )
    role: Optional[UserRole] = Field(
        None, description="Роль пользователя", json_schema_extra={"example": "user"}
    )

    model_config = {
        "extra": "forbid",
    }


class UserUpdate(BaseModel):
    """Схема для обновления данных пользователя"""

    first_name: Optional[str] = Field(
        None, description="Имя пользователя", json_schema_extra={"example": "Ivan"}
    )
    last_name: Optional[str] = Field(
        None,
        description="Фамилия пользователя",
        json_schema_extra={"example": "Ivanov"},
    )
    email: Optional[EmailStr] = Field(
        None,
        description="Email пользователя",
        json_schema_extra={"example": "new_email@example.com"},
    )
    password: Optional[str] = Field(
        None,
        description="Новый пароль пользователя (8–72 символа)",
        min_length=8,
        max_length=72,
        json_schema_extra={"example": "new_secure_password"},
    )
    role: Optional[UserRole] = Field(
        None, description="Роль пользователя", json_schema_extra={"example": "admin"}
    )

    model_config = {
        "extra": "forbid",
    }


class UserResponse(BaseModel):
    """Схема ответа с данными пользователя"""

    id: UUID = Field(..., description="UUID пользователя")
    first_name: str = Field(
        ..., description="Имя пользователя", json_schema_extra={"example": "Ivan"}
    )
    last_name: str = Field(
        ..., description="Фамилия пользователя", json_schema_extra={"example": "Ivanov"}
    )
    email: EmailStr = Field(
        ...,
        description="Email пользователя",
        json_schema_extra={"example": "ivan@example.com"},
    )
    role: UserRole = Field(
        ..., description="Роль пользователя", json_schema_extra={"example": "user"}
    )

    model_config = ConfigDict(from_attributes=True, extra="ignore")
