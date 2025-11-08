import os
from dataclasses import dataclass

@dataclass
class RedisConfig:
    host: str = os.getenv('REDIS_HOST', 'localhost')
    port: int = int(os.getenv('REDIS_PORT', 6379))
    password: str = os.getenv('REDIS_PASSWORD', None)
    db: int = int(os.getenv('REDIS_DB', 0))
    session_ttl: int = int(os.getenv('SESSION_TTL', 3600))  # 1 hour