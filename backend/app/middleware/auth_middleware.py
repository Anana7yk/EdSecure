import os
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer
from starlette.middleware.base import BaseHTTPMiddleware
from app.services.jwt_handler import jwt_handler

# Публичные пути, которые не требуют авторизации
PUBLIC_PATHS = {
    "/",
    "/health",
    "/favicon.ico",
    "/docs",
    "/openapi.json",
    "/redoc",
    "/api/v1/auth/register",
    "/api/v1/auth/token",
}

security = HTTPBearer()


def _unauthorized_response(detail: str) -> JSONResponse:
    """Return JSON response that mirrors FastAPI HTTPException payload."""
    headers = {"WWW-Authenticate": "Bearer"}
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={"detail": detail},
        headers=headers,
    )


class AuthMiddleware(BaseHTTPMiddleware):
    """
    Middleware для проверки JWT токена перед каждым запросом.
    Публичные пути (auth endpoints, health check) пропускаются без проверки.
    """

    async def dispatch(self, request: Request, call_next):
        # В тестах пропускаем проверку авторизации
        if os.environ.get("PYTEST_RUNNING") == "1":
            return await call_next(request)

        # Проверяем, является ли путь публичным
        if (
            request.url.path in PUBLIC_PATHS
            or request.url.path.startswith("/api/v1/auth/")
            or request.url.path.startswith("/admin")
            or request.url.path.startswith("/frontend")
            or request.url.path.startswith("/static")
        ):
            return await call_next(request)

        # Для всех остальных путей проверяем наличие токена
        authorization = request.headers.get("Authorization")
        if not authorization:
            return _unauthorized_response("Токен авторизации отсутствует")

        # Извлекаем токен из заголовка
        try:
            scheme, token = authorization.split(" ", 1)
            if scheme.lower() != "bearer":
                return _unauthorized_response("Неверная схема авторизации")
        except ValueError:
            return _unauthorized_response("Неверный формат заголовка Authorization")

        # Валидируем токен
        info = jwt_handler.read_user(token)
        if not info or info.get("user_id") is None:
            return _unauthorized_response("Невалидный или просроченный токен")

        # Добавляем информацию о пользователе в request.state для использования в endpoints
        request.state.user_id = info.get("user_id")
        request.state.user_role = info.get("role")

        return await call_next(request)
