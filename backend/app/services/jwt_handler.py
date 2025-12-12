import jwt
import datetime
from datetime import timezone, timedelta
from typing import Optional, Dict, Any
from uuid import UUID as _UUID
from app.core.config import settings


class JWTHandler:
    """
    Класс для работы с JWT токенами:
    - Генерация токена: generate_token(user_id=..., role="admin", email=None)
    - Декодирование: read_token(token) -> payload dict or None
    - Удобный доступ: read_user(token) -> {"user_id": int, "role": str} or None
    - Совместимость: read_email_from_token(token) возвращает email если есть
    """

    def __init__(
        self,
        secret_key: str = settings.JWT_SECRET_KEY,
        algorithm: str = settings.JWT_ALGORITHM,
        expiration_hours: int = 24,
    ):
        self.secret_key = secret_key or getattr(settings, "JWT_SECRET_KEY", "change-me")
        self.algorithm = algorithm or getattr(settings, "JWT_ALGORITHM", "HS256")
        self.expiration_hours = expiration_hours or getattr(
            settings, "JWT_EXPIRATION_HOURS", 24
        )

    def generate_token(
        self,
        user_id: Optional[int] = None,
        role: str = "admin",
        email: Optional[str] = None,
    ) -> str:
        """
        Генерирует JWT. В payload:
         - sub: user_id (str)
         - role: роль пользователя
         - email: опционально
         - iat, exp
        """
        now = datetime.datetime.now(timezone.utc)
        exp = now + timedelta(hours=self.expiration_hours)
        # безопасно сериализуем роль (поддержка Enum/строки)
        role_value = getattr(role, "value", str(role))
        payload: Dict[str, Any] = {
            "iat": int(now.timestamp()),
            "exp": int(exp.timestamp()),
            "role": role_value,
        }
        if user_id is not None:
            payload["sub"] = str(user_id)
        if email is not None:
            payload["email"] = email

        token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
        # Декодируем токен в строку, если нужно
        if isinstance(token, bytes):
            token = token.decode("utf-8")
        return token

    def read_token(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Декодирует токен и возвращает payload или None при ошибке.
        """
        #  Print для отладки
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            print("Токен просрочен")
            return None
        except jwt.InvalidSignatureError:
            print("Неверная подпись")
            return None
        except jwt.InvalidAlgorithmError:
            print("Неверный алгоритм")
            return None
        except jwt.DecodeError:
            print("Ошибка декодирования")
            return None
        except jwt.InvalidTokenError:
            print("Невалидный токен")
            return None
        except Exception:
            print("Ошибка при чтении токена")
            return None

    # Для обратной совместимости с тем что было (скорее всего мусорная функция)
    def read_email_from_token(self, token: str) -> Optional[str]:
        payload = self.read_token(token)
        if not payload:
            return None
        return payload.get("email")

    def read_user(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Возвращает {'user_id': int|None, 'role': str|None} или None при ошибке.
        """
        payload = self.read_token(token)
        if not payload:
            return None
        sub = payload.get("sub")
        user_id = None
        if sub is not None:
            # Попытка распарсить UUID, затем int, иначе оставить как строку
            try:
                user_id = _UUID(sub)
            except Exception:
                try:
                    user_id = int(sub)
                except Exception:
                    user_id = sub
        return {"user_id": user_id, "role": payload.get("role")}


# Синглтон экземпляр JWTHandler для использования в приложении
jwt_handler = JWTHandler()
