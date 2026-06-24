"""
Automated uninstaller for Korvix3D Blender Bridge
Removes plugin files from all detected Blender installations
"""

import os
import sys
import shutil
import platform
import json
import argparse
from pathlib import Path

# Fix encoding issues on Windows
if platform.system() == 'Windows':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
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


class BlenderUninstaller:
    """Automated uninstaller for Korvix3D Blender Bridge"""
    
    def __init__(self):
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
        
        appdata = os.getenv('APPDATA')
        if not appdata:
            return installations
        
        blender_base = Path(appdata) / "Blender Foundation" / "Blender"
        if not blender_base.exists():
            return installations
        
        # Scan for version directories
        for version_dir in blender_base.iterdir():
            if version_dir.is_dir():
                version = version_dir.name
                
                # Check for legacy addon location
                legacy_addons = version_dir / "scripts" / "addons"
                if (legacy_addons / ADDON_FOLDER_NAME).exists():
                    installations.append({
                        'version': version,
                        'addons_path': str(legacy_addons),
                        'source': 'user_addons'
                    })
                
                # Check for extension location
                extension_addons = version_dir / "extensions" / "user_default"
                if (extension_addons / EXTENSION_FOLDER_NAME).exists():
                    installations.append({
                        'version': version,
                        'addons_path': str(extension_addons),
                        'source': 'user_addons'
                    })
        
        return installations
    
    def _detect_macos(self):
        """Detect Blender installations on macOS"""
        installations = []
        
        blender_base = Path.home() / "Library" / "Application Support" / "Blender Foundation" / "Blender"
        if not blender_base.exists():
            return installations
        
        # Scan for version directories
        for version_dir in blender_base.iterdir():
            if version_dir.is_dir():
                version = version_dir.name
                
                # Check for legacy addon location
                legacy_addons = version_dir / "scripts" / "addons"
                if (legacy_addons / ADDON_FOLDER_NAME).exists():
                    installations.append({
                        'version': version,
                        'addons_path': str(legacy_addons),
                        'source': 'user_addons'
                    })
                
                # Check for extension location
                extension_addons = version_dir / "extensions" / "user_default"
                if (extension_addons / EXTENSION_FOLDER_NAME).exists():
                    installations.append({
                        'version': version,
                        'addons_path': str(extension_addons),
                        'source': 'user_addons'
                    })
        
        return installations
    
    def _detect_linux(self):
        """Detect Blender installations on Linux"""
        installations = []
        
        blender_base = Path.home() / ".config" / "blender"
        if not blender_base.exists():
            return installations
        
        # Scan for version directories
        for version_dir in blender_base.iterdir():
            if version_dir.is_dir():
                version = version_dir.name
                
                # Check for legacy addon location
                legacy_addons = version_dir / "scripts" / "addons"
                if (legacy_addons / ADDON_FOLDER_NAME).exists():
                    installations.append({
                        'version': version,
                        'addons_path': str(legacy_addons),
                        'source': 'user_addons'
                    })
                
                # Check for extension location
                extension_addons = version_dir / "extensions" / "user_default"
                if (extension_addons / EXTENSION_FOLDER_NAME).exists():
                    installations.append({
                        'version': version,
                        'addons_path': str(extension_addons),
                        'source': 'user_addons'
                    })
        
        return installations
    
    def uninstall_from_path(self, addons_path, version=None):
        """
        Uninstall plugin from a specific addons path
        
        Args:
            addons_path: Target addons directory
            version: Blender version (for display purposes)
        
        Returns:
            (success, message) tuple
        """
        try:
            target_path = Path(addons_path)
            removed_items = []
            
            # Remove plugin folder for both legacy and extension structures
            for folder_name in [ADDON_FOLDER_NAME, EXTENSION_FOLDER_NAME]:
                plugin_path = target_path / folder_name
                if plugin_path.exists():
                    try:
                        shutil.rmtree(plugin_path)
                        removed_items.append(f"Plugin folder: {plugin_path}")
                    except Exception as e:
                        return False, f"Failed to remove plugin folder {plugin_path}: {e}"
            
            version_str = f" (Blender {version})" if version else ""
            if removed_items:
                return True, f"Successfully uninstalled{version_str}\nRemoved:\n  " + "\n  ".join(removed_items)
            else:
                return True, f"Nothing found to remove{version_str}"
            
        except Exception as e:
            return False, f"Uninstallation failed: {str(e)}"


