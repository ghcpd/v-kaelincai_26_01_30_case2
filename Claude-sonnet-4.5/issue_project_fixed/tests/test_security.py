"""
Security-specific test suite.
Tests the security utilities and credential redaction.
"""

import pytest
from src.security import CredentialRedactor, mask_credential


class TestCredentialRedactor:
    """Test cases for CredentialRedactor utility."""
    
    def test_redact_api_key(self):
        """Test API key redaction."""
        api_key = "sk_test_EXAMPLE_KEY_REDACTED_12345"
        redacted = CredentialRedactor.redact_credential(api_key)
        
        # Should show prefix and suffix
        assert redacted.startswith("sk_live")
        assert redacted.endswith("6789")
        
        # Should contain asterisks
        assert "*" in redacted
        
        # Should NOT contain middle portion
        assert "HardcodedSecretKey" not in redacted
    
    def test_redact_webhook_secret(self):
        """Test webhook secret redaction."""
        secret = "whsec_EXAMPLE_SECRET_REDACTED"
        redacted = CredentialRedactor.redact_credential(secret)
        
        assert redacted.startswith("whsec_")
        assert "*" in redacted
        assert "HardcodedWebhookSecret" not in redacted
    
    def test_redact_text_with_credentials(self):
        """Test redacting credentials from text."""
        text = "Error: API call failed using key sk_live_51SecretKey789 and secret whsec_SecretValue123"
        redacted = CredentialRedactor.redact_text(text)
        
        # Original credentials should be gone
        assert "sk_live_51SecretKey789" not in redacted
        assert "whsec_SecretValue123" not in redacted
        
        # Should contain redaction markers
        assert "*" in redacted
    
    def test_sanitize_dict_with_sensitive_keys(self):
        """Test dictionary sanitization."""
        data = {
            "api_key": "sk_live_secret123",
            "api_secret": "whsec_secret456",
            "app_name": "PaymentAPI",
            "timeout": 30
        }
        
        sanitized = CredentialRedactor.sanitize_dict(data)
        
        # Sensitive values should be redacted
        assert "sk_live_secret123" not in str(sanitized)
        assert "whsec_secret456" not in str(sanitized)
        
        # Non-sensitive values should remain
        assert sanitized["app_name"] == "PaymentAPI"
        assert sanitized["timeout"] == 30
        
        # Keys should still exist
        assert "api_key" in sanitized
        assert "api_secret" in sanitized
    
    def test_sanitize_nested_dict(self):
        """Test sanitization of nested dictionaries."""
        data = {
            "app": {
                "name": "PaymentAPI",
                "credentials": {
                    "api_key": "secret_key_123"
                }
            }
        }
        
        sanitized = CredentialRedactor.sanitize_dict(data)
        
        # Nested secret should be redacted
        assert "secret_key_123" not in str(sanitized)
        
        # Structure should be preserved
        assert "app" in sanitized
        assert "credentials" in sanitized["app"]
    
    def test_mask_credential_function(self):
        """Test simple mask_credential function."""
        cred = "sk_live_123456789"
        masked = mask_credential(cred, visible_chars=4)
        
        assert masked.endswith("6789")
        assert "*" in masked
        assert len(masked) == len(cred)
    
    def test_empty_credential_handling(self):
        """Test handling of empty or None credentials."""
        assert CredentialRedactor.redact_credential("") == "*****"
        assert CredentialRedactor.redact_credential(None) == "*****"
        assert mask_credential("") == "*****"
        assert mask_credential(None) == "*****"
    
    def test_short_credential_handling(self):
        """Test handling of very short credentials."""
        short_cred = "abc"
        redacted = CredentialRedactor.redact_credential(short_cred)
        
        # Should return masked version for short strings
        assert redacted == "*****"
