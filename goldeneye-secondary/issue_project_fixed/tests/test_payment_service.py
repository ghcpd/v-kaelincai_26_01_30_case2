"""
Secure tests for PaymentService to ensure no credential leakage in logs.
"""

from __future__ import annotations

import logging
from io import StringIO

import pytest

from src.config import Config
from src.payment_service import PaymentService, PaymentError


@pytest.fixture
def config(tmp_path, monkeypatch):
    # Create a temporary config with known secrets for redaction tests
    cfg = {
        "api_endpoint": "https://api.payment-gateway.example.com",
        "api_key": "sk_test_EXAMPLE_KEY_REDACTED_12345",
        "api_secret": "whsec_EXAMPLE_SECRET_REDACTED",
        "timeout": 30,
        "retry_attempts": 3,
    }
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(__import__("json").dumps(cfg), encoding="utf-8")
    # Ensure env doesn't override for these tests
    monkeypatch.delenv("API_KEY", raising=False)
    monkeypatch.delenv("API_SECRET", raising=False)
    return Config(str(cfg_path), load_env_file=False)


@pytest.fixture
def payment_service(config):
    return PaymentService(config)


class TestPaymentServiceFunctionality:
    def test_successful_payment(self, payment_service):
        result = payment_service.process_payment(amount=100.0, currency="USD", customer_id="cust_123")
        assert result["status"] == "success"
        assert result["amount"] == 100.0
        assert "transaction_id" in result

    def test_invalid_amount_payment(self, payment_service):
        with pytest.raises(PaymentError):
            payment_service.process_payment(amount=-50.0)


class TestPaymentServiceSecurity:
    def _assert_no_secrets(self, payment_service: PaymentService, caplog: pytest.LogCaptureFixture):
        log_text = caplog.text
        # Ensure raw secrets are not present
        if payment_service.api_key:
            assert payment_service.api_key not in log_text
        if payment_service.api_secret:
            assert payment_service.api_secret not in log_text
        # Also ensure common prefixes are masked if present
        assert "sk_live_" not in log_text or "****" in log_text
        assert "whsec_" not in log_text or "****" in log_text
        return log_text

    def test_api_connection_error_does_not_log_credentials(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)
        with pytest.raises(PaymentError):
            payment_service.process_payment(amount=100.0, trigger_error=True)
        self._assert_no_secrets(payment_service, caplog)
        assert "connection failed" not in caplog.text.lower() or "ref_" in caplog.text

    def test_generic_error_logs_no_partial_credentials(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)
        original = payment_service._make_api_request

        def mock_api_request(*args, **kwargs):
            raise RuntimeError("Unexpected API error")

        payment_service._make_api_request = mock_api_request
        with pytest.raises(PaymentError):
            payment_service.process_payment(amount=100.0)
        self._assert_no_secrets(payment_service, caplog)
        payment_service._make_api_request = original

    def test_refund_error_logs_no_credentials(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)
        original = payment_service._make_api_request

        def mock_api_request(*args, **kwargs):
            raise ConnectionError("Refund API unavailable")

        payment_service._make_api_request = mock_api_request
        with pytest.raises(PaymentError):
            payment_service.refund_payment("txn_123", 50.0)
        self._assert_no_secrets(payment_service, caplog)
        payment_service._make_api_request = original

    def test_credential_validation_logs_no_secrets(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)
        original = payment_service._make_api_request

        def mock_api_request(*args, **kwargs):
            raise Exception("Invalid credentials")

        payment_service._make_api_request = mock_api_request
        result = payment_service.validate_credentials()
        assert result is False
        self._assert_no_secrets(payment_service, caplog)
        payment_service._make_api_request = original

    def test_config_data_not_dumped_in_error_logs(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)
        with pytest.raises(PaymentError):
            payment_service.process_payment(amount=-100.0)
        log_text = self._assert_no_secrets(payment_service, caplog)
        # Ensure that if config appears, it is sanitized
        assert "HardcodedSecret" not in log_text
        assert "api_key" not in log_text or "*" in log_text


class TestRedactionBehavior:
    def test_redaction_masks_known_patterns(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)
        # Force an error containing a synthetic message to pass through logger filter
        payment_service.logger.error(
            "Testing redaction sk_live_ABCDEF12345678 and whsec_SUPERSECRET1234",
        )
        log_text = caplog.text
        # The raw tokens must not appear
        assert "sk_live_ABCDEF12345678" not in log_text
        assert "whsec_SUPERSECRET1234" not in log_text
        # Masked versions should appear
        assert "sk_live_" in log_text
        assert "****" in log_text
