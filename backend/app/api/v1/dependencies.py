from typing import Optional
from fastapi import Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import User
from app.services.jwt_handler import jwt_handler

# auto_error=False позволяет коду не падать, если заголовок Authorization отсутствует.
# Это дает нам возможность проверить альтернативный источник (Query-параметр).
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/token", 
    auto_error=False
)


def get_current_user(
    token_from_header: Optional[str] = Depends(oauth2_scheme),
    token_from_query: Optional[str] = Query(None, alias="token"),
    db: Session = Depends(get_db),
) -> User:
    """
    Dependency: валидирует JWT (из заголовка или URL) и возвращает объект User.
    """
    # Выбираем токен: приоритет у заголовка, если его нет — берем из URL
    final_token = token_from_header or token_from_query

    if not final_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Токен не предоставлен. Введите токен в поле на странице списка видео.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Декодируем токен
    info = jwt_handler.read_user(final_token)

    if not info or info.get("user_id") is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Невалидный или просроченный токен"
        )
    
    user_id = info.get("user_id")
    
    # Ищем пользователя в БД
    user = db.execute(select(User).where(User.id == user_id)).scalars().first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Пользователь не найден"
        )
        
    return user