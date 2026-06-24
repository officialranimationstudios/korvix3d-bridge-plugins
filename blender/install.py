"""
Automated installer for Korvix3D Blender Bridge
Detects Blender installations and installs the plugin automatically
"""

import os
import sys
import shutil
import platform
import subprocess
import json
import argparse
from pathlib import Path

# Try to import winreg for Windows registry access
WINREG_AVAILABLE = False
if platform.system() == 'Windows':
    try:
        import winreg
        WINREG_AVAILABLE = True
    except ImportError:
        pass

# Extension folder name (matches id in blender_manifest.toml)
EXTENSION_FOLDER_NAME = "korvix3d_bridge"
# Legacy addon folder name
ADDON_FOLDER_NAME = "korvix3D_blender"


def _is_extension_version(version_str):
    """Returns True if Blender version >= 4.2 (uses Extensions system)."""
    try:
        # Strip pre-release suffixes before parsing (e.g. "4.2.0-beta", "4.2.0rc1")
        clean = version_str.split('-')[0].split('rc')[0].split('alpha')[0].split('beta')[0]
        parts = clean.split('.')
        major = int(parts[0])
        minor = int(parts[1]) if len(parts) > 1 else 0
        return (major, minor) >= (4, 2)
    except (ValueError, IndexError):
        return False


