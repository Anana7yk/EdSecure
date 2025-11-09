from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.db.session import get_db
from app.models import User
from app.schemas.user import CreateUserRequest, UserResponse
from app.services.jwt_handler import JWTHandler
from app.core.security import get_password_hash

router = APIRouter(tags=["authentication"])

jwt_handler = JWTHandler(secret_key="your_secret_key")

security = HTTPBearer()

@router.post("/create_user")
def create_user(request: CreateUserRequest, db: Session = Depends(get_db)):
    existing_user = db.execute(select(User).where(User.email == request.email)).scalars().first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Пользователь с таким email уже существует")

    new_user = User(
        first_name=request.first_name,
        last_name=request.last_name,
        email=request.email,
        pass_hash=get_password_hash(request.password),
        role=request.role
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    token = jwt_handler.generate_token(request.email)
    return {"token": token}

@router.get("/user_info", response_model=UserResponse)
def get_user_info(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    if not credentials:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    token = credentials.credentials  # Получаем сам токен из объекта credentials
    email = jwt_handler.read_email_from_token(token)
    if not email:
        raise HTTPException(status_code=401, detail="Невалидный или просроченный токен")
    user = db.execute(select(User).where(User.email == email)).scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    return user


# Альтернативный вариант с использованием Header напрямую
# Для его использования удалить или закомментировать текущий get_user_info
# А также закомментировать или удалить импорт HTTPBearer и HTTPAuthorizationCredentials
# Дополнительно нужно убрать security = HTTPBearer()

# @router.get("/user_info", response_model=UserResponse)
# def get_user_info(authorization: str, db: Session = Depends(get_db)):
#     if not authorization:
#         raise HTTPException(status_code=401, detail="Токен не предоставлен")
#
#     token = authorization
#     email = jwt_handler.read_email_from_token(token)
#     if not email:
#         raise HTTPException(status_code=401, detail="Невалидный или просроченный токен")
#
#     user = db.execute(select(User).where(User.email == email)).scalars().first()
#     if not user:
#         raise HTTPException(status_code=404, detail="Пользователь не найден")
#     return user
