"""Extra tests for security utilities."""

from src.security import redact_text


def test_redact_text_masks_known_patterns():
    s = "key=sk_live_1234567890ABCDEF secret=whsec_ABCDEFGH12345678"
    out = redact_text(s)
    assert "sk_live_1234567890ABCDEF" not in out
    assert "whsec_ABCDEFGH12345678" not in out
    assert "sk_live_" in out
    assert "whsec_" in out
    assert "*" in out