class BlenderInstaller:
    """Automated installer for Korvix3D Blender Bridge"""
    
    def __init__(self, plugin_source_path=None):
        """
        Initialize installer
        
        Args:
            plugin_source_path: Path to korvix3D_blender folder (if None, assumes current directory)
        """
        if plugin_source_path is None:
            # Assume installer is in bridges/blender/, plugin is in korvix3D_blender/
            script_dir = Path(__file__).parent
            self.plugin_source = script_dir / "korvix3D_blender"
        else:
            self.plugin_source = Path(plugin_source_path)
        
        self.blender_versions = []
        self.installation_paths = []
        
    def detect_blender_installations(self):
        """Detect all Blender installations on the system"""
        installations = []
        
        if platform.system() == 'Windows':
            installations.extend(self._detect_windows())
        elif platform.system() == 'Darwin':  # macOS
            installations.extend(self._detect_macos())
        else:  # Linux
            installations.extend(self._detect_linux())
        
        # Remove duplicates
        seen = set()
        unique_installations = []
        for inst in installations:
            key = (inst['version'], inst['addons_path'])
            if key not in seen:
                seen.add(key)
                unique_installations.append(inst)
        
        return unique_installations
    
    def _detect_windows(self):
        """Detect Blender installations on Windows"""
        installations = []
        
        # Method 1: Check Windows Registry
        if WINREG_AVAILABLE:
            try:
                # Blender stores installation info in registry
                # Check both HKLM and HKCU (modern per-user installs use HKCU)
                registry_hives = [
                    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Blender Foundation\Blender"),
                    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Blender Foundation\Blender"),
                    (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Blender Foundation\Blender"),
                ]
                
                for hive, base_key_path in registry_hives:
                    try:
                        base_key = winreg.OpenKey(hive, base_key_path, 0, winreg.KEY_READ)
                        
                        # Enumerate all Blender versions
                        i = 0
                        while True:
                            try:
                                version_key_name = winreg.EnumKey(base_key, i)
                                version_key = winreg.OpenKey(base_key, version_key_name, 0, winreg.KEY_READ)
                                
                                try:
                                    install_path, _ = winreg.QueryValueEx(version_key, "InstallPath")
                                    version = version_key_name
                                    
                                    # Enforce numeric versions (e.g. "4.0", "3.6"), skipping non-version keys
                                    parts = version.split('.')
                                    if parts and all(p.isdigit() for p in parts):
                                        # Always compute the addons path — installer will create dir if needed
                                        addons_path = self._find_addons_path_windows(version)
                                        if addons_path:
                                            installations.append({
                                                'version': version,
                                                'install_path': install_path,
                                                'addons_path': addons_path,
                                                'source': 'registry'
                                            })
                                except:
                                    pass
                                
                                winreg.CloseKey(version_key)
                                i += 1
                            except OSError:
                                break
                        
                        winreg.CloseKey(base_key)
                    except:
                        pass
            except Exception as e:
                print(f"Warning: Could not read Windows registry: {e}")
        
        # Method 2: Check common installation paths (Program Files)
        common_paths = [
            Path("C:/Program Files/Blender Foundation"),
            Path("C:/Program Files (x86)/Blender Foundation"),
        ]
        # Also check %LOCALAPPDATA%\Programs for per-user installs (Scoop, portable, winget)
        local_app_data = os.getenv('LOCALAPPDATA')
        if local_app_data:
            common_paths.append(Path(local_app_data) / 'Programs' / 'Blender Foundation')
            common_paths.append(Path(local_app_data) / 'Programs')

        for base_path in common_paths:
            if not base_path.exists():
                continue
            # Handle both "Blender Foundation/Blender X.Y" and "Blender X.Y" directly
            for blender_dir in list(base_path.glob("Blender*")) + list(base_path.glob("blender*")):
                if not blender_dir.is_dir():
                    continue
                raw_name = blender_dir.name
                # Skip the "Blender Foundation" container itself
                if raw_name.lower() == 'blender foundation':
                    continue
                version = raw_name.replace("Blender", "").replace("blender", "").strip()
                # Only include valid numeric version folders (e.g. "4.0", "3.6")
                parts = version.split('.')
                if not parts or not all(p.isdigit() for p in parts):
                    continue
                # Verify blender.exe exists in this dir
                if not (blender_dir / 'blender.exe').exists():
                    continue
                addons_path = self._find_addons_path_windows(version)
                if addons_path:
                    installations.append({
                        'version': version,
                        'install_path': str(blender_dir),
                        'addons_path': addons_path,
                        'source': 'filesystem'
                    })
        
        # Method 3: Check user AppData directory (finds versions that have been run at least once)
        user_addons_installations = self._detect_user_addons_windows()
        installations.extend(user_addons_installations)
        
        return installations
    
    def _detect_macos(self):
        """Detect Blender installations on macOS"""
        installations = []
        
        # Method 1: Check common installation paths
        common_paths = [
            Path("/Applications"),
            Path.home() / "Applications",
        ]
        
        for base_path in common_paths:
            if base_path.exists():
                for blender_dir in base_path.glob("Blender*.app"):
                    version = blender_dir.name.replace("Blender", "").replace(".app", "").strip()
                    # Only include valid numeric version folders (e.g. "4.0", "3.6"), skipping folders like "data", "matlib", etc.
                    parts = version.split('.')
                    if not parts or not all(p.isdigit() for p in parts):
                        continue
                    addons_path = self._find_addons_path_macos(version)
                    if addons_path:
                        installations.append({
                            'version': version,
                            'install_path': str(blender_dir),
                            'addons_path': addons_path,
                            'source': 'filesystem'
                        })
        
        # Method 2: Check user addons directory (most reliable)
        user_addons_installations = self._detect_user_addons_macos()
        installations.extend(user_addons_installations)
        
        return installations
    
    def _detect_linux(self):
        """Detect Blender installations on Linux"""
        installations = []
        
        # Method 1: Check common installation paths
        common_paths = [
            Path("/usr/bin"),
            Path("/usr/local/bin"),
            Path.home() / ".local" / "bin",
        ]
        
        # Try to find blender executable and detect version
        for base_path in common_paths:
            blender_exe = base_path / "blender"
            if blender_exe.exists():
                # Try to get version from executable
                try:
                    result = subprocess.run([str(blender_exe), "--version"], 
                                          capture_output=True, text=True, timeout=5)
                    # Parse version from output (first line usually has version)
                    if result.returncode == 0:
                        version = None
                        for line in result.stdout.split('\n'):
                            if 'Blender' in line:
                                # Extract version number (e.g., "4.5.0" from "Blender 4.5.0")
                                parts = line.split()
                                for part in parts:
                                    if part.replace('.', '').isdigit():
                                        version = part
                                        break
                                break
                        
                        if version:
                            addons_path = self._find_addons_path_linux(version)
                            if addons_path:
                                installations.append({
                                    'version': version,
                                    'install_path': str(blender_exe.parent),
                                    'addons_path': addons_path,
                                    'source': 'filesystem'
                                })
                except:
                    pass
        
        # Method 2: Check user addons directory (most reliable)
        user_addons_installations = self._detect_user_addons_linux()
        installations.extend(user_addons_installations)
        
        return installations
    
    def _detect_user_addons_windows(self):
        """Detect Blender versions by scanning user AppData directory (Windows).
        This only finds versions that have been launched at least once.
        """
        installations = []

        appdata = os.getenv('APPDATA')
        if not appdata:
            return installations

        blender_base = Path(appdata) / "Blender Foundation" / "Blender"
        if not blender_base.exists():
            return installations

        for version_dir in blender_base.iterdir():
            if not version_dir.is_dir():
                continue
            version = version_dir.name
            parts = version.split('.')
            if not parts or not all(p.isdigit() for p in parts):
                continue
            # Always compute the target addons path — installer creates the dir if needed
            addons_path = self._find_addons_path_windows(version)
            if addons_path:
                installations.append({
                    'version': version,
                    'install_path': str(version_dir),
                    'addons_path': addons_path,
                    'source': 'user_addons'
                })

        return installations

    def _detect_user_addons_macos(self):
        """Detect Blender versions by scanning user addons/extensions directory (macOS)"""
        installations = []

        blender_base = Path.home() / "Library" / "Application Support" / "Blender Foundation" / "Blender"
        if not blender_base.exists():
            return installations

        for version_dir in blender_base.iterdir():
            if not version_dir.is_dir():
                continue
            version = version_dir.name
            parts = version.split('.')
            if not parts or not all(p.isdigit() for p in parts):
                continue
            addons_path = self._find_addons_path_macos(version)
            if addons_path:
                installations.append({
                    'version': version,
                    'install_path': str(version_dir),
                    'addons_path': addons_path,
                    'source': 'user_addons'
                })

        return installations

    def _detect_user_addons_linux(self):
        """Detect Blender versions by scanning user addons/extensions directory (Linux)"""
        installations = []

        blender_base = Path.home() / ".config" / "blender"
        if not blender_base.exists():
            return installations

        for version_dir in blender_base.iterdir():
            if not version_dir.is_dir():
                continue
            version = version_dir.name
            parts = version.split('.')
            if not parts or not all(p.isdigit() for p in parts):
                continue
            addons_path = self._find_addons_path_linux(version)
            if addons_path:
                installations.append({
                    'version': version,
                    'install_path': str(version_dir),
                    'addons_path': addons_path,
                    'source': 'user_addons'
                })

        return installations
    
    def _find_addons_path_windows(self, version):
        """Compute the addons/extensions path for a Windows Blender installation.
        NOTE: The directory may not exist yet if Blender was installed but never launched.
        The installer will create the directory during installation.
        """
        appdata = os.getenv('APPDATA')
        if not appdata:
            return None

        base = Path(appdata) / "Blender Foundation" / "Blender" / version
        if _is_extension_version(version):
            return str(base / "extensions" / "user_default")
        return str(base / "scripts" / "addons")

    def _find_addons_path_macos(self, version):
        """Compute the addons/extensions path for a macOS Blender installation.
        NOTE: The directory may not exist yet if Blender was installed but never launched.
        """
        base = Path.home() / "Library" / "Application Support" / "Blender Foundation" / "Blender" / version
        if _is_extension_version(version):
            return str(base / "extensions" / "user_default")
        return str(base / "scripts" / "addons")

    def _find_addons_path_linux(self, version):
        """Compute the addons/extensions path for a Linux Blender installation.
        NOTE: The directory may not exist yet if Blender was installed but never launched.
        """
        base = Path.home() / ".config" / "blender" / version
        if _is_extension_version(version):
            return str(base / "extensions" / "user_default")
        return str(base / "scripts" / "addons")
    
    def install_to_path(self, addons_path, version=None):
        """
        Install plugin to a specific addons/extensions path

        Args:
            addons_path: Target directory (scripts/addons or extensions/user_default)
            version: Blender version string (used to pick folder name and display)

        Returns:
            (success, message) tuple
        """
        try:
            target_path = Path(addons_path)

            # Blender 4.2+ Extensions use a different folder name (matches manifest id)
            use_extension = _is_extension_version(version) if version else False
            folder_name = EXTENSION_FOLDER_NAME if use_extension else ADDON_FOLDER_NAME
            plugin_dest = target_path / folder_name

            # Create target directory if it doesn't exist
            target_path.mkdir(parents=True, exist_ok=True)

            # Check if plugin source exists
            if not self.plugin_source.exists():
                return False, f"Plugin source not found: {self.plugin_source}"

            # Remove existing installation if it exists
            if plugin_dest.exists():
                print(f"Removing existing installation at {plugin_dest}")
                shutil.rmtree(plugin_dest)

            # Copy plugin folder
            print(f"Copying plugin from {self.plugin_source} to {plugin_dest}")
            shutil.copytree(self.plugin_source, plugin_dest)

            version_str = f" (Blender {version})" if version else ""
            mode_str = " [Extension]" if use_extension else " [Legacy Add-on]"
            return True, f"Successfully installed to {plugin_dest}{version_str}{mode_str}"

        except Exception as e:
            return False, f"Installation failed: {str(e)}"


def list_versions():
    """List detected Blender installations (for programmatic use)"""
    installer = BlenderInstaller()
    installations = installer.detect_blender_installations()
    
    # Format for JSON output
    result = {
        'success': True,
        'installations': [
            {
                'version': inst['version'],
                'path': inst['addons_path'],
                'source': inst.get('source', 'unknown')
            }
            for inst in installations
        ]
    }
    
    print(json.dumps(result))
    return 0


def install_to_versions(versions, silent=False, dry_run=False):
    """
    Install plugin to specific versions
    
    Args:
        versions: List of version strings to install to, or None/empty for all
        silent: If True, suppress all output except JSON
        dry_run: If True, don't actually install, just check what would be installed
    """
    installer = BlenderInstaller()
    installations = installer.detect_blender_installations()
    
    if not installations:
        result = {'success': False, 'error': 'No Blender installations detected'}
        if silent:
            print(json.dumps(result))
        else:
            print(json.dumps(result, indent=2))
        return 1
    
    # Filter installations by version if specified
    if versions:
        installations = [inst for inst in installations if inst['version'] in versions]
        if not installations:
            result = {'success': False, 'error': f'No installations found for versions: {", ".join(versions)}'}
            if silent:
                print(json.dumps(result))
            else:
                print(json.dumps(result, indent=2))
            return 1
    
    # Install to all selected installations
    results = []
    for inst in installations:
        if dry_run:
            # Just check if installation would succeed
            plugin_dest = Path(inst['addons_path']) / "korvix3D_blender"
            can_install = installer.plugin_source.exists() and Path(inst['addons_path']).parent.exists()
            results.append({
                'version': inst['version'],
                'success': can_install,
                'message': f'Would install to {plugin_dest}' if can_install else 'Cannot install: source or destination missing',
                'path': inst['addons_path']
            })
        else:
            success, message = installer.install_to_path(inst['addons_path'], inst['version'])
            results.append({
                'version': inst['version'],
                'success': success,
                'message': message,
                'path': inst['addons_path']
            })
    
    # Check if all installations succeeded
    all_success = all(r['success'] for r in results)
    
    result = {
        'success': all_success,
        'installed_versions': [r['version'] for r in results if r['success']],
        'paths': {r['version']: r['path'] for r in results if r['success']},
        'results': results,
        'errors': [r['message'] for r in results if not r['success']]
    }
    
    if silent:
        print(json.dumps(result))
    else:
        print(json.dumps(result, indent=2))
    return 0 if all_success else 1


def main():
    """Main installer function"""
    parser = argparse.ArgumentParser(description='Korvix3D Blender Bridge Installer')
    parser.add_argument('--list', action='store_true', help='List detected Blender installations (JSON output)')
    parser.add_argument('--install', nargs='*', metavar='VERSION', help='Install to specified versions (space-separated), or all if not specified')
    parser.add_argument('--version', nargs='+', metavar='VERSION', help='Install to specific version(s) (alternative to --install)')
    parser.add_argument('--silent', action='store_true', help='Silent mode: suppress all output except JSON')
    parser.add_argument('--json', action='store_true', help='Output JSON instead of human-readable text')
    parser.add_argument('--dry-run', action='store_true', help='Check what would be installed without actually installing')
    
    args = parser.parse_args()
    
    # Handle --list flag
    if args.list:
        return list_versions()
    
    # Handle --install or --version flag (non-interactive mode)
    if args.install is not None or args.version is not None:
        versions = args.version if args.version is not None else (args.install if args.install else None)
        silent = args.silent or args.json  # JSON mode implies silent
        return install_to_versions(versions, silent=silent, dry_run=args.dry_run)
    
    # Interactive mode (default behavior)
    print("=" * 60)
    print("Korvix3D Blender Bridge - Automated Installer")
    print("=" * 60)
    print()
    
    installer = BlenderInstaller()
    
    # Detect Blender installations
    print("Detecting Blender installations...")
    installations = installer.detect_blender_installations()
    
    if not installations:
        print("❌ No Blender installations detected!")
        print()
        print("Please install Blender first, or manually specify the installation path.")
        print("You can also manually copy the plugin to:")
        if platform.system() == 'Windows':
            print("  %APPDATA%\\Blender Foundation\\Blender\\{version}\\scripts\\addons\\")
        elif platform.system() == 'Darwin':
            print("  ~/Library/Application Support/Blender Foundation/Blender/{version}/scripts/addons/")
        else:
            print("  ~/.config/blender/{version}/scripts/addons/")
        return 1
    
    print(f"✓ Found {len(installations)} Blender installation(s):")
    print()
    
    # Display installations
    for i, inst in enumerate(installations, 1):
        print(f"{i}. Blender {inst['version']} ({inst['source']})")
        print(f"   Addons path: {inst['addons_path']}")
        print()
    
    # Ask user which to install to
    if len(installations) == 1:
        selected = installations[0]
        print(f"Installing to Blender {selected['version']}...")
    else:
        print("Which installation would you like to install to? (Enter number, or 'all' for all)")
        try:
            choice_input = input("Choice: ").strip().lower()
            if choice_input == 'all':
                # Install to all versions
                selected = None
            else:
                choice = int(choice_input)
                if 1 <= choice <= len(installations):
                    selected = installations[choice - 1]
                else:
                    print("Invalid choice!")
                    return 1
        except (ValueError, KeyboardInterrupt):
            print("Installation cancelled.")
            return 1
    
    # Install plugin
    print()
    print("Installing plugin...")
    
    if selected is None:
        # Install to all versions
        all_success = True
        for inst in installations:
            success, message = installer.install_to_path(inst['addons_path'], inst['version'])
            if success:
                print(f"✓ Blender {inst['version']}: {message}")
            else:
                print(f"❌ Blender {inst['version']}: {message}")
                all_success = False
        if not all_success:
            return 1
    else:
        success, message = installer.install_to_path(selected['addons_path'], selected['version'])
        if not success:
            print(f"❌ {message}")
            return 1
        print(f"✓ {message}")
    
    # Success message
    print()
    print("=" * 60)
    print("✓ Installation Complete!")
    print("=" * 60)
    print()
    print("To use the bridge:")
    print("1. Open Blender")
    print("2. Go to Edit → Preferences → Add-ons")
    print("3. Search for 'Korvix3D'")
    print("4. Enable the 'Korvix3D Bridge' add-on")
    print("5. The add-on will appear in the 3D Viewport sidebar (press N to open)")
    print()
    
    return 0


if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\nInstallation cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Installation failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

