"""
Configuration for Korvix3D Blender Add-on
Contains default settings and configuration constants
"""

# API Configuration
API_CONFIG = {
    'base_url': 'http://localhost:3000',  # Local Korvix3D software
    'timeout': 30,
    'max_retries': 3,
    'retry_delay': 1
}

# File Format Configuration (source .blend only)
SUPPORTED_FORMATS = {
    'export': ['BLEND'],
    'import': ['BLEND']
}

# Export Configuration
EXPORT_CONFIG = {
    'max_file_size': 500 * 1024 * 1024,  # 500MB
    'max_file_size_mb': 500,
    'chunk_size': 1024 * 1024,  # 1MB chunks
    'compression_enabled': True,
    'default_format': 'BLEND',
    'supported_formats': ['BLEND']
}

# Import Configuration
IMPORT_CONFIG = {
    'auto_import_enabled': True,
    'import_check_interval': 30,  # seconds
    'max_queue_size': 100,
    'auto_cleanup': True,
    'backup_imports': True
}

# Asset Configuration
ASSET_CONFIG = {
    'max_name_length': 100,
    'max_description_length': 1000,
    'max_tags': 20,
    'max_tag_length': 30,
    'max_category_length': 50,
    'default_category': 'General'
}

# Error Messages
ERROR_MESSAGES = {
    'network_error': 'Network connection failed. Please check your internet connection.',
    'connection_error': 'Cannot connect to Korvix3D software. Make sure it is running.',
    'file_error': 'File operation failed. Please check file permissions.',
    'validation_error': 'Input validation failed. Please check your input.',
    'api_error': 'API request failed. Please try again later.',
    'export_error': 'Export operation failed. Please check your file and try again.',
    'import_error': 'Import operation failed. Please try again.',
    'unknown_error': 'An unknown error occurred. Please contact support.'
}

# Success Messages
SUCCESS_MESSAGES = {
    'export_success': 'Asset exported successfully to Korvix3D software',
    'import_success': 'Asset imported successfully from Korvix3D software',
    'connection_success': 'Connected to Korvix3D software',
    'validation_success': 'Export data validated successfully'
}

# File Extensions (source .blend only)
FILE_EXTENSIONS = {
    'BLEND': '.blend'
}

# MIME Types
MIME_TYPES = {
    '.blend': 'application/x-blender'
}




