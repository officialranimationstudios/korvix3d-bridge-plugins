"""
Icon utilities for Korvix3D Blender Add-on
Handles custom icon registration and retrieval
"""

import os

# Custom icon registry
_custom_icons = {}

def register_icons():
    """Register custom icons"""
    global _custom_icons
    
    icons_dir = os.path.join(os.path.dirname(__file__), "..", "assets", "icons")
    
    # Icon mappings - map icon IDs to filenames
    icon_files = {
        'KORVIX_EXPORT': 'export.png',
        'KORVIX_IMPORT': 'import.png',
        'KORVIX_BRIDGE': 'bridge.png',
        'KORVIX_SUCCESS': 'success.png',
        'KORVIX_ERROR': 'error.png',
    }
    
    # Check which icons exist and register them
    # Note: Blender's icon system requires compiled icon sets, so for now
    # we'll just track which icons are available for use in UI
    for icon_id, filename in icon_files.items():
        icon_path = os.path.join(icons_dir, filename)
        if os.path.exists(icon_path):
            _custom_icons[icon_id] = icon_path
            print(f"[Korvix3D] Custom icon found: {icon_id} at {icon_path}")
    
    return _custom_icons

def unregister_icons():
    """Unregister custom icons"""
    global _custom_icons
    _custom_icons.clear()

def get_custom_icon(icon_id):
    """Get custom icon path if available, returns None if not found"""
    return _custom_icons.get(icon_id)

def has_custom_icon(icon_id):
    """Check if custom icon is available"""
    return icon_id in _custom_icons

