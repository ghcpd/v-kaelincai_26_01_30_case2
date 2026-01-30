"""Tests for fixed configuration module."""

import json
import tempfile
from pathlib import Path

from src.config import Config


class TestConfig:
    def test_load_config_from_file(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            config_data = {
                "app_name": "TestApp",
                "api_key": "sk_test_UnitTestKey123456",
                "api_endpoint": "https://test.example.com",
            }
            json.dump(config_data, f)
            temp_config = f.name

        try:
            config = Config(temp_config)
            assert config.get("app_name") == "TestApp"
            assert config.get("api_key") == "sk_test_UnitTestKey123456"
            assert config.api_endpoint == "https://test.example.com"
        finally:
            Path(temp_config).unlink()

    def test_config_with_missing_file_has_no_hardcoded_secrets(self):
        config = Config("/nonexistent/path/config.json")
        assert config.get("api_key") is None
        assert config.get("api_secret") is None

    def test_get_all_redacted_masks_secrets(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            config_data = {
                "api_key": "sk_test_EXAMPLE_KEY_REDACTED_12345",
                "api_secret": "whsec_EXAMPLE_SECRET_REDACTED",
            }
            json.dump(config_data, f)
            temp_config = f.name

        try:
            config = Config(temp_config)
            redacted = config.get_all_redacted()
            assert "sk_live_" in redacted["api_key"]
            assert "*" in redacted["api_key"]
            assert redacted["api_secret"] != config_data["api_secret"]
        finally:
            Path(temp_config).unlink()
