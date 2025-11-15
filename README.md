# EdSecure Backend

## Требования

- Docker 
- Docker Compose
- PostgreSQL

## Запуск

```bash
sudo docker compose build backend
sudo docker compose up -d
```

Остановить:

```bash
sudo docker compose down
```

## Скрипты (/scripts)

- create_db.sh - создаёт базу данных PostgreSQL с владельцем из .env