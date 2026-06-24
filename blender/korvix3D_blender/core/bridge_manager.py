"""
Bridge Manager for Korvix3D Blender Add-on
Main controller for all bridge operations
"""

import bpy
import os
import time
import json
import uuid
from .file_watcher import FileWatcher
from .message_handler import MessageHandler
from .error_handler import ErrorHandler
from . import http_client

class BridgeManager:
    """Main controller for Korvix3D bridge operations"""
    
    def __init__(self):
        self.file_watcher = None
        self.message_handler = MessageHandler()
        self.error_handler = ErrorHandler()
        self.is_running = False
        self.shared_folder = None
        # Sanitize version string (remove spaces, replace with dots or underscores)
        version_str = f"{bpy.app.version_string}".strip().replace(" ", "_").replace("/", "_")
        self.blender_version = version_str
        self.instance_id = f"blender_{self.blender_version}_{os.getpid()}_{uuid.uuid4().hex[:8]}"
        self.is_creator = False
        self.creator_check_pending = False
        self.creator_check_timeout = 30  # seconds to wait for creator check response
        self.creator_check_requested_at = None
        self.creator_check_error = None
        self._creator_check_timer = None
        self._creator_check_attempts = 0
        self._creator_check_max_retries = 3
        self._creator_check_retry_delays = [5, 15, 30]  # exponential backoff seconds

    def _atomic_write_json(self, path: str, data: dict, indent: int | None = None):
        """Write JSON atomically to avoid partial reads by file watchers."""
        tmp_path = f"{path}.tmp"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(tmp_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=indent)
            f.flush()
            try:
                os.fsync(f.fileno())
            except Exception:
                pass
        os.replace(tmp_path, path)
        
    def start(self, shared_folder_path):
        """Start the bridge manager"""
        # Basic validation (defensive): shared folder must exist and be a directory.
        if not shared_folder_path or not os.path.isdir(shared_folder_path):
            raise ValueError(f"Invalid shared folder path: {shared_folder_path}")

        self.shared_folder = shared_folder_path
        self.setup_folders()
        self._cleanup_stale_files()
        self.start_file_watcher()
        self.is_running = True

        # Register this Blender instance with software
        self.register_with_software()

        # Request creator status check
        self.request_creator_check()
        self._start_heartbeat()

    def _start_heartbeat(self):
        """Update last_seen in the instance file every 30 seconds."""
        import threading
        self._stop_heartbeat()
        def _beat():
            self._update_last_seen()
            if self.is_running:
                self._heartbeat_timer = threading.Timer(30.0, _beat)
                self._heartbeat_timer.daemon = True
                self._heartbeat_timer.start()
        self._heartbeat_timer = threading.Timer(30.0, _beat)
        self._heartbeat_timer.daemon = True
        self._heartbeat_timer.start()

    def _stop_heartbeat(self):
        if getattr(self, '_heartbeat_timer', None):
            self._heartbeat_timer.cancel()
            self._heartbeat_timer = None

    def _update_last_seen(self):
        if not self.shared_folder:
            return
        instance_file = f"{self.shared_folder}/blender/instances/{self.instance_id}.json"
        try:
            if os.path.exists(instance_file):
                with open(instance_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                data['last_seen'] = time.time()
                self._atomic_write_json(instance_file, data)
        except Exception:
            pass

        # Also send HTTP heartbeat (best-effort, already on a background thread)
        http_client.send_heartbeat(
            self.shared_folder, self.instance_id, "blender", self.blender_version
        )
        
    def stop(self):
        """Stop the bridge manager"""
        if self.file_watcher:
            self.file_watcher.stop()
        self._stop_creator_check_polling()
        self._stop_heartbeat()
        self.is_running = False
        self.is_creator = False
        self.creator_check_pending = False
        self.creator_check_requested_at = None
        self.creator_check_error = None
        
    def setup_folders(self):
        """Setup required folder structure (version-specific) - only create if doesn't exist"""
        if not self.shared_folder:
            return
            
        # Define required folders
        folders = [
            f"{self.shared_folder}/blender/{self.blender_version}/imports",
            f"{self.shared_folder}/blender/{self.blender_version}/exports",
            f"{self.shared_folder}/blender/{self.blender_version}/library",
            f"{self.shared_folder}/blender/{self.blender_version}/messages/to_software",
            f"{self.shared_folder}/blender/{self.blender_version}/messages/to_blender",
            f"{self.shared_folder}/blender/instances",
            f"{self.shared_folder}/logs"
        ]
        
        # Only create folders if they don't exist (don't overwrite)
        for folder in folders:
            if not os.path.exists(folder):
                os.makedirs(folder, exist_ok=True)

    def _cleanup_stale_files(self):
        """Remove stale response files and dead instance entries on startup."""
        if not self.shared_folder:
            return

        now = time.time()

        # Clean stale response files (older than 60 seconds)
        response_folder = f"{self.shared_folder}/blender/{self.blender_version}/messages/to_blender"
        if os.path.isdir(response_folder):
            try:
                for fname in os.listdir(response_folder):
                    fpath = os.path.join(response_folder, fname)
                    try:
                        if os.path.isfile(fpath) and (now - os.path.getmtime(fpath)) > 60:
                            os.remove(fpath)
                    except OSError:
                        pass
            except OSError:
                pass

        # Clean stale instance files (last_seen older than 5 minutes)
        instances_folder = f"{self.shared_folder}/blender/instances"
        if os.path.isdir(instances_folder):
            try:
                for fname in os.listdir(instances_folder):
                    fpath = os.path.join(instances_folder, fname)
                    try:
                        if not os.path.isfile(fpath):
                            continue
                        with open(fpath, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                        last_seen = data.get('last_seen', 0)
                        if (now - last_seen) > 300:
                            os.remove(fpath)
                    except (OSError, json.JSONDecodeError, KeyError):
                        pass
            except OSError:
                pass

    def start_file_watcher(self):
        """Start monitoring for import messages and creator check responses"""
        if not self.shared_folder:
            return
            
        messages_folder = f"{self.shared_folder}/blender/{self.blender_version}/messages/to_blender"
        self.file_watcher = FileWatcher(messages_folder, self.handle_message)
        self.file_watcher.start()
        
    def register_with_software(self):
        """Register this Blender instance with software"""
        if not self.shared_folder:
            return

        instance_data = {
            "instance_id": self.instance_id,
            "version": self.blender_version,
            "software": "blender",
            "status": "active",
            "last_seen": time.time(),
            "port": 3001  # legacy field kept for compatibility
        }

        # Write instance file (file-based, always — used by health checks)
        instance_file = f"{self.shared_folder}/blender/instances/{self.instance_id}.json"
        os.makedirs(os.path.dirname(instance_file), exist_ok=True)
        self._atomic_write_json(instance_file, instance_data)

        # Also register via HTTP (best-effort, non-blocking)
        import threading
        def _register():
            http_client.register_instance(self.shared_folder, instance_data)
        threading.Thread(target=_register, daemon=True).start()
            
    def handle_message(self, message_file):
        """Handle messages from software (imports, creator check responses, etc.)"""
        try:
            self.message_handler.process_import_message(message_file)
            # Also check for creator response in case it wasn't handled
            self.check_creator_response()
        except Exception as e:
            self.error_handler.handle_error(f"Failed to process message: {e}")
            
    def send_export_message(self, asset_name, file_path, asset_id, metadata=None, lod_data=None):
        """Send export message to software"""
        if not self.shared_folder:
            return

        # Auto-detect file format from file path
        import os
        import bpy
        file_format = os.path.splitext(file_path)[1].lower()
        source_software = "blender"  # Always blender for this plugin

        # Detect render engine from current scene
        render_engine = None
        try:
            render_engine = bpy.context.scene.render.engine if hasattr(bpy.context, 'scene') else None
        except:
            pass

        message = {
            "type": "export_ready",
            "file_path": file_path,
            "asset_name": asset_name,
            "asset_id": asset_id,
            "instance_id": self.instance_id,
            "source_software": source_software,
            "file_format": file_format,
            "is_native": True,
            "blender_version": self.blender_version,
            "render_engine": render_engine,
            "timestamp": time.time()
        }

        # Include metadata if provided
        if metadata:
            message["metadata"] = metadata

        # Include LOD data if provided
        if lod_data:
            message["lods"] = lod_data
        
        # Also write message.json file in the asset folder for easier detection
        asset_folder = os.path.dirname(file_path)
        message_file = os.path.join(asset_folder, "message.json")
        self._atomic_write_json(message_file, message, indent=2)
        
        # Write message file to messages folder for software notification
        msg_name = f"{int(time.time())}_{uuid.uuid4().hex[:8]}.json"
        messages_file = f"{self.shared_folder}/blender/{self.blender_version}/messages/to_software/{msg_name}"
        self._atomic_write_json(messages_file, message)
            
    def request_creator_check(self):
        """Check creator status — HTTP first, file-based fallback."""
        if not self.shared_folder:
            print("[Korvix3D] ERROR: Shared folder not set, cannot check creator status")
            return

        self.creator_check_pending = True
        self.is_creator = False
        self.creator_check_requested_at = time.time()
        self.creator_check_error = None

        import threading

        def _http_check():
            is_creator, success = http_client.check_creator_status(self.shared_folder)
            if success:
                print(f"[Korvix3D] Creator status via HTTP: is_creator={is_creator}")
                # Schedule result back on Blender's main thread
                bpy.app.timers.register(
                    lambda: self._on_http_creator_result(is_creator),
                    first_interval=0.0
                )
            else:
                print("[Korvix3D] HTTP creator check unavailable, falling back to file-based check")
                # Fall back to file-based approach
                bpy.app.timers.register(
                    lambda: self._start_file_creator_check(),
                    first_interval=0.0
                )

        threading.Thread(target=_http_check, daemon=True).start()

    def _on_http_creator_result(self, is_creator: bool):
        """Called on main thread after HTTP creator check succeeds."""
        self.handle_creator_check_response(is_creator)
        return None  # Don't repeat the timer

    def _start_file_creator_check(self):
        """Fall back to file-based creator check (original implementation)."""
        if not self.shared_folder:
            return None

        messages_folder = f"{self.shared_folder}/blender/{self.blender_version}/messages/to_software"
        try:
            os.makedirs(messages_folder, exist_ok=True)
        except Exception as e:
            self.error_handler.handle_error(f"Failed to create messages folder: {e}")
            return None

        now = time.time()
        message = {
            "type": "check_creator_status",
            "instance_id": self.instance_id,
            "timestamp": now,
            "request_id": f"creator_check_{int(now)}"
        }
        message_file = f"{messages_folder}/{int(now)}_creator_check.json"
        try:
            self._atomic_write_json(message_file, message)
            print(f"[Korvix3D] File-based creator check request sent: {message_file}")
        except Exception as e:
            self.error_handler.handle_error(f"Failed to write creator check request: {e}")
            return None

        # Start polling for the file-based response
        self._start_creator_check_polling()
        return None  # Don't repeat the timer

    def handle_creator_check_response(self, is_creator):
        """Handle creator status response from software"""
        self.is_creator = is_creator
        self.creator_check_pending = False
        self.creator_check_requested_at = None
        self.creator_check_error = None
        
        # Stop polling timer since we got a response
        self._stop_creator_check_polling()
        
        print(f"[Korvix3D] Creator check response received: is_creator={is_creator}")

    def maybe_handle_creator_timeout(self):
        """If creator check has been pending too long, retry with backoff or give up."""
        if not self.creator_check_pending:
            return
        if not self.creator_check_requested_at:
            return

        elapsed = time.time() - self.creator_check_requested_at
        if elapsed <= self.creator_check_timeout:
            return

        # Stop current polling
        self._stop_creator_check_polling()
        self.creator_check_pending = False
        self.creator_check_requested_at = None

        self._creator_check_attempts += 1

        if self._creator_check_attempts < self._creator_check_max_retries:
            delay = self._creator_check_retry_delays[self._creator_check_attempts - 1]
            print(f"[Korvix3D] Creator check timeout (attempt {self._creator_check_attempts}/{self._creator_check_max_retries}), retrying in {delay}s")
            bpy.app.timers.register(
                lambda: self._retry_creator_check(),
                first_interval=delay
            )
        else:
            self.is_creator = False
            self.creator_check_error = "timeout"
            print(f"[Korvix3D] Creator check failed after {self._creator_check_max_retries} attempts")
            self.error_handler.handle_error(
                "Unable to verify creator status (timeout). "
                "Please ensure Korvix3D software is running. Use the Retry button to try again."
            )

    def _retry_creator_check(self):
        """Retry creator check after backoff delay."""
        if not self.is_running or not self.shared_folder:
            return None
        print(f"[Korvix3D] Retrying creator check (attempt {self._creator_check_attempts + 1})")
        self.request_creator_check()
        return None

    def retry_creator_check(self):
        """Manual retry triggered from UI."""
        self._creator_check_attempts = 0
        self.creator_check_error = None
        self.request_creator_check()
        
    def check_creator_response(self):
        """Check for creator status response from software"""
        if not self.creator_check_pending or not self.shared_folder:
            return

        # Timeout handling (prevents indefinite 'Checking...')
        self.maybe_handle_creator_timeout()
        if not self.creator_check_pending:
            return

        # Check messages folder for response
        response_folder = f"{self.shared_folder}/blender/{self.blender_version}/messages/to_blender"
        if not os.path.exists(response_folder):
            return

        import glob as _glob

        # Priority 1: Look for instance-targeted response file (avoids multi-instance race)
        targeted_file = os.path.join(response_folder, f"{self.instance_id}_creator_check_response.json")
        if os.path.exists(targeted_file):
            try:
                with open(targeted_file, 'r', encoding='utf-8') as f:
                    response = json.load(f)
                if response.get("type") == "creator_check_response":
                    is_creator = response.get("is_creator", False)
                    print(f"[Korvix3D] Found targeted creator check response: is_creator={is_creator}")
                    self.handle_creator_check_response(is_creator)
                    try:
                        os.remove(targeted_file)
                    except Exception:
                        pass
                    return
            except (json.JSONDecodeError, OSError):
                pass

        # Priority 2: Fall back to broadcast response files (legacy / no instance_id in request)
        all_json_files = _glob.glob(os.path.join(response_folder, "*.json"))
        all_json_files = [f for f in all_json_files if not f.endswith('.ignored')]

        for response_file in all_json_files:
            try:
                with open(response_file, 'r', encoding='utf-8') as f:
                    response = json.load(f)

                if response.get("type") != "creator_check_response":
                    continue

                response_instance_id = response.get("instance_id")
                if response_instance_id and response_instance_id != self.instance_id:
                    continue

                is_creator = response.get("is_creator", False)
                print(f"[Korvix3D] Found broadcast creator check response: {response_file}, is_creator={is_creator}")
                self.handle_creator_check_response(is_creator)

                # Only delete if targeted at us; leave broadcast files for other instances
                if response_instance_id == self.instance_id:
                    try:
                        os.remove(response_file)
                    except Exception:
                        pass

                return
            except (json.JSONDecodeError, OSError):
                continue
    
    def _start_creator_check_polling(self):
        """Start periodic polling for creator check response"""
        if self._creator_check_timer is not None:
            return  # Already polling
        
        def poll_creator_response():
            """Poll for creator check response"""
            if not self.creator_check_pending:
                self._creator_check_timer = None
                return None  # Stop timer
            
            self.check_creator_response()
            # Continue polling every 1 second
            return 1.0
        
        # Start polling immediately and then every 1 second
        self._creator_check_timer = bpy.app.timers.register(poll_creator_response, first_interval=1.0)
        print("[Korvix3D] Started periodic polling for creator check response")
    
    def _stop_creator_check_polling(self):
        """Stop periodic polling for creator check response"""
        if self._creator_check_timer is not None:
            try:
                bpy.app.timers.unregister(self._creator_check_timer)
            except:
                pass
            self._creator_check_timer = None
                
    def get_status(self):
        """Get current bridge status"""
        # Check for creator response if pending
        if self.creator_check_pending:
            self.check_creator_response()
        # Also handle timeout if still pending (e.g. if no messages arrive)
        self.maybe_handle_creator_timeout()
            
        return {
            "is_running": self.is_running,
            "shared_folder": self.shared_folder,
            "instance_id": self.instance_id,
            "blender_version": self.blender_version,
            "is_creator": self.is_creator,
            "creator_check_pending": self.creator_check_pending,
            "creator_check_error": self.creator_check_error,
        }

# Global bridge manager instance
bridge_manager = BridgeManager()

def register():
    """Register bridge manager"""
    # Bridge manager doesn't need Blender registration
    # It's a singleton that manages the connection
    pass

def unregister():
    """Unregister bridge manager"""
    if bridge_manager:
        bridge_manager.stop()

