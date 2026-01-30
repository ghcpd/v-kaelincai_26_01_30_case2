"""
Security utilities tests.
"""

import logging
from src.security import sanitize_message, redact_value, redact_dict, contains_secret
from src.logger import setup_logger


def test_sanitize_message_masks_known_patterns():
    raw = "API Key: sk_live_testkey123456789 and secret whsec_testsecret987654321"
    sanitized = sanitize_message(raw)
    assert "sk_live_testkey123456789" not in sanitized
    assert "whsec_testsecret987654321" not in sanitized
    assert contains_secret(raw) is True


def test_redact_value_masks_string():
    masked = redact_value("abcdefghij", visible=2)
    assert masked.startswith("ab") and masked.endswith("ij")
    assert "cdefgh" not in masked


def test_redact_dict_masks_sensitive_keys():
    data = {"api_key": "secret123456", "normal": "value"}
    masked = redact_dict(data)
    assert masked["api_key"] != data["api_key"]
    assert masked["normal"] == "value"


def test_logger_redacts_sensitive_data(caplog):
    logger = setup_logger("test_logger")
    caplog.set_level(logging.ERROR)
    secret = "sk_live_testkey123456789"
    logger.error(f"Leak: {secret}")
    assert secret not in caplog.text
