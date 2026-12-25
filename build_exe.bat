@echo off
setlocal
cd /d "%~dp0"

echo ==================================================
echo  Build Roblox Server Hopper (.exe)
echo ==================================================
echo.

python -m pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo [1/2] PyInstaller not found. Installing PyInstaller...
    python -m pip install pyinstaller
    if errorlevel 1 (
        echo Failed to install PyInstaller. Make sure Python and pip are available.
        pause
        exit /b 1
    )
) else (
    echo [1/2] PyInstaller is already installed.
)

echo [2/2] Building standalone .exe...
python -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onefile ^
    --windowed ^
    --name "RobloxServerHopper" ^
    --collect-all customtkinter ^
    hopper_app.py

if errorlevel 1 (
    echo.
    echo Build failed! Check the error messages above.
    pause
    exit /b 1
)

echo.
echo ==================================================
echo  DONE! Your executable is located at:
echo  %cd%\dist\RobloxServerHopper.exe
echo ==================================================
pause
