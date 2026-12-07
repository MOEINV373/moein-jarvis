# Mark-LIV Structural Refactor — Design Spec

**Date:** 2026-09-21
**Scope:** Code quality and structure improvements across the Mark-LIV codebase
**Approach:** Incremental — 4 phases, each independently shippable and testable

## Problem Statement

Mark-LIV is a 930KB Python codebase (39 source files) with three structural problems that compound each other:

1. **Duplicated utilities** — `_get_base_dir()` and `_get_api_key()` are copy-pasted across 5+ files each, creating maintenance drift and inconsistent error handling.
2. **Monolithic UI file** — `ui.py` is 5438 lines containing 15 classes. No file navigation, no logical grouping, merge-conflict magnet.
3. **God class** — `JarvisLive` in `main.py` (2284 lines) handles session lifecycle, audio I/O, tool dispatch, wake word, push-to-talk, background monitors, dashboard relay, and morning briefing. 30+ responsibilities.
4. **Missing type hints** — Almost no annotations across the codebase, making refactoring risky and IDE support weak.

## Approach: Incremental

Each phase produces a working, shippable state. No phase depends on a later phase. Phases are ordered by risk (lowest first) and dependency (shared utilities before splits that import them).

---

## Phase 1: Shared Utilities (Deduplication)

### Goal
Eliminate all copies of `_get_base_dir()` and `_get_api_key()`. Standardize config access patterns.

### New File: `core/paths.py`

```python
"""Single source for project paths and config access."""

def get_base_dir() -> Path:
    """Return the project root directory (where main.py lives)."""

def get_config_path() -> Path:
    """Return path to config/api_keys.json."""

def get_api_key(name: str = "gemini_api_key") -> str:
    """Read an API key from config. Raises ValueError with clear message if missing."""

def get_config() -> dict:
    """Read entire config dict. Returns empty dict if file missing."""

def patch_config(updates: dict) -> None:
    """Atomic read-modify-write for api_keys.json."""
```

### Changes to Existing Files

**Files to update (swap local function for import from `core.paths`):**

| File | Remove | Replace With |
|------|--------|-------------|
| `main.py:91` | `_get_base_dir()` | `from core.paths import get_base_dir` |
| `main.py:285` | `_get_api_key()` | `from core.paths import get_api_key` |
| `ui.py:42` | `get_base_dir()` | `from core.paths import get_base_dir` |
| `actions/web_search.py:66,76` | `_get_base_dir()`, `_get_api_key()` | imports from `core.paths` |
| `actions/desktop.py:22,26` | `_get_base_dir()`, `_get_api_key()` | imports from `core.paths` |
| `memory/memory_manager.py:9` | `get_base_dir()` | `from core.paths import get_base_dir` |
| `memory/config_manager.py:5,291` | `get_base_dir()`, inline config writes | `from core.paths import get_base_dir, patch_config` |
| `core/llm_client.py:33` | `_get_base_dir()` | `from core.paths import get_base_dir` |
| `dashboard/server.py:61` | `_get_api_key()` | `from core.paths import get_api_key` |

**`config_manager.py` cleanup:**
- Refactor all 10+ getter/setter functions to use `_patch_config()` instead of inline read-modify-write
- All functions become thin wrappers: validate input, call `patch_config()`

### Backward Compatibility
- All existing imports continue to work via re-exports or updated import paths
- No behavioral changes — pure mechanical deduplication

### Testing
- Launch app, verify settings load, voice changes save, API key reads correctly
- Test missing config file: `get_api_key()` should raise `ValueError`, not `KeyError`

---

## Phase 2: Split ui.py (5438 lines -> 5 modules)

### Goal
Break `ui.py` into logical modules grouped by responsibility. Maintain backward compatibility via `ui/__init__.py` re-exports.

### Target Structure

```
ui/
  __init__.py        # Re-exports all public classes
  main_window.py     # MainWindow class (~1200 lines)
  hud.py             # HudCanvas, HudTheme (~800 lines)
  overlays.py        # All overlay/dialog classes (~1800 lines)
  widgets.py         # Reusable widgets (~1000 lines)
  theme.py           # Color constants, THEMES dict, _lbl() helper (~200 lines)
```

### Class Distribution

**`ui/theme.py`** (extract from ui.py top section):
- `C` (color constants namespace)
- `THEMES` dict
- `DEFAULT_UI_COLOR`
- `_lbl()` helper function
- `rtheme_all_widgets()` function