def uninstall_from_versions(versions, silent=False):
    """
    Uninstall plugin from specific versions
    
    Args:
        versions: List of version strings to uninstall from, or None/empty for all
        silent: If True, suppress all output except JSON
    """
    uninstaller = BlenderUninstaller()
    installations = uninstaller.detect_blender_installations()
    
    if not installations:
        result = {'success': True, 'message': 'No Blender installations with plugin found', 'uninstalled_versions': []}
        if silent:
            print(json.dumps(result))
        else:
            print(json.dumps(result, indent=2))
        return 0
    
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
    
    # Uninstall from all selected installations
    results = []
    for inst in installations:
        success, message = uninstaller.uninstall_from_path(inst['addons_path'], inst['version'])
        results.append({
            'version': inst['version'],
            'success': success,
            'message': message,
            'path': inst['addons_path']
        })
    
    # Check if all uninstallations succeeded
    all_success = all(r['success'] for r in results)
    
    result = {
        'success': all_success,
        'uninstalled_versions': [r['version'] for r in results if r['success']],
        'results': results,
        'errors': [r['message'] for r in results if not r['success']]
    }
    
    if silent:
        print(json.dumps(result))
    else:
        print(json.dumps(result, indent=2))
    return 0 if all_success else 1


def main():
    """Main uninstaller function"""
    parser = argparse.ArgumentParser(description='Korvix3D Blender Bridge Uninstaller')
    parser.add_argument('--version', nargs='+', metavar='VERSION', help='Uninstall from specific version(s)')
    parser.add_argument('--silent', action='store_true', help='Silent mode: suppress all output except JSON')
    parser.add_argument('--json', action='store_true', help='Output JSON instead of human-readable text')
    
    args = parser.parse_args()
    
    # Handle non-interactive mode
    if args.version is not None or args.silent or args.json:
        versions = args.version if args.version else None
        silent = args.silent or args.json
        return uninstall_from_versions(versions, silent=silent)
    
    # Interactive mode (default behavior)
    print("=" * 60)
    print("Korvix3D Blender Bridge - Uninstaller")
    print("=" * 60)
    print()
    
    uninstaller = BlenderUninstaller()
    
    # Detect installations
    print("Step 1/2: Detecting Blender installations...", end=' ', flush=True)
    installations = uninstaller.detect_blender_installations()
    
    if not installations:
        print("✗")
        print("\nNo Blender installations with plugin found.")
        print("Plugin may already be uninstalled or Blender is not installed.")
        return 0
    
    print("✓")
    print(f"✓ Found {len(installations)} Blender installation(s) with plugin:\n")
    
    for i, inst in enumerate(installations, 1):
        print(f"  {i}. Blender {inst['version']} ({inst['source']})")
        print(f"     Addons path: {inst['addons_path']}")
    
    print()
    
    # Ask user which versions to uninstall
    if len(installations) == 1:
        selected = installations[0]
        print(f"Uninstalling from Blender {selected['version']}...")
    else:
        print("Which version(s) would you like to uninstall?")
        print("  Enter version numbers separated by commas (e.g., 1,2,3)")
        print("  Or press Enter to uninstall from all versions")
        print()
        
        try:
            response = input("Selection: ").strip()
            if not response:
                # Uninstall from all
                selected_installations = installations
            else:
                indices = [int(x.strip()) - 1 for x in response.split(',')]
                selected_installations = [installations[i] for i in indices if 0 <= i < len(installations)]
        except (ValueError, KeyboardInterrupt):
            print("\nUninstallation cancelled.")
            return 1
        
        if not selected_installations:
            print("No valid selections. Uninstallation cancelled.")
            return 1
        
        # Confirm
        print("\nYou selected:")
        for inst in selected_installations:
            print(f"  - Blender {inst['version']}")
        print()
        
        try:
            confirm = input("Are you sure you want to uninstall? (yes/no): ").strip().lower()
            if confirm not in ['yes', 'y']:
                print("Uninstallation cancelled.")
                return 0
        except KeyboardInterrupt:
            print("\nUninstallation cancelled.")
            return 1
    
    # Uninstall
    print("\nStep 2/2: Uninstalling...")
    print("=" * 60)
    
    all_success = True
    selected_installations = [selected] if len(installations) == 1 else selected_installations
    for inst in selected_installations:
        print(f"\nUninstalling from Blender {inst['version']}...")
        try:
            success, message = uninstaller.uninstall_from_path(inst['addons_path'], inst['version'])
            if success:
                print(f"✓ {message}")
            else:
                print(f"✗ {message}")
                all_success = False
        except Exception as e:
            print(f"✗ Uninstallation failed: {e}")
            all_success = False
    
    print()
    print("=" * 60)
    if all_success:
        print("✓ Uninstallation Complete!")
    else:
        print("⚠ Uninstallation completed with warnings")
    print("=" * 60)
    print()
    print("Next steps:")
    print("1. Restart Blender (if already open)")
    print("2. The plugin will no longer appear in Add-ons preferences")
    print()
    
    return 0 if all_success else 1


if __name__ == "__main__":
    try:
        exit_code = main()
        if sys.stdin.isatty():
            input("\nPress Enter to exit...")
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\nUninstallation cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n✗ Uninstallation failed with error: {e}")
        import traceback
        traceback.print_exc()
        if sys.stdin.isatty():
            input("\nPress Enter to exit...")
        sys.exit(1)
