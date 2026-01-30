"""
Redaction utilities for sensitive data.

Provides masking helpers, dictionary sanitization, and a logging filter that
removes or masks secrets before they are written to logs.
"""
from __future__ import annotations

import logging
import re
from typing import Any, Dict, Iterable, List, Mapping, MutableMapping, Optional, Pattern

# Common sensitive key substrings to guard
SENSITIVE_KEYWORDS: List[str] = [
    "api_key", "api_secret", "secret", "token", "password", "pass", "credential", "key", "private_key"
]

# Patterns for common payment-related secrets
DEFAULT_SENSITIVE_PATTERNS: List[Pattern[str]] = [
    re.compile(r"sk_(live|test)_[A-Za-z0-9]+"),
    re.compile(r"whsec_[A-Za-z0-9]+"),
]


def mask_secret(value: str, visible_prefix: int = 4, visible_suffix: int = 2, mask_char: str = "*") -> str:
    """
    Mask a secret value keeping only a small prefix/suffix visible.

    Example: mask_secret("sk_live_1234567890", 6, 2) -> "sk_liv**********90"
    """
    if value is None:
        return ""
    try:
        s = str(value)
    except Exception:
        return ""
    if len(s) <= visible_prefix + visible_suffix:
        return mask_char * len(s)
    return f"{s[:visible_prefix]}{mask_char * (len(s) - visible_prefix - visible_suffix)}{s[-visible_suffix:]}"


def is_sensitive_key(key: str) -> bool:
    key_lower = key.lower()
    # Match whole tokens (split on non-alphanumerics/underscores) to avoid false positives like "non_secret"
    import re
    tokens = re.split(r"[^a-z0-9]+", key_lower)
    return any(tok == kw for tok in tokens for kw in SENSITIVE_KEYWORDS)


def redact_value(value: Any, 
                 known_secrets: Iterable[str] | None = None,
                 patterns: Iterable[Pattern[str]] | None = None) -> Any:
    """
    Redact a single value if it matches known secrets or patterns.
    Non-str values are returned as-is.
    """
    if value is None:
        return None
    if isinstance(value, (int, float, bool)):
        return value
    s = str(value)

    # Direct match against known secrets
    if known_secrets:
        for secret in known_secrets:
            if secret and secret == s:
                return mask_secret(secret)

    # Pattern-based masking
    for pat in patterns or []:
        if pat.search(s):
            # Replace all matches with masked variants
            def _repl(m: re.Match) -> str:
                return mask_secret(m.group(0))
            return pat.sub(_repl, s)

    return s


def sanitize_dict(data: Mapping[str, Any], 
                  known_secrets: Iterable[str] | None = None,
                  patterns: Iterable[Pattern[str]] | None = None) -> Dict[str, Any]:
    """
    Return a shallow copy of `data` with sensitive values redacted.
    Keys containing sensitive keywords are masked regardless of value.
    """
    sanitized: Dict[str, Any] = {}
    for k, v in data.items():
        if is_sensitive_key(k):
            sanitized[k] = mask_secret(str(v)) if v is not None else None
        else:
            sanitized[k] = redact_value(v, known_secrets=known_secrets, patterns=patterns)
    return sanitized


def redact_message(message: str,
                   known_secrets: Iterable[str] | None = None,
                   patterns: Iterable[Pattern[str]] | None = None) -> str:
    """
    Redact sensitive substrings inside a message string.
    """
    if not message:
        return message

    redacted = message
    # Direct secret replacement
    for secret in known_secrets or []:
        if secret:
            redacted = redacted.replace(secret, mask_secret(secret))

    # Pattern-based replacement
    for pat in patterns or []:
        redacted = pat.sub(lambda m: mask_secret(m.group(0)), redacted)

    return redacted


class SensitiveDataFilter(logging.Filter):
    """
    Logging filter that redacts known secrets and pattern-matching tokens
    from log records before they are emitted.
    """

    def __init__(self, 
                 known_secrets: Optional[Iterable[str]] = None,
                 patterns: Optional[Iterable[Pattern[str]]] = None):
        super().__init__()
        self.known_secrets = [s for s in (known_secrets or []) if s]
        self.patterns = list(patterns or DEFAULT_SENSITIVE_PATTERNS)

    def filter(self, record: logging.LogRecord) -> bool:
        # Sanitize the formatted message
        try:
            msg = record.getMessage()
        except Exception:
            msg = str(record.msg)

        sanitized_msg = redact_message(msg, self.known_secrets, self.patterns)
        # Replace record message safely
        record.msg = sanitized_msg
        record.args = ()

        # Sanitize any extra fields attached to the record
        for attr, val in list(record.__dict__.items()):
            if isinstance(val, str):
                record.__dict__[attr] = redact_message(val, self.known_secrets, self.patterns)
            elif isinstance(val, Mapping):
                record.__dict__[attr] = sanitize_dict(val, self.known_secrets, self.patterns)

        return True


def attach_sensitive_filter(logger: logging.Logger,
                            known_secrets: Iterable[str] | None = None,
                            patterns: Iterable[Pattern[str]] | None = None) -> None:
    """
    Attach a SensitiveDataFilter to a logger if not already present.
    """
    if any(isinstance(f, SensitiveDataFilter) for f in logger.filters):
        return
    logger.addFilter(SensitiveDataFilter(known_secrets=known_secrets, patterns=patterns))


__all__ = [
    "mask_secret",
    "is_sensitive_key",
    "redact_value",
    "sanitize_dict",
    "redact_message",
    "SensitiveDataFilter",
    "attach_sensitive_filter",
    "SENSITIVE_KEYWORDS",
    "DEFAULT_SENSITIVE_PATTERNS",
]
