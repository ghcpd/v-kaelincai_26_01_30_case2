"""
Security utilities for redaction and safe logging.
"""

import re
from typing import Any, Dict

# Keywords that indicate sensitive values
SENSITIVE_KEYS = (
    "api_key",
    "api_secret",
    "secret",
    "token",
    "password",
    "key",
)

# Regex patterns for common credential formats (Stripe-like, webhook secrets, etc.)
SECRET_PATTERNS = [
    re.compile(r"(sk_(live|test)_[0-9a-zA-Z]{4,})", re.IGNORECASE),
    re.compile(r"(whsec_[0-9a-zA-Z]{4,})", re.IGNORECASE),
]

# Generic long secret-like token pattern (alphanumeric >= 12 chars)
GENERIC_SECRET_PATTERN = re.compile(r"([A-Za-z0-9_\-]{12,})")


def redact_value(value: Any, visible: int = 4) -> Any:
    """Redact a potentially sensitive value.

    If the value is a string, mask the middle characters.
    Otherwise, return the value unchanged (or recursively redacted for dict/list).
    """
    if value is None:
        return None
    if isinstance(value, dict):
        return redact_dict(value)
    if isinstance(value, list):
        return [redact_value(v, visible=visible) for v in value]
    if not isinstance(value, str):
        return value

    if len(value) <= visible:
        return "*" * len(value)
    return f"{value[:visible]}{'*' * max(len(value) - 2 * visible, 4)}{value[-visible:]}"


def redact_dict(data: Dict[str, Any]) -> Dict[str, Any]:
    """Return a redacted copy of a dict, masking sensitive keys."""
    safe = {}
    for k, v in data.items():
        if any(sens in k.lower() for sens in SENSITIVE_KEYS):
            safe[k] = redact_value(v)
        else:
            safe[k] = redact_value(v) if isinstance(v, (dict, list)) else v
    return safe


def sanitize_message(message: str) -> str:
    """Sanitize a log message string by masking known secret patterns."""
    if not isinstance(message, str):
        return message

    sanitized = message
    for pattern in SECRET_PATTERNS:
        sanitized = pattern.sub(lambda m: redact_value(m.group(1)), sanitized)

    # Mask generic long secret-like tokens conservatively
    sanitized = GENERIC_SECRET_PATTERN.sub(lambda m: redact_value(m.group(1)), sanitized)
    return sanitized


def sanitize_mapping(mapping: Dict[str, Any]) -> Dict[str, Any]:
    """Sanitize a mapping/dict by redacting sensitive keys/values."""
    return redact_dict(mapping)


def contains_secret(text: str) -> bool:
    """Heuristic check if a string contains secret-like tokens."""
    if not isinstance(text, str):
        return False
    if any(pattern.search(text) for pattern in SECRET_PATTERNS):
        return True
    if GENERIC_SECRET_PATTERN.search(text):
        return True
    return False
