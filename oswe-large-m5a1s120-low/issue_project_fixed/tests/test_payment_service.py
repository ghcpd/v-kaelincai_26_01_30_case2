"""
Test suite for hardened payment service module.
Ensures credential redaction in logs and preserved functionality.
"""
from __future__ import annotations

import logging
from io import StringIO
from typing import Dict

import pytest

from src.config import Config
from src.payment_service import PaymentService, PaymentError
from src.redaction import mask_secret


@pytest.fixture
def config(tmp_path) -> Config:
    # Provide a test config with known secrets for redaction tests
    cfg_path = tmp_path / "config.json"
    cfg_data: Dict[str, str] = {
        "api_key": "sk_test_EXAMPLE_KEY_REDACTED_12345",
        "api_secret": "whsec_EXAMPLE_SECRET_REDACTED",
        "api_endpoint": "https://api.payment-gateway.example.com",
    }
    cfg_path.write_text(__import__("json").dumps(cfg_data), encoding="utf-8")
    return Config(str(cfg_path), load_env=False)


@pytest.fixture
def payment_service(config: Config) -> PaymentService:
    return PaymentService(config)


def test_successful_payment(payment_service: PaymentService):
    result = payment_service.process_payment(amount=100.00, currency="USD", customer_id="cust_123")
    assert result["status"] == "success"
    assert result["amount"] == 100.00
    assert "transaction_id" in result


def test_invalid_amount_payment_logs_no_secrets(payment_service: PaymentService, caplog):
    caplog.set_level(logging.ERROR)
    with pytest.raises(PaymentError):
        payment_service.process_payment(amount=-50.00)
    error_log = caplog.text
    # Raw secrets must not appear
    assert payment_service.api_key not in error_log
    assert payment_service.api_secret not in error_log
    # Redacted config may be present
    assert mask_secret(payment_service.api_key) in error_log


def test_api_connection_error_does_not_log_credentials(payment_service: PaymentService, caplog):
    caplog.set_level(logging.ERROR)
    with pytest.raises(PaymentError):
        payment_service.process_payment(amount=100.00, trigger_error=True)
    error_log = caplog.text
    assert payment_service.api_key not in error_log
    assert payment_service.api_secret not in error_log
    # Masked key may appear for troubleshooting
    assert mask_secret(payment_service.api_key) in error_log


def test_generic_error_logs_no_partial_credentials(payment_service: PaymentService, caplog):
    caplog.set_level(logging.ERROR)
    original = payment_service._make_api_request

    def mock_api_request(*args, **kwargs):
        raise RuntimeError("Unexpected API error")

    payment_service._make_api_request = mock_api_request

    with pytest.raises(PaymentError):
        payment_service.process_payment(amount=100.00)

    error_log = caplog.text
    partial_key = payment_service.api_key[:10]
    assert partial_key not in error_log
    assert payment_service.api_key not in error_log
    assert mask_secret(payment_service.api_key) in error_log or "Incident:" in error_log

    payment_service._make_api_request = original


def test_refund_error_logs_no_credentials(payment_service: PaymentService, caplog):
    caplog.set_level(logging.ERROR)
    original = payment_service._make_api_request

    def mock_api_request(*args, **kwargs):
        raise ConnectionError("Refund API unavailable")

    payment_service._make_api_request = mock_api_request

    with pytest.raises(PaymentError):
        payment_service.refund_payment("txn_123", 50.00)

    error_log = caplog.text
    assert payment_service.api_key not in error_log
    assert payment_service.api_secret not in error_log
    assert mask_secret(payment_service.api_key) in error_log

    payment_service._make_api_request = original


def test_credential_validation_logs_are_sanitized(payment_service: PaymentService, caplog):
    caplog.set_level(logging.ERROR)
    original = payment_service._make_api_request

    def mock_api_request(*args, **kwargs):
        raise Exception("Invalid credentials")

    payment_service._make_api_request = mock_api_request

    result = payment_service.validate_credentials()
    assert result is False

    error_log = caplog.text
    assert payment_service.api_key not in error_log
    assert payment_service.api_secret not in error_log
    assert mask_secret(payment_service.api_key) in error_log

    payment_service._make_api_request = original


def test_config_data_in_error_logs_is_redacted(payment_service: PaymentService, caplog):
    caplog.set_level(logging.ERROR)
    with pytest.raises(PaymentError):
        payment_service.process_payment(amount=-100.00)
    error_log = caplog.text
    # Ensure config snapshot was redacted
    assert payment_service.api_key not in error_log
    assert payment_service.api_secret not in error_log
    assert mask_secret(payment_service.api_key) in error_log


class TestPaymentServiceSecurityBestPractices:
    @pytest.fixture
    def payment_service(self, config: Config) -> PaymentService:
        return PaymentService(config)

    def test_credentials_should_be_redacted_in_logs(self, payment_service: PaymentService, caplog):
        caplog.set_level(logging.ERROR)
        original = payment_service._make_api_request
        payment_service._make_api_request = lambda *a, **k: (_ for _ in ()).throw(Exception("Test"))

        with pytest.raises(PaymentError):
            payment_service.process_payment(amount=100.00)

        error_log = caplog.text
        assert payment_service.api_key not in error_log, "API key found in logs - should be redacted!"
        assert payment_service.api_secret not in error_log, "API secret found in logs - should be redacted!"
        # Masked value is acceptable
        assert mask_secret(payment_service.api_key) in error_log or "Incident:" in error_log

        payment_service._make_api_request = original