**`ui/widgets.py`** (reusable, no overlay dependencies):
- `LogWidget` — message display with typing animation
- `MetricBar` — single metric gauge (CPU/MEM/etc.)
- `FileDropZone` — drag-and-drop file area
- `ClipboardPanel` — clipboard history
- `QuickDrawer` — slide-out settings panel
- `ConfirmBanner` — irreversible action gate

**`ui/hud.py`** (rendering):
- `HudTheme` — theme data for the HUD
- `HudCanvas` — QPainter avatar/reactor rendering

**`ui/overlays.py`** (all dialog/modal classes):
- `SetupOverlay` — first-launch API key entry
- `CustomizeOverlay` — name, color, voice picker
- `PluginManagerOverlay` — enable/disable plugins
- `MemoryOverlay` — long-term memory viewer/editor
- `AudioDeviceOverlay` — mic/speaker picker
- `RemoteKeyOverlay` — QR code pairing
- `PluginSettingsOverlay` — per-plugin config

**`ui/main_window.py`** (orchestrator):
- `MainWindow` — top-level window, assembles all components

### `ui/__init__.py` Re-exports

```python
from ui.theme import C, THEMES, DEFAULT_UI_COLOR, _lbl
from ui.widgets import LogWidget, MetricBar, FileDropZone, ClipboardPanel, QuickDrawer, ConfirmBanner
from ui.hud import HudTheme, HudCanvas
from ui.overlays import (SetupOverlay, CustomizeOverlay, PluginManagerOverlay,
    MemoryOverlay, AudioDeviceOverlay, RemoteKeyOverlay, PluginSettingsOverlay)
from ui.main_window import MainWindow
```

