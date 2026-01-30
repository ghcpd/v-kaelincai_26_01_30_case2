"""
Test suite for payment service module - SECURED VERSION.
Tests payment processing and verifies security fixes.

All security vulnerability tests should now PASS, demonstrating
that credentials are properly redacted in all error scenarios.
"""

import pytest
import logging
import os
from io import StringIO
from src.config import Config
from src.payment_service import PaymentService, PaymentError


class TestPaymentService:
    """Test cases for PaymentService class."""
    
    @pytest.fixture
    def config(self):
        """Create a test configuration with credentials from environment."""
        # Set test credentials in environment
        os.environ['API_KEY'] = 'sk_test_EXAMPLE_KEY_REDACTED_12345'
        os.environ['API_SECRET'] = 'whsec_EXAMPLE_SECRET_REDACTED'
        os.environ['API_ENDPOINT'] = 'https://api.payment-gateway.example.com'
        
        config = Config(load_dotenv_file=False)
        yield config
        
        # Cleanup
        for key in ['API_KEY', 'API_SECRET', 'API_ENDPOINT']:
            if key in os.environ:
                del os.environ[key]
    
    @pytest.fixture
    def payment_service(self, config):
        """Create a payment service instance for testing."""
        return PaymentService(config)
    
    def test_successful_payment(self, payment_service):
        """Test successful payment processing."""
        result = payment_service.process_payment(
            amount=100.00,
            currency="USD",
            customer_id="cust_123"
        )
        
        assert result["status"] == "success"
        assert result["amount"] == 100.00
        assert "transaction_id" in result
    
    def test_invalid_amount_payment(self, payment_service):
        """Test payment with invalid amount."""
        with pytest.raises(PaymentError):
            payment_service.process_payment(amount=-50.00)
    
    def test_api_connection_error_logs_credentials(self, payment_service, caplog):
        """
        SECURITY FIX VERIFICATION #1: Connection errors should NOT log credentials.
        
        This test verifies that when API connection fails, the error
        message includes REDACTED credentials, not plain text.
        
        Expected: Error logs contain redacted credentials (sk_live****)
        This test should now PASS (was failing in vulnerable version).
        """
        caplog.set_level(logging.ERROR)
        
        with pytest.raises(PaymentError):
            # Trigger connection error
            payment_service.process_payment(
                amount=100.00,
                trigger_error=True
            )
        
        # Check that logs were created
        assert len(caplog.records) > 0
        
        error_log = caplog.text
        
        # SECURITY FIX: Full credentials should NOT appear in logs
        assert payment_service.api_key not in error_log, \
            "SECURITY VIOLATION: Full API key found in logs!"
        assert payment_service.api_secret not in error_log, \
            "SECURITY VIOLATION: Full API secret found in logs!"
        
        # Verify that redacted version IS present
        assert "sk_live" in error_log, "Redacted key prefix should be visible"
        assert "*" in error_log, "Redaction markers should be present"
    
    def test_generic_error_logs_partial_credentials(self, payment_service, caplog):
        """
        SECURITY FIX VERIFICATION #2: Generic errors should use redacted credentials.
        
        This test verifies that generic exceptions use credential redaction.
        
        Expected: Only redacted credentials in logs
        This test should now PASS.
        """
        caplog.set_level(logging.ERROR)
        
        # Monkey patch to trigger generic exception
        original_method = payment_service._make_api_request
        
        def mock_api_request(*args, **kwargs):
            raise RuntimeError("Unexpected API error")
        
        payment_service._make_api_request = mock_api_request
        
        with pytest.raises(PaymentError):
            payment_service.process_payment(amount=100.00)
        
        error_log = caplog.text
        
        # SECURITY FIX: Full credentials should NOT be in logs
        assert payment_service.api_key not in error_log, \
            "SECURITY VIOLATION: Full API key in logs!"
        
        # Redacted version should be present
        assert "*" in error_log, "Redaction should be present"
        
        # Restore original method
        payment_service._make_api_request = original_method
    
    def test_refund_error_logs_full_credentials(self, payment_service, caplog):
        """
        SECURITY FIX VERIFICATION #3: Refund errors should use redacted credentials.
        
        Verifies that refund operations also use secure logging.
        
        Expected: Redacted credentials only
        This test should now PASS.
        """
        caplog.set_level(logging.ERROR)
        
        # Monkey patch to trigger exception in refund
        original_method = payment_service._make_api_request
        
        def mock_api_request(*args, **kwargs):
            raise ConnectionError("Refund API unavailable")
        
        payment_service._make_api_request = mock_api_request
        
        with pytest.raises(PaymentError):
            payment_service.refund_payment("txn_123", 50.00)
        
        error_log = caplog.text
        
        # SECURITY FIX: Full API key should NOT be in refund logs
        assert payment_service.api_key not in error_log, \
            "SECURITY VIOLATION: Full API key in refund logs!"
        
        # Redacted version should be present
        assert "*" in error_log, "Redaction should be present"
        
        # Restore
        payment_service._make_api_request = original_method
    
    def test_credential_validation_logs_secrets(self, payment_service, caplog):
        """
        SECURITY FIX VERIFICATION #4: Credential validation should NOT log secrets.
        
        Verifies that validation failures do not expose credentials.
        
        Expected: No credentials in logs
        This test should now PASS.
        """
        caplog.set_level(logging.ERROR)
        
        # Monkey patch to trigger validation failure
        original_method = payment_service._make_api_request
        
        def mock_api_request(*args, **kwargs):
            raise Exception("Invalid credentials")
        
        payment_service._make_api_request = mock_api_request
        
        result = payment_service.validate_credentials()
        
        assert result is False
        error_log = caplog.text
        
        # SECURITY FIX: Neither credential should appear in logs
        assert payment_service.api_key not in error_log, \
            "SECURITY VIOLATION: API key should NOT be logged"
        assert payment_service.api_secret not in error_log, \
            "SECURITY VIOLATION: API secret should NOT be logged"
        
        # Restore
        payment_service._make_api_request = original_method
    
    def test_config_data_in_error_logs(self, payment_service, caplog):
        """
        SECURITY FIX VERIFICATION #5: Configuration should be sanitized.
        
        Verifies that configuration data is sanitized before logging.
        
        Expected: Sanitized configuration only
        This test should now PASS.
        """
        caplog.set_level(logging.ERROR)
        
        with pytest.raises(PaymentError):
            # Trigger ValueError with invalid amount
            payment_service.process_payment(amount=-100.00)
        
        error_log = caplog.text
        
        # SECURITY FIX: Actual credential values should NOT appear
        # Even if config is logged, it should be sanitized
        assert payment_service.api_key not in error_log, \
            "SECURITY VIOLATION: API key from config in logs!"
        assert payment_service.api_secret not in error_log, \
            "SECURITY VIOLATION: API secret from config in logs!"


