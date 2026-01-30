"""
Tests for Config with secure defaults.
"""

import pytest
import json
import tempfile
from pathlib import Path
from src.config import Config


class TestConfig:
    def test_load_config_from_file(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            config_data = {
                "app_name": "TestApp",
                "api_key": "test_key_123",
                "api_endpoint": "https://test.example.com",
            }
            json.dump(config_data, f)
            temp_config = f.name
        try:
            config = Config(temp_config)
            assert config.get("app_name") == "TestApp"
            assert config.get("api_key") == "test_key_123"
            assert config.api_endpoint == "https://test.example.com"
        finally:
            Path(temp_config).unlink()

    def test_config_with_missing_file(self):
        config = Config("/nonexistent/path/config.json")
        assert config.get("nonexistent_key") is None

    def test_hardcoded_credentials_fallback_is_none(self):
        config = Config("/nonexistent/path/config.json")
        assert config.get("api_key") is None
        assert config.get("api_secret") is None

    def test_plaintext_config_contains_placeholders_only(self):
        config_path = Path(__file__).parent.parent / "data" / "config.json"
        if config_path.exists():
            with open(config_path, 'r') as f:
                content = f.read()
            assert "CHANGE_ME" in content or "placeholder" in content.lower()
