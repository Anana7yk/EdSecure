from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field, EmailStr

class CreateUserRequest(BaseModel):
    first_name: str = Field(..., description="Имя пользователя", example="Ivan")
    last_name: str = Field(..., description="Фамилия пользователя", example="Ivanov")
    email: EmailStr = Field(..., description="Email пользователя", example="ivan@example.com")
    password: str = Field(..., description="Пароль (8-72 символов)", min_length=8, max_length=72, example="strong_password_123")
    role: Optional[str] = Field(None, description="Роль пользователя", example="user")

    model_config = {
        "extra": "ignore",
    }


class UserResponse(BaseModel):
    id: UUID = Field(..., description="UUID пользователя", example="3fa85f64-5717-4562-b3fc-2c963f66afa6")
    first_name: str = Field(..., description="Имя пользователя", example="Ivan")
    last_name: str = Field(..., description="Фамилия пользователя", example="Ivanov")
    email: EmailStr = Field(..., description="Email", example="ivan@example.com")
    role: str = Field(..., description="Роль пользователя", example="user")

    model_config = {
        "from_attributes": True,
        "extra": "ignore",
    }