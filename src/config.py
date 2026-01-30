"""
Configuration module.
Loads application configuration from various sources.

SECURITY ISSUE: This module contains hardcoded credentials and loads
sensitive configuration from plaintext JSON files.
"""

import json
import os
from pathlib import Path
from typing import Dict, Any


class Config:
    """Application configuration manager."""
    
    # SECURITY ISSUE #1: Hardcoded fallback credentials
    DEFAULT_API_KEY = "sk_test_EXAMPLE_DEFAULT_KEY_999"
    DEFAULT_API_SECRET = "whsec_EXAMPLE_DEFAULT_REDACTED"
    
    def __init__(self, config_path: str = None):
        """
        Initialize configuration.
        
        Args:
            config_path: Path to configuration file
        """
        self.config_path = config_path or self._get_default_config_path()
        self._config_data = {}
        self.load_config()
    
    def _get_default_config_path(self) -> str:
        """Get default configuration file path."""
        return str(Path(__file__).parent.parent / "data" / "config.json")
    
    def load_config(self):
        """
        Load configuration from file.
        
        SECURITY ISSUE #2: Loads sensitive data from plaintext JSON file
        without any encryption or secure storage mechanism.
        """
        try:
            with open(self.config_path, 'r') as f:
                self._config_data = json.load(f)
        except FileNotFoundError:
            print(f"Warning: Config file not found at {self.config_path}")
            self._config_data = {}
        except json.JSONDecodeError as e:
            print(f"Error: Invalid JSON in config file: {e}")
            self._config_data = {}
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by key.
        
        Args:
            key: Configuration key
            default: Default value if key not found
        
        Returns:
            Configuration value
        """
        # Try environment variable first (better practice)
        env_value = os.getenv(key.upper())
        if env_value:
            return env_value
        
        # Fall back to config file
        value = self._config_data.get(key, default)
        
        # SECURITY ISSUE #3: Use hardcoded credentials as final fallback
        if value is None:
            if key == "api_key":
                return self.DEFAULT_API_KEY
            elif key == "api_secret":
                return self.DEFAULT_API_SECRET
        
        return value
    
    def get_all(self) -> Dict[str, Any]:
        """
        Get all configuration data.
        
        Returns:
            Dictionary of all configuration values
        """
        return self._config_data.copy()
    
    @property
    def api_key(self) -> str:
        """Get API key from configuration."""
        return self.get("api_key")
    
    @property
    def api_secret(self) -> str:
        """Get API secret from configuration."""
        return self.get("api_secret")
    
    @property
    def api_endpoint(self) -> str:
        """Get API endpoint from configuration."""
        return self.get("api_endpoint", "https://api.example.com")
