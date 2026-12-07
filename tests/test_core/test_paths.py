import pytest
from pathlib import Path
from unittest.mock import patch, mock_open
import json

from core.paths import get_base_dir, get_config_path, get_api_key, get_config, patch_config

def test_get_base_dir_returns_path():
    result = get_base_dir()
    assert isinstance(result, Path)
    assert result.exists()

def test_get_config_path_points_to_api_keys_json():
    result = get_config_path()
    assert result.name == "api_keys.json"
    assert result.parent.name == "config"

def test_get_api_key_returns_string():
    with patch("builtins.open", mock_open(read_data=json.dumps({"gemini_api_key": "test-key-123"}))):
        result = get_api_key()
        assert result == "test-key-123"

def test_get_api_key_raises_on_missing():
    with patch("builtins.open", mock_open(read_data=json.dumps({}))):
        with pytest.raises(ValueError, match="API key.*gemini_api_key.*not found"):
            get_api_key()

def test_get_config_returns_dict():
    test_data = {"gemini_api_key": "test", "voice_name": "Puck"}
    with patch("builtins.open", mock_open(read_data=json.dumps(test_data))):
        result = get_config()
        assert result == test_data

def test_get_config_returns_empty_dict_on_missing():
    with patch("builtins.open", side_effect=FileNotFoundError):
        result = get_config()
        assert result == {}

def test_patch_config_merges_updates():
    original = {"gemini_api_key": "old", "voice_name": "Kore"}
    updated = {"voice_name": "Puck"}
    with patch("builtins.open", mock_open(read_data=json.dumps(original))):
        patch_config(updated)
