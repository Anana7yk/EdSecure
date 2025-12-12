from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str
    DATABASE_URL_LOCAL: str
    START: str

    ADMIN_PASSWORD: str
    ADMIN_LOGIN: str
    ADMIN_SECRET_KEY: str

    MINIO_ENDPOINT: str
    MINIO_ROOT_USER: str
    MINIO_ROOT_PASSWORD: str
    MINIO_BUCKET_NAME: str
    PUBLIC_MINIO_HOST_WITH_PORT: str

    VIDEOS_PATH_CONTAINER: str
    VIDEOS_PATH_HOST: str

    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"

    BCRYPT_ROUNDS: int

    model_config = ConfigDict(env_file=".env", env_file_encoding="utf-8", extra="allow")


settings = Settings()
