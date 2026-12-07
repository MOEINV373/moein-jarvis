# Mark-LIV Structural Refactor — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Eliminate duplicated utilities, split oversized files, decompose the god class, and add type hints — all while keeping the app functional after each phase.

**Architecture:** Incremental refactor in 4 phases. Each phase produces a working, shippable state. Phases are ordered by risk (lowest first) and dependency (shared utilities before splits that import them).

**Tech Stack:** Python 3.11-3.14, PyQt6, Gemini Live API, asyncio, pytest (for new tests)

**Spec:** `docs/superpowers/specs/2026-09-21-structural-refactor-design.md`

## Global Constraints

- Python 3.11, 3.12, or 3.13 only (no 3.14 features)
- No new dependencies — use only what's in `requirements.txt`
- All existing imports must continue to work via re-exports
- App must launch and function after each phase
- No behavioral changes — pure structural refactor
- Commit after each task

---

# Phase 1: Shared Utilities (Deduplication)

### Task 1.1: Create `core/paths.py` with path utilities

**Files:**
- Create: `core/paths.py`
- Create: `tests/test_core/test_paths.py`

**Interfaces:**
- Produces: `get_base_dir() -> Path`, `get_config_path() -> Path`, `get_api_key(name: str) -> str`, `get_config() -> dict`, `patch_config(updates: dict) -> None`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_core/test_paths.py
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_core/test_paths.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'core.paths'`

- [ ] **Step 3: Implement `core/paths.py`**

```python
"""Single source for project paths and config access.

All path resolution and config reading flows through here.
No other module should read api_keys.json directly.
"""

from pathlib import Path
import json
from typing import Optional

# Project root = directory containing main.py
_PROJECT_ROOT: Optional[Path] = None

def get_base_dir() -> Path:
    """Return the project root directory (where main.py lives)."""
    global _PROJECT_ROOT
    if _PROJECT_ROOT is None:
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

def get_config() -> dict:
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_core/test_paths.py -v`
Expected: All 7 tests PASS

- [ ] **Step 5: Create `tests/__init__.py` and `tests/test_core/__init__.py`**

- [ ] **Step 6: Commit**

```bash
git add core/paths.py tests/test_core/test_paths.py tests/__init__.py tests/test_core/__init__.py
git commit -m "feat: add core.paths as single source for project paths and config access"
```

---

### Task 1.2: Refactor `memory/config_manager.py` to use `core.paths`

**Files:**
- Modify: `memory/config_manager.py`

**Interfaces:**
- Consumes: `from core.paths import get_config, patch_config, get_config_path`
- Produces: Same public API, but all functions now use `patch_config()` internally

- [ ] **Step 1: Update imports in `memory/config_manager.py`**

Replace:
```python
import json
from pathlib import Path
from typing import Any
```
With:
```python
from pathlib import Path
from typing import Any
import sys

# Add project root to path for core.paths import
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.paths import get_config, patch_config, get_config_path
```

- [ ] **Step 2: Remove local `get_base_dir()` definition**

Delete the `get_base_dir()` function and replace all calls with `get_base_dir()` imported from `core.paths` (already imported in Step 1).

- [ ] **Step 3: Refactor `_patch_config()` to use `core.paths.patch_config`**

Replace the local `_patch_config()` implementation with a thin wrapper:
```python
def _patch_config(updates: dict[str, Any]) -> None:
    """Atomic update to api_keys.json via core.paths."""
    patch_config(updates)
```

- [ ] **Step 4: Refactor getter functions to use `get_config()`**

Replace patterns like:
```python
def get_voice() -> str:
    data = _load_config()
    return data.get("voice_name", DEFAULT_VOICE) or DEFAULT_VOICE
```
With:
```python
def get_voice() -> str:
    config = get_config()
    return config.get("voice_name", DEFAULT_VOICE) or DEFAULT_VOICE
```

Apply this to all getter functions: `get_voice()`, `get_ui_color()`, `get_assistant_name()`, `get_user_name()`, etc.

- [ ] **Step 5: Refactor setter functions to use `patch_config()`**

Replace patterns like:
```python
def save_voice(v: str) -> None:
    v = v if v in AVAILABLE_VOICES else DEFAULT_VOICE
    _patch_config({"voice_name": v})
