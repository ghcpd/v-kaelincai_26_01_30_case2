"""Logger configuration module.

Adds a redaction filter to prevent sensitive values from being written to logs.
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path
from typing import Iterable, Optional

from src.security import redact_text


class RedactionFilter(logging.Filter):
    """Scrubs secrets from log messages.

    This is a defensive layer: application code should avoid logging secrets,
    but this filter ensures accidental leakage is still redacted.
    """

    def __init__(self, name: str = "", secrets: Optional[Iterable[str]] = None):
        super().__init__(name)
        self._secrets = [s for s in (secrets or []) if s]

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            # Force message formatting, then overwrite msg/args with a safe, already-formatted string.
            original = record.getMessage()
            record.msg = redact_text(original, additional_secrets=self._secrets, mask=True)
            record.args = ()
        except Exception:
            # Never break logging; worst case is an unredacted message.
            return True
        return True


def setup_logger(name: str, log_file: str | None = None, level: int = logging.INFO):
    """Configure and return a logger instance."""
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Avoid adding handlers multiple times
    if logger.handlers:
        return logger

    secrets = [os.getenv("API_KEY"), os.getenv("API_SECRET")]
    redaction_filter = RedactionFilter(secrets=secrets)

    formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(redaction_filter)
    logger.addHandler(console_handler)

    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        file_handler.addFilter(redaction_filter)
        logger.addHandler(file_handler)

    return logger
