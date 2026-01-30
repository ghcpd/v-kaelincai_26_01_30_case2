import logging

import pytest

from src.config import Config
from src.logger import RedactingFilter, build_redaction_config
from src.payment_service import PaymentError, PaymentService


@pytest.fixture()
def config() -> Config:
    return Config(
        api_endpoint="https://api.payment-gateway.example.com",
        api_key="sk_test_EXAMPLE_KEY_REDACTED_12345",
        api_secret="whsec_EXAMPLE_SECRET_REDACTED",
        timeout_seconds=10,
    )


def _build_test_logger(caplog, config: Config) -> logging.Logger:
    logger = logging.getLogger("payment_service_test")
    logger.handlers = []
    logger.setLevel(logging.INFO)
    caplog.set_level(logging.INFO)
    caplog.handler.addFilter(RedactingFilter(build_redaction_config([config.api_key, config.api_secret])))
    logger.addHandler(caplog.handler)
    logger.propagate = False
    return logger


def test_process_payment_success(config, caplog):
    logger = _build_test_logger(caplog, config)
    service = PaymentService(config, logger=logger)

    result = service.process_payment(25.0, "ref_abc123")

    assert result.status == "success"
    assert "ref_abc123" in caplog.text


def test_refund_success(config, caplog):
    logger = _build_test_logger(caplog, config)
    service = PaymentService(config, logger=logger)

    result = service.refund("ref_refund_001")

    assert result.status == "refunded"
    assert "ref_refund_001" in caplog.text


def test_credentials_should_be_redacted_in_logs(config, caplog):
    logger = _build_test_logger(caplog, config)
    service = PaymentService(config, logger=logger)

    with pytest.raises(PaymentError):
        service.process_payment(10.0, "ref_safe", simulate_error=True)

    assert config.api_key not in caplog.text
    assert config.api_secret not in caplog.text
    assert "[REDACTED]" in caplog.text


def test_missing_credentials_logs_no_secrets(caplog):
    config = Config(
        api_endpoint="https://api.payment-gateway.example.com",
        api_key="",
        api_secret="",
        timeout_seconds=10,
    )
    logger = _build_test_logger(caplog, config)
    service = PaymentService(config, logger=logger)

    with pytest.raises(PaymentError):
        service.process_payment(5.0, "ref_missing")

    assert "Missing API credentials" in caplog.text
    assert "sk_live" not in caplog.text
    assert "whsec" not in caplog.text
