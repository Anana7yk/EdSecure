from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import User, UserRole
from app.schemas import UserCreate, UserUpdate, UserResponse
from app.core.security import get_password_hash
from app.api.v1.dependencies import get_current_user, require_roles

router = APIRouter()


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Создать нового пользователя.
    Требует авторизации.
    """
    # Проверяем, что email не занят
    existing = (
        db.execute(select(User).where(User.email == user_data.email)).scalars().first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь с таким email уже существует",
        )

    try:
        pass_hash = get_password_hash(user_data.password)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Неподдержимая длина пароля"
        )

    # по умолчанию роль — student, если не передана явно
    role_val = user_data.role if user_data.role else UserRole.student

    user = User(
        first_name=user_data.first_name,
        last_name=user_data.last_name,
        email=user_data.email,
        pass_hash=pass_hash,
        role=role_val,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Получить пользователя по ID.
    Требует авторизации.
    """
    user = db.execute(select(User).where(User.id == user_id)).scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден"
        )
    # разрешаем смотреть только свой профиль или администратору
    if (
        getattr(current_user.role, "value", current_user.role) != UserRole.admin.value
        and current_user.id != user_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Доступ запрещён"
        )
    return user


@router.get("/", response_model=List[UserResponse])
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    """
    Получить список всех пользователей.
    Требует авторизации админом.
    """
    users = db.execute(select(User)).scalars().all()
    return list(users)


@router.put("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: UUID,
    user_data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Обновить данные пользователя.
    Требует авторизации.
    """
    user = db.execute(select(User).where(User.id == user_id)).scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден"
        )

    # только владелец или админ могут обновлять профиль
    if not (
        current_user.id == user_id
        or getattr(current_user.role, "value", current_user.role)
        == UserRole.admin.value
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Доступ запрещён"
        )

    # Проверяем уникальность email, если он обновляется
    if user_data.email and user_data.email != user.email:
        existing = (
            db.execute(select(User).where(User.email == user_data.email))
            .scalars()
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Пользователь с таким email уже существует",
            )

    # Обновляем только переданные поля
    if user_data.first_name is not None:
        user.first_name = user_data.first_name
    if user_data.last_name is not None:
        user.last_name = user_data.last_name
    if user_data.email is not None:
        user.email = user_data.email
    if user_data.password is not None:
        try:
            user.pass_hash = get_password_hash(user_data.password)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Неподдержимая длина пароля",
            )
    if user_data.role is not None:
        # только админ может менять роль
        if (
            getattr(current_user.role, "value", current_user.role)
            != UserRole.admin.value
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Только админ может менять роль",
            )
        user.role = user_data.role

    db.commit()
    db.refresh(user)
    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    """
    Удалить пользователя.
    Требует авторизации.
    """
    user = db.execute(select(User).where(User.id == user_id)).scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден"
        )

    db.delete(user)
    db.commit()
    return None
