@echo off
setlocal EnableDelayedExpansion
title Build Monitoring Canggih
cd /d "%~dp0"

echo ============================================
 echo   Build Monitoring Canggih v5 menjadi EXE
echo ============================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python tidak ditemukan. Install Python terlebih dahulu.
    pause
    exit /b 1
)

echo [1/4] Memeriksa modul pendukung (PyInstaller, Pillow, OpenCV, ReportLab)...
python -m pip install --upgrade pyinstaller Pillow opencv-python reportlab >nul 2>&1
if errorlevel 1 (
    echo [PERINGATAN] Instalasi dependensi gagal. Build tetap dicoba.
)

echo [2/4] Membersihkan build lama...
if exist "build" rmdir /s /q "build" >nul 2>&1
if exist "dist" rmdir /s /q "dist" >nul 2>&1
if exist "MonitoringCanggih.spec" del /q "MonitoringCanggih.spec" >nul 2>&1

echo [3/4] Membuild EXE... (Mohon tunggu beberapa saat)
python -m PyInstaller --noconfirm --clean --onefile --noconsole --name "MonitoringCanggih" ^
    --collect-all reportlab ^
    "monitoring_canggih.py"
if errorlevel 1 (
    echo.
    echo [ERROR] Build gagal. Periksa log PyInstaller di atas.
    pause
    exit /b 1
)

echo [4/4] Memindahkan hasil build...
if exist "dist\MonitoringCanggih.exe" (
    copy /y "dist\MonitoringCanggih.exe" "MonitoringCanggih.exe" >nul
    echo.
    echo ============================================
    echo   BERHASIL! Cek file MonitoringCanggih.exe
    echo ============================================
) else (
    echo [ERROR] File hasil build tidak ditemukan.
    pause
    exit /b 1
)
pause >nul
endlocal