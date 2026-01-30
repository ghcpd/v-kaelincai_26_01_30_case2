"""Additional security-focused tests for redaction utilities."""

from __future__ import annotations

from src.security import mask_value, redact_message, redact_dict


def test_mask_value_basic():
    masked = mask_value("sk_live_ABCDEFGH1234", keep_start=7, keep_end=4)
    assert masked.startswith("sk_live_")
    assert masked.endswith("1234")
    assert "ABCDEFGH" not in masked


def test_redact_message_with_patterns():
    msg = "Token sk_live_SUPERSECRET123456 and whsec_ANOTHERSECRET9876"
    redacted = redact_message(msg)
    assert "SUPERSECRET" not in redacted
    assert "ANOTHERSECRET" not in redacted
    assert "sk_live_" in redacted
    assert "whsec_" in redacted


def test_redact_dict_masks_sensitive_keys():
    data = {"api_key": "secret-key", "nested": {"api_secret": "secret2"}, "safe": "ok"}
    sanitized = redact_dict(data)
    assert sanitized["api_key"] != "secret-key"
    assert sanitized["nested"]["api_secret"] != "secret2"
    assert sanitized["safe"] == "ok"
