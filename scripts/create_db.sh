# #!/usr/bin/env bash
# set -e

# # Загружаем .env
# source "$(dirname "$0")/../.env"

# if ! sudo systemctl is-active --quiet postgresql; then
#   sudo systemctl start postgresql
# fi

# sudo -u postgres psql <<SQL
# CREATE ROLE ${POSTGRES_USER} WITH LOGIN PASSWORD '${POSTGRES_PASSWORD}';
# CREATE DATABASE ${POSTGRES_DB} OWNER ${POSTGRES_USER};
# SQL

# sudo systemctl stop postgresql

# echo "Пользователь '${POSTGRES_USER}' и база '${POSTGRES_DB}' созданы."

#!/usr/bin/env bash
set -e

# Загружаем .env
source "$(dirname "$0")/../.env"

if ! sudo systemctl is-active --quiet postgresql; then
  sudo systemctl start postgresql
fi

# Чтобы sudo не жаловался на отсутствие доступа к текущему каталогу — временно перейдём в /tmp
pushd /tmp >/dev/null

# создаём роль только если её нет
if ! sudo -u postgres psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='${POSTGRES_USER}'" | grep -q 1; then
  sudo -u postgres psql -c "CREATE ROLE ${POSTGRES_USER} WITH LOGIN PASSWORD '${POSTGRES_PASSWORD}';"
fi

# создаём базу только если её нет
if ! sudo -u postgres psql -tAc "SELECT 1 FROM pg_database WHERE datname='${POSTGRES_DB}'" | grep -q 1; then
  sudo -u postgres psql -c "CREATE DATABASE ${POSTGRES_DB} OWNER ${POSTGRES_USER};"
fi

popd >/dev/null
sudo systemctl stop postgresql

echo "Пользователь '${POSTGRES_USER}' и база '${POSTGRES_DB}' созданы."
