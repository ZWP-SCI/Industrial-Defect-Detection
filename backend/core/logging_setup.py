import logging
from logging.handlers import RotatingFileHandler

from backend.core.config import LOG_FILE_PATH, ensure_platform_dirs

LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
_MAX_BYTES = 5 * 1024 * 1024
_BACKUP_COUNT = 3


def setup_logging():
    ensure_platform_dirs()

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    if getattr(root_logger, "_zhijian_configured", False):
        return

    formatter = logging.Formatter(LOG_FORMAT)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    file_handler = RotatingFileHandler(
        LOG_FILE_PATH,
        maxBytes=_MAX_BYTES,
        backupCount=_BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    root_logger._zhijian_configured = True