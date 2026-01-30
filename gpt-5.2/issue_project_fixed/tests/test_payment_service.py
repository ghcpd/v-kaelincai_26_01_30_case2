"""Security-hardened test suite for payment service."""

import logging

import pytest

from src.config import Config
from src.payment_service import PaymentError, PaymentService


class TestPaymentService:
    @pytest.fixture
    def config(self):
        return Config()

    @pytest.fixture
    def payment_service(self, config):
        return PaymentService(config)

    def test_successful_payment(self, payment_service):
        result = payment_service.process_payment(amount=100.00, currency="USD", customer_id="cust_123")
        assert result["status"] == "success"
        assert result["amount"] == 100.00
        assert "transaction_id" in result

    def test_invalid_amount_payment_raises_paymenterror(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)
        with pytest.raises(PaymentError):
            payment_service.process_payment(amount=-50.00)
        # No credentials in logs
        assert "API Key" not in caplog.text
        assert "API Secret" not in caplog.text

    def test_api_connection_error_does_not_log_credentials(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)
        with pytest.raises(PaymentError) as excinfo:
            payment_service.process_payment(amount=100.00, trigger_error=True)

        assert "incident_id=" in caplog.text
        assert payment_service.api_endpoint in caplog.text

        # Credentials must not appear in logs OR exception message
        if payment_service.api_key:
            assert payment_service.api_key not in caplog.text
            assert payment_service.api_key not in str(excinfo.value)
        if payment_service.api_secret:
            assert payment_service.api_secret not in caplog.text
            assert payment_service.api_secret not in str(excinfo.value)

    def test_generic_error_does_not_log_partial_credentials(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)

        original_method = payment_service._make_api_request

        def mock_api_request(*args, **kwargs):
            raise RuntimeError("Unexpected API error")

        payment_service._make_api_request = mock_api_request

        with pytest.raises(PaymentError):
            payment_service.process_payment(amount=100.00)

        if payment_service.api_key:
            assert payment_service.api_key[:10] not in caplog.text

        payment_service._make_api_request = original_method

    def test_refund_error_does_not_log_credentials(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)

        original_method = payment_service._make_api_request

        def mock_api_request(*args, **kwargs):
            raise ConnectionError("Refund API unavailable")

        payment_service._make_api_request = mock_api_request

        with pytest.raises(PaymentError):
            payment_service.refund_payment("txn_123", 50.00)

        if payment_service.api_key:
            assert payment_service.api_key not in caplog.text

        payment_service._make_api_request = original_method

    def test_credential_validation_does_not_log_secrets(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)

        original_method = payment_service._make_api_request

        def mock_api_request(*args, **kwargs):
            raise Exception("Invalid credentials")

        payment_service._make_api_request = mock_api_request

        result = payment_service.validate_credentials()
        assert result is False

        if payment_service.api_key:
            assert payment_service.api_key not in caplog.text
        if payment_service.api_secret:
            assert payment_service.api_secret not in caplog.text

        payment_service._make_api_request = original_method


class TestPaymentServiceSecurityBestPractices:
    @pytest.fixture
    def payment_service(self):
        return PaymentService(Config())

    def test_credentials_should_be_redacted_in_logs(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)

        original_method = payment_service._make_api_request
        payment_service._make_api_request = lambda *a, **k: (_ for _ in ()).throw(Exception("Test"))

        with pytest.raises(PaymentError):
            payment_service.process_payment(amount=100.00)

        # In secure code, credentials are not present at all.
        if payment_service.api_key:
            assert payment_service.api_key not in caplog.text
        if payment_service.api_secret:
            assert payment_service.api_secret not in caplog.text

        payment_service._make_api_request = original_method
