"""Configuration module (fixed).

Loads configuration from JSON and environment variables.

Security notes:
- No hardcoded credential fallbacks.
- Provides a redacted view for safe diagnostics.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

from src.security import mask_value


class Config:
    """Application configuration manager."""

    def __init__(self, config_path: str | None = None):
        self.config_path = config_path or self._get_default_config_path()
        self._config_data: Dict[str, Any] = {}
        self.load_config()

    def _get_default_config_path(self) -> str:
        return str(Path(__file__).parent.parent / "data" / "config.json")

    def load_config(self) -> None:
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                self._config_data = json.load(f)
        except FileNotFoundError:
            self._config_data = {}
        except json.JSONDecodeError:
            self._config_data = {}

    def get(self, key: str, default: Any = None) -> Any:
        env_value = os.getenv(key.upper())
        if env_value is not None and env_value != "":
            return env_value
        return self._config_data.get(key, default)

    def get_all(self) -> Dict[str, Any]:
        return self._config_data.copy()

    def get_all_redacted(self) -> Dict[str, Any]:
        redacted = self._config_data.copy()
        if "api_key" in redacted and redacted["api_key"]:
            # Keep prefix like "sk_live_" / "sk_test_" for safe diagnostics.
            redacted["api_key"] = mask_value(str(redacted["api_key"]), keep_prefix=8)
        if "api_secret" in redacted and redacted["api_secret"]:
            # Keep "whsec_" prefix.
            redacted["api_secret"] = mask_value(str(redacted["api_secret"]), keep_prefix=6)
        return redacted

    @property
    def api_key(self) -> Optional[str]:
        return self.get("api_key")

    @property
    def api_secret(self) -> Optional[str]:
        return self.get("api_secret")

    @property
    def api_endpoint(self) -> str:
        return self.get("api_endpoint", "https://api.payment-gateway.example.com")
