from fastapi import Request, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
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


class AuthMiddleware(BaseHTTPMiddleware):
    """
    Middleware для проверки JWT токена перед каждым запросом.
    Публичные пути (auth endpoints, health check) пропускаются без проверки.
    """

    async def dispatch(self, request: Request, call_next):
        # Проверяем, является ли путь публичным
        if (
            request.url.path in PUBLIC_PATHS
            or request.url.path.startswith("/api/v1/auth/")
            or request.url.path.startswith("/admin/")
        ):
            return await call_next(request)

        # Для всех остальных путей проверяем наличие токена
        authorization = request.headers.get("Authorization")
        if not authorization:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Токен авторизации отсутствует",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Извлекаем токен из заголовка
        try:
            scheme, token = authorization.split(" ", 1)
            if scheme.lower() != "bearer":
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Неверная схема авторизации",
                    headers={"WWW-Authenticate": "Bearer"},
                )
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Неверный формат заголовка Authorization",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Валидируем токен
        info = jwt_handler.read_user(token)
        if not info or info.get("user_id") is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Невалидный или просроченный токен",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Добавляем информацию о пользователе в request.state для использования в endpoints
        request.state.user_id = info.get("user_id")
        request.state.user_role = info.get("role")

        return await call_next(request)

