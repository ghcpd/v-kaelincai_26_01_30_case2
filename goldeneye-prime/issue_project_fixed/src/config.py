"""
Configuration module.
Loads application configuration securely and avoids leaking secrets.
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional

try:  # optional dependency
    from dotenv import load_dotenv
    load_dotenv()  # load from .env if present
except Exception:
    pass

from .security import redact_dict


class Config:
    """Application configuration manager."""

    # Default fallback credentials are intentionally None to avoid hardcoded secrets
    DEFAULT_API_KEY: Optional[str] = None
    DEFAULT_API_SECRET: Optional[str] = None

    def __init__(self, config_path: str = None):
        self.config_path = config_path or self._get_default_config_path()
        self._config_data: Dict[str, Any] = {}
        self.load_config()

    def _get_default_config_path(self) -> str:
        return str(Path(__file__).parent.parent / "data" / "config.json")

    def load_config(self):
        try:
            with open(self.config_path, 'r') as f:
                self._config_data = json.load(f)
        except FileNotFoundError:
            self._config_data = {}
        except json.JSONDecodeError:
            self._config_data = {}

    def get(self, key: str, default: Any = None) -> Any:
        # Environment variables first
        env_value = os.getenv(key.upper())
        if env_value is not None:
            return env_value

        # Fall back to config file
        value = self._config_data.get(key, default)

        if value is None:
            if key == "api_key":
                return self.DEFAULT_API_KEY
            if key == "api_secret":
                return self.DEFAULT_API_SECRET
        return value

    def get_all(self, redact: bool = True) -> Dict[str, Any]:
        """Get all configuration data, redacted by default."""
        return redact_dict(self._config_data) if redact else self._config_data.copy()

    @property
    def api_key(self) -> Optional[str]:
        return self.get("api_key")

    @property
    def api_secret(self) -> Optional[str]:
        return self.get("api_secret")

    @property
    def api_endpoint(self) -> str:
        return self.get("api_endpoint", "https://api.payment-gateway.example.com")

    def __repr__(self) -> str:
        return f"Config({self.get_all(redact=True)})"
