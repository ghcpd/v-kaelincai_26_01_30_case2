"""
Test suite for configuration module.
"""

import pytest
import os
from pathlib import Path
from src.config import Config


class TestConfig:
    """Test cases for Config class."""
    
    def test_config_loads_from_env_variables(self):
        """Test that environment variables take precedence."""
        # Set environment variable
        os.environ['API_KEY'] = 'env_test_key_123'
        
        config = Config(load_dotenv_file=False)
        
        assert config.api_key == 'env_test_key_123'
        
        # Cleanup
        del os.environ['API_KEY']
    
    def test_config_validation_missing_credentials(self):
        """Test configuration validation detects missing credentials."""
        # Clear any existing environment variables
        env_backup = {}
        for key in ['API_KEY', 'API_SECRET', 'API_ENDPOINT']:
            if key in os.environ:
                env_backup[key] = os.environ[key]
                del os.environ[key]
        
        # Create config without credentials
        config = Config(config_path=None, load_dotenv_file=False)
        
        is_valid, missing = config.validate()
        
        assert is_valid is False
        assert 'api_key' in missing
        assert 'api_secret' in missing
        
        # Restore environment variables
        for key, value in env_backup.items():
            os.environ[key] = value
    
    def test_config_validation_with_credentials(self):
        """Test configuration validation with all required fields."""
        os.environ['API_KEY'] = 'test_key'
        os.environ['API_SECRET'] = 'test_secret'
        os.environ['API_ENDPOINT'] = 'https://test.example.com'
        
        config = Config(load_dotenv_file=False)
        is_valid, missing = config.validate()
        
        assert is_valid is True
        assert len(missing) == 0
        
        # Cleanup
        del os.environ['API_KEY']
        del os.environ['API_SECRET']
        del os.environ['API_ENDPOINT']
    
    def test_get_all_sanitizes_by_default(self):
        """Test that get_all() sanitizes sensitive data by default."""
        os.environ['API_KEY'] = 'sk_live_very_secret_key_12345'
        
        config = Config(load_dotenv_file=False)
        all_config = config.get_all(sanitized=True)
        
        # The actual key should NOT appear in sanitized output
        all_config_str = str(all_config)
        assert 'sk_live_very_secret_key_12345' not in all_config_str
        
        # Cleanup
        del os.environ['API_KEY']
