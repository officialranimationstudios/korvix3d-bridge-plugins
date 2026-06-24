"""
Preferences module for Korvix3D Blender Add-on
Contains add-on preferences and scene properties
"""

import bpy

# Import preference modules
from . import addon_preferences
from . import scene_properties

def register():
    """Register preferences"""
    # Register preferences in order
    addon_preferences.register()
    scene_properties.register()

def unregister():
    """Unregister preferences"""
    # Unregister in reverse order
    scene_properties.unregister()
    addon_preferences.unregister()

