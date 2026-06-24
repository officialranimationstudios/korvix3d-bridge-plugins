"""
Korvix3D Blender Add-on
Export and import 3D assets between Blender and Korvix3D software
"""

bl_info = {
    "name": "Korvix3D Bridge",
    "author": "Korvix3D Team",
    "version": (1, 0, 0),
    "blender": (3, 0, 0),
    "location": "View3D > Sidebar > Korvix3D",
    "description": "Export and import 3D assets between Blender and Korvix3D software",
    "warning": "",
    "doc_url": "",
    "category": "Import-Export",
    "support": "COMMUNITY",
}

import bpy
import os
import platform

# Dependencies (requests, urllib3, etc.) are provided via wheels in
# blender_manifest.toml and installed automatically by Blender's extension system.
try:
    import requests
except ImportError as e:
    print(f"[Korvix3D] Missing dependency: {e}")
    requests = None

# Import modules
from . import core
from . import operators
from . import ui
from . import utils
from . import preferences
from . import install_dependencies

def _autostart_bridge():
    """Best-effort auto-start of the bridge after Blender finishes loading UI."""
    try:
        from .core.bridge_manager import bridge_manager
        if bridge_manager.is_running:
            return None

        # On Windows: registry is authoritative.
        if platform.system() == "Windows":
            from .utils.registry_config import RegistryConfig
            registry = RegistryConfig()
            path, _ = registry.read_shared_folder()
            if not path:
                # No UI popups during autostart; just log.
                print("[Korvix3D] Auto-start skipped: Korvix3D Directory not configured.")
                return None
            is_valid, msg = registry.validate_shared_folder(path)
            if not is_valid:
                print(f"[Korvix3D] Auto-start skipped: invalid Korvix3D Directory: {msg}")
                return None
            bridge_manager.start(path)
            return None

        # Non-Windows: fallback to add-on preferences shared_folder.
        from .preferences.addon_preferences import get_addon_preferences
        prefs = get_addon_preferences()
        shared = getattr(prefs, "shared_folder", "") if prefs else ""
        if shared and shared.strip():
            bridge_manager.start(shared)
    except Exception as e:
        print(f"[Korvix3D] Auto-start failed: {e}")
    return None

def register():
    """Register all add-on components"""
    # Register in dependency order
    preferences.register()  # First - preferences and scene properties
    core.register()         # Second - core functionality
    operators.register()    # Third - operators
    ui.register()          # Fourth - UI components
    install_dependencies.register()  # Last - dependency installer

    # Deterministic auto-start (if enabled in preferences)
    try:
        from .preferences.addon_preferences import get_addon_preferences
        prefs = get_addon_preferences()
        if prefs and getattr(prefs, "auto_start_bridge", False):
            bpy.app.timers.register(_autostart_bridge, first_interval=0.5)
    except Exception as e:
        print(f"[Korvix3D] Failed to schedule auto-start: {e}")

def unregister():
    """Unregister all add-on components"""
    # Stop progress overlay if active (immediate when unregistering)
    try:
        from .ui.progress_overlay import ProgressOverlay
        ProgressOverlay.stop(immediate=True)
    except Exception:
        pass
    
    # Unregister in reverse order
    install_dependencies.unregister()
    ui.unregister()
    operators.unregister()
    core.unregister()
    preferences.unregister()

if __name__ == "__main__":
    register()