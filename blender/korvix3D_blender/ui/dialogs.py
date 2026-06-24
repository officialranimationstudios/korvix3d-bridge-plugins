"""
Dialog boxes for Korvix3D Blender Add-on
Contains modal dialogs and popup windows
"""

import bpy
import os
from bpy.types import Operator
from bpy.props import StringProperty, BoolProperty, IntProperty
from ..core.error_handler import ErrorHandler

class KORVIX_OT_export_dialog(Operator):
    """Export dialog with advanced options"""
    bl_idname = "korvix.export_dialog"
    bl_label = "Export Asset"
    bl_description = "Export asset with advanced options"
    bl_options = {'REGISTER'}

    asset_name: StringProperty(
        name="Asset Name",
        description="Name for the exported asset",
        default=""
    )

    category: StringProperty(
        name="Category",
        description="Category for the asset",
        default=""
    )

    tags: StringProperty(
        name="Tags",
        description="Comma-separated tags for the asset",
        default=""
    )

    description: StringProperty(
        name="Description",
        description="Description of the asset",
        default=""
    )

    is_public: BoolProperty(
        name="Public",
        description="Make asset publicly available",
        default=False
    )

    def execute(self, context):
        # TODO: Implement export dialog logic
        self.report({'INFO'}, "Export dialog functionality will be implemented")
        return {'FINISHED'}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

class KORVIX_OT_progress_dialog(Operator):
    """Progress dialog for long operations"""
    bl_idname = "korvix.progress_dialog"
    bl_label = "Operation Progress"
    bl_description = "Shows progress for long-running operations"
    bl_options = {'REGISTER'}

    operation_name: StringProperty(
        name="Operation",
        description="Name of the operation",
        default="Processing..."
    )

    progress: IntProperty(
        name="Progress",
        description="Progress percentage",
        default=0,
        min=0,
        max=100
    )

    def execute(self, context):
        # TODO: Implement progress dialog logic
        return {'FINISHED'}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

class KORVIX_OT_error_dialog(Operator):
    """Error dialog for displaying errors"""
    bl_idname = "korvix.error_dialog"
    bl_label = "Error"
    bl_description = "Display error message"
    bl_options = {'REGISTER'}

    error_message: StringProperty(
        name="Error Message",
        description="Error message to display",
        default=""
    )

    error_code: StringProperty(
        name="Error Code",
        description="Error code",
        default=""
    )

    def execute(self, context):
        return {'FINISHED'}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

class KORVIX_OT_show_error_log(Operator):
    """Show error log dialog"""
    bl_idname = "korvix.show_error_log"
    bl_label = "Error Log"
    bl_description = "Show error log"
    bl_options = {'REGISTER'}

    def execute(self, context):
        # Best-effort: open the shared log file in Blender's Text Editor (if available)
        try:
            error_handler = ErrorHandler()
            log_file = None
            try:
                log_file = error_handler._get_log_file_path()  # internal helper (best effort)
            except Exception:
                log_file = None

            if not log_file or not os.path.exists(log_file):
                self.report({'INFO'}, "No error log found yet")
                return {'FINISHED'}

            bpy.ops.text.open(filepath=log_file)
            self.report({'INFO'}, "Opened error log in Text Editor")
            return {'FINISHED'}
        except Exception as e:
            ErrorHandler().handle_error(f"Failed to open error log: {e}")
            self.report({'ERROR'}, f"Failed to open error log: {e}")
            return {'CANCELLED'}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

class KORVIX_OT_copy_error_log(Operator):
    """Copy error log to clipboard"""
    bl_idname = "korvix.copy_error_log"
    bl_label = "Copy Error Log"
    bl_description = "Copy error log to clipboard"
    bl_options = {'REGISTER'}

    def execute(self, context):
        error_handler = ErrorHandler()
        log_text = error_handler.copy_error_log()
        self.report({'INFO'}, "Error log copied to clipboard")
        return {'FINISHED'}

class KORVIX_OT_clear_errors(Operator):
    """Clear all errors"""
    bl_idname = "korvix.clear_errors"
    bl_label = "Clear Errors"
    bl_description = "Clear all error messages"
    bl_options = {'REGISTER'}

    def execute(self, context):
        error_handler = ErrorHandler()
        error_handler.clear_logs()
        self.report({'INFO'}, "Errors cleared")
        return {'FINISHED'}

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

class KORVIX_OT_check_registry(Operator):
    """Check registry key and display path"""
    bl_idname = "korvix.check_registry"
    bl_label = "Check Registry Key"
    bl_description = "Read shared folder path from Windows Registry and display it"
    bl_options = {'REGISTER'}

    def execute(self, context):
        from ..utils.registry_config import RegistryConfig
        
        # Scene property should be registered in register() function
        # Just use it here
        if not hasattr(bpy.types.Scene, 'korvix_registry_path'):
            self.report({'ERROR'}, "Scene property not registered. Please restart Blender or reload the add-on.")
            return {'CANCELLED'}
        
        registry_config = RegistryConfig()
        path, message = registry_config.read_shared_folder()
        
        if path:
            # Validate the path
            is_valid, validation_message = registry_config.validate_shared_folder(path)
            if is_valid:
                context.scene.korvix_registry_path = path
                self.report({'INFO'}, f"Registry key found and valid: {path}")
            else:
                context.scene.korvix_registry_path = f"{path} (INVALID: {validation_message})"
                self.report({'WARNING'}, f"Registry key found but path is invalid: {path} - {validation_message}")
        else:
            context.scene.korvix_registry_path = f"Not found: {message}"
            self.report({'WARNING'}, f"Registry key not found: {message}")
        
        # Force UI refresh
        for area in context.screen.areas:
            area.tag_redraw()
        
        return {'FINISHED'}

