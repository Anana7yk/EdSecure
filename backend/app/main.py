from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.responses import FileResponse

from app.admin.core import setup_admin
from app.db.session import engine
from app.models import *
from app.api.v1 import api_router
from app.api.v1.playback import router as playback_router
from app.middleware.auth_middleware import AuthMiddleware

app = FastAPI(title="My App", description="API with SQLAdmin panel", version="1.0.0")

Base.metadata.create_all(bind=engine)

setup_admin(app)  # Админ-панель из SQLAdmin

# Добавляем middleware для проверки токена
app.add_middleware(AuthMiddleware)

# Подключаем роутеры API
app.include_router(api_router, prefix="/api/v1")
app.include_router(playback_router, prefix="/api/v1")


@app.get("/")
async def read_root():
    return {"message": "FastAPI + PostgreSQL работает!"}


@app.get("/favicon.ico")
async def favicon():
    return FileResponse("app/favicon.ico")


@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok"}
