# Korvix3D Blender Bridge

A focused Blender add-on for seamless export and import of 3D assets between Blender and Korvix3D software.

## 📁 Folder Structure

```
korvix3D_blender/
├── __init__.py                 # Main add-on entry point
├── manifest.json              # Add-on manifest (Blender 4.5+)
├── requirements.txt            # Python dependencies
├── README.md                  # Documentation
├── core/                      # Core functionality
│   ├── __init__.py
│   ├── bridge_manager.py      # Main bridge controller
│   ├── file_watcher.py        # File system monitoring
│   ├── message_handler.py     # Message processing
│   └── error_handler.py       # Error handling & retry logic
├── operators/                 # Blender operators
│   ├── __init__.py
│   ├── export_operators.py    # Export operations
│   ├── import_operators.py    # Import operations
│   └── material_operators.py  # Material conversion
├── ui/                        # User interface
│   ├── __init__.py
│   ├── main_panel.py          # Main bridge panel
│   ├── material_panel.py      # Material conversion panel
│   ├── status_panel.py        # Status & error display
│   └── dialogs.py             # Modal dialogs
├── utils/                     # Utilities
│   ├── __init__.py
│   ├── file_handlers.py       # File operations
│   ├── material_converters.py # Renderer material conversion
│   ├── config.py              # Configuration
│   └── helpers.py             # Helper functions
├── preferences/               # Settings
│   ├── __init__.py
│   ├── addon_preferences.py   # Add-on settings
│   └── scene_properties.py    # Scene properties
├── assets/                    # Static assets
│   ├── icons/                 # UI icons
│   ├── presets/               # Export presets
│   └── templates/             # Material templates
├── tests/                     # Test suite
│   ├── __init__.py
│   ├── test_export.py
│   ├── test_import.py
│   └── test_materials.py
└── docs/                      # Documentation
    ├── README.md
    ├── user_guide.md
    └── api_reference.md
```

## 🚀 Key Features

- **Export Focus**: Streamlined interface for exporting 3D assets to Korvix3D software
- **Automatic Import**: Background import of assets exported from Korvix3D software
- **Manual Sync Check**: Button to manually check for new exports from your software
- **Progress Tracking**: Real-time export/import progress and status updates
- **Queue Management**: Import queue with batch processing capabilities
- **Material Conversion**: Convert materials between different renderers
- **No Authentication**: Seamless integration without login requirements

## 📦 Installation

1. Download the add-on from the Korvix3D website
2. Open Blender and go to `Edit > Preferences > Add-ons`
3. Click "Install" and select the downloaded add-on file
4. Enable the add-on by checking the box next to "Korvix3D Bridge"

## 🎯 Quick Start

1. **Export**: Select objects and click "Export Selected" in the Korvix3D panel
2. **Name**: Set an asset name when prompted
3. **Export**: Confirm to send to Korvix3D software
4. **Auto Import**: Assets exported from your software will be automatically imported
5. **Manual Check**: Use "Check for Imports" to manually sync

## 🔧 Export

- Export is designed to be a one-click workflow from Blender to Korvix3D.

### Import Features
- **Automatic Import**: Assets are imported automatically when exported from your software
- **Import Queue**: Manage pending imports with batch processing
- **Manual Sync**: Check for new imports manually
- **Progress Tracking**: Real-time import progress and status

## 🔧 Development

### Prerequisites

- Blender 3.0 or higher
- Python 3.7 or higher
- `requests` library for API communication

### Testing

Run the test suite:

```bash
python -m pytest tests/
```

## 📚 Documentation

- See `docs/README.md`

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 📄 License

This add-on is licensed under the MIT License. See [LICENSE](LICENSE.md) for details.

## 🆘 Support

For support and documentation, visit: https://docs.korvix3d.com/blender-addon

## 🔗 Links

- [Website](https://korvix3d.com)
- [Documentation](https://docs.korvix3d.com)
- [GitHub Repository](https://github.com/korvix3d/blender-addon)
- [Issue Tracker](https://github.com/korvix3d/blender-addon/issues)




