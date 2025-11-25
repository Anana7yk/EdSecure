from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from app.models import UserRole


class CreateUserRequest(BaseModel):
    """Схема для создания нового пользователя"""

    first_name: str = Field(..., description="Имя пользователя", example="Ivan")
    last_name: str = Field(..., description="Фамилия пользователя", example="Ivanov")
    email: EmailStr = Field(
        ..., description="Email пользователя", example="ivan@example.com"
    )
    password: str = Field(
        ...,
        description="Пароль пользователя (8–72 символа)",
        min_length=8,
        max_length=72,
        example="strong_password_123",
    )
    role: Optional[UserRole] = Field(
        None, description="Роль пользователя", example="user"
    )

    model_config = {
        "extra": "forbid",
    }


class UpdateUserRequest(BaseModel):
    """Схема для обновления данных пользователя"""

    first_name: Optional[str] = Field(
        None, description="Имя пользователя", example="Ivan"
    )
    last_name: Optional[str] = Field(
        None, description="Фамилия пользователя", example="Ivanov"
    )
    email: Optional[EmailStr] = Field(
        None, description="Email пользователя", example="new_email@example.com"
    )
    password: Optional[str] = Field(
        None,
        description="Новый пароль пользователя (8–72 символа)",
        min_length=8,
        max_length=72,
        example="new_secure_password",
    )
    role: Optional[UserRole] = Field(
        None, description="Роль пользователя", example="admin"
    )

    model_config = {
        "extra": "forbid",
    }


class UserResponse(BaseModel):
    """Схема ответа с данными пользователя"""

    id: UUID = Field(..., description="UUID пользователя")
    first_name: str = Field(..., description="Имя пользователя", example="Ivan")
    last_name: str = Field(..., description="Фамилия пользователя", example="Ivanov")
    email: EmailStr = Field(
        ..., description="Email пользователя", example="ivan@example.com"
    )
    role: UserRole = Field(..., description="Роль пользователя", example="user")

    # В версии pydantic 3 будет использоваться только ConfigDict
    # class Config:
    #     from_attributes = True  # для работы с ORM моделями

    model_config = ConfigDict(
        from_attributes=True, extra="ignore"
    )  # для работы с ORM моделями


# Aliases для соответствия требованиям CRUD API
UserCreate = CreateUserRequest
UserUpdate = UpdateUserRequest
