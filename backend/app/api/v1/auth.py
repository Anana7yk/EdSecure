from fastapi import APIRouter, HTTPException, Depends, Header
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import CreateUserRequest, UserResponse
from app.utils.jwt_handler import JWTHandler
from app.core.security import get_password_hash

router = APIRouter(prefix="/auth", tags=["authentication"])

jwt_handler = JWTHandler(secret_key="your_secret_key")

@router.post("/create_user")
def create_user(request: CreateUserRequest, db: Session = Depends(get_db)):
    existing_user = db.execute(select(User).where(User.email == request.email)).scalars().first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Пользователь с таким email уже существует")

    new_user = User(
        first_name=request.first_name,
        last_name=request.last_name,
        email=request.email,
        pass_hash=get_password_hash(request.password)
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    token = jwt_handler.generate_token(request.email)
    return {"token": token}

@router.get("/user_info", response_model=UserResponse)
def get_user_info(authorization: str = Header(None), db: Session = Depends(get_db)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    email = jwt_handler.read_email_from_token(authorization)
    if not email:
        raise HTTPException(status_code=401, detail="Невалидный или просроченный токен")
    user = db.execute(select(User).where(User.email == email)).scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    return {"email": user.email}