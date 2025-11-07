from pydantic import BaseModel, EmailStr, Field
from typing import Annotated

class CreateUserRequest(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    password: Annotated[str, Field(..., min_length=8, max_length=72, description="Пароль (8-72 символов)")]

class UserResponse(BaseModel):
    id: int
    first_name: str
    last_name: str
    email: str
    full_name: str
    
    class Config:
        from_attributes = True  # для работы с ORM моделями