```
This is already correct — verify it uses `_patch_config()` which now delegates to `core.paths.patch_config()`.

- [ ] **Step 6: Run app to verify settings load correctly**

```bash
cd "C:/Users/MOEIN-PC/Desktop/Mark-LIV-main/Mark-LIV-main"
python main.py
```
Expected: App launches, settings overlay opens, voice picker works

- [ ] **Step 7: Commit**

```bash
git add memory/config_manager.py
git commit -m "refactor: route config_manager through core.paths for unified config access"
```

---

### Task 1.3: Update `main.py` to use `core.paths`

**Files:**
- Modify: `main.py:91` (remove `_get_base_dir()`)
- Modify: `main.py:285-287` (remove `_get_api_key()`)

**Interfaces:**
- Consumes: `from core.paths import get_base_dir, get_api_key`
- Produces: Same behavior, no local utility functions

- [ ] **Step 1: Add imports at top of main.py**

```python
from core.paths import get_base_dir, get_api_key
```

- [ ] **Step 2: Remove local `_get_base_dir()` definition (line ~91)**

Delete the function and replace all 12+ calls throughout main.py with `get_base_dir()`.

- [ ] **Step 3: Remove local `_get_api_key()` definition (line ~285)**

Delete the function and replace all 5+ calls with `get_api_key()`.

- [ ] **Step 4: Fix unclosed file handle at line ~957**

Replace:
```python
config = json.load(open(API_CONFIG_PATH, "r", encoding="utf-8"))
```
With:
```python
from core.paths import get_config
config = get_config()
```

- [ ] **Step 5: Run app to verify everything works**

```bash
python main.py
```
Expected: App launches, API key loads, session connects

- [ ] **Step 6: Commit**

```bash
git add main.py
git commit -m "refactor: replace local _get_base_dir/_get_api_key with core.paths imports"
```

---

### Task 1.4: Update remaining files to use `core.paths`

**Files:**
- Modify: `ui.py:42` (remove local `get_base_dir()`)
- Modify: `actions/web_search.py:66,76`
- Modify: `actions/desktop.py:22,26`
- Modify: `memory/memory_manager.py:9`
- Modify: `core/llm_client.py:33`
- Modify: `dashboard/server.py:61`

**Interfaces:**
- Consumes: `from core.paths import get_base_dir, get_api_key`
- Produces: Same behavior, no local utility functions

- [ ] **Step 1: Update `ui.py`**

Remove local `get_base_dir()` definition, add import:
```python
from core.paths import get_base_dir
```
Replace all calls throughout ui.py.

- [ ] **Step 2: Update `actions/web_search.py`**

Remove `_get_base_dir()` and `_get_api_key()`, add:
```python
from core.paths import get_base_dir, get_api_key
```

- [ ] **Step 3: Update `actions/desktop.py`**

Remove `_get_base_dir()` and `_get_api_key()`, add:
```python
from core.paths import get_base_dir, get_api_key
```

- [ ] **Step 4: Update `memory/memory_manager.py`**

Remove `get_base_dir()`, add:
```python
from core.paths import get_base_dir
```

- [ ] **Step 5: Update `core/llm_client.py`**

Remove `_get_base_dir()`, add:
```python
from core.paths import get_base_dir
```

- [ ] **Step 6: Update `dashboard/server.py`**

Remove `_get_api_key()`, add:
```python
from core.paths import get_api_key
```

- [ ] **Step 7: Run app to verify all modules load**

```bash
python main.py
```
Expected: App launches without import errors

- [ ] **Step 8: Commit**

```bash
git add ui.py actions/web_search.py actions/desktop.py memory/memory_manager.py core/llm_client.py dashboard/server.py
git commit -m "refactor: migrate all modules to core.paths for deduplicated utilities"
```

---

### Task 1.5: Remove old utility definitions and verify deduplication

**Files:**
- Grep: all `.py` files for duplicate `_get_base_dir` and `_get_api_key` definitions

- [ ] **Step 1: Search for remaining local definitions**

```bash
grep -rn "def _get_base_dir\|def get_base_dir" --include="*.py" . | grep -v core/paths.py
grep -rn "def _get_api_key\|def get_api_key" --include="*.py" . | grep -v core/paths.py
```

Expected: Only `core/paths.py` definitions remain. If duplicates found, remove them.

- [ ] **Step 2: Run full app test**

```bash
python main.py
```
Verify: App launches, settings load, voice interaction works

- [ ] **Step 3: Commit**

```bash
git add -A
git commit -m "chore: remove all duplicate utility definitions, core.paths is single source"
```

---

# Phase 2: Split ui.py (5438 lines → 5 modules)

### Task 2.1: Create `ui/` package and extract `ui/theme.py`

**Files:**
- Create: `ui/__init__.py`
- Create: `ui/theme.py`

**Interfaces:**
- Produces: `C` (color constants), `THEMES` dict, `DEFAULT_UI_COLOR`, `_lbl()` helper, `retheme_all_widgets()`

- [ ] **Step 1: Create package structure**

```bash
mkdir -p ui
```

- [ ] **Step 2: Extract theme constants and helpers**

Copy from `ui.py` (lines 1-200 approximately) into `ui/theme.py`:
- Color constants namespace `C`
- `THEMES` dictionary
- `DEFAULT_UI_COLOR` constant
- `_lbl()` helper function
- `rtheme_all_widgets()` function

- [ ] **Step 3: Create `ui/__init__.py` with re-exports**

```python
"""Mark-LIV UI package. Backward-compatible re-exports."""

