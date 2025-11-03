import jwt
import datetime
from datetime import timezone
from typing import Optional


class JWTHandler:
    """
    Класс для работы с JWT токенами:
    - Генерация JWT токена по email пользователя
    - Чтение email из JWT токена
    """
    
    def __init__(self, secret_key: str, algorithm: str = 'HS256', expiration_hours: int = 24):
        """
        Инициализация JWT обработчика
        
        Args:
            secret_key (str): Секретный ключ для подписи токенов
            algorithm (str): Алгоритм шифрования (по умолчанию HS256)
            expiration_hours (int): Время жизни токена в часах (по умолчанию 24)
        """
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.expiration_hours = expiration_hours
    
    def generate_token(self, email: str) -> str:
        """
        Генерирует JWT токен для указанного email
        
        Args:
            email (str): Email пользователя
            
        Returns:
            str: JWT токен
        """
        # Создаем payload с данными пользователя
        now = datetime.datetime.now(timezone.utc)
        payload = {
            'email': email,
            'iat': now,  # время создания токена
            'exp': now + datetime.timedelta(hours=self.expiration_hours)  # время истечения
        }
        
        # Генерируем токен
        token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
        return token
    
    def read_email_from_token(self, token: str) -> Optional[str]:
        """
        Извлекает email из JWT токена
        
        Args:
            token (str): JWT токен
            
        Returns:
            Optional[str]: Email пользователя или None если токен невалидный
        """
        try:
            # Декодируем токен
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            
            # Извлекаем email
            email = payload.get('email')
            return email
            
        except jwt.ExpiredSignatureError:
            print("Токен просрочен")
            return None
        except jwt.InvalidSignatureError:
            print("Неверная подпись токена")
            return None
        except jwt.InvalidAlgorithmError:
            print("Неверный алгоритм токена")
            return None
        except jwt.DecodeError:
            print("Ошибка декодирования структуры токена")
            return None
        except jwt.InvalidTokenError:
            print("Невалидный токен")
            return None
        except (TypeError, ValueError) as e:
            print(f"Ошибка формата данных: {e}")
            return None
        except Exception as e:
            print(f"Неожиданная ошибка при декодировании токена: {e}")
            return None
    


# Пример использования
if __name__ == "__main__":
    # Создаем экземпляр JWT обработчика
    jwt_handler = JWTHandler(secret_key="our-secret-key", expiration_hours=24)
    
    user_email = "user@example.com"
    token = jwt_handler.generate_token(user_email)
    print(f"Сгенерированный токен: {token}")
    
    extracted_email = jwt_handler.read_email_from_token(token)
    print(f"Email из токена: {extracted_email}")

