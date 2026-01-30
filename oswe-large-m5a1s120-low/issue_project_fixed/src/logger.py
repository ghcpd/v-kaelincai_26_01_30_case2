"""
Logger configuration module with security-conscious filtering.
Ensures sensitive data is redacted from log messages before emission.
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Iterable, Optional

from .redaction import attach_sensitive_filter, SensitiveDataFilter


LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'


def setup_logger(name: str,
                 log_file: Optional[str] = None,
                 level: int = logging.INFO,
                 known_secrets: Optional[Iterable[str]] = None) -> logging.Logger:
    """
    Configure and return a logger instance with sensitive data filtering.

    Args:
        name: Logger name
        log_file: Optional log file path
        level: Logging level
        known_secrets: Optional iterable of secret values to redact

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Avoid adding handlers/filters multiple times
    if not logger.handlers:
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        formatter = logging.Formatter(LOG_FORMAT)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

        # File handler if specified
        if log_file:
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            file_handler = logging.FileHandler(log_file)
            file_handler.setLevel(level)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)

    # Attach sensitive data filter (idempotent)
    attach_sensitive_filter(logger, known_secrets=known_secrets)
    return logger


__all__ = ["setup_logger", "SensitiveDataFilter"]