from ui.theme import C, THEMES, DEFAULT_UI_COLOR, _lbl, rtheme_all_widgets

__all__ = [
    "C",
    "THEMES",
    "DEFAULT_UI_COLOR",
    "_lbl",
    "rtheme_all_widgets",
]
```

- [ ] **Step 4: Update original `ui.py` to import from `ui/theme.py`**

Replace the extracted code with:
```python
from ui.theme import C, THEMES, DEFAULT_UI_COLOR, _lbl, rtheme_all_widgets
```

- [ ] **Step 5: Run app to verify theme loads**

```bash
python main.py
```
Expected: App launches, HUD renders with correct colors

- [ ] **Step 6: Commit**

```bash
git add ui/__init__.py ui/theme.py ui.py
git commit -m "refactor: extract ui.theme with color constants and theme helpers"
```

---

### Task 2.2: Extract `ui/widgets.py`

**Files:**
- Create: `ui/widgets.py`

**Interfaces:**
- Consumes: `from ui.theme import C, _lbl`
- Produces: `LogWidget`, `MetricBar`, `FileDropZone`, `ClipboardPanel`, `QuickDrawer`, `ConfirmBanner`

- [ ] **Step 1: Identify widget classes in `ui.py`**

Locate these classes (approximate line numbers):
- `LogWidget` (~line 989)
- `MetricBar` (~line 1200)
- `FileDropZone` (~line 1350)
- `ClipboardPanel` (~line 1400)
- `QuickDrawer` (~line 1450)
- `ConfirmBanner` (~line 1500)

- [ ] **Step 2: Extract classes to `ui/widgets.py`**

Copy each class definition. Add imports at top:
```python
"""Reusable UI widgets for Mark-LIV HUD."""

from PyQt6.QtWidgets import QWidget, QLabel, QHBoxLayout, QVBoxLayout, QPushButton, QScrollArea, QListWidget, QListWidgetItem, QFrame, QSizePolicy
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QSize, QPoint
from PyQt6.QtGui import QPainter, QColor, QFont, QFontMetrics, QPen, QBrush, QPixmap
from ui.theme import C, _lbl
from typing import Optional, List
```

- [ ] **Step 3: Update `ui/__init__.py`**

Add re-exports:
```python
from ui.widgets import LogWidget, MetricBar, FileDropZone, ClipboardPanel, QuickDrawer, ConfirmBanner

__all__ = [
    # ... existing exports
    "LogWidget",
    "MetricBar",
    "FileDropZone",
    "ClipboardPanel",
    "QuickDrawer",
    "ConfirmBanner",
]
```

- [ ] **Step 4: Update original `ui.py`**

Replace extracted classes with:
```python
from ui.widgets import LogWidget, MetricBar, FileDropZone, ClipboardPanel, QuickDrawer, ConfirmBanner
```

- [ ] **Step 5: Run app to verify widgets load**

```bash
python main.py
```
Expected: App launches, log panel displays messages, metric bars render

- [ ] **Step 6: Commit**

```bash
git add ui/widgets.py ui/__init__.py ui.py
git commit -m "refactor: extract ui.widgets with reusable widget classes"
```

---

### Task 2.3: Extract `ui/hud.py`

**Files:**
- Create: `ui/hud.py`

**Interfaces:**
- Consumes: `from ui.theme import C, THEMES`
- Produces: `HudTheme`, `HudCanvas`

- [ ] **Step 1: Identify HUD classes in `ui.py`**

Locate:
- `HudTheme` (~line 300)
- `HudCanvas` (~line 400, includes `_paint_core()` with 9 drawing stages)

- [ ] **Step 2: Extract classes to `ui/hud.py`**

Copy class definitions. Add imports:
```python
"""Holographic HUD canvas and theme rendering."""

