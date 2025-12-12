# Использование логгера в приложении

## Быстрый старт

```python
from app.core.logging_config import get_logger

# Получить логгер для вашего модуля
logger = get_logger("app.auth")  # или "app.users", "app.services" и т.д.

# Использовать разные уровни
logger.info("Информационное сообщение")
logger.debug("Детальная информация для отладки")
logger.error("Сообщение об ошибке", exc_info=True)
```

## Примеры использования

### 1. В обработчиках API

```python
from fastapi import APIRouter, HTTPException
from app.core.logging_config import get_logger

router = APIRouter()
logger = get_logger("app.api.users")

@router.post("/users")
def create_user(user_data: UserCreate):
    logger.info("Создание нового пользователя", extra={"email": user_data.email})
    
    try:
        # создание пользователя
        logger.debug("Валидация данных пользователя")
        user = create_user_in_db(user_data)
        logger.info("Пользователь успешно создан", extra={"user_id": user.id})
        return user
    except ValueError as e:
        logger.error("Ошибка при создании пользователя", exc_info=True)
        raise HTTPException(status_code=400, detail=str(e))
```

### 2. В сервисах

```python
from app.core.logging_config import get_logger

logger = get_logger("app.services.jwt")

def generate_token(user_id: str):
    logger.debug(f"Генерация токена для пользователя {user_id}")
    # код генерации
    logger.info("Токен успешно сгенерирован")
    return token
```

### 3. В бизнес-логике

```python
from app.core.logging_config import get_logger

logger = get_logger("app.business.video")

def process_video(video_id: str):
    logger.info("Начало обработки видео", extra={"video_id": video_id})
    logger.debug("Параметры обработки: format=mp4, quality=high")
    
    try:
        # обработка
        logger.info("Видео успешно обработано")
    except Exception as e:
        logger.error("Ошибка при обработке видео", exc_info=True)
        raise
```

## Уровни логирования

### INFO
Используется для обычной информации о работе приложения:
```python
logger.info("Пользователь зарегистрирован")
logger.info("Файл загружен", extra={"filename": "video.mp4"})
```

### DEBUG
Детальная информация для отладки. **Автоматически содержит имя файла и номер строки**:
```python
logger.debug("Параметры запроса: user_id=123")
logger.debug(f"Текущее состояние: {state}")
```

### ERROR
Ошибки, требующие внимания. Используйте `exc_info=True` для полного traceback:
```python
try:
    # код
    pass
except Exception as e:
    logger.error("Ошибка при выполнении операции", exc_info=True)
    # или
    logger.error(f"Ошибка: {e}", exc_info=True)
```

## Именование логгеров (группы)

Имя логгера отображается в логах как группа `[app.auth]`, `[app.users]` и т.д.

Рекомендуемая структура:
- `app.api.users` - для API endpoints пользователей
- `app.api.auth` - для API endpoints авторизации
- `app.services.jwt` - для JWT сервиса
- `app.services.minio` - для MinIO сервиса
- `app.business.video` - для бизнес-логики видео
- `app.db` - для операций с БД

## Формат логов

Все логи имеют формат:
```
2025-12-05 14:48:46 [INFO] [app.auth] Пользователь зарегистрирован (auth.py:45)
```

Где:
- `2025-12-05 14:48:46` - время
- `[INFO]` - уровень
- `[app.auth]` - группа (имя логгера)
- `Пользователь зарегистрирован` - сообщение
- `(auth.py:45)` - файл и строка (в DEBUG всегда присутствует)

## Где пишутся логи

- **Консоль** - все логи выводятся в stdout/stderr
- **Файл** - все логи пишутся в `logs/app.log`

## Примеры из реального кода

### Пример 1: Логирование в auth handler

```python
from app.core.logging_config import get_logger

logger = get_logger("app.auth")

@router.post("/register")
def register(request: CreateUserRequest, db: Session = Depends(get_db)):
    logger.info("Попытка регистрации", extra={"email": request.email})
    
    existing = db.execute(select(User).where(User.email == request.email)).scalars().first()
    if existing:
        logger.warning("Попытка регистрации с существующим email", extra={"email": request.email})
        raise HTTPException(status_code=400, detail="Email уже существует")
    
    try:
        user = create_user(request)
        logger.info("Пользователь зарегистрирован", extra={"user_id": user.id, "email": user.email})
        return user
    except Exception as e:
        logger.error("Ошибка при регистрации", exc_info=True)
        raise
```

### Пример 2: Логирование в сервисе

```python
from app.core.logging_config import get_logger

logger = get_logger("app.services.jwt")

def generate_token(user_id, role, email):
    logger.debug(f"Генерация токена: user_id={user_id}, role={role}")
    try:
        token = jwt.encode(...)
        logger.info("Токен сгенерирован", extra={"user_id": user_id})
        return token
    except Exception as e:
        logger.error("Ошибка генерации токена", exc_info=True)
        raise
```

## Важные замечания

1. **Всегда используйте `get_logger()`** - не создавайте логгеры напрямую через `logging.getLogger()`
2. **Используйте осмысленные имена** - они помогают фильтровать логи по группам
3. **DEBUG логи содержат файл и строку автоматически** - это встроено в формат
4. **Используйте `exc_info=True`** для ошибок - это добавит полный traceback
5. **Логи пишутся и в консоль, и в файл** - настройка уже сделана

