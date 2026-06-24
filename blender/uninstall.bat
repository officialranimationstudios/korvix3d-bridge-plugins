@echo off
REM Korvix3D Blender Bridge Uninstaller
REM Windows batch script wrapper

python uninstall.py %*

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Uninstallation failed. Check the error messages above.
    pause
    exit /b %ERRORLEVEL%
)

exit /b 0
