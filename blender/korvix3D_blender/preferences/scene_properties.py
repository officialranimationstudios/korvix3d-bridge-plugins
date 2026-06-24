"""
Scene properties for Korvix3D Blender Add-on
Contains custom properties added to Blender scenes
"""

import bpy
from bpy.props import StringProperty, BoolProperty, IntProperty, FloatProperty, EnumProperty
from bpy.types import PropertyGroup

class KorvixSceneProperties(PropertyGroup):
    """Custom properties for Korvix3D Bridge integration"""
    
    # Export properties
    export_progress: FloatProperty(
        name="Export Progress",
        description="Export progress percentage",
        default=0.0,
        min=0.0,
        max=100.0
    )
    
    export_status: EnumProperty(
        name="Export Status",
        description="Current export status",
        items=[
            ('IDLE', "Idle", "No export operation in progress"),
            ('EXPORTING', "Exporting", "Export operation in progress"),
            ('SUCCESS', "Success", "Export completed successfully"),
            ('ERROR', "Error", "Export operation failed"),
        ],
        default='IDLE'
    )
    
    # Import properties
    import_progress: FloatProperty(
        name="Import Progress",
        description="Import progress percentage",
        default=0.0,
        min=0.0,
        max=100.0
    )
    
    import_status: EnumProperty(
        name="Import Status",
        description="Current import status",
        items=[
            ('IDLE', "Idle", "No import operation in progress"),
            ('IMPORTING', "Importing", "Import operation in progress"),
            ('SUCCESS', "Success", "Import completed successfully"),
            ('ERROR', "Error", "Import operation failed"),
        ],
        default='IDLE'
    )
    
    # Auto import settings
    auto_import_enabled: BoolProperty(
        name="Auto Import Enabled",
        description="Automatically import assets from Korvix3D software",
        default=True
    )
    
    import_queue_count: IntProperty(
        name="Import Queue Count",
        description="Number of assets waiting to be imported",
        default=0,
        min=0
    )
    
    # Last operation timestamps
    last_export_time: FloatProperty(
        name="Last Export Time",
        description="Timestamp of last export",
        default=0.0
    )
    
    last_import_time: FloatProperty(
        name="Last Import Time",
        description="Timestamp of last import",
        default=0.0
    )
    
    # Connection status
    connection_status: EnumProperty(
        name="Connection Status",
        description="Status of connection to Korvix3D software",
        items=[
            ('DISCONNECTED', "Disconnected", "Not connected to Korvix3D software"),
            ('CONNECTED', "Connected", "Connected to Korvix3D software"),
            ('ERROR', "Error", "Connection error"),
        ],
        default='DISCONNECTED'
    )
    
    # Error handling
    has_error: BoolProperty(
        name="Has Error",
        description="Whether there are any errors",
        default=False
    )
    
    last_error: StringProperty(
        name="Last Error",
        description="Last error message",
        default=""
    )
    
    last_success: StringProperty(
        name="Last Success",
        description="Last success message",
        default=""
    )

def register():
    """Register scene properties"""
    bpy.utils.register_class(KorvixSceneProperties)
    bpy.types.Scene.korvix = bpy.props.PointerProperty(type=KorvixSceneProperties)

def unregister():
    """Unregister scene properties"""
    del bpy.types.Scene.korvix
    bpy.utils.unregister_class(KorvixSceneProperties)




