import logging

from src.logger import RedactingFilter, build_redaction_config


def test_redaction_filter_masks_patterns(caplog):
    logger = logging.getLogger("security_test")
    logger.handlers = []
    logger.setLevel(logging.INFO)
    caplog.set_level(logging.INFO)
    caplog.handler.addFilter(RedactingFilter(build_redaction_config([])))
    logger.addHandler(caplog.handler)
    logger.propagate = False

    logger.error("api_key: sk_live_ABC123, api_secret=whsec_DEF456")

    assert "sk_live_ABC123" not in caplog.text
    assert "whsec_DEF456" not in caplog.text
    assert "[REDACTED]" in caplog.text
