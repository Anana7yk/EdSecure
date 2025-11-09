import os
import sys

# Установить значения по умолчанию для Settings до импорта app
DEFAULT_ENV = {
    "DATABASE_URL": "sqlite:///:memory:",
    "SECRET_KEY": "testsecret",
    "ALGORITHM": "HS256",
    "ACCESS_TOKEN_EXPIRE_MINUTES": "60",
}
for k, v in DEFAULT_ENV.items():
    os.environ.setdefault(k, v)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)