class KORVIX_OT_start_bridge(Operator):
    """Start bridge connection"""
    bl_idname = "korvix.start_bridge"
    bl_label = "Start Bridge"
    bl_description = "Start bridge to Korvix3D software and check creator status"
    bl_options = {'REGISTER'}

    def execute(self, context):
        from ..core.bridge_manager import bridge_manager
        from ..utils.registry_config import RegistryConfig
        from ..preferences.addon_preferences import get_addon_preferences
        import platform
        
        # Step 1: Resolve shared folder (Windows registry is source of truth)
        registry_config = RegistryConfig()
        shared_folder = None
        error_message = None
        is_windows = platform.system() == 'Windows'
        
        # Always try registry first.
        path, message = registry_config.read_shared_folder()
        if path:
            is_valid, validation_message = registry_config.validate_shared_folder(path)
            if is_valid:
                shared_folder = path
                # Store in scene property for UI display
                if not hasattr(context.scene, 'korvix_registry_path'):
                    from bpy.props import StringProperty
                    bpy.types.Scene.korvix_registry_path = StringProperty(default="")
                context.scene.korvix_registry_path = path
            else:
                error_message = (
                    f"Invalid Korvix3D directory from system configuration: {validation_message}\n\n"
                    "Please open Korvix3D software Settings and fix the Korvix3D Directory."
                )
        else:
            if is_windows:
                # On Windows, registry is the only supported configuration source.
                error_message = (
                    "Korvix3D Directory is not configured.\n\n"
                    "Please:\n"
                    "1. Start Korvix3D software\n"
                    "2. Go to Settings → Download Settings\n"
                    "3. Set Korvix3D Directory\n"
                    "4. Restart the bridge"
                )
            else:
                # Non-Windows fallback: allow using add-on preferences.
                try:
                    prefs = get_addon_preferences()
                    if prefs and getattr(prefs, 'shared_folder', '').strip():
                        is_valid, validation_message = registry_config.validate_shared_folder(prefs.shared_folder)
                        if is_valid:
                            shared_folder = prefs.shared_folder
                        else:
                            error_message = f"Invalid shared folder in add-on preferences: {validation_message}"
                except Exception as e:
                    print(f"Warning: Could not access preferences: {e}")
        
        # If still no valid path, show error
        if not shared_folder:
            if not error_message:
                error_message = (
                    "Shared folder path not configured.\n\n"
                    "Please configure it and try again."
                )
            
            # Show error dialog
            self.report({'ERROR'}, error_message)
            ErrorHandler().handle_error(error_message)
            return {'CANCELLED'}
        
        # Step 2: Start bridge (will check folders and request creator status)
        try:
            bridge_manager.start(shared_folder)
            self.report({'INFO'}, f"Starting bridge. Checking creator status...")
            
            # Force UI refresh to show creator check status
            for area in context.screen.areas:
                area.tag_redraw()
                
            return {'FINISHED'}
        except Exception as e:
            ErrorHandler().handle_error(f"Failed to start bridge: {str(e)}")
            self.report({'ERROR'}, f"Failed to start bridge: {str(e)}")
            return {'CANCELLED'}

class KORVIX_OT_stop_bridge(Operator):
    """Stop bridge connection"""
    bl_idname = "korvix.stop_bridge"
    bl_label = "Stop Bridge"
    bl_description = "Stop bridge connection"
    bl_options = {'REGISTER'}

    def execute(self, context):
        from ..core.bridge_manager import bridge_manager
        
        try:
            bridge_manager.stop()
            self.report({'INFO'}, "Bridge stopped")
            return {'FINISHED'}
        except Exception as e:
            ErrorHandler().handle_error(f"Failed to stop bridge: {str(e)}")
            self.report({'ERROR'}, f"Failed to stop bridge: {str(e)}")
            return {'CANCELLED'}

def register():
    """Register dialog operators"""
    # Register scene property first (before operators that use it)
    if not hasattr(bpy.types.Scene, 'korvix_registry_path'):
        from bpy.props import StringProperty
        bpy.types.Scene.korvix_registry_path = StringProperty(
            name="Korvix Registry Path",
            description="Shared folder path from Windows Registry",
            default=""
        )
    
    # Register operators
    bpy.utils.register_class(KORVIX_OT_export_dialog)
    bpy.utils.register_class(KORVIX_OT_progress_dialog)
    bpy.utils.register_class(KORVIX_OT_error_dialog)
    bpy.utils.register_class(KORVIX_OT_show_error_log)
    bpy.utils.register_class(KORVIX_OT_copy_error_log)
    bpy.utils.register_class(KORVIX_OT_clear_errors)
    bpy.utils.register_class(KORVIX_OT_check_registry)
    bpy.utils.register_class(KORVIX_OT_start_bridge)
    bpy.utils.register_class(KORVIX_OT_stop_bridge)

def unregister():
    """Unregister dialog operators"""
    bpy.utils.unregister_class(KORVIX_OT_stop_bridge)
    bpy.utils.unregister_class(KORVIX_OT_start_bridge)
    bpy.utils.unregister_class(KORVIX_OT_check_registry)
    bpy.utils.unregister_class(KORVIX_OT_clear_errors)
    bpy.utils.unregister_class(KORVIX_OT_copy_error_log)
    bpy.utils.unregister_class(KORVIX_OT_show_error_log)
    bpy.utils.unregister_class(KORVIX_OT_error_dialog)
    bpy.utils.unregister_class(KORVIX_OT_progress_dialog)
    bpy.utils.unregister_class(KORVIX_OT_export_dialog)
    
    # Cleanup scene property
    if hasattr(bpy.types.Scene, 'korvix_registry_path'):
        del bpy.types.Scene.korvix_registry_path

