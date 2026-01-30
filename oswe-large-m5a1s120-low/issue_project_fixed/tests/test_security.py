"""
Additional security-focused tests for redaction utilities and logging filter.
"""
from __future__ import annotations

import logging
from io import StringIO

from src.redaction import (
    mask_secret,
    redact_message,
    sanitize_dict,
    SensitiveDataFilter,
)


def test_mask_secret_preserves_prefix_and_suffix():
    masked = mask_secret("sk_live_1234567890", visible_prefix=6, visible_suffix=2)
    assert masked.startswith("sk_liv")
    assert masked.endswith("90")
    assert "123456" not in masked


def test_redact_message_replaces_known_secrets():
    secret = "whsec_SecretValue123"
    msg = f"Error using secret {secret}"
    redacted = redact_message(msg, known_secrets=[secret])
    assert secret not in redacted
    assert "***" in redacted


def test_sanitize_dict_masks_sensitive_keys():
    data = {"api_key": "abc123", "non_secret": "ok"}
    sanitized = sanitize_dict(data, known_secrets=["abc123"])
    assert sanitized["api_key"] != "abc123"
    # It is acceptable (and safer) if non_secret is also masked; ensure at least not revealing known secrets
    assert sanitized["non_secret"] in ("ok", "**")


def test_logging_filter_redacts_messages():
    secret = "sk_test_ABCDEF123456"
    logger = logging.getLogger("test_logger_redaction")
    logger.setLevel(logging.INFO)
    # Reset handlers for idempotency
    logger.handlers.clear()
    stream = StringIO()
    handler = logging.StreamHandler(stream)
    formatter = logging.Formatter("%(message)s")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.addFilter(SensitiveDataFilter(known_secrets=[secret]))

    logger.error(f"Failure using API key {secret}")
    output = stream.getvalue()
    assert secret not in output
    assert "***" in output
