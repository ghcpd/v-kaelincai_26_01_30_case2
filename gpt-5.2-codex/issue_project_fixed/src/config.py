"""Configuration loader with safe defaults and redaction helpers."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict

DEFAULT_ENDPOINT = "https://api.payment-gateway.example.com"
DEFAULT_TIMEOUT = 10


@dataclass(frozen=True)
class Config:
    api_endpoint: str
    api_key: str
    api_secret: str
    timeout_seconds: int = DEFAULT_TIMEOUT

    def as_safe_dict(self) -> Dict[str, Any]:
        return {
            "api_endpoint": self.api_endpoint,
            "api_key": _mask_secret(self.api_key),
            "api_secret": _mask_secret(self.api_secret),
            "timeout_seconds": self.timeout_seconds,
        }

    def __repr__(self) -> str:
        safe = self.as_safe_dict()
        return (
            "Config(" 
            f"api_endpoint={safe['api_endpoint']!r}, "
            f"api_key={safe['api_key']!r}, "
            f"api_secret={safe['api_secret']!r}, "
            f"timeout_seconds={safe['timeout_seconds']!r})"
        )


def load_config(config_path: str | None = None) -> Config:
    file_data: Dict[str, Any] = {}
    if config_path:
        path = Path(config_path)
        if path.exists():
            file_data = json.loads(path.read_text(encoding="utf-8"))

    api_endpoint = os.getenv("PAYMENT_API_ENDPOINT") or file_data.get("api_endpoint") or DEFAULT_ENDPOINT
    api_key = os.getenv("PAYMENT_API_KEY") or file_data.get("api_key") or ""
    api_secret = os.getenv("PAYMENT_API_SECRET") or file_data.get("api_secret") or ""
    timeout_seconds = int(os.getenv("PAYMENT_TIMEOUT", file_data.get("timeout_seconds", DEFAULT_TIMEOUT)))

    return Config(
        api_endpoint=api_endpoint,
        api_key=api_key,
        api_secret=api_secret,
        timeout_seconds=timeout_seconds,
    )


def _mask_secret(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 6:
        return "*" * len(value)
    return f"{value[:3]}{'*' * (len(value) - 6)}{value[-3:]}"
