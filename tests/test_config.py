"""
Test suite for configuration module.
Tests basic configuration loading and security issues.
"""

import pytest
import json
import tempfile
from pathlib import Path
from src.config import Config


class TestConfig:
    """Test cases for Config class."""
    
    def test_load_config_from_file(self):
        """Test loading configuration from JSON file."""
        # Create temporary config file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            config_data = {
                "app_name": "TestApp",
                "api_key": "test_key_123",
                "api_endpoint": "https://test.example.com"
            }
            json.dump(config_data, f)
            temp_config = f.name
        
        try:
            config = Config(temp_config)
            assert config.get("app_name") == "TestApp"
            assert config.get("api_key") == "test_key_123"
            assert config.api_endpoint == "https://test.example.com"
        finally:
            Path(temp_config).unlink()
    
    def test_config_with_missing_file(self):
        """Test configuration behavior with missing file."""
        config = Config("/nonexistent/path/config.json")
        # Should fall back to default values
        assert config.get("nonexistent_key") is None
    
    def test_hardcoded_credentials_fallback(self):
        """
        Test that hardcoded credentials are used as fallback.
        
        SECURITY ISSUE TEST: This test verifies that hardcoded
        credentials exist in the codebase, which is a security risk.
        """
        config = Config("/nonexistent/path/config.json")
        
        # This should return hardcoded default values
        api_key = config.get("api_key")
        api_secret = config.get("api_secret")
        
        # These assertions will PASS, demonstrating the security issue
        assert api_key == "sk_test_EXAMPLE_DEFAULT_KEY_999"
        assert api_secret == "whsec_EXAMPLE_DEFAULT_REDACTED"
        
        # SECURITY PROBLEM: Hardcoded credentials should not exist
        # Expected behavior: Should return None or raise error
        # Actual behavior: Returns hardcoded sensitive credentials
    
    def test_plaintext_config_contains_secrets(self):
        """
        Test that configuration file contains plaintext secrets.
        
        SECURITY ISSUE TEST: Verifies that secrets are stored in
        plaintext, which is a security vulnerability.
        """
        config_path = Path(__file__).parent.parent / "data" / "config.json"
        
        if config_path.exists():
            with open(config_path, 'r') as f:
                content = f.read()
            
            # SECURITY PROBLEM: Secrets are in plaintext
            assert "sk_live_" in content or "api_key" in content
            assert "secret" in content.lower()
            
            # Expected: Secrets should be encrypted or not present in files
            # Actual: Secrets are stored in plaintext JSON
