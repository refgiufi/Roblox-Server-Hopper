@echo off
setlocal
cd /d "%~dp0"

echo ==================================================
echo  Build Roblox Server Hopper (.exe)
echo ==================================================
echo.

python -m pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo [1/2] PyInstaller belum terpasang. Menginstall PyInstaller...
    python -m pip install pyinstaller
    if errorlevel 1 (
        echo Gagal menginstall PyInstaller. Pastikan Python & pip aktif.
        pause
        exit /b 1
    )
) else (
    echo [1/2] PyInstaller sudah terpasang.
)

echo [2/2] Memulai proses build .exe...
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
    echo Build gagal! Periksa pesan error di atas.
    pause
    exit /b 1
)

echo.
echo ==================================================
echo  SELESAI! File .exe ada di:
echo  %cd%\dist\RobloxServerHopper.exe
echo ==================================================
pause
