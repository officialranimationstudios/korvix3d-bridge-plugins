"""
Import operators for Korvix3D Blender Add-on
Handles automatic and manual import operations from Korvix3D software
"""

import bpy
import os
import time
from bpy.types import Operator
from bpy.props import StringProperty, BoolProperty
from ..core.bridge_manager import bridge_manager
from ..core.error_handler import ErrorHandler

class KORVIX_OT_check_imports(Operator):
    """Check for new assets to import from Korvix3D software"""
    bl_idname = "korvix.check_imports"
    bl_label = "Check for Imports"
    bl_description = "Check for new assets exported from Korvix3D software"
    bl_options = {'REGISTER'}

    def execute(self, context):
        if not bridge_manager.is_running:
            self.report({'ERROR'}, "Bridge not running. Please check connection.")
            return {'CANCELLED'}

        try:
            # Check for pending import messages
            messages_folder = f"{bridge_manager.shared_folder}/blender/{bridge_manager.blender_version}/messages/to_blender"
            if os.path.exists(messages_folder):
                message_files = [f for f in os.listdir(messages_folder) if f.endswith('.json')]
                if message_files:
                    self.report({'INFO'}, f"Found {len(message_files)} pending imports")
                    # Process messages
                    from ..core.message_handler import MessageHandler
                    handler = bridge_manager.message_handler
                    for message_file in message_files:
                        handler.process_import_message(os.path.join(messages_folder, message_file))
                else:
                    self.report({'INFO'}, "No pending imports found")
            else:
                self.report({'WARNING'}, "Messages folder not found")
                
            return {'FINISHED'}
        except Exception as e:
            ErrorHandler().handle_error(f"Check imports failed: {str(e)}")
            self.report({'ERROR'}, f"Check imports failed: {str(e)}")
            return {'CANCELLED'}

class KORVIX_OT_import_asset(Operator):
    """Import specific asset from Korvix3D software"""
    bl_idname = "korvix.import_asset"
    bl_label = "Import Asset"
    bl_description = "Import specific asset from Korvix3D software"
    bl_options = {'REGISTER', 'UNDO'}

    asset_id: StringProperty(
        name="Asset ID",
        description="ID of the asset to import",
        default=""
    )

    def execute(self, context):
        if not bridge_manager.is_running:
            self.report({'ERROR'}, "Bridge not running. Please check connection.")
            return {'CANCELLED'}

        if not self.asset_id:
            self.report({'ERROR'}, "Asset ID required")
            return {'CANCELLED'}

        try:
            try:
                if hasattr(context.scene, 'korvix'):
                    context.scene.korvix.import_status = 'IMPORTING'
                    context.scene.korvix.import_progress = 10.0
            except Exception:
                pass

            # Look for asset file
            imports_folder = f"{bridge_manager.shared_folder}/blender/{bridge_manager.blender_version}/imports"
            asset_file = self.find_asset_file(imports_folder, self.asset_id)
            
            if asset_file and os.path.exists(asset_file):
                # Import the asset (source .blend only)
                file_ext = os.path.splitext(asset_file)[1].lower()
                if file_ext == '.blend':
                    # For native .blend files, append objects to current scene
                    # This preserves user's current work and adds the asset
                    try:
                        # Use bpy.data.libraries.load to read and append objects
                        with bpy.data.libraries.load(asset_file, link=False) as (data_from, data_to):
                            # Append all objects
                            data_to.objects = data_from.objects
                        
                        # Link appended objects to current scene
                        appended_count = 0
                        for obj in data_to.objects:
                            if obj is not None:
                                # Link to current scene's active collection
                                bpy.context.collection.objects.link(obj)
                                # Select the imported object
                                obj.select_set(True)
                                appended_count += 1
                        
                        if appended_count == 0:
                            self.report({'WARNING'}, "No objects found in blend file to append")
                    except Exception as e:
                        ErrorHandler().handle_error(f"Failed to append objects from blend file: {e}")
                        self.report({'ERROR'}, f"Failed to append blend file: {str(e)}")
                        return {'CANCELLED'}
                else:
                    self.report({'ERROR'}, f"Unsupported file type: {file_ext} (only .blend supported)")
                    return {'CANCELLED'}
                self.report({'INFO'}, f"Imported asset: {self.asset_id}")
                try:
                    if hasattr(context.scene, 'korvix'):
                        context.scene.korvix.import_status = 'SUCCESS'
                        context.scene.korvix.import_progress = 100.0
                        context.scene.korvix.last_import_time = time.time()
                except Exception:
                    pass
                return {'FINISHED'}
            else:
                try:
                    if hasattr(context.scene, 'korvix'):
                        context.scene.korvix.import_status = 'ERROR'
                        context.scene.korvix.import_progress = 0.0
                except Exception:
                    pass
                self.report({'ERROR'}, f"Asset file not found: {self.asset_id}")
                return {'CANCELLED'}
        except Exception as e:
            ErrorHandler().handle_error(f"Import asset failed: {str(e)}")
            try:
                if hasattr(context.scene, 'korvix'):
                    context.scene.korvix.import_status = 'ERROR'
                    context.scene.korvix.import_progress = 0.0
            except Exception:
                pass
            self.report({'ERROR'}, f"Import asset failed: {str(e)}")
            return {'CANCELLED'}

    def find_asset_file(self, imports_folder, asset_id):
        """Find asset file by ID"""
        # Source .blend only
        preferred_exts = ['.blend']

        # Prefer searching within the asset folder if it exists.
        candidate_root = os.path.join(imports_folder, asset_id)
        search_root = candidate_root if os.path.isdir(candidate_root) else imports_folder

        matches = []
        for root, dirs, files in os.walk(search_root):
            for file in files:
                lower = file.lower()
                # Best-effort: match by folder name or filename containing asset_id.
                if asset_id not in root and asset_id not in file:
                    continue

                for idx, ext in enumerate(preferred_exts):
                    if lower.endswith(ext):
                        full = os.path.join(root, file)
                        try:
                            mtime = os.path.getmtime(full)
                        except Exception:
                            mtime = 0
                        matches.append((idx, -mtime, full))
                        break

        if not matches:
            return None

        matches.sort()
        return matches[0][2]

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

