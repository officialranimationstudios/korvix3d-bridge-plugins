"""
Message Handler for Korvix3D Blender Add-on
Processes JSON messages between Blender and Korvix3D software
"""

import json
import os
import bpy
import time
from .error_handler import ErrorHandler

class MessageHandler:
    """Handles message processing between Blender and software"""
    
    def __init__(self):
        self.error_handler = ErrorHandler()
        self._ignored_suffix = ".ignored"
    
    def _update_import_queue_count(self, delta):
        """Update import queue count in scene properties"""
        try:
            if hasattr(bpy.context.scene, 'korvix'):
                bpy.context.scene.korvix.import_queue_count = max(0, 
                    bpy.context.scene.korvix.import_queue_count + delta)
        except Exception:
            pass
        
    def process_import_message(self, message_file):
        """Process import message from software"""
        # Normalize path (handle mixed slashes)
        message_file = os.path.normpath(message_file)
        
        if message_file.endswith(self._ignored_suffix) or self._ignored_suffix in os.path.basename(message_file):
            return

        # Check if file exists (may have been processed/deleted by another handler already)
        if not os.path.exists(message_file):
            # This is normal in multi-instance scenarios or race conditions; don't log as error
            return
            
        message = None
        try:
            # Read message with retry (handles partial writes and Windows file locking)
            last_err = None
            for _ in range(8):
                try:
                    with open(message_file, 'r', encoding='utf-8', errors='replace') as f:
                        message = json.load(f)
                    last_err = None
                    break
                except (json.JSONDecodeError, OSError, PermissionError) as e:
                    last_err = e
                    time.sleep(0.1)
            if last_err is not None:
                raise last_err
                
            # Validate message
            ok, reason = self.validate_message(message)
            if not ok:
                self.error_handler.handle_error(f"Invalid message format: {reason}")
                self._quarantine_message(message_file)
                return
                
            # Process based on message type
            mtype = message["type"]
            if mtype == "import_ready":
                self.handle_import_ready(message)
            elif mtype == "export_status":
                self.handle_export_status(message)
            elif mtype == "creator_check_response":
                self.handle_creator_check_response(message)
            else:
                self.error_handler.handle_error(f"Unknown message type: {mtype}")
                self._quarantine_message(message_file)
                return
        except Exception as e:
            self.error_handler.handle_error(f"Failed to process message: {e}")
            self._quarantine_message(message_file)
            return
        finally:
            # Clean up successfully processed files
            try:
                if os.path.exists(message_file) and not message_file.endswith(self._ignored_suffix):
                    os.remove(message_file)
            except Exception:
                pass

    def _quarantine_message(self, message_file: str):
        """Rename invalid/unknown message files to prevent repeated processing."""
        try:
            if not os.path.exists(message_file):
                return
            base = message_file + self._ignored_suffix
            # Avoid collisions
            if os.path.exists(base):
                base = f"{message_file}.{int(time.time())}{self._ignored_suffix}"
            os.replace(message_file, base)
        except Exception:
            # As a last resort, delete to avoid infinite processing loops.
            try:
                os.remove(message_file)
            except Exception:
                pass
            
    def validate_message(self, message):
        """Validate message structure. Returns (ok: bool, reason: str)."""
        if not isinstance(message, dict):
            return False, "message is not an object"

        if "type" not in message or "timestamp" not in message:
            return False, "missing required fields: type/timestamp"

        mtype = message.get("type")
        ts = message.get("timestamp")

        if not isinstance(mtype, str) or not mtype:
            return False, "type must be a non-empty string"
        if not isinstance(ts, (int, float)):
            return False, "timestamp must be a number"

        # Optional instance targeting: if present and doesn't match this Blender instance, ignore.
        # Exception: creator_check_response and export_status are broadcast to all instances.
        if mtype not in ("creator_check_response", "export_status"):
            try:
                from .bridge_manager import bridge_manager
                target_id = message.get("instance_id")
                if isinstance(target_id, str) and target_id and target_id != bridge_manager.instance_id:
                    return False, "message is for a different instance"
            except Exception:
                pass

        if mtype == "import_ready":
            if not isinstance(message.get("file_path"), str) or not message.get("file_path"):
                return False, "import_ready missing file_path"
            if not isinstance(message.get("asset_name"), str) or not message.get("asset_name"):
                return False, "import_ready missing asset_name"
            return True, "ok"

        if mtype == "export_status":
            if not isinstance(message.get("asset_name"), str) or not message.get("asset_name"):
                return False, "export_status missing asset_name"
            status = message.get("status")
            if status not in ("success", "error"):
                return False, "export_status.status must be 'success' or 'error'"
            if status == "error" and not isinstance(message.get("error", ""), str):
                return False, "export_status.error must be a string"
            return True, "ok"

        if mtype == "creator_check_response":
            if not isinstance(message.get("is_creator"), bool):
                return False, "creator_check_response.is_creator must be boolean"
            return True, "ok"

        return False, f"unsupported type '{mtype}'"
        
    def handle_import_ready(self, message):
        """Handle import ready message"""
        file_path = message["file_path"]
        asset_name = message["asset_name"]
        
        # Normalize path (handle mixed slashes)
        file_path = os.path.normpath(file_path)

        # Safety: only import files that are within the configured shared-folder imports root.
        try:
            from .bridge_manager import bridge_manager

            if not bridge_manager.shared_folder:
                self.error_handler.handle_error("Shared folder not configured; cannot import.")
                return

            imports_root = os.path.normpath(os.path.join(
                bridge_manager.shared_folder,
                "blender",
                bridge_manager.blender_version,
                "imports",
            ))

            abs_root = os.path.abspath(imports_root)
            abs_file = os.path.abspath(file_path)

            # On Windows, different drives raise ValueError in commonpath.
            if os.path.commonpath([abs_root, abs_file]) != abs_root:
                self.error_handler.handle_error(f"Rejected import outside imports folder: {file_path}")
                return
        except ValueError:
            self.error_handler.handle_error(f"Rejected import path on different drive/outside imports folder: {file_path}")
            return
        except Exception as e:
            self.error_handler.handle_error(f"Failed to validate import path '{file_path}': {e}")
            return
        
        # Check if file exists
        if not os.path.exists(file_path):
            self.error_handler.handle_error(f"Import file not found: {file_path}")
            return
        
        # Detect file type and import accordingly
        file_ext = os.path.splitext(file_path)[1].lower()

        # Source files (.blend, .glb, .gltf)
        allowed_exts = {'.blend', '.glb', '.gltf'}
        if file_ext not in allowed_exts:
            self.error_handler.handle_error(f"Rejected import due to unsupported format: {file_ext}")
            return
        
        # Check if auto-import is enabled
        try:
            if hasattr(bpy.context.scene, 'korvix'):
                if not bpy.context.scene.korvix.auto_import_enabled:
                    # Auto-import is disabled, just queue the import instead
                    # Update queue count but don't import
                    self._update_import_queue_count(1)
                    return
        except Exception:
            # If we can't check, default to allowing import (backward compatible)
            pass
        
        # Schedule import on main thread using bpy.app.timers
        # This is necessary when called from background threads (file watcher)
        import bpy
        
        def do_import():
            """Execute import on main thread"""
            try:
                # Progress/status updates (main thread)
                try:
                    if hasattr(bpy.context.scene, 'korvix'):
                        bpy.context.scene.korvix.import_status = 'IMPORTING'
                        bpy.context.scene.korvix.import_progress = 10.0  # Starting import
                except Exception:
                    pass

                # Get a valid context for the operator
                window = None
                area = None
                region = None
                
                # First try to use current context if available
                if bpy.context.area:
                    window = bpy.context.window
                    area = bpy.context.area
                    region = bpy.context.region
                else:
                    # Find any VIEW_3D area
                    for win in bpy.context.window_manager.windows:
                        for a in win.screen.areas:
                            if a.type == 'VIEW_3D':
                                window = win
                                area = a
                                region = a.regions[0] if a.regions else None
                                break
                        if area:
                            break
                
                # Update progress: File validation complete
                try:
                    if hasattr(bpy.context.scene, 'korvix'):
                        bpy.context.scene.korvix.import_progress = 30.0
                except Exception:
                    pass
                
                # Helper function to append all objects from blend file
                def append_all_objects(blend_path):
                    """Append all objects from a blend file to current scene"""
                    try:
                        # Use bpy.data.libraries.load to read what's in the file
                        with bpy.data.libraries.load(blend_path, link=False) as (data_from, data_to):
                            # Append all objects
                            data_to.objects = data_from.objects
                        
                        # Link appended objects to current scene
                        for obj in data_to.objects:
                            if obj is not None:
                                # Link to current scene's active collection
                                bpy.context.collection.objects.link(obj)
                                # Select the imported object
                                obj.select_set(True)
                        
                        return len(data_to.objects) if data_to.objects else 0
                    except Exception as e:
                        self.error_handler.handle_error(f"Failed to append objects from blend file: {e}")
                        # Fallback: try using append operator for collections
                        try:
                            # Try appending the default Scene collection
                            bpy.ops.wm.append(
                                filepath=blend_path,
                                directory=blend_path + "/Collection/",
                                filename="Scene"
                            )
                            return 1
                        except:
                            raise e

                # Update progress: Import operation starting
                try:
                    if hasattr(bpy.context.scene, 'korvix'):
                        bpy.context.scene.korvix.import_progress = 50.0
                except Exception:
                    pass
                
                # Use temp_override context manager (Blender 3.2+)
                if hasattr(bpy.context, 'temp_override') and window and area:
                    with bpy.context.temp_override(window=window, area=area, region=region):
                        # Update progress: Import operation in progress
                        try:
                            if hasattr(bpy.context.scene, 'korvix'):
                                bpy.context.scene.korvix.import_progress = 75.0
                        except Exception:
                            pass
                        
                        if file_ext == '.blend':
                            obj_count = append_all_objects(file_path)
                            if obj_count == 0:
                                self.error_handler.handle_error("No objects found in blend file to append")
                                return None
                        elif file_ext in ('.glb', '.gltf'):
                            bpy.ops.import_scene.gltf(filepath=file_path)
                        else:
                            self.error_handler.handle_error(f"Unsupported file format: {file_ext}")
                            return None
                elif window and area:
                    # Fallback for older Blender versions
                    override_context = {
                        'window': window,
                        'area': area,
                    }
                    if region:
                        override_context['region'] = region
                    if file_ext == '.blend':
                        obj_count = append_all_objects(file_path)
                        if obj_count == 0:
                            self.error_handler.handle_error("No objects found in blend file to append")
                            return None
                    elif file_ext in ('.glb', '.gltf'):
                        bpy.ops.import_scene.gltf(filepath=file_path)
                    else:
                        self.error_handler.handle_error(f"Unsupported file format: {file_ext}")
                        return None
                else:
                    # Last resort: try without override
                    if file_ext == '.blend':
                        obj_count = append_all_objects(file_path)
                        if obj_count == 0:
                            self.error_handler.handle_error("No objects found in blend file to append")
                            return None
                    elif file_ext in ('.glb', '.gltf'):
                        bpy.ops.import_scene.gltf(filepath=file_path)
                    else:
                        self.error_handler.handle_error(f"Unsupported file format: {file_ext}")
                        return None
                
                # Update progress: Linking objects to scene
                try:
                    if hasattr(bpy.context.scene, 'korvix'):
                        bpy.context.scene.korvix.import_progress = 90.0
                except Exception:
                    pass
                
                self.error_handler.log_success(f"Successfully imported: {asset_name}")
                try:
                    if hasattr(bpy.context.scene, 'korvix'):
                        bpy.context.scene.korvix.import_status = 'SUCCESS'
                        bpy.context.scene.korvix.import_progress = 100.0  # Import complete
                        bpy.context.scene.korvix.last_import_time = time.time()
                        # Decrement queue count since import completed
                        self._update_import_queue_count(-1)
                except Exception:
                    pass
                return None  # Don't repeat timer
            except Exception as e:
                self.error_handler.handle_error(f"Failed to import {asset_name}: {e}")
                try:
                    if hasattr(bpy.context.scene, 'korvix'):
                        bpy.context.scene.korvix.import_status = 'ERROR'
                        bpy.context.scene.korvix.import_progress = 0.0
                except Exception:
                    pass
                return None  # Don't repeat timer
        
        # Schedule import on main thread (delay 0.1 seconds to ensure context is ready)
        bpy.app.timers.register(do_import, first_interval=0.1)
            
    def handle_export_status(self, message):
        """Handle export status message"""
        status = message["status"]
        asset_name = message["asset_name"]
        
        if status == "success":
            self.error_handler.log_success(f"Export successful: {asset_name}")
        elif status == "error":
            error_msg = message.get("error", "Unknown error")
            self.error_handler.handle_error(f"Export failed for {asset_name}: {error_msg}")
    
    def handle_creator_check_response(self, message):
        """Handle creator check response message"""
        from .bridge_manager import bridge_manager
        is_creator = message.get("is_creator", False)
        bridge_manager.handle_creator_check_response(is_creator)
        
        if is_creator:
            self.error_handler.log_success("Creator profile verified — export enabled")
        else:
            self.error_handler.log_success("Non Creator — export disabled (requires Creator profile)")
            
    def send_export_message(self, asset_name, file_path):
        """Send export message to software"""
        from .bridge_manager import bridge_manager
        bridge_manager.send_export_message(asset_name, file_path)

def register():
    """Register message handler"""
    # Message handler doesn't need Blender registration
    pass

def unregister():
    """Unregister message handler"""
    # Message handler cleanup is handled by bridge manager
    pass

