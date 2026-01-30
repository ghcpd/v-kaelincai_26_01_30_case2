"""Security utilities for redaction/masking.

This module centralizes logic used by logging and config rendering to ensure
sensitive values never appear in logs or exception messages.
"""

from __future__ import annotations

import re
from typing import Iterable, Optional


# Common secret-ish patterns in this demo project.
# Keep patterns conservative to avoid accidental over-redaction.
_DEFAULT_SECRET_PATTERNS: tuple[tuple[re.Pattern[str], int], ...] = (
    # Keep the non-sensitive prefix to aid debugging without exposing the token.
    (re.compile(r"\bsk_(?:live|test)_[A-Za-z0-9_\-]{8,}\b"), 8),   # "sk_live_" / "sk_test_"
    (re.compile(r"\bwhsec_[A-Za-z0-9_\-]{8,}\b"), 6),            # "whsec_"
)


def mask_value(value: str, *, keep_prefix: int = 6, keep_suffix: int = 2, mask_char: str = "*") -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        value = str(value)
    if len(value) <= keep_prefix + keep_suffix:
        return mask_char * len(value)
    return f"{value[:keep_prefix]}{mask_char * (len(value) - keep_prefix - keep_suffix)}{value[-keep_suffix:]}"


def redact_text(
    text: str,
    *,
    additional_secrets: Optional[Iterable[str]] = None,
    mask: bool = True,
) -> str:
    """Redact secrets from arbitrary text.

    - Replaces known patterns (e.g., `sk_live_...`, `whsec_...`).
    - Replaces any explicit secret values provided via `additional_secrets`.

    If `mask=True`, patterned secrets are masked (retain small prefix/suffix).
    Otherwise they are replaced with "[REDACTED]".
    """
    if text is None:
        return ""
    if not isinstance(text, str):
        text = str(text)

    redacted = text

    for pattern, keep_prefix in _DEFAULT_SECRET_PATTERNS:
        if mask:
            redacted = pattern.sub(lambda m, kp=keep_prefix: mask_value(m.group(0), keep_prefix=kp), redacted)
        else:
            redacted = pattern.sub("[REDACTED]", redacted)

    if additional_secrets:
        for secret in additional_secrets:
            if not secret:
                continue
            # Simple string replace is OK here; we only use it to remove exact configured secrets.
            redacted = redacted.replace(secret, "[REDACTED]")

    return redacted
