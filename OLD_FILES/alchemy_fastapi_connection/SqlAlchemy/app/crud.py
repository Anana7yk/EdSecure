from typing import Generator, Optional
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.db import SessionLocal
from app.models import User

def get_db() -> Generator[Session, None, None]:
    """ 
    Создаёт подключение к БД.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_user(db: Session, user_id: int) -> Optional[User]:
    return db.query(User).filter(User.id == user_id).first()

def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()

def get_password_hash(password: str) -> str:
    #TODO
    return password

def create_user(db: Session, *, first_name: str, last_name: str, email: str, password: str) -> User:
    """
    Создаёт пользователя. При дублирующемся email бросает IntegrityError.
    """
    hashed = get_password_hash(password)
    user = User(
        first_name=first_name,
        last_name=last_name,
        email=email,
        pass_hash=hashed
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise
    db.refresh(user)
    return user

def delete_user(db: Session, user_id: int) -> bool:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return False
    db.delete(user)
    db.commit()
    return True