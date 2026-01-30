"""
Configuration module - SECURED VERSION.
Loads application configuration with security best practices.

Security improvements:
- Prioritizes environment variables over config files
- Removes hardcoded credential defaults
- Sanitizes configuration data in logs
- Supports .env files for local development
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv


class Config:
    """
    Application configuration manager with security enhancements.
    
    Security Design:
    - Environment variables take precedence
    - No hardcoded credentials
    - Configuration data is sanitized before logging
    - Supports .env files for development
    """
    
    def __init__(self, config_path: str = None, load_dotenv_file: bool = True):
        """
        Initialize configuration.
        
        Args:
            config_path: Path to configuration file (optional)
            load_dotenv_file: Whether to load .env file
        """
        # Load environment variables from .env file if present
        if load_dotenv_file:
            env_file = Path(__file__).parent.parent / ".env"
            if env_file.exists():
                load_dotenv(env_file)
        
        self.config_path = config_path or self._get_default_config_path()
        self._config_data = {}
        self.load_config()
    
    def _get_default_config_path(self) -> str:
        """Get default configuration file path."""
        config_file = Path(__file__).parent.parent / "data" / "config.json"
        return str(config_file) if config_file.exists() else None
    
    def load_config(self):
        """
        Load configuration from file.
        
        Non-sensitive configuration only. Credentials should come from
        environment variables for security.
        """
        if not self.config_path:
            self._config_data = {}
            return
        
        try:
            with open(self.config_path, 'r') as f:
                self._config_data = json.load(f)
        except FileNotFoundError:
            # Not an error - config file is optional
            self._config_data = {}
        except json.JSONDecodeError as e:
            print(f"Warning: Invalid JSON in config file: {e}")
            self._config_data = {}
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by key.
        
        Priority order:
        1. Environment variable (uppercase key)
        2. Config file value
        3. Provided default
        
        Args:
            key: Configuration key
            default: Default value if key not found
        
        Returns:
            Configuration value
        """
        # Priority 1: Environment variable
        env_value = os.getenv(key.upper())
        if env_value is not None:
            return env_value
        
        # Priority 2: Config file
        file_value = self._config_data.get(key)
        if file_value is not None:
            return file_value
        
        # Priority 3: Provided default
        return default
    
    def get_all(self, sanitized: bool = True) -> Dict[str, Any]:
        """
        Get all configuration data.
        
        Args:
            sanitized: Whether to redact sensitive values (recommended)
        
        Returns:
            Dictionary of configuration values
        """
        if sanitized:
            # Import here to avoid circular dependency
            from src.security import CredentialRedactor
            return CredentialRedactor.sanitize_dict(self._config_data)
        else:
            return self._config_data.copy()
    
    @property
    def api_key(self) -> Optional[str]:
        """
        Get API key from environment or configuration.
        
        Returns:
            API key or None if not configured
        """
        return self.get("api_key")
    
    @property
    def api_secret(self) -> Optional[str]:
        """
        Get API secret from environment or configuration.
        
        Returns:
            API secret or None if not configured
        """
        return self.get("api_secret")
    
    @property
    def api_endpoint(self) -> str:
        """
        Get API endpoint from configuration.
        
        Returns:
            API endpoint URL
        """
        return self.get("api_endpoint", "https://api.example.com")
    
    def validate(self) -> tuple[bool, list[str]]:
        """
        Validate that required configuration is present.
        
        Returns:
            Tuple of (is_valid, list of missing keys)
        """
        required_keys = ["api_key", "api_secret", "api_endpoint"]
        missing = []
        
        for key in required_keys:
            if not self.get(key):
                missing.append(key)
        
        return (len(missing) == 0, missing)
