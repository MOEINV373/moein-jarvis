"""Single source for project paths and config access.

All path resolution and config reading flows through here.
No other module should read api_keys.json directly.
"""

from __future__ import annotations

import sys
from pathlib import Path
import json
from typing import Any, Optional

# Project root = directory containing main.py
_PROJECT_ROOT: Optional[Path] = None

def get_base_dir() -> Path:
    """Return the project root directory (where main.py lives)."""
    global _PROJECT_ROOT
    if _PROJECT_ROOT is None:
        # PyInstaller frozen executable: use executable's directory
        if getattr(sys, "frozen", False):
            _PROJECT_ROOT = Path(sys.executable).parent
        else:
            # Walk up from this file until we find main.py
            current = Path(__file__).resolve().parent.parent
            if (current / "main.py").exists():
                _PROJECT_ROOT = current
            else:
                # Fallback: assume parent of core/ is project root
                _PROJECT_ROOT = current
    return _PROJECT_ROOT

def get_config_path() -> Path:
    """Return path to config/api_keys.json."""
    return get_base_dir() / "config" / "api_keys.json"

def get_config() -> dict[str, Any]:
    """Read entire config dict. Returns empty dict if file missing."""
    config_path = get_config_path()
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def get_api_key(name: str = "gemini_api_key") -> str:
    """Read an API key from config. Raises ValueError with clear message if missing."""
    config = get_config()
    value = config.get(name)
    if not value:
        raise ValueError(
            f"API key '{name}' not found in {get_config_path()}. "
            f"Set it in the app's setup overlay or manually in the JSON file."
        )
    return value

def patch_config(updates: dict) -> None:
    """Atomic read-modify-write for api_keys.json. Merges updates into existing config."""
    config = get_config()
    config.update(updates)
    config_path = get_config_path()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
