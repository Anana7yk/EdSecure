from fastapi import FastAPI, HTTPException, Depends, Header
from sqlalchemy import create_engine, Column, String, select
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel
import os


from jwt_handler import JWTHandler

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://___:@localhost/auth_db")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    email = Column(String, primary_key=True, index=True)

Base.metadata.create_all(bind=engine)

class CreateUserRequest(BaseModel):
    email: str


class UserResponse(BaseModel):
    email: str

app = FastAPI()

jwt_handler = JWTHandler(secret_key="your_secret_key")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/create_user")
def create_user(request: CreateUserRequest, db: Session = Depends(get_db)):
    existing_user = db.execute(select(User).where(User.email == request.email)).scalars().first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Пользователь с таким email уже существует")
    new_user = User(email=request.email)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    token = jwt_handler.generate_token(request.email)
    return {"token": token}

@app.get("/user_info", response_model=UserResponse)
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
