"""
Secure configuration management.

- Loads from environment variables (preferred)
- Optionally loads from a JSON config file (non-sensitive fields recommended)
- Supports .env files for local development (never commit real secrets)
- Avoids hardcoded credential fallbacks
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

try:
    from dotenv import load_dotenv  # type: ignore
except ImportError:  # pragma: no cover - dependency is in requirements
    load_dotenv = None

from src.security import redact_dict


class Config:
    """Application configuration manager."""

    def __init__(self, config_path: Optional[str] = None, load_env_file: bool = True):
        self.config_path = config_path or self._default_config_path()
        self._config_data: Dict[str, Any] = {}
        if load_env_file and load_dotenv:
            # Load .env if present (local dev convenience)
            load_dotenv()
        self.load_config()

    @staticmethod
    def _default_config_path() -> str:
        return str(Path(__file__).parent.parent / "data" / "config.json")

    def load_config(self) -> None:
        """Load configuration from JSON file if it exists (non-fatal)."""
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                self._config_data = json.load(f)
        except FileNotFoundError:
            # Non-fatal: rely on environment variables
            self._config_data = {}
        except json.JSONDecodeError:
            # Invalid config shouldn't crash the app; keep empty
            self._config_data = {}

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value, preferring environment variables."""
        env_key = key.upper()
        if env_key in os.environ:
            return os.environ[env_key]
        return self._config_data.get(key, default)

    def require(self, key: str) -> Any:
        """Get a required configuration value or raise a KeyError."""
        value = self.get(key)
        if value is None or value == "":
            raise KeyError(f"Missing required config key: {key}")
        return value

    def get_all(self) -> Dict[str, Any]:
        """Return raw config data (use cautiously, avoid logging)."""
        return dict(self._config_data)

    def get_all_sanitized(self) -> Dict[str, Any]:
        """Return a redacted copy safe for logging/display."""
        return redact_dict(self._config_data)

    @property
    def api_key(self) -> Optional[str]:
        return self.get("api_key")

    @property
    def api_secret(self) -> Optional[str]:
        return self.get("api_secret")

    @property
    def api_endpoint(self) -> str:
        return self.get("api_endpoint", "https://api.example.com")

    @property
    def timeout(self) -> int:
        return int(self.get("timeout", 30))

    @property
    def retry_attempts(self) -> int:
        return int(self.get("retry_attempts", 3))
