from pydantic import BaseModel, ConfigDict, EmailStr, Field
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

    # В версии pydantic 3 будет использоваться только ConfigDict
    # class Config:
    #     from_attributes = True  # для работы с ORM моделями

    model_config = ConfigDict(from_attributes=True)