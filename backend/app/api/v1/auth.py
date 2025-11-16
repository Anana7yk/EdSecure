from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import User
from app.schemas import CreateUserRequest, UserResponse
from app.services.jwt_handler import JWTHandler
from app.core.security import get_password_hash
from app.models.user import User
from app.schemas.user import CreateUserRequest, UserResponse
from app.core.security import get_password_hash, verify_password
from app.utils.jwt_handler import jwt_handler


router = APIRouter(tags=["authentication"])


security = HTTPBearer()


# Oauth2 scheme используется в Swagger UI для получения токена
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(request: CreateUserRequest, db: Session = Depends(get_db)):
    existing = db.execute(select(User).where(User.email == request.email)).scalars().first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Пользователь с таким email уже существует")

    try:
        pass_hash = get_password_hash(request.password)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Неподдержимая длина пароля")

    user = User(
        first_name=request.first_name,
        last_name=request.last_name,
        email=request.email,
        pass_hash=get_password_hash(request.password),
        role=request.role
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("/token")
def login_for_access_token_get(username: str, password: str, db: Session = Depends(get_db)):
    """
    GET альтернатива для получения токена
    """
    user = db.execute(select(User).where(User.email == username)).scalars().first()
    # временно в auth handler (для отладки)

    if not user or not password:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверные учётные данные")
    if not verify_password(password, user.pass_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверные учётные данные")

    token = jwt_handler.generate_token(user_id=user.id, role="admin", email=user.email)
    return {"access_token": token, "token_type": "bearer"}


# Нужна для Swagger UI и стандартного OAuth2 flow
@router.post("/token")
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """
    OAuth2-совместимая ручка получения токена (POST форма). Swagger UI будет использовать этот endpoint при Authorize.
    """
    user = db.execute(select(User).where(User.email == form_data.username)).scalars().first()
    if not user or not form_data.password:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверные учётные данные")
    if not verify_password(form_data.password, user.pass_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверные учётные данные")

    token = jwt_handler.generate_token(user_id=user.id, role="admin", email=user.email)
    return {"access_token": token, "token_type": "bearer"}


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    """
    Dependency: валидирует JWT (через jwt_handler.read_user) и возвращает User.
    Бросает 401 при невалидном/просроченном токене, 404 если user_id не найден.
    """
    info = jwt_handler.read_user(token)
    if not info or not info.get("sub") and not info.get("user_id"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Невалидный или просроченный токен")

    # payload может содержать user_id в "user_id" или "sub"
    user_id = info.get("user_id") or (int(info.get("sub")) if info.get("sub") else None)
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Невалидный токен")

    user = db.execute(select(User).where(User.id == user_id)).scalars().first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден")
    return user


@router.get("/user_info", response_model=UserResponse)
def user_info(current_user: User = Depends(get_current_user)):
    """
    Возвращает информацию о текущем авторизованном пользователе.
    Использует get_current_user dependency.
    """
    return current_user