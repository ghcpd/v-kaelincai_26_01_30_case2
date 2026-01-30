"""
Security helper utilities for redacting sensitive data from logs and outputs.

Key goals:
- Prevent API keys, secrets, tokens, and other credentials from appearing in logs
- Provide consistent masking/redaction for known patterns and config keys
- Offer helpers to sanitize dictionaries and messages before logging
"""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, Mapping

# Common secret-bearing keys to sanitize in dictionaries
SENSITIVE_KEYS = {
    "api_key",
    "api_secret",
    "secret",
    "token",
    "password",
    "passphrase",
    "authorization",
    "auth_header",
}

# Regex patterns to catch typical credential formats (Stripe-like keys, webhook secrets, JWTs, etc.)
PATTERNS = [
    re.compile(r"\bsk_(live|test)_[A-Za-z0-9]{8,}\b", re.IGNORECASE),
    re.compile(r"\bpk_(live|test)_[A-Za-z0-9]{8,}\b", re.IGNORECASE),
    re.compile(r"\bwhsec_[A-Za-z0-9]{8,}\b", re.IGNORECASE),
    # JWT-ish tokens (3 parts separated by dots, base64-like)
    re.compile(r"\b[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b"),
]

PREFIXES = (
    "sk_live_",
    "sk_test_",
    "pk_live_",
    "pk_test_",
    "whsec_",
)


def mask_value(value: str, keep_start: int = 2, keep_end: int = 4, mask_char: str = "*") -> str:
    """Mask a sensitive string, keeping a small prefix/suffix for reference.

    Example: mask_value("sk_live_ABCDEF123456", keep_start=8, keep_end=4)
             -> "sk_live_*******3456"
    """
    if value is None:
        return ""
    if not isinstance(value, str):
        value = str(value)
    length = len(value)

    # Preserve known prefixes fully (e.g., sk_live_)
    for prefix in PREFIXES:
        if value.startswith(prefix):
            keep_start_effective = max(keep_start, len(prefix))
            keep_start = keep_start_effective
            break

    # If very short, fully redact
    if length <= keep_start + keep_end:
        return mask_char * length if length else ""
    return f"{value[:keep_start]}{mask_char * (length - keep_start - keep_end)}{value[-keep_end:]}"


def redact_message(message: str, secrets: Iterable[str] | None = None) -> str:
    """Redact known secrets and pattern-matched tokens from a message string."""
    if message is None:
        return ""
    redacted = message

    # Replace explicit secrets first to avoid partial leaks
    if secrets:
        for secret in secrets:
            if not secret:
                continue
            masked = mask_value(secret)
            redacted = redacted.replace(secret, masked)

    # Apply regex-based masking
    for pattern in PATTERNS:
        def _mask(match: re.Match) -> str:
            token = match.group(0)
            # Keep full known prefixes (handled in mask_value)
            return mask_value(token, keep_start=8, keep_end=4)
        redacted = pattern.sub(_mask, redacted)

    return redacted


def redact_dict(data: Mapping[str, Any]) -> Dict[str, Any]:
    """Return a sanitized copy of a dict with sensitive keys masked."""
    sanitized: Dict[str, Any] = {}
    for key, value in data.items():
        if key.lower() in SENSITIVE_KEYS:
            sanitized[key] = mask_value(str(value)) if value is not None else None
        elif isinstance(value, Mapping):
            sanitized[key] = redact_dict(value)
        else:
            sanitized[key] = value
    return sanitized


def collect_secrets_from_config(config: Any) -> Iterable[str]:
    """Best-effort extraction of known secret attributes from a config object."""
    candidates = []
    for attr in ("api_key", "api_secret", "token", "password"):
        if hasattr(config, attr):
            val = getattr(config, attr)
            if val:
                candidates.append(val)
    return candidates
