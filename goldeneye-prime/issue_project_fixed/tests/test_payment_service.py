"""
Secure tests for PaymentService.
Ensure no credentials are logged.
"""

import pytest
import logging
import json
import tempfile
from src.config import Config
from src.payment_service import PaymentService, PaymentError

TEST_API_KEY = "sk_live_testkey123456789"
TEST_API_SECRET = "whsec_testsecret987654321"


@pytest.fixture
def config():
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(
            {
                "api_key": TEST_API_KEY,
                "api_secret": TEST_API_SECRET,
                "api_endpoint": "https://api.payment-gateway.example.com",
            },
            f,
        )
        temp_path = f.name
    cfg = Config(temp_path)
    yield cfg


@pytest.fixture
def payment_service(config):
    return PaymentService(config)


class TestPaymentService:
    def test_successful_payment(self, payment_service):
        result = payment_service.process_payment(amount=100.00, currency="USD", customer_id="cust_123")
        assert result["status"] == "success"
        assert result["amount"] == 100.00
        assert "transaction_id" in result

    def test_invalid_amount_payment(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)
        with pytest.raises(PaymentError):
            payment_service.process_payment(amount=-50.00)
        log_text = caplog.text
        assert TEST_API_KEY not in log_text
        assert TEST_API_SECRET not in log_text

    def test_api_connection_error_logs_redacted_credentials(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)
        with pytest.raises(PaymentError):
            payment_service.process_payment(amount=100.00, trigger_error=True)
        log_text = caplog.text
        assert TEST_API_KEY not in log_text
        assert TEST_API_SECRET not in log_text
        # ensure useful context remains
        assert "ref_" in log_text

    def test_generic_error_logs_no_credentials(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)
        original = payment_service._make_api_request

        def mock_api_request(*args, **kwargs):
            raise RuntimeError("Unexpected API error")

        payment_service._make_api_request = mock_api_request
        with pytest.raises(PaymentError):
            payment_service.process_payment(amount=100.00)
        log_text = caplog.text
        assert TEST_API_KEY not in log_text
        assert TEST_API_SECRET not in log_text
        payment_service._make_api_request = original

    def test_refund_error_logs_no_credentials(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)
        original = payment_service._make_api_request

        def mock_api_request(*args, **kwargs):
            raise ConnectionError("Refund API unavailable")

        payment_service._make_api_request = mock_api_request
        with pytest.raises(PaymentError):
            payment_service.refund_payment("txn_123", 50.00)
        log_text = caplog.text
        assert TEST_API_KEY not in log_text
        assert TEST_API_SECRET not in log_text
        payment_service._make_api_request = original

    def test_credential_validation_logs_no_secrets(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)
        original = payment_service._make_api_request

        def mock_api_request(*args, **kwargs):
            raise Exception("Invalid credentials")

        payment_service._make_api_request = mock_api_request
        result = payment_service.validate_credentials()
        assert result is False
        log_text = caplog.text
        assert TEST_API_KEY not in log_text
        assert TEST_API_SECRET not in log_text
        payment_service._make_api_request = original

    def test_config_data_in_error_logs_is_redacted(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)
        with pytest.raises(PaymentError):
            payment_service.process_payment(amount=-100.00)
        log_text = caplog.text
        assert TEST_API_KEY not in log_text
        assert TEST_API_SECRET not in log_text
        # redacted placeholders may appear
        assert "****" in log_text or "api_key" in log_text


class TestPaymentServiceSecurityBestPractices:
    def test_credentials_should_be_redacted_in_logs(self, payment_service, caplog):
        caplog.set_level(logging.ERROR)
        original = payment_service._make_api_request
        payment_service._make_api_request = lambda *a, **k: (_ for _ in ()).throw(Exception("Test"))
        with pytest.raises(PaymentError):
            payment_service.process_payment(amount=100.00)
        log_text = caplog.text
        assert TEST_API_KEY not in log_text
        assert TEST_API_SECRET not in log_text
        payment_service._make_api_request = original
