@echo off
echo ===================================================
echo   TAHAP 2: INSTALASI OFFLINE
echo   Script ini menginstall library dari folder 'packages'
echo   TIDAK PERLU INTERNET.
echo ===================================================
echo.
if not exist packages (
    echo [ERROR] Folder 'packages' tidak ditemukan!
    echo Harap jalankan '1_siapkan_offline.bat' terlebih dahulu
    echo (saat masih ada internet).
    pause
    exit
)

echo [1/2] Mengupdate pip offline...
python -m pip install --no-index --find-links=packages pip setuptools wheel

echo [2/2] Menginstall library project offline...
python -m pip install --no-index --find-links=packages -r requirements.txt

echo.
echo [3/3] Menginstall Tesseract OCR...
if exist "packages\tesseract-ocr-w64-setup-5.5.0.20241111.exe" (
    echo    Installing Tesseract OCR silently...
    start /wait "" "packages\tesseract-ocr-w64-setup-5.5.0.20241111.exe" /S
    echo    Tesseract Installed!
) else (
    echo    [WARNING] Installer Tesseract tidak ditemukan di folder packages.
    echo    Pastikan 'tesseract-ocr-w64-setup-5.5.0.20241111.exe' ada.
)

echo.
echo ===================================================
echo   SETUP BERHASIL!
echo   Program siap dijalankan.
echo ===================================================
pause
