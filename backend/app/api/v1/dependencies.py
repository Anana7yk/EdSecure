from typing import Any, Dict, Optional, Set, Union

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import User, UserRole
from app.services.jwt_handler import jwt_handler

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> User:
    """
    Декодирует JWT и возвращает объект User из БД.
    Бросает 401 при невалидном/просроченном токене и 404 если пользователь не найден.
    """
    info = jwt_handler.read_user(token)
    if not info or not info.get("user_id"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Невалидный или просроченный токен",
        )

    user_id = info["user_id"]
    user = db.execute(select(User).where(User.id == user_id)).scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден"
        )
    return user


def require_roles(*allowed: Union[UserRole, str]):
    """
    Фабрика dependency для проверки ролей.
    Использование: Depends(require_roles(UserRole.teacher, 'admin'))
    При отсутствии прав — 403.
    """
    allowed_set: Set[str] = set()
    for a in allowed:
        allowed_set.add(getattr(a, "value", str(a)))

    def _dependency(current_user: User = Depends(get_current_user)) -> User:
        role_val = getattr(current_user.role, "value", current_user.role)
        if str(role_val) not in allowed_set:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Доступ запрещён: недостаточно прав",
            )
        return current_user

    return _dependency
