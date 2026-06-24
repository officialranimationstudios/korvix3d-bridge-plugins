# Korvix3D Blender Add-on Installation Guide

## Quick Installation

### Method 1: Automated Installer (Recommended)
1. **Open Korvix3D Asset Hub**: Launch the Korvix3D Asset Hub application
2. **Go to Bridges Page**: Navigate to the Bridges section
3. **Click Install Plugin**: Click the "Install Plugin" button next to the Blender Bridge
4. **Select Version**: If multiple Blender versions are detected, choose which one to install to
5. **Done!**: The plugin will be installed automatically
6. **Enable in Blender**: Open Blender → Edit → Preferences → Add-ons → Search "Korvix3D" → Enable

**Note**: You can also run the installer manually:
- **Windows**: Double-click `install.bat` in the `bridges/blender/` folder
- **macOS/Linux**: Run `./install.sh` in the `bridges/blender/` folder

### Method 2: Install as ZIP
1. **Download the add-on**: Get the `korvix3D_blender.zip` file
2. **Open Blender**: Launch Blender 4.5 or later
3. **Go to Preferences**: Edit → Preferences → Add-ons
4. **Install Add-on**: Click "Install..." button
5. **Select ZIP file**: Choose the `korvix3D_blender.zip` file
6. **Enable Add-on**: Check the box next to "Korvix3D Bridge"
7. **Done!**: The add-on is now installed and ready to use

### Method 3: Manual Installation
1. **Extract the ZIP**: Extract `korvix3D_blender.zip` to a folder
2. **Copy to Add-ons**: Copy the `korvix3D_blender` folder to your Blender add-ons directory:
   - **Windows**: `%APPDATA%\Blender Foundation\Blender\4.5\scripts\addons\`
   - **macOS**: `~/Library/Application Support/Blender Foundation/Blender/4.5/scripts/addons/`
   - **Linux**: `~/.config/blender/4.5/scripts/addons/`
3. **Restart Blender**: Close and reopen Blender
4. **Enable Add-on**: Go to Edit → Preferences → Add-ons → Search "Korvix3D" → Enable

## Verification

### Test the Installation
1. **Open Blender**: Launch Blender
2. **Open Text Editor**: Switch to Text Editor workspace
3. **Load Test Script**: Open the `test_addon.py` file from the add-on folder
4. **Run Test**: Click "Run Script" button
5. **Check Results**: All tests should show "✅ PASS"

### Check UI
1. **Switch to 3D Viewport**: Go to 3D Viewport workspace
2. **Open Sidebar**: Press `N` key or click the arrow on the right
3. **Find Korvix3D Tab**: Look for "Korvix3D" tab in the sidebar
4. **Verify Panels**: You should see:
   - Main Bridge panel
   - Material Conversion panel
   - Status panel

## Troubleshooting

### Common Issues

#### "No module named 'watchdog'" Error
- **Solution**: The add-on includes bundled dependencies in the `libs` folder
- **Check**: Make sure the `libs` folder is present in the add-on directory
- **Fix**: Reinstall the add-on or download a fresh copy

#### Add-on Not Appearing in Preferences
- **Check**: Make sure you're using Blender 4.5 or later
- **Check**: Verify the add-on folder is in the correct location
- **Check**: Look for any error messages in the Blender console

#### UI Panels Not Showing
- **Check**: Make sure the add-on is enabled in Preferences
- **Check**: Switch to 3D Viewport workspace
- **Check**: Open the sidebar (press `N` key)

#### Import Errors
- **Check**: Run the test script (`test_addon.py`) to identify specific issues
- **Check**: Look for error messages in the Blender console
- **Check**: Ensure all files are present in the add-on folder

### Getting Help

1. **Check Console**: Look for error messages in Blender's console
2. **Run Test Script**: Use `test_addon.py` to diagnose issues
3. **Check Logs**: Look for error logs in the shared folder
4. **Contact Support**: Send error messages and logs to the development team

## First Use

### Setup Bridge Connection
1. **Open Korvix3D Software**: Launch the main Korvix3D application
2. **Choose Shared Folder**: Select a folder for communication between Blender and Korvix3D
3. **Start Bridge**: In Blender, go to the Korvix3D panel and click "Start Bridge"
4. **Verify Connection**: The status should show "Connected"

### Export Assets
1. **Select Objects**: Choose objects you want to export
2. **Choose Export Type**: Select "Export Selected", "Export Scene", or "Export Collection"
3. **Set Asset Name**: Enter a name for your asset
4. **Choose Renderer**: Select the target renderer (Shared, Cycles, Eevee, V-Ray)
5. **Export**: Click the export button

### Import Assets
1. **Auto-Import**: Assets are automatically imported when exported from Korvix3D software
2. **Manual Check**: Use "Check for Imports" to manually sync
3. **Toggle Auto-Import**: Use the toggle button to enable/disable automatic importing

### Material Conversion
1. **Select Objects**: Choose objects with materials to convert
2. **Choose Renderer**: Select target renderer from dropdown
3. **Convert**: Click "Convert Materials" button
4. **Reset**: Use "Reset Materials" to return to standard materials

## System Requirements

- **Blender**: Version 4.5 or later
- **Python**: 3.12 (included with Blender)
- **Operating System**: Windows 10+, macOS 10.15+, or Linux
- **Memory**: 4GB RAM minimum, 8GB recommended
- **Storage**: 100MB free space for add-on and dependencies

## Dependencies

The add-on includes the following bundled dependencies:
- **watchdog**: File system monitoring
- **requests**: HTTP requests (for future features)
- **certifi**: SSL certificates
- **charset_normalizer**: Character encoding detection
- **idna**: Internationalized domain names
- **urllib3**: HTTP client library

All dependencies are automatically included and don't require separate installation.

## Support

For technical support or bug reports:
1. Check this installation guide
2. Run the test script to identify issues
3. Check the Blender console for error messages
4. Contact the development team with detailed error information

---

**Note**: This add-on is designed to work with the Korvix3D software. Make sure you have the main Korvix3D application installed and running for full functionality.