### Migration Strategy
1. Create `ui/` package directory
2. Extract `theme.py` first (no dependencies on other ui classes)
3. Extract `widgets.py` (depends only on theme)
4. Extract `hud.py` (depends on theme + core/avatar)
5. Extract `overlays.py` (depends on theme + widgets + core/*)
6. Extract `main_window.py` (depends on everything)
7. Create `__init__.py` with re-exports
8. Delete old `ui.py`

### Backward Compatibility
- `from ui import MainWindow` still works
- `from ui import C, THEMES` still works
- All imports in `main.py` and other files unchanged

### Testing
- Launch app after each extraction step
- Verify: avatar renders, settings open, voice picker works, plugin manager loads, theme switching works

---

## Phase 3: Decompose main.py God Class

### Goal
Extract `JarvisLive` responsibilities into focused modules. Reduce `main.py` to a thin orchestrator (~400-500 lines).

### Target Structure

```
core/
  session.py         # Gemini session lifecycle (NEW)
  audio.py           # Mic/speaker I/O management (NEW)
  tools.py           # Tool dispatch and registry (NEW)
  background.py      # Background task loops (NEW)
  dashboard.py       # Dashboard server lifecycle (NEW)
main.py              # Orchestrator only (~400-500 lines)
```

### Module Responsibilities

**`core/session.py`** — Gemini Live session lifecycle:
- `GeminiSession` class wrapping `google.genai` WebSocket
- Connect, reconnect, resume logic
- Session handle management
- Model ladder (move from `core/gemini.py` or wrap it)
- Input: config, voice selection, tool definitions
- Output: audio chunks, transcripts, tool call requests

**`core/audio.py`** — Audio I/O:
- `AudioManager` class
- Microphone callback and stream management
- Speaker output loop
- `out_queue` and `audio_in_queue` management
- Audio device enumeration (delegate to existing `core/audio_devices.py`)
- Echo cancellation integration (delegate to existing `core/echo.py`)

**`core/tools.py`** — Tool dispatch:
- `ToolDispatcher` class
- `_build_tool_list()` — collect from inline + ActionRegistry + PluginRegistry
- `_execute_tool()` — route tool calls to correct handler
- Context dict management (`_ctx`) with typed accessors instead of string keys
- Confirmation gate integration (`core/confirm.py`)

**`core/background.py`** — Background task loops:
- `BackgroundManager` class
- System monitor loop
- Background monitor loop (topic tracking, news alerts)
- Proactive conversation triggers
- Sleep/watch state management
- All currently in `JarvisLive._system_monitor_loop`, `_background_monitor_loop`, etc.

**`core/dashboard.py`** — Dashboard lifecycle:
- `DashboardManager` class
- Start/stop FastAPI server
- Phone relay WebSocket handling
- Remote key generation and QR display trigger

**`main.py`** (orchestrator):
```python
class JarvisApp:
    def __init__(self):
        self.session = GeminiSession(config)
        self.audio = AudioManager(config)
        self.tools = ToolDispatcher(config)
        self.background = BackgroundManager(config)
        self.dashboard = DashboardManager(config)
        self.ui = MainWindow(config)

    async def run(self):
        """Wire components together and run the event loop."""
```

### Shared State Problem

The current `JarvisLive` uses `self.*` to share state between components. After decomposition, shared state needs explicit interfaces:

| State | Current Owner | New Owner | Access Pattern |
|-------|--------------|-----------|----------------|
| Gemini session handle | `JarvisLive._session` | `GeminiSession` | `session.handle` property |
| Audio queues | `JarvisLive.out_queue` | `AudioManager` | `audio.out_queue`, `audio.in_queue` |
| Tool context | `JarvisLive._ctx` | `ToolDispatcher` | `tools.get_context()` method |
| UI reference | `JarvisLive.ui` | `JarvisApp` (orchestrator) | Passed to components that need it |
| Session log | `JarvisLive._session_log` | `GeminiSession` or new `SessionLog` | Bounded deque (fix unbounded growth) |

### Migration Strategy
1. Extract `core/audio.py` (most self-contained, fewest dependencies)
2. Extract `core/tools.py` (depends on action/plugin loaders, which are already separate)
3. Extract `core/session.py` (depends on gemini.py, audio)
4. Extract `core/background.py` (depends on config, session)
5. Extract `core/dashboard.py` (least coupled to main loop)
6. Refactor `main.py` into thin orchestrator

### Backward Compatibility
- `main.py` entry point (`python main.py`) unchanged
- No external API changes — all internal restructuring

### Testing
- Launch app after each extraction
- Verify: voice interaction works, tool calls execute, background monitors run, dashboard accessible
- Test session reconnect after voice change
- Test tool dispatch for at least 3 different tools (web search, file ops, system monitor)

---

## Phase 4: Type Hints

### Goal
Add type annotations to all files created or modified in Phases 1-3. No changes to untouched legacy code.

### Priority Targets

**New files (full hints from the start):**
- `core/paths.py`
- `core/session.py`
- `core/audio.py`
- `core/tools.py`
- `core/background.py`
- `core/dashboard.py`
- All `ui/*.py` modules

**Modified legacy files (annotate public API only):**
- `config_manager.py` — all public getter/setter functions
- `core/gemini.py` — `call()` and `text()` signatures
- `core/action_loader.py` — `TOOL` dict TypedDict, `ActionRegistry` methods
- `core/plugin_loader.py` — `PLUGIN` dict TypedDict, `PluginRegistry` methods

### TypedDicts to Define

```python
# core/tools.py or separate types.py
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

### Testing
- Run `python -m py_compile` on all modified files
- Launch app to verify no runtime import errors

---

## Success Criteria

After all 4 phases:

1. **No duplicate utility functions** — single source of truth for paths and config access
2. **No file over 1500 lines** — `ui.py` split into 5 modules, `main.py` reduced to ~500 lines
3. **No class with more than 5 responsibilities** — `JarvisLive` decomposed into 5 focused modules
4. **Type hints on all new/modified code** — IDE support, refactor safety
5. **App launches and functions identically** — no behavioral changes
6. **Each phase independently shippable** — working state after every phase

## Out of Scope

- Test coverage (separate effort)
- Security fixes (separate effort — API key rotation, sandbox hardening, HTTPS)
- Performance optimization (thread pool, bounded logs)
- New features
- Changes to untouched legacy files in `actions/`

## Risk Mitigation

- **Phase 1 (dedup):** Purely mechanical. Low risk. Test by launching app.
- **Phase 2 (ui split):** File moves only. Test after each class extraction. `__init__.py` re-exports guarantee backward compat.
- **Phase 3 (main.py decompose):** Highest risk. Extract one module at a time. Test after each extraction. Shared state is the danger zone — define explicit interfaces.
- **Phase 4 (type hints):** Zero risk — annotations only, no runtime effect.
