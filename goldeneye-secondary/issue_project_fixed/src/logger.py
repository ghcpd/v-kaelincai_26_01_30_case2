"""
Logger configuration with security redaction.

Adds a logging.Filter that scrubs sensitive data from log records before output.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Iterable, Optional

from src.security import redact_message


class SensitiveDataFilter(logging.Filter):
    """Logging filter that redacts sensitive data in log records."""

    def __init__(self, secrets: Optional[Iterable[str]] = None):
        super().__init__()
        self._secrets = list(secrets) if secrets else []

    def set_secrets(self, secrets: Iterable[str]):
        self._secrets = list(secrets)

    def filter(self, record: logging.LogRecord) -> bool:
        # Redact message and any args
        record.msg = redact_message(str(record.getMessage()), secrets=self._secrets)
        # Ensure record.message used by Formatter is also redacted
        if hasattr(record, "message"):
            record.message = redact_message(str(record.message), secrets=self._secrets)
        # Redact args if they are strings
        if record.args:
            redacted_args = []
            for arg in record.args if isinstance(record.args, tuple) else (record.args,):
                if isinstance(arg, str):
                    redacted_args.append(redact_message(arg, secrets=self._secrets))
                else:
                    redacted_args.append(arg)
            record.args = tuple(redacted_args)
        return True


def setup_logger(name: str,
                 log_file: Optional[str] = None,
                 level: int = logging.INFO,
                 secrets: Optional[Iterable[str]] = None) -> logging.Logger:
    """
    Configure and return a logger instance with security redaction filter.

    Args:
        name: Logger name
        log_file: Optional log file path
        level: Logging level
        secrets: Optional iterable of sensitive strings to redact

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Avoid duplicating handlers
    if not any(isinstance(h, logging.Handler) for h in logger.handlers):
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    # Attach security filter (update secrets if already present)
    existing_filter = next((f for f in logger.filters if isinstance(f, SensitiveDataFilter)), None)
    if existing_filter:
        if secrets:
            existing_filter.set_secrets(secrets)
    else:
        logger.addFilter(SensitiveDataFilter(secrets=secrets))

    # Optional file handler
    if log_file and not any(isinstance(h, logging.FileHandler) for h in logger.handlers):
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
        logger.addHandler(file_handler)

    return logger