class KORVIX_OT_import_all_pending(Operator):
    """Import all pending assets from Korvix3D software"""
    bl_idname = "korvix.import_all_pending"
    bl_label = "Import All Pending"
    bl_description = "Import all pending assets from Korvix3D software"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        if not bridge_manager.is_running:
            self.report({'ERROR'}, "Bridge not running. Please check connection.")
            return {'CANCELLED'}

        try:
            try:
                if hasattr(context.scene, 'korvix'):
                    context.scene.korvix.import_status = 'IMPORTING'
                    context.scene.korvix.import_progress = 5.0
            except Exception:
                pass

            # Check for pending import messages
            messages_folder = f"{bridge_manager.shared_folder}/blender/{bridge_manager.blender_version}/messages/to_blender"
            if not os.path.exists(messages_folder):
                self.report({'WARNING'}, "Messages folder not found")
                return {'CANCELLED'}

            message_files = [f for f in os.listdir(messages_folder) if f.endswith('.json')]
            if not message_files:
                self.report({'INFO'}, "No pending imports found")
                return {'FINISHED'}

            # Process all messages
            from ..core.message_handler import MessageHandler
            handler = MessageHandler()
            imported_count = 0
            
            for message_file in message_files:
                try:
                    handler.process_import_message(os.path.join(messages_folder, message_file))
                    imported_count += 1
                except Exception as e:
                    ErrorHandler().handle_error(f"Failed to import {message_file}: {str(e)}")

            self.report({'INFO'}, f"Imported {imported_count} assets")
            try:
                if hasattr(context.scene, 'korvix'):
                    context.scene.korvix.import_status = 'SUCCESS'
                    context.scene.korvix.import_progress = 100.0
                    context.scene.korvix.last_import_time = time.time()
            except Exception:
                pass
            return {'FINISHED'}
        except Exception as e:
            ErrorHandler().handle_error(f"Import all pending failed: {str(e)}")
            try:
                if hasattr(context.scene, 'korvix'):
                    context.scene.korvix.import_status = 'ERROR'
                    context.scene.korvix.import_progress = 0.0
            except Exception:
                pass
            self.report({'ERROR'}, f"Import all pending failed: {str(e)}")
            return {'CANCELLED'}

class KORVIX_OT_clear_import_queue(Operator):
    """Clear the import queue"""
    bl_idname = "korvix.clear_import_queue"
    bl_label = "Clear Import Queue"
    bl_description = "Clear all pending imports from the queue"
    bl_options = {'REGISTER'}

    def execute(self, context):
        if not bridge_manager.is_running:
            self.report({'ERROR'}, "Bridge not running. Please check connection.")
            return {'CANCELLED'}

        try:
            messages_folder = f"{bridge_manager.shared_folder}/blender/{bridge_manager.blender_version}/messages/to_blender"
            if os.path.exists(messages_folder):
                message_files = [f for f in os.listdir(messages_folder) if f.endswith('.json')]
                for message_file in message_files:
                    try:
                        os.remove(os.path.join(messages_folder, message_file))
                    except Exception as e:
                        ErrorHandler().handle_error(f"Failed to remove message '{message_file}': {e}")
                self.report({'INFO'}, f"Cleared {len(message_files)} pending imports")
            else:
                self.report({'WARNING'}, "Messages folder not found")
            return {'FINISHED'}
        except Exception as e:
            ErrorHandler().handle_error(f"Clear import queue failed: {str(e)}")
            self.report({'ERROR'}, f"Clear import queue failed: {str(e)}")
            return {'CANCELLED'}

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

