from src.config import Config, _mask_secret


def test_mask_secret_short():
    assert _mask_secret("abc") == "***"


def test_mask_secret_long():
    masked = _mask_secret("sk_live_1234567890")
    assert masked.startswith("sk_")
    assert masked.endswith("890")
    assert "sk_live_1234567890" not in masked


def test_safe_dict_redacts():
    config = Config(
        api_endpoint="https://api.payment-gateway.example.com",
        api_key="sk_live_secret",
        api_secret="whsec_secret",
        timeout_seconds=10,
    )
    safe = config.as_safe_dict()
    assert safe["api_key"] != config.api_key
    assert safe["api_secret"] != config.api_secret
