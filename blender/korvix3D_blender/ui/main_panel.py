"""
Main panel for Korvix3D Blender Add-on
Primary interface for export and import operations
"""

import bpy
from bpy.types import Panel
from ..core.bridge_manager import bridge_manager
from .icon_utils import get_custom_icon, has_custom_icon

def _get_icon(icon_id, fallback_icon):
    """Get custom icon if available, otherwise return fallback built-in icon"""
    # For now, Blender's icon system requires compiled icon sets
    # So we'll use built-in icons but keep the infrastructure for future custom icons
    # When custom icons are properly registered with Blender's icon system, this can be updated
    if has_custom_icon(icon_id):
        # Custom icon available - for now still use fallback until icon system is fully integrated
        # In the future, this would return the custom icon ID
        return fallback_icon
    return fallback_icon

class KORVIX_PT_main_panel(Panel):
    """Main Korvix3D Bridge panel"""
    bl_label = "Korvix3D Bridge"
    bl_idname = "KORVIX_PT_main_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Korvix3D"

    def draw(self, context):
        layout = self.layout
        
        # Check dependencies first
        try:
            import requests
            deps_available = True
        except ImportError:
            deps_available = False
            box = layout.box()
            box.alert = True
            box.label(text="Missing Dependencies", icon='ERROR')
            box.operator("korvix.install_dependencies", text="Install Dependencies")
            return
        
        # Connection section - simplified
        box = layout.box()
        if bridge_manager.is_running:
            connection_row = box.row()
            connection_row.label(text="Bridge Live", icon='CHECKMARK')
            connection_row.operator("korvix.stop_bridge", text="", icon='X')
            
            # Show creator status
            status = bridge_manager.get_status()
            creator_check_pending = status.get('creator_check_pending', False)
            is_creator = status.get('is_creator', False)
            creator_check_error = status.get('creator_check_error', None)
            
            if creator_check_pending:
                box.label(text="Checking creator status...", icon='TIME')
            elif creator_check_error == "timeout":
                error_icon = _get_icon('KORVIX_ERROR', 'ERROR')
                box.label(text="Unable to verify creator status", icon=error_icon)
            elif is_creator:
                success_icon = _get_icon('KORVIX_SUCCESS', 'CHECKMARK')
                box.label(text="Creator (export enabled)", icon=success_icon)
            else:
                box.label(text="Non Creator (export requires Creator profile)", icon='LOCKED')
        else:
            box.operator("korvix.start_bridge", text="Start Bridge", icon='PLAY')
        
        # Only show export/import sections if bridge is running
        if bridge_manager.is_running:
            # Export section
            self.draw_export_section(layout, context)
            
            # Import section
            self.draw_import_section(layout, context)

    def draw_export_section(self, layout, context):
        """Draw export section - only for creators"""
        box = layout.box()
        export_icon = _get_icon('KORVIX_EXPORT', 'EXPORT')
        box.label(text="Export to Korvix3D", icon=export_icon)
        
        # Check creator status
        from ..core.bridge_manager import bridge_manager
        status = bridge_manager.get_status()
        is_creator = status.get('is_creator', False)
        creator_check_pending = status.get('creator_check_pending', False)
        creator_check_error = status.get('creator_check_error', None)
        
        if creator_check_pending:
            # Waiting for creator status response
            col = box.column()
            col.label(text="Checking creator status...", icon='TIME')
            # Don't show export button while checking
        elif creator_check_error == "timeout":
            col = box.column()
            col.label(text="Unable to verify creator status", icon='ERROR')
            col.label(text="Please ensure Korvix3D is running", icon='INFO')
            row = col.row()
            row.operator("korvix.retry_creator_check", text="Retry", icon='FILE_REFRESH')
            row.operator("korvix.diagnose_creator_check", text="Diagnose", icon='CONSOLE')
        elif is_creator:
            # Creator profile - show export button (GLB auto-exports alongside .blend)
            col = box.column()
            export_icon = _get_icon('KORVIX_EXPORT', 'EXPORT')
            col.operator("korvix.export_selected", text="Export Selected", icon=export_icon)
        else:
            # Not a creator - show message only (no export button)
            col = box.column()
            col.enabled = False
            col.label(text="Export requires Creator profile", icon='INFO')
            col.label(text="Apply for Creator profile in Korvix3D to export", icon='LOCKED')

    def draw_import_section(self, layout, context):
        """Draw import section"""
        box = layout.box()
        import_icon = _get_icon('KORVIX_IMPORT', 'IMPORT')
        box.label(text="Import from Korvix3D", icon=import_icon)
        
        # Import options
        col = box.column()
        col.operator("korvix.check_imports", text="Check for Imports", icon='FILE_REFRESH')
        
        # Auto import toggle
        if hasattr(context.scene, 'korvix'):
            row = col.row()
            row.prop(context.scene.korvix, "auto_import_enabled", text="Auto Import")
            row.operator("korvix.auto_import_toggle", text="", icon='CHECKMARK' if context.scene.korvix.auto_import_enabled else 'X')
        
        # Import queue info
        if hasattr(context.scene, 'korvix') and context.scene.korvix.import_queue_count > 0:
            box = layout.box()
            box.label(text=f"Pending Imports: {context.scene.korvix.import_queue_count}", icon='INFO')
            
            col = box.column()
            import_icon = _get_icon('KORVIX_IMPORT', 'IMPORT')
            col.operator("korvix.import_all_pending", text="Import All Pending", icon=import_icon)
            col.operator("korvix.clear_import_queue", text="Clear Queue", icon='TRASH')

def register():
    """Register main panel"""
    bpy.utils.register_class(KORVIX_PT_main_panel)

def unregister():
    """Unregister main panel"""
    bpy.utils.unregister_class(KORVIX_PT_main_panel)
