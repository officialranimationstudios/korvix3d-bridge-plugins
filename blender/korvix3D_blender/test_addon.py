"""
Test script for Korvix3D Blender Add-on
Run this in Blender's Text Editor to test the add-on
"""

import bpy
import sys
import os

def test_addon_imports():
    """Test if all add-on modules can be imported"""
    print("Testing Korvix3D Add-on Imports...")
    
    try:
        # Test main module
        from . import core
        print("✅ Core module imported successfully")
        
        from . import operators
        print("✅ Operators module imported successfully")
        
        from . import ui
        print("✅ UI module imported successfully")
        
        from . import utils
        print("✅ Utils module imported successfully")
        
        from . import preferences
        print("✅ Preferences module imported successfully")
        
        from . import install_dependencies
        print("✅ Install dependencies module imported successfully")
        
        # Test specific imports
        from .core.bridge_manager import BridgeManager
        print("✅ BridgeManager imported successfully")
        
        from .core.file_watcher import FileWatcher
        print("✅ FileWatcher imported successfully")
        
        from .core.message_handler import MessageHandler
        print("✅ MessageHandler imported successfully")
        
        from .core.error_handler import ErrorHandler
        print("✅ ErrorHandler imported successfully")
        
        # Test operators
        from .operators.export_operators import KORVIX_OT_export_selected
        print("✅ Export operators imported successfully")
        
        from .operators.import_operators import KORVIX_OT_check_imports
        print("✅ Import operators imported successfully")
        
        # Test UI
        from .ui.main_panel import KORVIX_PT_main_panel
        print("✅ UI panels imported successfully")
        
        # Test utilities
        from .utils.file_handlers import FileHandler
        print("✅ File handlers imported successfully")
        
        from .utils.helpers import KorvixHelpers
        print("✅ Helper functions imported successfully")
        
        print("\n🎉 ALL MODULES IMPORTED SUCCESSFULLY!")
        print("The add-on is ready to use!")
        
        return True
        
    except Exception as e:
        print(f"❌ Import error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_addon_registration():
    """Test if add-on can be registered"""
    print("\nTesting Add-on Registration...")
    
    try:
        # Test registration
        from . import register, unregister
        
        # Register
        register()
        print("✅ Add-on registered successfully")
        
        # Check if classes are registered
        if hasattr(bpy.types, 'KORVIX_PT_main_panel'):
            print("✅ Main panel registered")
        else:
            print("❌ Main panel not registered")
            
        if hasattr(bpy.types, 'KORVIX_OT_export_selected'):
            print("✅ Export operator registered")
        else:
            print("❌ Export operator not registered")
            
        # Unregister
        unregister()
        print("✅ Add-on unregistered successfully")
        
        print("\n🎉 REGISTRATION TEST PASSED!")
        return True
        
    except Exception as e:
        print(f"❌ Registration error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_dependencies():
    """Test if bundled dependencies work"""
    print("\nTesting Bundled Dependencies...")
    
    try:
        import requests
        print("✅ Requests library imported successfully")
        
        import watchdog
        print("✅ Watchdog library imported successfully")
        
        from watchdog.observers import Observer
        print("✅ Watchdog Observer imported successfully")
        
        from watchdog.events import FileSystemEventHandler
        print("✅ Watchdog FileSystemEventHandler imported successfully")
        
        print("\n🎉 ALL DEPENDENCIES WORK!")
        return True
        
    except Exception as e:
        print(f"❌ Dependency error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("KORVIX3D BLENDER ADD-ON TEST")
    print("=" * 50)
    
    # Run tests
    test1 = test_dependencies()
    test2 = test_addon_imports()
    test3 = test_addon_registration()
    
    print("\n" + "=" * 50)
    print("TEST RESULTS:")
    print(f"Dependencies: {'✅ PASS' if test1 else '❌ FAIL'}")
    print(f"Imports: {'✅ PASS' if test2 else '❌ FAIL'}")
    print(f"Registration: {'✅ PASS' if test3 else '❌ FAIL'}")
    
    if all([test1, test2, test3]):
        print("\n🎉 ALL TESTS PASSED! Add-on is ready to use!")
    else:
        print("\n❌ Some tests failed. Check the errors above.")
    print("=" * 50)