class KORVIX_OT_auto_import_toggle(Operator):
    """Toggle automatic import on/off"""
    bl_idname = "korvix.auto_import_toggle"
    bl_label = "Toggle Auto Import"
    bl_description = "Toggle automatic import of assets from Korvix3D software"
    bl_options = {'REGISTER'}

    def execute(self, context):
        if not hasattr(context.scene, 'korvix'):
            self.report({'ERROR'}, "Scene properties not initialized")
            return {'CANCELLED'}

        # Toggle auto import
        context.scene.korvix.auto_import_enabled = not context.scene.korvix.auto_import_enabled
        
        status = "enabled" if context.scene.korvix.auto_import_enabled else "disabled"
        self.report({'INFO'}, f"Auto import {status}")
        return {'FINISHED'}

class KORVIX_OT_retry_creator_check(Operator):
    """Retry creator status check"""
    bl_idname = "korvix.retry_creator_check"
    bl_label = "Retry Creator Check"
    bl_description = "Retry checking creator account status"
    bl_options = {'REGISTER'}

    def execute(self, context):
        if not bridge_manager.is_running:
            self.report({'ERROR'}, "Bridge not running. Please check connection.")
            return {'CANCELLED'}

        try:
            bridge_manager.retry_creator_check()
            self.report({'INFO'}, "Retrying creator status check...")
            return {'FINISHED'}
        except Exception as e:
            ErrorHandler().handle_error(f"Retry creator check failed: {str(e)}")
            self.report({'ERROR'}, f"Retry failed: {str(e)}")
            return {'CANCELLED'}

class KORVIX_OT_diagnose_creator_check(Operator):
    """Diagnose creator check communication"""
    bl_idname = "korvix.diagnose_creator_check"
    bl_label = "Diagnose Creator Check"
    bl_description = "Check if creator check request/response files exist"
    bl_options = {'REGISTER'}

    def execute(self, context):
        if not bridge_manager.is_running:
            self.report({'ERROR'}, "Bridge not running")
            return {'CANCELLED'}

        try:
            import glob
            diagnostics = []
            
            # Check request folder
            request_folder = f"{bridge_manager.shared_folder}/blender/{bridge_manager.blender_version}/messages/to_software"
            if os.path.exists(request_folder):
                request_files = glob.glob(os.path.join(request_folder, "*_creator_check.json"))
                diagnostics.append(f"Request folder: {request_folder}")
                diagnostics.append(f"Request files found: {len(request_files)}")
                if request_files:
                    # Show most recent
                    request_files.sort(key=os.path.getmtime, reverse=True)
                    for f in request_files[:3]:
                        mtime = os.path.getmtime(f)
                        diagnostics.append(f"  - {os.path.basename(f)} (modified: {time.ctime(mtime)})")
            else:
                diagnostics.append(f"Request folder does NOT exist: {request_folder}")
            
            # Check response folder
            response_folder = f"{bridge_manager.shared_folder}/blender/{bridge_manager.blender_version}/messages/to_blender"
            if os.path.exists(response_folder):
                response_files = glob.glob(os.path.join(response_folder, "*_creator_check_response.json"))
                all_json = glob.glob(os.path.join(response_folder, "*.json"))
                diagnostics.append(f"\nResponse folder: {response_folder}")
                diagnostics.append(f"Response files found: {len(response_files)}")
                diagnostics.append(f"All JSON files: {len(all_json)}")
                if response_files:
                    response_files.sort(key=os.path.getmtime, reverse=True)
                    for f in response_files[:3]:
                        mtime = os.path.getmtime(f)
                        diagnostics.append(f"  - {os.path.basename(f)} (modified: {time.ctime(mtime)})")
            else:
                diagnostics.append(f"\nResponse folder does NOT exist: {response_folder}")
            
            # Print to console
            print("\n[Korvix3D] Creator Check Diagnostics:")
            print("=" * 50)
            for line in diagnostics:
                print(line)
            print("=" * 50)
            
            # Show in UI
            self.report({'INFO'}, f"Diagnostics printed to console. Check Blender console for details.")
            return {'FINISHED'}
        except Exception as e:
            ErrorHandler().handle_error(f"Diagnostics failed: {str(e)}")
            self.report({'ERROR'}, f"Diagnostics failed: {str(e)}")
            return {'CANCELLED'}

def register():
    """Register import operators"""
    bpy.utils.register_class(KORVIX_OT_check_imports)
    bpy.utils.register_class(KORVIX_OT_import_asset)
    bpy.utils.register_class(KORVIX_OT_import_all_pending)
    bpy.utils.register_class(KORVIX_OT_clear_import_queue)
    bpy.utils.register_class(KORVIX_OT_auto_import_toggle)
    bpy.utils.register_class(KORVIX_OT_retry_creator_check)
    bpy.utils.register_class(KORVIX_OT_diagnose_creator_check)

def unregister():
    """Unregister import operators"""
    # Safe unregistration (avoid runtime errors if partially registered)
    for cls in (
        KORVIX_OT_diagnose_creator_check,
        KORVIX_OT_retry_creator_check,
        KORVIX_OT_auto_import_toggle,
        KORVIX_OT_clear_import_queue,
        KORVIX_OT_import_all_pending,
        KORVIX_OT_import_asset,
        KORVIX_OT_check_imports,
    ):
        try:
            bpy.utils.unregister_class(cls)
        except Exception:
            pass

