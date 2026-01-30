"""
Secure configuration module.
Loads application configuration from environment variables and optional JSON file,
with safeguards to avoid leaking secrets.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv

from .redaction import sanitize_dict


class Config:
    """
    Application configuration manager (hardened).

    Precedence for keys:
    1) Environment variables (upper-case keys)
    2) JSON config file (if present)
    3) Default value provided by caller

    No hardcoded credentials are embedded in code.
    """

    def __init__(self, config_path: Optional[str] = None, load_env: bool = True):
        """
        Initialize configuration.

        Args:
            config_path: Optional path to configuration JSON file
            load_env: Whether to load environment variables from a .env file
        """
        if load_env:
            # Load .env if present (does nothing if file missing)
            load_dotenv()

        self.config_path = config_path or self._get_default_config_path()
        self._config_data: Dict[str, Any] = {}
        self.load_config()

    def _get_default_config_path(self) -> str:
        return str(Path(__file__).parent.parent / "data" / "config.json")

    def load_config(self) -> None:
        """
        Load configuration from file if it exists.
        Secrets should not be stored here in plaintext in production; this file is optional
        and primarily for local development examples.
        """
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                self._config_data = json.load(f)
        except FileNotFoundError:
            # Missing config is acceptable; rely on env vars or defaults
            self._config_data = {}
        except json.JSONDecodeError as e:
            # Do not leak file contents; provide minimal context
            raise ValueError(f"Invalid JSON in config file: {e}") from e

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by key with env-first precedence.
        """
        env_key = key.upper()
        if env_key in os.environ:
            return os.environ[env_key]
        return self._config_data.get(key, default)

    def get_all(self, redact: bool = True) -> Dict[str, Any]:
        """
        Return a snapshot of all configuration values (redacted by default).
        """
        snapshot = self._config_data.copy()
        # Include environment-derived values for keys that exist in the file
        for k in list(snapshot.keys()):
            env_key = k.upper()
            if env_key in os.environ:
                snapshot[k] = os.environ[env_key]
        return sanitize_dict(snapshot, known_secrets=self.sensitive_values) if redact else snapshot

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

    @property
    def sensitive_values(self) -> Dict[str, str]:
        """
        Collect known sensitive values to aid redaction filters.
        Returns a dict for clarity but can be used as an iterable of values.
        """
        vals: Dict[str, str] = {}
        if self.api_key:
            vals["api_key"] = self.api_key
        if self.api_secret:
            vals["api_secret"] = self.api_secret
        return vals


__all__ = ["Config"]
