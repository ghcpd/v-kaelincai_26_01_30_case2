"""
Tests for secure configuration management.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

import pytest

from src.config import Config
from src.security import redact_dict


class TestConfig:
    def test_load_config_from_file(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            config_data = {"app_name": "TestApp", "api_key": "test_key_123", "api_endpoint": "https://test.example.com"}
            json.dump(config_data, f)
            temp_config = f.name
        try:
            config = Config(temp_config, load_env_file=False)
            assert config.get("app_name") == "TestApp"
            assert config.get("api_key") == "test_key_123"
            assert config.api_endpoint == "https://test.example.com"
        finally:
            Path(temp_config).unlink(missing_ok=True)

    def test_config_with_missing_file(self):
        config = Config("/nonexistent/path/config.json", load_env_file=False)
        assert config.get("nonexistent_key") is None

    def test_missing_credentials_do_not_fall_back_to_hardcoded(self):
        config = Config("/nonexistent/path/config.json", load_env_file=False)
        assert config.get("api_key") is None
        assert config.get("api_secret") is None

    def test_env_overrides_file(self, monkeypatch):
        monkeypatch.setenv("API_KEY", "env_key")
        monkeypatch.setenv("API_SECRET", "env_secret")
        config = Config(load_env_file=False)
        assert config.api_key == "env_key"
        assert config.api_secret == "env_secret"

    def test_plaintext_config_should_be_sanitized_when_logging(self):
        config_path = Path(__file__).parent.parent / "data" / "config.json"
        if config_path.exists():
            with open(config_path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            sanitized = redact_dict(raw)
            if "api_key" in raw:
                assert raw["api_key"] != sanitized["api_key"]
            if "api_secret" in raw:
                assert raw["api_secret"] != sanitized["api_secret"]

    def test_require_raises_on_missing(self, monkeypatch):
        monkeypatch.delenv("API_KEY", raising=False)
        config = Config(load_env_file=False)
        with pytest.raises(KeyError):
            _ = config.require("nonexistent_key")
