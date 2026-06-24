# Korvix3D Blender Bridge Documentation

## User Guide

### Getting Started
1. Install the add-on in Blender
2. Configure the shared folder path
3. Start the bridge connection
4. Begin exporting and importing assets

### Exporting Assets
- Select objects in Blender
- Click "Export Selected" to send to Korvix3D software

### Importing Assets
- Assets are automatically imported when exported from software
- Use "Check for Imports" to manually sync
- Toggle auto-import on/off as needed

### Material Conversion
- Choose target renderer from dropdown
- Convert materials to optimize for specific renderers
- Reset to standard materials when needed

## API Reference

### Core Classes
- `BridgeManager`: Main controller for bridge operations
- `FileWatcher`: Monitors shared folder for new files
- `MessageHandler`: Processes JSON messages
- `ErrorHandler`: Handles errors and retry logic

### Operators
- `KORVIX_OT_export_selected`: Export selected objects
- `KORVIX_OT_check_imports`: Check for pending imports
- `KORVIX_OT_convert_materials`: Convert materials to target renderer

## Troubleshooting

### Common Issues
1. **Bridge not connecting**: Check shared folder path
2. **Export fails**: Verify file permissions
3. **Import not working**: Check auto-import settings
4. **Material conversion errors**: Ensure target renderer is available

### Error Messages
- Check the Status panel for error details
- Use "Copy Error Log" to send error information
- Clear errors when resolved




