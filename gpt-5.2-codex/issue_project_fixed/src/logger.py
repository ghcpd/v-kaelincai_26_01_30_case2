"""Logging utilities with credential redaction."""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Iterable, List


REDACTION_TEXT = "[REDACTED]"


@dataclass(frozen=True)
class RedactionConfig:
    secrets: List[str]
    patterns: List[re.Pattern]


DEFAULT_PATTERNS = [
    re.compile(r"(api[_-]?key\s*[:=]\s*)([^\s,;]+)", re.IGNORECASE),
    re.compile(r"(api[_-]?secret\s*[:=]\s*)([^\s,;]+)", re.IGNORECASE),
    re.compile(r"(secret\s*[:=]\s*)([^\s,;]+)", re.IGNORECASE),
    re.compile(r"(token\s*[:=]\s*)([^\s,;]+)", re.IGNORECASE),
    re.compile(r"(password\s*[:=]\s*)([^\s,;]+)", re.IGNORECASE),
    re.compile(r"(sk_(?:live|test)_[A-Za-z0-9]+)", re.IGNORECASE),
    re.compile(r"(whsec_[A-Za-z0-9]+)", re.IGNORECASE),
]


class RedactingFilter(logging.Filter):
    """Filter that scrubs sensitive values from log records."""

    def __init__(self, config: RedactionConfig) -> None:
        super().__init__()
        self._config = config

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        redacted = redact_text(message, self._config)
        record.msg = redacted
        record.args = ()
        return True


def redact_text(text: str, config: RedactionConfig) -> str:
    redacted = text
    for secret in config.secrets:
        if secret:
            redacted = redacted.replace(secret, REDACTION_TEXT)
    for pattern in config.patterns:
        redacted = pattern.sub(_redact_match, redacted)
    return redacted


def _redact_match(match: re.Match) -> str:
    if match.lastindex and match.lastindex >= 2:
        return f"{match.group(1)}{REDACTION_TEXT}"
    return REDACTION_TEXT


def build_redaction_config(secrets: Iterable[str] | None = None) -> RedactionConfig:
    return RedactionConfig(
        secrets=[s for s in (secrets or []) if s],
        patterns=list(DEFAULT_PATTERNS),
    )


def get_logger(name: str, secrets: Iterable[str] | None = None) -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    handler = logging.StreamHandler()
    formatter = logging.Formatter("%(levelname)s - %(message)s")
    handler.setFormatter(formatter)
    handler.addFilter(RedactingFilter(build_redaction_config(secrets)))
    logger.addHandler(handler)
    logger.propagate = False
    return logger