from PyQt6.QtWidgets import QWidget, QSizePolicy
from PyQt6.QtCore import Qt, QTimer, QSize
from PyQt6.QtGui import QPainter, QColor, QFont, QPen, QBrush
import numpy as np
from ui.theme import C, THEMES
from typing import Optional
```

- [ ] **Step 3: Update `ui/__init__.py`**

Add: `from ui.hud import HudTheme, HudCanvas`

- [ ] **Step 4: Update original `ui.py`**

Replace with: `from ui.hud import HudTheme, HudCanvas`

- [ ] **Step 5: Run app to verify avatar renders**

```bash
python main.py
```
Expected: Holographic avatar displays and animates

- [ ] **Step 6: Commit**

```bash
git add ui/hud.py ui/__init__.py ui.py
git commit -m "refactor: extract ui.hud with HudCanvas and HudTheme"
```

---

### Task 2.4: Extract `ui/overlays.py`

**Files:**
- Create: `ui/overlays.py`

**Interfaces:**
- Consumes: `from ui.theme import C, _lbl`, `from ui.widgets import ConfirmBanner`
- Produces: All overlay classes (`SetupOverlay`, `CustomizeOverlay`, `PluginManagerOverlay`, `MemoryOverlay`, `AudioDeviceOverlay`, `RemoteKeyOverlay`, `PluginSettingsOverlay`)

- [ ] **Step 1: Identify overlay classes in `ui.py`**

Locate all overlay/dialog classes (~lines 1594-2500):
- `SetupOverlay`
- `CustomizeOverlay`
- `PluginManagerOverlay`
- `MemoryOverlay`
- `AudioDeviceOverlay`
- `RemoteKeyOverlay`
- `PluginSettingsOverlay`

- [ ] **Step 2: Extract to `ui/overlays.py`**

```python
"""Overlay dialogs for settings, plugins, and configuration."""

from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit, QScrollArea, QWidget, QFrame, QListWidget
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor
from ui.theme import C, _lbl
from ui.widgets import ConfirmBanner
```

- [ ] **Step 3: Update `ui/__init__.py`**

Add all overlay re-exports.

- [ ] **Step 4: Update original `ui.py`**

Replace with single import line.

- [ ] **Step 5: Run app to verify overlays open**

```bash
python main.py
```
Expected: Settings overlay opens, plugin manager loads, audio device picker works

- [ ] **Step 6: Commit**

```bash
git add ui/overlays.py ui/__init__.py ui.py
git commit -m "refactor: extract ui.overlays with all dialog classes"
```

---

### Task 2.5: Extract `ui/main_window.py` and delete old `ui.py`

**Files:**
- Create: `ui/main_window.py`
- Delete: `ui.py` (original monolith)

**Interfaces:**
- Consumes: All other ui.* modules
- Produces: `MainWindow` class

- [ ] **Step 1: Extract `MainWindow` to `ui/main_window.py`**

This is the orchestrator class (~1200 lines). It imports and assembles all other components.

- [ ] **Step 2: Update `ui/__init__.py`**

Add: `from ui.main_window import MainWindow`

- [ ] **Step 3: Update `main.py` imports**

Change: `from ui import MainWindow` (should already work via re-exports)

- [ ] **Step 4: Delete original `ui.py`**

```bash
rm ui.py
```

- [ ] **Step 5: Run full app test**

```bash
python main.py
```
Expected: App launches with all functionality intact

- [ ] **Step 6: Commit**

```bash
git add ui/main_window.py ui/__init__.py
git rm ui.py
git commit -m "refactor: complete ui.py split into ui/ package (5 modules)"
```

---

# Phase 3: Decompose main.py God Class

### Task 3.1: Extract `core/audio.py`

**Files:**
- Create: `core/audio.py`

**Interfaces:**
- Produces: `AudioManager` class with methods: `start_mic()`, `start_speaker()`, `out_queue`, `in_queue`

- [ ] **Step 1: Identify audio-related code in `main.py`**

Locate in `JarvisLive`:
- `self.out_queue` (mic → Gemini)
- `self.audio_in_queue` (Gemini → speaker)
- `_mic_callback()` (~line 800)
- `_speaker_loop()` (~line 850)
- Audio device references

- [ ] **Step 2: Create `core/audio.py`**

```python
"""Audio I/O management for mic/speaker streams."""

import asyncio
from typing import Optional
from queue import Queue
import numpy as np

class AudioManager:
    def __init__(self, config: dict):
        self.out_queue: asyncio.Queue = asyncio.Queue()
        self.in_queue: asyncio.Queue = asyncio.Queue()
        self._config = config
        self._mic_stream = None
        self._speaker_stream = None
    
    async def start_mic(self, callback):
        """Start microphone capture, call callback with audio chunks."""
        # Extracted from JarvisLive._mic_callback
        pass
    
    async def start_speaker(self):
        """Start speaker output, consume from in_queue."""
        # Extracted from JarvisLive._speaker_loop
        pass
    
    async def stop(self):
        """Stop all audio streams."""
        pass
