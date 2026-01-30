"""
Secure logger configuration module.
Adds redaction to prevent credential leakage in logs.
"""

import logging
import sys
from pathlib import Path
from typing import Any
from .security import sanitize_message, sanitize_mapping, SENSITIVE_KEYS, redact_value


class SensitiveDataFilter(logging.Filter):
    """Logging filter that redacts sensitive data from log records."""

    def filter(self, record: logging.LogRecord) -> bool:  # type: ignore[override]
        # Sanitize msg and args
        if isinstance(record.msg, str):
            record.msg = sanitize_message(record.msg)
        # Sanitize args if provided
        if record.args:
            if isinstance(record.args, dict):
                record.args = sanitize_mapping(record.args)
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    sanitize_mapping(a) if isinstance(a, dict) else sanitize_message(a) if isinstance(a, str) else a
                    for a in record.args
                )
        # Sanitize any extra attributes attached to record
        for key in list(record.__dict__.keys()):
            if any(sens in key.lower() for sens in SENSITIVE_KEYS):
                record.__dict__[key] = redact_value(record.__dict__[key])
        return True


class SafeFormatter(logging.Formatter):
    """Formatter that sanitizes messages before formatting."""

    def format(self, record: logging.LogRecord) -> str:  # type: ignore[override]
        original_msg = record.getMessage()
        sanitized_msg = sanitize_message(original_msg)
        # Temporarily replace message
        record.message = sanitized_msg
        return super().format(record)


def setup_logger(name: str, log_file: str = None, level=logging.INFO):
    """Configure and return a logger instance with redaction enabled."""
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Avoid adding handlers multiple times
    if logger.handlers:
        return logger

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)

    # Formatter
    formatter = SafeFormatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    console_handler.setFormatter(formatter)
    console_handler.addFilter(SensitiveDataFilter())
    logger.addHandler(console_handler)

    # File handler if specified
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        file_handler.addFilter(SensitiveDataFilter())
        logger.addHandler(file_handler)

    return logger
