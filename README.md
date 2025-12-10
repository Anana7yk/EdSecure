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