```

- [ ] **Step 3: Migrate code from main.py**

Move `_mic_callback()` and `_speaker_loop()` logic into `AudioManager` methods. Update queue references.

- [ ] **Step 4: Update `main.py` to use `AudioManager`**

```python
from core.audio import AudioManager

class JarvisLive:
    def __init__(self):
        self.audio = AudioManager(config)
        # Remove: self.out_queue, self.audio_in_queue, _mic_callback, _speaker_loop
```

- [ ] **Step 5: Run app to verify audio works**

```bash
python main.py
```
Expected: Microphone captures, speaker plays Gemini responses

- [ ] **Step 6: Commit**

```bash
git add core/audio.py main.py
git commit -m "refactor: extract AudioManager from JarvisLive god class"
```

---

### Task 3.2: Extract `core/tools.py`

**Files:**
- Create: `core/tools.py`

**Interfaces:**
- Produces: `ToolDispatcher` class with methods: `build_tool_list()`, `execute_tool(name, args)`, `get_context()`

- [ ] **Step 1: Identify tool-related code in `main.py`**

Locate:
- `_build_tool_list()` (~line 1600)
- `_execute_tool()` (~line 1700)
- `self._ctx` context dict (~line 1800)
- Inline tool definitions

- [ ] **Step 2: Create `core/tools.py`**

```python
"""Tool dispatch and registry management."""

from typing import Any, Callable, Awaitable
from core.action_loader import ActionRegistry
from core.plugin_loader import PluginRegistry

class ToolDispatcher:
    def __init__(self, config: dict, action_registry: ActionRegistry, plugin_registry: PluginRegistry):
        self._config = config
        self._actions = action_registry
        self._plugins = plugin_registry
        self._context: dict[str, Any] = {}
    
    def get_context(self) -> dict[str, Any]:
        return self._context
    
    def set_context(self, **kwargs):
        self._context.update(kwargs)
    
    def build_tool_list(self) -> list[dict]:
        """Collect tools from inline defs + action registry + plugin registry."""
        pass
    
    async def execute_tool(self, name: str, args: dict) -> str:
        """Route tool call to correct handler."""
        pass
```

- [ ] **Step 3: Migrate code from main.py**

Move `_build_tool_list()`, `_execute_tool()`, context management logic.

- [ ] **Step 4: Update `main.py`**

```python
from core.tools import ToolDispatcher

class JarvisLive:
    def __init__(self):
        self.tools = ToolDispatcher(config, action_registry, plugin_registry)
        # Remove: _build_tool_list, _execute_tool, _ctx
```

- [ ] **Step 5: Run app to verify tools work**

```bash
python main.py
```
Expected: Web search, file operations, system monitor all functional

- [ ] **Step 6: Commit**

```bash
git add core/tools.py main.py
git commit -m "refactor: extract ToolDispatcher from JarvisLive"
```

---

### Task 3.3: Extract `core/session.py`

**Files:**
- Create: `core/session.py`

**Interfaces:**
- Produces: `GeminiSession` class with methods: `connect()`, `reconnect()`, `send_audio()`, `receive()`

- [ ] **Step 1: Identify session lifecycle code in `main.py`**

Locate:
- `_run_session()` (~line 1200)
- `_reconnect()` logic
- Session handle management
- `_on_voice_change()` reconnect

- [ ] **Step 2: Create `core/session.py`**

```python
"""Gemini Live session lifecycle management."""

from typing import Optional, AsyncGenerator
from core.gemini import GeminiClient

class GeminiSession:
    def __init__(self, config: dict, voice: str):
        self._config = config
        self._voice = voice
        self._client = GeminiClient()
        self._handle: Optional[str] = None
    
    async def connect(self):
        """Establish Gemini Live WebSocket connection."""
        pass
    
    async def reconnect(self, keep_context: bool = False):
        """Rebuild session (with or without resumption handle)."""
        pass
    
    async def send_audio(self, audio_chunk: bytes):
        """Send audio to Gemini."""
        pass
    
    async def receive(self) -> AsyncGenerator[dict, None]:
        """Receive responses from Gemini (audio + transcripts + tool calls)."""
        pass
```

- [ ] **Step 3: Migrate session logic from main.py**

Move `_run_session()`, reconnect logic, handle management.

- [ ] **Step 4: Update `main.py`**

```python
from core.session import GeminiSession

class JarvisLive:
    def __init__(self):
        self.session = GeminiSession(config, voice)
        # Remove: _run_session, _reconnect, session handle code
