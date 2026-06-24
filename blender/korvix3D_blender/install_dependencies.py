"""
Dependency management for Korvix3D Blender Add-on.
Dependencies are now provided via wheels declared in blender_manifest.toml
and installed automatically by Blender's extension system.
"""

import bpy


def check_dependencies():
    """Check if required dependencies are available"""
    try:
        import requests
        return True
    except ImportError as e:
        print(f"[Korvix3D] Missing dependency: {e}")
        return False


class KORVIX_OT_install_dependencies(bpy.types.Operator):
    """Check required dependencies for Korvix3D Bridge"""
    bl_idname = "korvix.install_dependencies"
    bl_label = "Check Dependencies"
    bl_description = "Verify that required Python packages are available (installed via extension wheels)"
    bl_options = {'REGISTER'}

    def execute(self, context):
        if check_dependencies():
            self.report({'INFO'}, "All dependencies are available")
            return {'FINISHED'}
        else:
            self.report({'ERROR'}, "Missing dependencies — try reinstalling the extension")
            return {'CANCELLED'}


def register():
    bpy.utils.register_class(KORVIX_OT_install_dependencies)


def unregister():
    bpy.utils.unregister_class(KORVIX_OT_install_dependencies)