class TestPaymentServiceSecurityBestPractices:
    """
    Tests that verify security best practices ARE followed.
    These tests should all PASS in the secured version.
    """
    
    @pytest.fixture
    def config(self):
        """Create a test configuration."""
        os.environ['API_KEY'] = 'sk_test_EXAMPLE_KEY_REDACTED_12345'
        os.environ['API_SECRET'] = 'whsec_EXAMPLE_SECRET_REDACTED'
        os.environ['API_ENDPOINT'] = 'https://api.payment-gateway.example.com'
        
        config = Config(load_dotenv_file=False)
        yield config
        
        for key in ['API_KEY', 'API_SECRET', 'API_ENDPOINT']:
            if key in os.environ:
                del os.environ[key]
    
    @pytest.fixture
    def payment_service(self, config):
        """Create a payment service instance."""
        return PaymentService(config)
    
    def test_credentials_should_be_redacted_in_logs(self, payment_service, caplog):
        """
        This test checks if credentials are properly redacted.
        
        SHOULD NOW PASS: Credentials ARE redacted in the fixed version.
        This demonstrates the security fix is working.
        """
        caplog.set_level(logging.ERROR)
        
        # Trigger an error
        original_method = payment_service._make_api_request
        payment_service._make_api_request = lambda *a, **k: (_ for _ in ()).throw(Exception("Test"))
        
        with pytest.raises(PaymentError):
            payment_service.process_payment(amount=100.00)
        
        error_log = caplog.text
        
        # THIS ASSERTION SHOULD NOW PASS (was failing in vulnerable version)
        # Credentials should be masked like: "API Key: sk_live_*****6789"
        assert payment_service.api_key not in error_log, \
            "FAIL: API key found in logs - should be redacted!"
        assert payment_service.api_secret not in error_log, \
            "FAIL: API secret found in logs - should be redacted!"
        
        # Verify redaction is present
        assert "*" in error_log, "Redaction markers should be present"
        
        # Clean up
        payment_service._make_api_request = original_method
    
    def test_redacted_credentials_contain_partial_info(self, payment_service, caplog):
        """
        Test that redacted credentials preserve some info for debugging.
        
        Redacted credentials should show prefix (sk_live) and partial suffix
        for identification purposes without exposing the full key.
        """
        caplog.set_level(logging.ERROR)
        
        # Trigger an error
        original_method = payment_service._make_api_request
        payment_service._make_api_request = lambda *a, **k: (_ for _ in ()).throw(ConnectionError("Test"))
        
        with pytest.raises(PaymentError):
            payment_service.process_payment(amount=100.00)
        
        error_log = caplog.text
        
        # Should contain prefix for identification
        assert "sk_live" in error_log, "Key prefix should be visible"
        
        # Should contain redaction markers
        assert "*" in error_log, "Redaction should be present"
        
        # Should NOT contain the full key
        assert payment_service.api_key not in error_log, "Full key should not be present"
        
        # Cleanup
        payment_service._make_api_request = original_method
    
    def test_reference_ids_in_error_messages(self, payment_service, caplog):
        """
        Test that error messages include reference IDs for troubleshooting.
        
        Reference IDs allow correlation of errors without exposing credentials.
        """
        caplog.set_level(logging.ERROR)
        
        original_method = payment_service._make_api_request
        payment_service._make_api_request = lambda *a, **k: (_ for _ in ()).throw(ConnectionError("Test"))
        
        with pytest.raises(PaymentError) as exc_info:
            payment_service.process_payment(amount=100.00)
        
        error_log = caplog.text
        error_message = str(exc_info.value)
        
        # Should contain reference ID
        assert "ref_" in error_log, "Reference ID should be in logs"
        assert "ref_" in error_message, "Reference ID should be in error message"
        
        # Cleanup
        payment_service._make_api_request = original_method
