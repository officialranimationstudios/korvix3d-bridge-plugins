"""
Add-on preferences for Korvix3D Blender Add-on
"""

import bpy
import platform
from bpy.types import AddonPreferences
from bpy.props import StringProperty, BoolProperty

_ADDON_MODULE = __package__.rsplit('.', 1)[0] if '.' in __package__ else __package__


class KorvixAddonPreferences(AddonPreferences):
    """Korvix3D add-on preferences"""
    bl_idname = _ADDON_MODULE

    shared_folder: StringProperty(
        name="Shared Folder",
        description="Path to shared folder for communication with Korvix3D software",
        default="",
        subtype='DIR_PATH'
    )

    auto_start_bridge: BoolProperty(
        name="Auto Start Bridge",
        description="Automatically start bridge connection on add-on enable",
        default=True
    )

    def draw(self, context):
        layout = self.layout

        # Shared Folder Configuration
        box = layout.box()
        box.label(text="Shared Folder Configuration", icon='FILE_FOLDER')
        is_windows = platform.system() == "Windows"

        try:
            from ..utils.registry_config import RegistryConfig
            registry_config = RegistryConfig()
            config_status = registry_config.get_configuration_status()

            if config_status['status'] == 'configured':
                row = box.row()
                row.label(text="Using Registry Path:", icon='CHECKMARK')
                box.label(text=config_status['path'], icon='FILE_FOLDER')
                box.label(text="(Configured in Korvix3D Software)", icon='INFO')
                if is_windows:
                    box.label(text="This is the only supported source on Windows.", icon='INFO')
                box.separator()
                if not is_windows:
                    box.label(text="Preferences Path (Fallback):", icon='SETTINGS')
            elif config_status['status'] == 'not_configured':
                box.label(text="Korvix3D Directory not configured", icon='ERROR' if is_windows else 'INFO')
                if is_windows:
                    box.label(text="Please configure it in Korvix3D Software Settings.", icon='INFO')
                else:
                    box.label(text="Using Preferences Path:", icon='SETTINGS')
            else:
                box.label(text="Registry path invalid", icon='ERROR')
                if not is_windows:
                    box.label(text="Using Preferences Path:", icon='SETTINGS')
        except Exception:
            if is_windows:
                box.label(text="Unable to read Korvix3D system configuration", icon='ERROR')
            else:
                box.label(text="Using Preferences Path:", icon='SETTINGS')

        row = box.row()
        row.enabled = not is_windows
        row.prop(self, "shared_folder")

        try:
            if config_status['status'] == 'configured':
                box.label(text="Note: Registry path takes priority", icon='INFO')
        except:
            pass

        # Connection Settings
        box = layout.box()
        box.label(text="Connection Settings", icon='WORLD')
        box.prop(self, "auto_start_bridge")


def get_addon_preferences():
    """Get add-on preferences instance"""
    try:
        addon_name = KorvixAddonPreferences.bl_idname
        if addon_name in bpy.context.preferences.addons:
            return bpy.context.preferences.addons[addon_name].preferences
    except (AttributeError, KeyError, RuntimeError):
        pass

    for package_name in ['korvix3D_blender', 'korvix3d_bridge', 'korvix3d_blender', _ADDON_MODULE]:
        try:
            if package_name in bpy.context.preferences.addons:
                return bpy.context.preferences.addons[package_name].preferences
        except (AttributeError, KeyError, RuntimeError):
            continue

    return None


def register():
    bpy.utils.register_class(KorvixAddonPreferences)


def unregister():
    bpy.utils.unregister_class(KorvixAddonPreferences)