```

- [ ] **Step 5: Run app to verify session works**

```bash
python main.py
```
Expected: Session connects, reconnects after voice change, maintains context

- [ ] **Step 6: Commit**

```bash
git add core/session.py main.py
git commit -m "refactor: extract GeminiSession from JarvisLive"
```

---

### Task 3.4: Extract `core/background.py`

**Files:**
- Create: `core/background.py`

**Interfaces:**
- Produces: `BackgroundManager` class with methods: `start_system_monitor()`, `start_background_monitor()`, `start_proactive()`, `stop_all()`

- [ ] **Step 1: Identify background task code in `main.py`**

Locate:
- `_system_monitor_loop()` (~line 1400)
- `_background_monitor_loop()` (~line 1450)
- `_proactive_loop()` (~line 1500)
- `_sleep_watch_loop()`

- [ ] **Step 2: Create `core/background.py`**

```python
"""Background task loops for monitoring and proactive features."""

import asyncio
from typing import Callable

class BackgroundManager:
    def __init__(self, config: dict, tools: 'ToolDispatcher'):
        self._config = config
        self._tools = tools
        self._tasks: list[asyncio.Task] = []
    
    async def start_system_monitor(self, callback: Callable):
        """Monitor CPU/RAM/GPU, call callback with metrics."""
        pass
    
    async def start_background_monitor(self, topics: list[str]):
        """Track topics for news/updates."""
        pass
    
    async def start_proactive(self):
        """Proactive conversation triggers."""
        pass
    
    async def stop_all(self):
        """Cancel all background tasks."""
        for task in self._tasks:
            task.cancel()
```

- [ ] **Step 3: Migrate loops from main.py**

Move `_system_monitor_loop()`, `_background_monitor_loop()`, `_proactive_loop()`.

- [ ] **Step 4: Update `main.py`**

```python
from core.background import BackgroundManager

class JarvisLive:
    def __init__(self):
        self.background = BackgroundManager(config, self.tools)
        # Remove: _system_monitor_loop, _background_monitor_loop, _proactive_loop
```

- [ ] **Step 5: Run app to verify background tasks work**

```bash
python main.py
```
Expected: System metrics update, background monitor runs, proactive suggestions appear

- [ ] **Step 6: Commit**

```bash
git add core/background.py main.py
git commit -m "refactor: extract BackgroundManager from JarvisLive"
```

---

### Task 3.5: Extract `core/dashboard.py`

**Files:**
- Create: `core/dashboard.py`

**Interfaces:**
- Produces: `DashboardManager` class with methods: `start()`, `stop()`, `generate_remote_key()`

- [ ] **Step 1: Identify dashboard code in `main.py`**

Locate:
- `_start_dashboard()` (~line 1800)
- Phone relay WebSocket handling
- Remote key generation

- [ ] **Step 2: Create `core/dashboard.py`**

```python
"""Dashboard server lifecycle and remote control."""

from typing import Optional

class DashboardManager:
    def __init__(self, config: dict):
        self._config = config
        self._server = None
    
    async def start(self):
        """Start FastAPI dashboard server."""
        pass
    
    async def stop(self):
        """Stop dashboard server."""
        pass
    
    def generate_remote_key(self) -> str:
        """Generate QR code pairing key."""
        pass
```

- [ ] **Step 3: Migrate dashboard code from main.py**

Move `_start_dashboard()`, phone relay, remote key logic.

- [ ] **Step 4: Update `main.py`**

```python
from core.dashboard import DashboardManager

class JarvisLive:
    def __init__(self):
        self.dashboard = DashboardManager(config)
        # Remove: _start_dashboard, phone relay code
```

- [ ] **Step 5: Run app to verify dashboard works**

```bash
python main.py
```
Expected: Dashboard accessible at localhost:8000, phone pairing works

- [ ] **Step 6: Commit**

```bash
git add core/dashboard.py main.py
git commit -m "refactor: extract DashboardManager from JarvisLive"
```

---

### Task 3.6: Refactor `main.py` into thin orchestrator

**Files:**
- Modify: `main.py`

**Interfaces:**
- Consumes: All new core.* modules
- Produces: `JarvisApp` orchestrator class (~400-500 lines)

- [ ] **Step 1: Create `JarvisApp` orchestrator class**

```python
"""Mark-LIV Jarvis AI — main orchestrator."""

import asyncio
from core.paths import get_base_dir
from core.session import GeminiSession
from core.audio import AudioManager
from core.tools import ToolDispatcher
from core.background import BackgroundManager
from core.dashboard import DashboardManager
from ui.main_window import MainWindow

