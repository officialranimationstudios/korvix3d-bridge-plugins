"""
Build script for Korvix3D Blender Add-on
Creates a distributable extension package using Blender's extension system.
Dependencies are declared as wheels in blender_manifest.toml.
"""

import os
import sys
import subprocess
import shutil
import zipfile
from pathlib import Path


WHEEL_PACKAGES = [
    'requests',
    'urllib3',
    'charset-normalizer',
    'certifi',
    'idna',
]


def download_wheels(wheels_dir: Path):
    """Download pure-Python wheels for all platforms"""
    wheels_dir.mkdir(exist_ok=True)

    # All our deps are py3-none-any so one download covers all platforms
    subprocess.check_call([
        sys.executable, '-m', 'pip', 'download',
        *WHEEL_PACKAGES,
        '--only-binary=:all:',
        '--python-version', '3.11',
        '--platform', 'any',
        '--no-deps',
        '-d', str(wheels_dir),
    ])
    print(f"Wheels downloaded to {wheels_dir}")


def create_extension_package():
    """Create a distributable extension zip"""

    addon_dir = Path(__file__).parent
    build_dir = addon_dir / 'build'
    dist_dir = addon_dir / 'dist'

    build_dir.mkdir(exist_ok=True)
    dist_dir.mkdir(exist_ok=True)

    addon_name = 'korvix3d_bridge'
    build_addon_dir = build_dir / addon_name

    if build_addon_dir.exists():
        shutil.rmtree(build_addon_dir)

    ignore = shutil.ignore_patterns(
        'build',
        'dist',
        '__pycache__',
        '*.pyc',
        '*.pyo',
        '*.pyd',
        '*.zip',
        'tests',
        'docs',
        'libs',
        'TODO_COMPLETE.md',
        'test_addon.py',
    )
    shutil.copytree(addon_dir, build_addon_dir, ignore=ignore)

    # Download fresh wheels
    wheels_dir = build_addon_dir / 'wheels'
    download_wheels(wheels_dir)

    # Create zip package
    zip_path = dist_dir / f'{addon_name}.zip'

    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(build_addon_dir):
            for file in files:
                file_path = Path(root) / file
                arc_path = file_path.relative_to(build_addon_dir.parent)
                zipf.write(file_path, arc_path)

    print(f"Extension package created: {zip_path}")
    return True


if __name__ == '__main__':
    print("Building Korvix3D Blender Bridge extension package...")

    if create_extension_package():
        print("Build completed successfully!")
    else:
        print("Build failed!")
        sys.exit(1)
