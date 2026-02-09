# EdSecure Backend

## Требования

- Docker 
- Docker Compose
- PostgreSQL

## Запуск

```bash
sudo docker compose build --no-cache backend
sudo docker compose up -d
```

Остановить:

```bash
sudo docker compose down
```

### Инструкция для работы с Docker

## Запуск

1. Запустить debug: `make up-debug`.
2. Запустить основной конфиг: `make up`.
3. Запустить в общей сети: `make up-debug-shared`

## Остановка

1. Остановить debug: `make down-debug`.
2. Остановить основной конфиг: `make down`.
3. Остановить в общей сети: `make down-debug-shared`

## Перезапустить весь сервис целиком 

1. Перезапустить debug: `make restart-debug`.
2. Перезапустить основной конфиг: `make restart`.

## Удалить volumes

1. Удалить debug: `make clean-debug`.
2. Удалить основной конфиг: `make clean`.


## Скрипты (/scripts)

- create_db.sh - создаёт базу данных PostgreSQL с владельцем из .env

- [Документация по использованию ffmpeg и VideoProcessingService](docs/video_proc.md)

## Миграция базы данных

Перед миграцией перейдите в директорию backend и запустите сервис postgresql.

```bash
cd backend
sudo systemctl start postgresql
alembic revision --autogenerate -m "some message"
alembic upgrade head
sudo systemctl stop postgresql
```