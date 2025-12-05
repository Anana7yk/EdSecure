import logging
import os
from typing import Optional


LOG_FORMAT = (
    "%(asctime)s [%(levelname)s] [%(name)s] %(message)s (%(filename)s:%(lineno)d)"
)
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def configure_logging(
    log_dir: str = "logs", log_filename: str = "app.log", level: int = logging.DEBUG
) -> logging.Logger:
    """
    Настраивает логирование для приложения:
    - уровни INFO/DEBUG/ERROR
    - вывод в консоль и файл
    - формат с именем файла и номером строки
    """
    logger = logging.getLogger("app")
    if logger.handlers:
        return logger  # уже сконфигурирован

    logger.setLevel(level)

    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, log_filename)

    formatter = logging.Formatter(LOG_FORMAT, DATE_FORMAT)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)

    file_handler = logging.FileHandler(log_path)
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    logger.propagate = False

    return logger
