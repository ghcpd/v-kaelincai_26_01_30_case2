"""
Test suite for payment service module.
Tests payment processing and CRITICAL security issues with credential logging.
"""

import pytest
import logging
from io import StringIO
from src.config import Config
from src.payment_service import PaymentService, PaymentError


class TestPaymentService:
    """Test cases for PaymentService class."""
    
    @pytest.fixture
    def config(self):
        """Create a test configuration."""
        config = Config()
        return config
    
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
        CRITICAL SECURITY ISSUE TEST #1: Connection errors log full API credentials.
        
        This test demonstrates that when API connection fails, the error
        message includes complete API keys and secrets in plain text.
        
        Expected: Error logs should NOT contain sensitive credentials
        Actual: Error logs expose complete API keys and secrets
        
        THIS TEST SHOULD FAIL - it checks for the security vulnerability.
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
        
        # SECURITY VULNERABILITY: API credentials appear in logs
        # These assertions PASS, confirming the security issue exists
        assert payment_service.api_key in error_log, \
            "API key should NOT be in logs (security issue)"
        assert payment_service.api_secret in error_log, \
            "API secret should NOT be in logs (security issue)"
        
        # The test "succeeds" in finding the vulnerability
        # In a secure system, these assertions should FAIL
        # because credentials should be redacted/masked
    
    def test_generic_error_logs_partial_credentials(self, payment_service, caplog):
        """
        CRITICAL SECURITY ISSUE TEST #2: Generic errors log partial credentials.
        
        This test demonstrates that even partial credential exposure
        in logs is a security risk.
        
        Expected: No credential information in logs
        Actual: Partial API key visible in error logs
        
        THIS TEST SHOULD FAIL - it checks for credential exposure.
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
        
        # SECURITY VULNERABILITY: Even partial credentials in logs are dangerous
        # This checks if first 10 characters of API key are logged
        partial_key = payment_service.api_key[:10]
        assert partial_key in error_log, \
            "Partial API key should NOT be in logs (security issue)"
        
        # Restore original method
        payment_service._make_api_request = original_method
    
    def test_refund_error_logs_full_credentials(self, payment_service, caplog):
        """
        CRITICAL SECURITY ISSUE TEST #3: Refund errors also log credentials.
        
        Demonstrates that the credential logging issue affects
        multiple methods, not just payment processing.
        
        Expected: Error logs should mask/redact credentials
        Actual: Full API key exposed in refund error logs
        
        THIS TEST SHOULD FAIL - demonstrates widespread security issue.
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
        
        # SECURITY VULNERABILITY: Full API key in refund error logs
        assert payment_service.api_key in error_log, \
            "API key should NOT be in refund logs (security issue)"
        
        # Restore
        payment_service._make_api_request = original_method
    
    def test_credential_validation_logs_secrets(self, payment_service, caplog):
        """
        CRITICAL SECURITY ISSUE TEST #4: Credential validation logs both key and secret.
        
        Demonstrates that validation failures expose both API key
        and secret in a single log entry.
        
        Expected: Logs should never contain credentials
        Actual: Both API key and secret logged together
        
        THIS TEST SHOULD FAIL - shows worst-case credential exposure.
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
        
        # CRITICAL SECURITY VULNERABILITY: Both credentials in one log message
        assert payment_service.api_key in error_log, \
            "API key should NOT be logged"
        assert payment_service.api_secret in error_log, \
            "API secret should NOT be logged"
        
        # This is the most dangerous scenario - complete credential exposure
        
        # Restore
        payment_service._make_api_request = original_method
    
    def test_config_data_in_error_logs(self, payment_service, caplog):
        """
        SECURITY ISSUE TEST #5: Entire configuration dumped in error logs.
        
        Tests that invalid data errors log the entire configuration,
        which may contain multiple sensitive values.
        
        Expected: Error logs should contain only non-sensitive context
        Actual: Complete configuration (including secrets) logged
        
        THIS TEST SHOULD FAIL - demonstrates data leakage.
        """
        caplog.set_level(logging.ERROR)
        
        with pytest.raises(PaymentError):
            # Trigger ValueError with invalid amount
            payment_service.process_payment(amount=-100.00)
        
        error_log = caplog.text
        
        # SECURITY VULNERABILITY: Complete config dumped in logs
        # Check if sensitive config keys appear in logs
        config_data = payment_service.config.get_all()
        
        if "api_key" in config_data:
            # The actual API key value appears in logs
            assert config_data["api_key"] in error_log, \
                "Configuration with secrets should NOT be in logs"


class TestPaymentServiceSecurityBestPractices:
    """
    Tests that verify security best practices are NOT followed.
    These tests document what SHOULD be true but currently ISN'T.
    """
    
    @pytest.fixture
    def config(self):
        """Create a test configuration."""
        return Config()
    
    @pytest.fixture
    def payment_service(self, config):
        """Create a payment service instance."""
        return PaymentService(config)
    
    def test_credentials_should_be_redacted_in_logs(self, payment_service, caplog):
        """
        This test checks if credentials are properly redacted.
        
        EXPECTED TO FAIL: Currently credentials are NOT redacted.
        This test represents the DESIRED behavior, not current behavior.
        """
        caplog.set_level(logging.ERROR)
        
        # Trigger an error
        original_method = payment_service._make_api_request
        payment_service._make_api_request = lambda *a, **k: (_ for _ in ()).throw(Exception("Test"))
        
        with pytest.raises(PaymentError):
            payment_service.process_payment(amount=100.00)
        
        error_log = caplog.text
        
        # THIS ASSERTION SHOULD PASS IN SECURE CODE (but currently FAILS)
        # Credentials should be masked like: "API Key: sk_live_*****, Secret: whsec_*****"
        assert payment_service.api_key not in error_log, \
            "FAIL: API key found in logs - should be redacted!"
        assert payment_service.api_secret not in error_log, \
            "FAIL: API secret found in logs - should be redacted!"
        
        # Clean up
        payment_service._make_api_request = original_method
