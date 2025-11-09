#!/usr/bin/env bash
set -e

# Загружаем .env
source "$(dirname "$0")/../.env"

if ! sudo systemctl is-active --quiet postgresql; then
  sudo systemctl start postgresql
fi

sudo -u postgres psql <<SQL
CREATE ROLE ${POSTGRES_USER} WITH LOGIN PASSWORD '${POSTGRES_PASSWORD}';
CREATE DATABASE ${POSTGRES_DB} OWNER ${POSTGRES_USER};
SQL

sudo systemctl stop postgresql

echo "Пользователь '${POSTGRES_USER}' и база '${POSTGRES_DB}' созданы."
