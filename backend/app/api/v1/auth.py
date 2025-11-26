from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import User
from app.schemas import UserCreate, UserResponse
from app.services.jwt_handler import jwt_handler
from app.core.security import get_password_hash, verify_password
from app.api.v1.dependencies import get_current_user, oauth2_scheme


router = APIRouter(tags=["authentication"])


@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
def register(request: UserCreate, db: Session = Depends(get_db)):
    existing = (
        db.execute(select(User).where(User.email == request.email)).scalars().first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь с таким email уже существует",
        )

    try:
        pass_hash = get_password_hash(request.password)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Неподдержимая длина пароля"
        )

    user = User(
        first_name=request.first_name,
        last_name=request.last_name,
        email=request.email,
        pass_hash=get_password_hash(request.password),
        role=request.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("/token")
def login_for_access_token_get(
    username: str, password: str, db: Session = Depends(get_db)
):
    """
    GET альтернатива для получения токена
    """
    user = db.execute(select(User).where(User.email == username)).scalars().first()
    # временно в auth handler (для отладки)

    if not user or not password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверные учётные данные"
        )
    if not verify_password(password, user.pass_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверные учётные данные"
        )

    token = jwt_handler.generate_token(
        user_id=user.id, role=user.role, email=user.email
    )
    return {"access_token": token, "token_type": "bearer"}


# Нужна для Swagger UI и стандартного OAuth2 flow
@router.post("/token")
def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
):
    """
    OAuth2-совместимая ручка получения токена (POST форма). Swagger UI будет использовать этот endpoint при Authorize.
    """
    user = (
        db.execute(select(User).where(User.email == form_data.username))
        .scalars()
        .first()
    )
    if not user or not form_data.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверные учётные данные"
        )
    if not verify_password(form_data.password, user.pass_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверные учётные данные"
        )

    token = jwt_handler.generate_token(
        user_id=user.id, role=user.role, email=user.email
    )
    return {"access_token": token, "token_type": "bearer"}


@router.get("/user_info", response_model=UserResponse)
def user_info(current_user: User = Depends(get_current_user)):
    """
    Возвращает информацию о текущем авторизованном пользователе.
    Использует get_current_user dependency.
    """
    return current_user
