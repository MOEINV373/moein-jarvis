"""Legacy re-export — all classes now live in ui.main_window.

This file exists only so that `from ui._legacy_ui import JarvisUI` keeps working
during the transition. Will be deleted once no internal code references it.
"""

from ui.main_window import (
    _SysMetrics, HudCanvas, MainWindow, _RootShim, JarvisUI,
    _read_full_config, APP_VERSION, APP_PROTOCOL,
    _DEFAULT_W, _DEFAULT_H, _MIN_W, _MIN_H, _LEFT_W, _RIGHT_W,
    _OS, BASE_DIR, CONFIG_DIR, API_FILE,
)

__all__ = [
    "_SysMetrics", "HudCanvas", "MainWindow", "_RootShim", "JarvisUI",
    "_read_full_config", "APP_VERSION", "APP_PROTOCOL",
    "_DEFAULT_W", "_DEFAULT_H", "_MIN_W", "_MIN_H", "_LEFT_W", "_RIGHT_W",
    "_OS", "BASE_DIR", "CONFIG_DIR", "API_FILE",
]
