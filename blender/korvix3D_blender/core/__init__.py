"""
Core functionality for Korvix3D Blender Add-on
Contains main bridge controller, file monitoring, and message handling
"""

import bpy

# Import core modules
from . import bridge_manager
from . import file_watcher
from . import message_handler
from . import error_handler

def register():
    """Register core components"""
    # Register core components only
    # Preferences are registered separately in main __init__.py
    bridge_manager.register()
    file_watcher.register()
    message_handler.register()
    error_handler.register()

def unregister():
    """Unregister core components"""
    # Unregister in reverse order
    error_handler.unregister()
    message_handler.unregister()
    file_watcher.unregister()
    bridge_manager.unregister()

