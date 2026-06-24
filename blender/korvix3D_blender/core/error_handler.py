"""
Error Handler for Korvix3D Blender Add-on
Handles errors, retry logic, and logging
"""

import os
import time
import json
import bpy
from typing import List, Dict, Any

class ErrorHandler:
    """Handles errors, retries, and logging for bridge operations"""
    
    def __init__(self):
        self.max_retries = 3
        self.retry_delay = 1  # seconds
        self.error_log = []
        self.success_log = []
        self._max_log_bytes = 1024 * 1024  # 1MB
        self._log_backups = 3
        
    def handle_error(self, error_message: str, retry_count: int = 0):
        """Handle error with retry logic"""
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        error_entry = {
            "timestamp": timestamp,
            "message": error_message,
            "retry_count": retry_count
        }
        
        self.error_log.append(error_entry)
        
        # Log to Blender console
        print(f"[Korvix3D] ERROR: {error_message}")
        
        # Update UI
        try:
            if hasattr(bpy.context.scene, 'korvix'):
                bpy.context.scene.korvix.last_error = error_message
                bpy.context.scene.korvix.has_error = True
        except Exception:
            pass
            
        # Write to log file
        self.write_error_log(error_entry)
        
    def log_success(self, success_message: str):
        """Log success message"""
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        success_entry = {
            "timestamp": timestamp,
            "message": success_message
        }
        
        self.success_log.append(success_entry)
        
        # Log to Blender console
        print(f"[Korvix3D] SUCCESS: {success_message}")
        
        # Update UI
        try:
            if hasattr(bpy.context.scene, 'korvix'):
                bpy.context.scene.korvix.last_success = success_message
        except Exception:
            pass
            
    def retry_operation(self, operation, *args, **kwargs):
        """Retry operation with exponential backoff"""
        for attempt in range(self.max_retries):
            try:
                return operation(*args, **kwargs)
            except Exception as e:
                if attempt < self.max_retries - 1:
                    # Wait before retry
                    delay = self.retry_delay * (2 ** attempt)
                    time.sleep(delay)
                    self.handle_error(f"Retry {attempt + 1}/{self.max_retries}: {str(e)}", attempt + 1)
                else:
                    # Final attempt failed
                    self.handle_error(f"Operation failed after {self.max_retries} attempts: {str(e)}")
                    raise
                    
    def _get_log_file_path(self) -> str | None:
        """Return the configured log file path, or None if unavailable."""
        try:
            from .bridge_manager import bridge_manager
            if bridge_manager.shared_folder:
                return os.path.join(bridge_manager.shared_folder, "logs", "blender_errors.log")
        except Exception:
            pass
        return None

    def _rotate_log_if_needed(self, log_file: str):
        """Rotate blender_errors.log if it exceeds max size."""
        try:
            if not os.path.exists(log_file):
                return
            if os.path.getsize(log_file) < self._max_log_bytes:
                return

            # Shift backups: .2 -> .3, .1 -> .2, base -> .1
            for i in range(self._log_backups, 0, -1):
                src = f"{log_file}.{i}"
                dst = f"{log_file}.{i+1}"
                if os.path.exists(dst):
                    try:
                        os.remove(dst)
                    except Exception:
                        pass
                if os.path.exists(src):
                    try:
                        os.replace(src, dst)
                    except Exception:
                        pass

            rotated = f"{log_file}.1"
            try:
                if os.path.exists(rotated):
                    os.remove(rotated)
            except Exception:
                pass
            os.replace(log_file, rotated)
        except Exception:
            # Rotation must never crash the add-on.
            pass

    def write_error_log(self, error_entry: Dict[str, Any] | None = None):
        """Append a single error entry to the shared log file (with rotation)."""
        try:
            log_file = self._get_log_file_path()
            if not log_file:
                return

            os.makedirs(os.path.dirname(log_file), exist_ok=True)
            self._rotate_log_if_needed(log_file)

            entry = error_entry or (self.error_log[-1] if self.error_log else None)
            if not entry:
                return

            line = f"[{entry.get('timestamp','')}] ERROR: {entry.get('message','')}\n"
            with open(log_file, 'a', encoding='utf-8', errors='replace') as f:
                f.write(line)
                        
        except Exception as e:
            print(f"[Korvix3D] Failed to write error log: {e}")
            
    def get_error_log(self) -> List[Dict[str, Any]]:
        """Get recent error log"""
        return self.error_log[-10:]  # Last 10 errors
        
    def get_success_log(self) -> List[Dict[str, Any]]:
        """Get recent success log"""
        return self.success_log[-10:]  # Last 10 successes
        
    def clear_logs(self):
        """Clear all logs"""
        self.error_log.clear()
        self.success_log.clear()
        # Also clear shared log file (best effort)
        try:
            log_file = self._get_log_file_path()
            if log_file and os.path.exists(log_file):
                with open(log_file, 'w', encoding='utf-8') as f:
                    f.write("")
        except Exception:
            pass
        
    def get_last_error(self) -> str:
        """Get last error message"""
        if self.error_log:
            return self.error_log[-1]["message"]
        return ""
        
    def get_last_success(self) -> str:
        """Get last success message"""
        if self.success_log:
            return self.success_log[-1]["message"]
        return ""
        
    def has_errors(self) -> bool:
        """Check if there are any errors"""
        return len(self.error_log) > 0
        
    def copy_error_log(self) -> str:
        """Copy error log to clipboard"""
        log_text = "Korvix3D Blender Bridge Error Log\n"
        log_text += "=" * 40 + "\n\n"
        
        # Prefer shared log file (so this works across instances)
        try:
            log_file = self._get_log_file_path()
            if log_file and os.path.exists(log_file):
                with open(log_file, 'r', encoding='utf-8', errors='replace') as f:
                    lines = f.readlines()
                for line in lines[-50:]:
                    log_text += line
            else:
                for error in self.error_log[-10:]:
                    log_text += f"[{error['timestamp']}] {error['message']}\n"
        except Exception:
            for error in self.error_log[-10:]:
                log_text += f"[{error['timestamp']}] {error['message']}\n"
            
        # Copy to clipboard (platform-specific)
        try:
            import subprocess
            import sys
            if os.name == 'nt':
                subprocess.run(['clip'], input=log_text, text=True, check=True)
            elif sys.platform == 'darwin':
                subprocess.run(['pbcopy'], input=log_text, text=True, check=True)
            elif sys.platform.startswith('linux'):
                subprocess.run(['xclip', '-selection', 'clipboard'], input=log_text, text=True, check=True)
        except Exception as e:
            print(f"[Korvix3D] Failed to copy to clipboard: {e}")
            
        return log_text

def register():
    """Register error handler"""
    # Error handler doesn't need Blender registration
    pass

def unregister():
    """Unregister error handler"""
    # Error handler cleanup is handled by bridge manager
    pass