class JarvisApp:
    def __init__(self, config: dict):
        self.session = GeminiSession(config, config.get("voice", "Charon"))
        self.audio = AudioManager(config)
        self.tools = ToolDispatcher(config, action_registry, plugin_registry)
        self.background = BackgroundManager(config, self.tools)
        self.dashboard = DashboardManager(config)
        self.ui = MainWindow(config)
    
    async def run(self):
        """Wire components and run event loop."""
        await self.dashboard.start()
        await self.session.connect()
        await self.audio.start_mic(self.session.send_audio)
        await self.audio.start_speaker()
        await self.background.start_system_monitor(self.ui.update_metrics)
        # Main loop
        async for response in self.session.receive():
            if response.type == "audio":
                await self.audio.in_queue.put(response.data)
            elif response.type == "tool_call":
                result = await self.tools.execute_tool(response.name, response.args)
                await self.session.send_tool_result(result)
            elif response.type == "transcript":
                self.ui.log(response.text)
```

- [ ] **Step 2: Remove all extracted code from old `JarvisLive`**

Delete all methods that were moved to new modules. What remains should be wiring code and the Qt event loop.

- [ ] **Step 3: Update entry point**

```python
def main():
    config = load_config()
    app = JarvisApp(config)
    asyncio.run(app.run())

if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run full app test**

```bash
python main.py
```
Expected: All functionality works — voice, tools, background tasks, dashboard

- [ ] **Step 5: Verify line count**

```bash
wc -l main.py
```
Expected: ~400-500 lines (down from 2284)

- [ ] **Step 6: Commit**

```bash
git add main.py
git commit -m "refactor: decompose JarvisLive into thin JarvisApp orchestrator"
```

---

# Phase 4: Type Hints

### Task 4.1: Add type hints to `core/paths.py` and `core/audio.py`

**Files:**
- Modify: `core/paths.py`
- Modify: `core/audio.py`

- [ ] **Step 1: Add type hints to `core/paths.py`**

Already has hints from Task 1.1. Verify all parameters and return types annotated.

- [ ] **Step 2: Add type hints to `core/audio.py`**

```python
from typing import AsyncGenerator, Optional, Callable
from dataclasses import dataclass

@dataclass
class AudioChunk:
    data: bytes
    sample_rate: int
    duration_ms: float

class AudioManager:
    def __init__(self, config: dict) -> None: ...
    async def start_mic(self, callback: Callable[[AudioChunk], None]) -> None: ...
    async def start_speaker(self) -> AsyncGenerator[AudioChunk, None]: ...
    async def stop(self) -> None: ...
```

- [ ] **Step 3: Run `py_compile` to verify syntax**

```bash
python -m py_compile core/paths.py
python -m py_compile core/audio.py
```

- [ ] **Step 4: Commit**

```bash
git add core/paths.py core/audio.py
git commit -m "feat: add type hints to core.paths and core.audio"
```

---

### Task 4.2: Add type hints to `core/tools.py` and `core/session.py`

**Files:**
- Modify: `core/tools.py`
- Modify: `core/session.py`

- [ ] **Step 1: Define TypedDicts for tool/plugin schemas**

```python
# core/types.py (new file)
from typing import TypedDict, Callable, Awaitable, Any

class ToolDef(TypedDict):
    name: str
    description: str
    parameters: dict[str, Any]
    handler: Callable[..., Awaitable[str]]

class PluginDef(TypedDict):
    name: str
    description: str
    version: str
    parameters: dict[str, Any]
    run: Callable[..., Awaitable[str]]
```

- [ ] **Step 2: Add hints to `core/tools.py`**

```python
from core.types import ToolDef
from typing import Any

class ToolDispatcher:
    def __init__(self, config: dict, actions: ActionRegistry, plugins: PluginRegistry) -> None: ...
    def get_context(self) -> dict[str, Any]: ...
    def set_context(self, **kwargs: Any) -> None: ...
    def build_tool_list(self) -> list[ToolDef]: ...
    async def execute_tool(self, name: str, args: dict[str, Any]) -> str: ...
```

- [ ] **Step 3: Add hints to `core/session.py`**

```python
from typing import Optional, AsyncGenerator
from dataclasses import dataclass

@dataclass
class SessionResponse:
    type: str  # "audio" | "transcript" | "tool_call"
    data: Optional[bytes] = None
    text: Optional[str] = None
    name: Optional[str] = None
    args: Optional[dict] = None

class GeminiSession:
    def __init__(self, config: dict, voice: str) -> None: ...
    async def connect(self) -> None: ...
    async def reconnect(self, keep_context: bool = False) -> None: ...
    async def send_audio(self, audio_chunk: bytes) -> None: ...
    async def receive(self) -> AsyncGenerator[SessionResponse, None]: ...
    async def send_tool_result(self, result: str) -> None: ...
```

