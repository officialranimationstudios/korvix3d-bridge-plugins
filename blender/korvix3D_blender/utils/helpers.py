"""
Helper functions for Korvix3D Blender Add-on
Contains utility functions and common operations
"""

import bpy
import os
import json
from typing import Dict, List, Any, Optional
from pathlib import Path

class KorvixHelpers:
    """Helper functions for Korvix3D add-on"""
    
    @staticmethod
    def get_addon_preferences():
        """Get add-on preferences"""
        return bpy.context.preferences.addons[__package__].preferences
    
    @staticmethod
    def show_message(message: str, type: str = 'INFO'):
        """Show message to user"""
        if type == 'ERROR':
            bpy.context.window_manager.popup_menu(
                lambda self, context: self.layout.label(text=message),
                title="Error",
                icon='ERROR'
            )
        elif type == 'WARNING':
            bpy.context.window_manager.popup_menu(
                lambda self, context: self.layout.label(text=message),
                title="Warning",
                icon='ERROR'
            )
        else:
            bpy.context.window_manager.popup_menu(
                lambda self, context: self.layout.label(text=message),
                title="Info",
                icon='INFO'
            )
    
    @staticmethod
    def get_selected_objects() -> List[bpy.types.Object]:
        """Get list of selected objects"""
        return [obj for obj in bpy.context.selected_objects]
    
    @staticmethod
    def get_selected_collections() -> List[bpy.types.Collection]:
        """Get list of selected collections"""
        return [col for col in bpy.context.selected_ids if isinstance(col, bpy.types.Collection)]
    
    @staticmethod
    def get_scene_info() -> Dict[str, Any]:
        """Get information about current scene"""
        scene = bpy.context.scene
        return {
            'name': scene.name,
            'frame_start': scene.frame_start,
            'frame_end': scene.frame_end,
            'frame_current': scene.frame_current,
            'objects_count': len(scene.objects),
            'collections_count': len(scene.collection.children),
            'materials_count': len(bpy.data.materials),
            'textures_count': len(bpy.data.textures),
            'images_count': len(bpy.data.images)
        }
    
    @staticmethod
    def format_file_size(size_bytes: int) -> str:
        """Format file size in human readable format"""
        if size_bytes == 0:
            return "0 B"
        
        size_names = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        
        return f"{size_bytes:.1f} {size_names[i]}"
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Sanitize filename for safe use"""
        # Remove invalid characters
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        
        # Remove leading/trailing spaces and dots
        filename = filename.strip(' .')
        
        # Ensure filename is not empty
        if not filename:
            filename = "untitled"
        
        return filename
    
    @staticmethod
    def get_asset_name_from_selection() -> str:
        """Generate asset name from selected objects"""
        selected = KorvixHelpers.get_selected_objects()
        
        if not selected:
            return "scene"
        elif len(selected) == 1:
            return KorvixHelpers.sanitize_filename(selected[0].name)
        else:
            return f"selection_{len(selected)}_objects"
    
    @staticmethod
    def create_asset_preview() -> Optional[str]:
        """Create preview image for asset"""
        try:
            # Set up viewport for rendering
            bpy.context.scene.render.engine = 'BLENDER_EEVEE'
            bpy.context.scene.render.resolution_x = 512
            bpy.context.scene.render.resolution_y = 512
            
            # Set camera to view selected objects
            if bpy.context.selected_objects:
                bpy.ops.view3d.camera_to_view_selected()
            
            # Render preview
            preview_path = KorvixHelpers.create_temp_file('preview_', '.png')
            bpy.context.scene.render.filepath = preview_path
            bpy.ops.render.render(write_still=True)
            
            return preview_path
        except Exception as e:
            print(f"Failed to create preview: {str(e)}")
            return None
    
    @staticmethod
    def create_temp_file(prefix: str = 'korvix_', suffix: str = '.tmp') -> str:
        """Create temporary file"""
        import tempfile
        temp_dir = tempfile.gettempdir()
        temp_file = tempfile.NamedTemporaryFile(
            prefix=prefix, 
            suffix=suffix, 
            dir=temp_dir, 
            delete=False
        )
        temp_file.close()
        return temp_file.name
    
    @staticmethod
    def cleanup_temp_file(file_path: str):
        """Clean up temporary file"""
        try:
            if os.path.exists(file_path):
                os.unlink(file_path)
        except Exception as e:
            print(f"Failed to cleanup temp file: {str(e)}")
    
    @staticmethod
    def save_user_data(key: str, data: Any):
        """Save user data to Blender's user preferences"""
        try:
            user_data = bpy.context.preferences.addons[__package__].preferences.get('user_data', {})
            if not isinstance(user_data, dict):
                user_data = {}
            
            user_data[key] = data
            bpy.context.preferences.addons[__package__].preferences['user_data'] = json.dumps(user_data)
        except Exception as e:
            print(f"Failed to save user data: {str(e)}")
    
    @staticmethod
    def load_user_data(key: str, default: Any = None) -> Any:
        """Load user data from Blender's user preferences"""
        try:
            user_data_str = bpy.context.preferences.addons[__package__].preferences.get('user_data', '{}')
            user_data = json.loads(user_data_str)
            return user_data.get(key, default)
        except Exception as e:
            print(f"Failed to load user data: {str(e)}")
            return default
    
    @staticmethod
    def validate_asset_name(name: str) -> bool:
        """Validate asset name"""
        if not name or not name.strip():
            return False
        
        # Check length
        if len(name) > 100:
            return False
        
        # Check for invalid characters
        invalid_chars = '<>:"/\\|?*'
        if any(char in name for char in invalid_chars):
            return False
        
        return True
    
    @staticmethod
    def parse_tags(tags_string: str) -> List[str]:
        """Parse comma-separated tags string into list"""
        if not tags_string:
            return []
        
        tags = [tag.strip() for tag in tags_string.split(',')]
        return [tag for tag in tags if tag]  # Remove empty tags




