"""
Status panel for Korvix3D Blender Add-on
Displays status indicators, errors, and progress
"""

import bpy
from bpy.types import Panel
from ..core.bridge_manager import bridge_manager
from ..core.error_handler import ErrorHandler

class KORVIX_PT_status_panel(Panel):
    """Status panel for Korvix3D Bridge"""
    bl_label = "Status & Errors"
    bl_idname = "KORVIX_PT_status_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Korvix3D"
    bl_parent_id = "KORVIX_PT_main_panel"

    def draw(self, context):
        layout = self.layout
        
        # Export status
        self.draw_export_status(layout, context)
        
        # Import status
        self.draw_import_status(layout, context)
        
        # Error display
        self.draw_error_display(layout, context)

    def draw_export_status(self, layout, context):
        """Draw export status"""
        if hasattr(context.scene, 'korvix') and context.scene.korvix.export_status != 'IDLE':
            box = layout.box()
            box.label(text="Export Status", icon='EXPORT')
            
            # Progress bar is now shown in 3D viewport overlay, not in UI panel
            # Only show status messages
            if context.scene.korvix.export_status == 'SUCCESS':
                box.label(text="Export completed!", icon='CHECKMARK')
            elif context.scene.korvix.export_status == 'ERROR':
                box.label(text="Export failed!", icon='ERROR')
            elif context.scene.korvix.export_status == 'EXPORTING':
                # Show brief message that progress is in viewport
                box.label(text="Exporting... (see viewport)", icon='TIME')

    def draw_import_status(self, layout, context):
        """Draw import status"""
        if hasattr(context.scene, 'korvix') and context.scene.korvix.import_status != 'IDLE':
            box = layout.box()
            box.label(text="Import Status", icon='IMPORT')
            
            # Progress bar removed from UI panel (keeping import progress for now, can be updated later)
            row = box.row()
            row.prop(context.scene.korvix, "import_progress", text="Progress")
            
            if context.scene.korvix.import_status == 'SUCCESS':
                box.label(text="Import completed!", icon='CHECKMARK')
            elif context.scene.korvix.import_status == 'ERROR':
                box.label(text="Import failed!", icon='ERROR')

    def draw_error_display(self, layout, context):
        """Draw error display"""
        if not hasattr(context.scene, 'korvix'):
            return

        korvix = context.scene.korvix
        last_error = getattr(korvix, "last_error", "")
        has_error = bool(getattr(korvix, "has_error", False))
        last_success = getattr(korvix, "last_success", "")
        
        # Show errors with actions
        if has_error and last_error:
            box = layout.box()
            box.alert = True
            box.label(text="Errors", icon='ERROR')
            box.label(text=last_error)
            
            col = box.column()
            col.operator("korvix.show_error_log", text="View Error Log")
            col.operator("korvix.copy_error_log", text="Copy Error Log")
            col.operator("korvix.clear_errors", text="Clear Errors")
        
        # Show last success
        elif last_success:
            box = layout.box()
            box.label(text="Last Success", icon='CHECKMARK')
            box.label(text=last_success)
        
        # Show "Nothing to show" when no errors or successes
        else:
            box = layout.box()
            box.label(text="Nothing to show", icon='INFO')

class KORVIX_PT_debug_panel(Panel):
    """Debug panel for Korvix3D Bridge"""
    bl_label = "Debug Info"
    bl_idname = "KORVIX_PT_debug_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Korvix3D"
    bl_parent_id = "KORVIX_PT_main_panel"

    @classmethod
    def poll(cls, context):
        # Only show in debug mode
        return bpy.app.debug

    def draw(self, context):
        layout = self.layout
        
        # Bridge status
        box = layout.box()
        box.label(text="Bridge Status", icon='INFO')
        
        status = bridge_manager.get_status()
        for key, value in status.items():
            box.label(text=f"{key}: {value}")
        
        # File watcher status
        if bridge_manager.file_watcher:
            box = layout.box()
            box.label(text="File Watcher", icon='FILE_REFRESH')
            box.label(text=f"Active: {bridge_manager.file_watcher.is_active()}")
            box.label(text=f"Watching: {bridge_manager.file_watcher.watch_folder}")
        
        # Error log
        error_handler = ErrorHandler()
        if error_handler.has_errors():
            box = layout.box()
            box.label(text="Recent Errors", icon='ERROR')
            
            for error in error_handler.get_error_log()[-5:]:
                box.label(text=f"[{error['timestamp']}] {error['message']}")
        
        # Success log
        if error_handler.get_success_log():
            box = layout.box()
            box.label(text="Recent Successes", icon='CHECKMARK')
            
            for success in error_handler.get_success_log()[-5:]:
                box.label(text=f"[{success['timestamp']}] {success['message']}")

def register():
    """Register status panels"""
    bpy.utils.register_class(KORVIX_PT_status_panel)
    bpy.utils.register_class(KORVIX_PT_debug_panel)

def unregister():
    """Unregister status panels"""
    bpy.utils.unregister_class(KORVIX_PT_debug_panel)
    bpy.utils.unregister_class(KORVIX_PT_status_panel)

