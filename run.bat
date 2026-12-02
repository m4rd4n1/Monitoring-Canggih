@echo off
setlocal
title Menjalankan Monitoring Canggih
color 0B
cd /d "%~dp0"

echo ===================================================
echo       MEMULAI APLIKASI MONITORING CANGGIH v5
echo ===================================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python tidak ditemukan.
    echo Install Python 3.8+ dari https://www.python.org/downloads/
    echo Pastikan opsi "Add Python to PATH" dicentang.
    pause
    exit /b 1
)

:: Cek modul opsional (tidak wajib untuk menjalankan aplikasi)
python -c "import PIL" >nul 2>&1
if errorlevel 1 echo [INFO] Pillow belum terinstal - tampilan foto memakai fallback Tk.
python -c "import cv2" >nul 2>&1
if errorlevel 1 echo [INFO] OpenCV belum terinstal - pemutaran video nonaktif.
python -c "import reportlab" >nul 2>&1
if errorlevel 1 echo [INFO] ReportLab belum terinstal - ekspor PDF nonaktif.
echo.
echo Sedang memuat modul dan tampilan antarmuka...
echo.

python monitoring_canggih.py
set EXITCODE=%errorlevel%
if not "%EXITCODE%"=="0" (
    echo.
    echo [ERROR] Aplikasi berhenti dengan kode %EXITCODE%.
    echo Log error: %USERPROFILE%\monitoring_canggih.log
    pause
)
endlocal