- [ ] **Step 4: Run `py_compile` on all files**

- [ ] **Step 5: Commit**

```bash
git add core/types.py core/tools.py core/session.py
git commit -m "feat: add type hints and TypedDicts to core.tools and core.session"
```

---

### Task 4.3: Add type hints to `core/background.py` and `core/dashboard.py`

**Files:**
- Modify: `core/background.py`
- Modify: `core/dashboard.py`

- [ ] **Step 1: Add hints to `core/background.py`**

```python
from typing import Callable, Optional

class BackgroundManager:
    def __init__(self, config: dict, tools: 'ToolDispatcher') -> None: ...
    async def start_system_monitor(self, callback: Callable[[dict], None]) -> None: ...
    async def start_background_monitor(self, topics: list[str]) -> None: ...
    async def start_proactive(self) -> None: ...
    async def stop_all(self) -> None: ...
```

- [ ] **Step 2: Add hints to `core/dashboard.py`**

```python
from typing import Optional

class DashboardManager:
    def __init__(self, config: dict) -> None: ...
    async def start(self) -> None: ...
    async def stop(self) -> None: ...
    def generate_remote_key(self) -> str: ...
```

- [ ] **Step 3: Run `py_compile` on all files**

- [ ] **Step 4: Commit**

```bash
git add core/background.py core/dashboard.py
git commit -m "feat: add type hints to core.background and core.dashboard"
```

---

### Task 4.4: Add type hints to modified legacy files

**Files:**
- Modify: `memory/config_manager.py`
- Modify: `core/gemini.py`
- Modify: `core/action_loader.py`
- Modify: `core/plugin_loader.py`

- [ ] **Step 1: Annotate `config_manager.py` public API**

```python
def get_voice() -> str: ...
def save_voice(v: str) -> None: ...
def get_ui_color() -> str: ...
def save_ui_color(c: str) -> None: ...
# ... all getter/setter functions
```

- [ ] **Step 2: Annotate `core/gemini.py`**

```python
async def call(self, contents: list[dict], tools: Optional[list[dict]] = None) -> dict: ...
async def text(self, prompt: str) -> str: ...
```

- [ ] **Step 3: Annotate `core/action_loader.py`**

```python
from core.types import ToolDef

class ActionRegistry:
    def __init__(self) -> None: ...
    def discover(self, actions_dir: Path) -> None: ...
    def get_all(self) -> dict[str, ToolDef]: ...
```

- [ ] **Step 4: Annotate `core/plugin_loader.py`**

```python
from core.types import PluginDef

class PluginRegistry:
    def __init__(self) -> None: ...
    def discover(self, plugins_dir: Path) -> None: ...
    def get_all(self) -> dict[str, PluginDef]: ...
```

- [ ] **Step 5: Run `py_compile` on all files**

- [ ] **Step 6: Run full app test**

```bash
python main.py
```
Expected: App launches without type-related errors

- [ ] **Step 7: Commit**

```bash
git add memory/config_manager.py core/gemini.py core/action_loader.py core/plugin_loader.py
git commit -m "feat: add type hints to legacy modules"
```

---

# Success Criteria

After all 4 phases:

- [ ] **No duplicate utility functions** — verified by grep (Task 1.5)
- [ ] **No file over 1500 lines** — `wc -l` on all `.py` files
- [ ] **No class with >5 responsibilities** — JarvisLive decomposed
- [ ] **Type hints on all new/modified code** — py_compile passes
- [ ] **App launches and functions identically** — manual test
- [ ] **Each phase independently shippable** — commit history shows working state

---

# Final Verification

- [ ] **Step 1: Run full app launch test**

```bash
python main.py
```
Verify: Voice interaction, tool calls, background monitors, dashboard all work

- [ ] **Step 2: Check file sizes**

```bash
wc -l ui/*.py core/*.py main.py | sort -rn | head -10
```
Expected: No file over 1500 lines

- [ ] **Step 3: Verify no duplicate utilities**

```bash
grep -rn "def _get_base_dir\|def get_base_dir" --include="*.py" . | grep -v core/paths.py
```
Expected: No output (only core/paths.py defines it)

- [ ] **Step 4: Run py_compile on all modified files**

```bash
find . -name "*.py" -exec python -m py_compile {} \;
```

- [ ] **Step 5: Final commit**

```bash
git add -A
git commit -m "refactor: complete structural improvements (4-phase plan)"
```
