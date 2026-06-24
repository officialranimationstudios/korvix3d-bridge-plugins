"""
UI module for Korvix3D Blender Add-on
Contains all user interface components
"""

import bpy

# Import icon utilities first (before other UI modules that might use them)
from . import icon_utils

# Import UI modules
from . import main_panel
from . import status_panel
from . import dialogs
from . import progress_overlay

# Re-export icon functions for backward compatibility
get_custom_icon = icon_utils.get_custom_icon
has_custom_icon = icon_utils.has_custom_icon
register_icons = icon_utils.register_icons
unregister_icons = icon_utils.unregister_icons

def register():
    """Register all UI components"""
    # Register custom icons first
    icon_utils.register_icons()
    
    # Register operators first (dialogs contain operators used by panels)
    dialogs.register()
    # Then register panels
    main_panel.register()
    status_panel.register()

def unregister():
    """Unregister all UI components"""
    # Unregister in reverse order
    dialogs.unregister()
    status_panel.unregister()
    main_panel.unregister()
    
    # Unregister custom icons
    icon_utils.unregister_icons()

