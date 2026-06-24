"""
Registry utilities for Korvix3D Blender Add-on
Handles reading shared folder configuration from Windows Registry
"""

import os
import sys
import platform

# Try to import winreg (Windows registry access)
WINREG_AVAILABLE = False
if platform.system() == 'Windows':
    try:
        import winreg
        WINREG_AVAILABLE = True
    except ImportError:
        WINREG_AVAILABLE = False
        print("Warning: winreg not available, registry reading disabled")


class RegistryConfig:
    """Registry-based configuration manager for Blender bridge"""
    
    # Registry key path - matches desktop app
    # Desktop app uses: HKEY_CURRENT_USER\SOFTWARE\Korvix3D
    REGISTRY_KEY = r"Software\Korvix3D"
    
    # Registry value names (desktop app uses both)
    REGISTRY_VALUE_SHARED_FOLDER = "SharedFolderPath"
    REGISTRY_VALUE_KORVIX_DIRECTORY = "Korvix3D_Directory"
    
    def __init__(self):
        self.shared_folder_path = None
        self.last_updated = None
        self.status = None
    
    def read_shared_folder(self):
        """
        Read shared folder path from Windows Registry
        Tries both registry value names: SharedFolderPath and Korvix3D_Directory
        Returns: (path, message) tuple
        """
        if not WINREG_AVAILABLE:
            return None, "Windows registry not available (not running on Windows)"
        
        try:
            # Open the registry key
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                self.REGISTRY_KEY,
                0,
                winreg.KEY_READ
            )
            
            # Try to read SharedFolderPath first
            try:
                self.shared_folder_path, _ = winreg.QueryValueEx(key, self.REGISTRY_VALUE_SHARED_FOLDER)
                winreg.CloseKey(key)
                return self.shared_folder_path, "Success"
            except FileNotFoundError:
                # Try alternative registry value name
                try:
                    self.shared_folder_path, _ = winreg.QueryValueEx(key, self.REGISTRY_VALUE_KORVIX_DIRECTORY)
                    winreg.CloseKey(key)
                    return self.shared_folder_path, "Success"
                except FileNotFoundError:
                    winreg.CloseKey(key)
                    return None, "Shared folder path not found in registry. Please configure in Korvix3D software Settings."
            
        except FileNotFoundError:
            return None, "Korvix3D registry key not found. Please configure shared folder in Korvix3D software Settings."
        except PermissionError:
            return None, "Permission denied accessing registry"
        except Exception as e:
            return None, f"Registry error: {str(e)}"
    
    def validate_shared_folder(self, path):
        """
        Validate that the shared folder exists and is accessible
        Returns: (is_valid, message) tuple
        """
        if not path:
            return False, "Path is empty"
        
        if not os.path.exists(path):
            return False, f"Shared folder does not exist: {path}"
        
        if not os.path.isdir(path):
            return False, f"Path is not a directory: {path}"
        
        # Check if we can read the directory
        try:
            os.listdir(path)
        except PermissionError:
            return False, f"Permission denied accessing folder: {path}"
        except Exception as e:
            return False, f"Error accessing folder: {str(e)}"
        
        return True, "Folder is valid"
    
    def get_configuration_status(self):
        """
        Get current configuration status
        Returns: dict with status, path, and message
        """
        path, message = self.read_shared_folder()
        
        if path is None:
            return {
                'status': 'not_configured',
                'message': message,
                'path': None
            }
        
        is_valid, validation_message = self.validate_shared_folder(path)
        
        if not is_valid:
            return {
                'status': 'invalid_path',
                'message': validation_message,
                'path': path
            }
        
        return {
            'status': 'configured',
            'path': path,
            'message': 'Configuration is valid'
        }
    
    def get_user_friendly_message(self, config_status=None):
        """
        Get user-friendly message for configuration status
        """
        if config_status is None:
            config_status = self.get_configuration_status()
        
        status = config_status['status']
        
        if status == 'not_configured':
            return (
                "Korvix3D Directory Not Set",
                "Korvix3D directory is not configured. Please:\n\n"
                "1. Start Korvix3D software\n"
                "2. Go to Settings → Download Settings\n"
                "3. Set up Korvix3D Directory\n"
                "4. Restart Blender bridge"
            )
        elif status == 'invalid_path':
            return (
                "Korvix3D Directory Not Found",
                f"The configured Korvix3D directory does not exist:\n{config_status['path']}\n\n"
                f"Please check your Korvix3D software settings."
            )
        elif status == 'configured':
            return (
                "Korvix3D Bridge Ready",
                f"Korvix3D directory configured successfully:\n{config_status['path']}\n\n"
                "Bridge is ready to connect."
            )
        else:
            return (
                "Configuration Error",
                config_status.get('message', 'Unknown configuration error')
            )

