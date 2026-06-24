# Dependency Management for Korvix3D Blender Add-on

## 📦 **Dependencies Required**

The add-on requires these Python packages:
- `requests>=2.25.0` - For HTTP communication
- `watchdog>=2.1.0` - For file system monitoring

## 🚀 **Installation Methods**

### **Method 1: Automatic Installation (Recommended)**
1. Install the add-on in Blender
2. Open the Korvix3D panel in the 3D View sidebar
3. Click "Install Dependencies" button
4. Wait for installation to complete

### **Method 2: Manual Installation**
Run this in Blender's Python console:
```python
import subprocess
import sys

# Install dependencies
packages = ['requests>=2.25.0', 'watchdog>=2.1.0']
for package in packages:
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])
```

### **Method 3: Bundled Package**
1. Download the bundled package from releases
2. Install the add-on normally
3. Dependencies are already included

## 🔧 **Development Setup**

### **For Developers:**
```bash
# Install dependencies locally
pip install -r requirements.txt

# Build bundled package
python build.py
```

### **For Users:**
- Use the automatic installation method
- Or download the bundled package

## ⚠️ **Troubleshooting**

### **Permission Errors:**
- Run Blender as Administrator (Windows)
- Use `--user` flag: `pip install --user requests watchdog`

### **Network Issues:**
- Check internet connection
- Try installing packages individually
- Use bundled package as fallback

### **Blender Python Issues:**
- Ensure you're using Blender's Python console
- Check Blender version compatibility
- Try restarting Blender after installation

## 📋 **Verification**

To verify dependencies are installed:
```python
# In Blender's Python console
try:
    import requests
    import watchdog
    print("All dependencies are available!")
except ImportError as e:
    print(f"Missing dependency: {e}")
```

## 🎯 **Fallback Mode**

If dependencies can't be installed, the add-on will:
- Show dependency installation button
- Disable advanced features
- Provide basic functionality only
- Display helpful error messages




