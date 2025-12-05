from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.admin.core import setup_admin
from app.core.logging_config import configure_logging
from app.db.session import engine
from app.models import *
from app.api.v1 import api_router
from app.api.frontend import frontend_router
from app.middleware import AuthMiddleware, RequestLoggingMiddleware

# Настройка логирования (консоль + файл)
configure_logging()

app = FastAPI(title="My App", description="API with SQLAdmin panel", version="1.0.0")

Base.metadata.create_all(bind=engine)

setup_admin(app)  # Админ-панель из SQLAdmin

# Логируем все входящие запросы
app.add_middleware(RequestLoggingMiddleware)
# Проверяем токен для всех приватных маршрутов
app.add_middleware(AuthMiddleware)

# Подключаем роутеры API
app.include_router(api_router, prefix="/api/v1")
app.include_router(frontend_router, prefix="/frontend")


@app.get("/")
async def read_root():
    return {"message": "FastAPI + PostgreSQL работает!"}


@app.get("/favicon.ico")
async def favicon():
    return FileResponse("app/favicon.ico")


@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok"}
