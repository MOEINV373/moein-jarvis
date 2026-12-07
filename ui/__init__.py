"""Mark-LIV UI package.

Backward-compatible re-exports: `from ui import JarvisUI` still works.
"""

from ui.theme import C, DEFAULT_UI_COLOR, apply_ui_accent, current_palette, retheme_all_widgets, qcol
from ui.widgets import MetricBar, LogWidget, _FILE_ICONS, _EXT_TO_CAT, _file_category, _fmt_size, FileDropZone, _DropCanvas, _CameraPreview
from ui.overlays import (
    SetupOverlay, HueWheel, CustomizeOverlay, PluginManagerOverlay,
    _HudOverlay, ConfirmBanner, AudioDeviceOverlay, MemoryOverlay,
    ClipboardPanel, PluginSettingsOverlay, RemoteKeyOverlay,
)
from ui._legacy_ui import JarvisUI, MainWindow

__all__ = [
    "C", "DEFAULT_UI_COLOR", "apply_ui_accent", "current_palette",
    "retheme_all_widgets", "qcol",
    "MetricBar", "LogWidget", "_FILE_ICONS", "_EXT_TO_CAT", "_file_category", "_fmt_size",
    "FileDropZone", "_DropCanvas", "_CameraPreview",
    "SetupOverlay", "HueWheel", "CustomizeOverlay", "PluginManagerOverlay",
    "_HudOverlay", "ConfirmBanner", "AudioDeviceOverlay", "MemoryOverlay",
    "ClipboardPanel", "PluginSettingsOverlay", "RemoteKeyOverlay",
    "JarvisUI", "MainWindow",
]
