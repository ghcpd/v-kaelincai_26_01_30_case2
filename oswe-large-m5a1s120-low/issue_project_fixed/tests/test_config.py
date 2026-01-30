"""
Tests for secure configuration module.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

import pytest

from src.config import Config
from src.redaction import mask_secret


class TestConfig:
    def test_load_config_from_file(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            config_data = {
                "app_name": "TestApp",
                "api_key": "test_key_123",
                "api_secret": "test_secret_456",
                "api_endpoint": "https://test.example.com",
            }
            json.dump(config_data, f)
            temp_config = f.name
        try:
            config = Config(temp_config, load_env=False)
            assert config.get("app_name") == "TestApp"
            assert config.api_key == "test_key_123"
            assert config.api_secret == "test_secret_456"
            assert config.api_endpoint == "https://test.example.com"

            # Redacted snapshot masks sensitive fields
            snap = config.get_all(redact=True)
            assert snap["api_key"] == mask_secret("test_key_123")
            assert snap["api_secret"] == mask_secret("test_secret_456")

            # Raw snapshot (use carefully) still matches original
            raw_snap = config.get_all(redact=False)
            assert raw_snap["api_key"] == "test_key_123"
        finally:
            Path(temp_config).unlink(missing_ok=True)

    def test_config_with_missing_file(self):
        config = Config("/nonexistent/path/config.json", load_env=False)
        assert config.get("nonexistent_key") is None
        assert config.api_key is None
        assert config.api_secret is None

    def test_no_hardcoded_credentials_fallback(self):
        config = Config("/nonexistent/path/config.json", load_env=False)
        assert config.get("api_key") is None
        assert config.get("api_secret") is None

    def test_env_overrides_file(self, monkeypatch):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"api_key": "file_key", "api_secret": "file_secret"}, f)
            temp_config = f.name
        try:
            monkeypatch.setenv("API_KEY", "env_key")
            monkeypatch.setenv("API_SECRET", "env_secret")
            config = Config(temp_config, load_env=False)
            assert config.api_key == "env_key"
            assert config.api_secret == "env_secret"
            snap = config.get_all(redact=True)
            assert snap["api_key"] == mask_secret("env_key")
            assert snap["api_secret"] == mask_secret("env_secret")
        finally:
            Path(temp_config).unlink(missing_ok=True)
            monkeypatch.delenv("API_KEY", raising=False)
            monkeypatch.delenv("API_SECRET", raising=False)

    def test_plaintext_config_placeholder_is_safe(self):
        config_path = Path(__file__).parent.parent / "data" / "config.json"
        if not config_path.exists():
            pytest.skip("sample config file not present")
        with open(config_path, "r", encoding="utf-8") as f:
            content = f.read()
        # Ensure sample file uses placeholders, not production-like secrets
        assert "HardcodedSecret" not in content
        assert "sk_test_EXAMPLE_KEY_REDACTED_12345" not in content
        # Allowed to contain obvious placeholder prefixes for docs
        assert "sk_live" in content or "api_key" in content
