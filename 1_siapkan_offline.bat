@echo off
echo ===================================================
echo   TAHAP 1: PERSIAPAN RESOURCE (ONLINE)
echo   Script ini mendownload file library ke folder 'packages'
echo   Pastikan internet TERHUBUNG.
echo ===================================================
echo.
mkdir packages
echo [1/2] Mendownload pip packaging tools...
python -m pip download pip setuptools wheel -d packages

echo [2/2] Mendownload library project...
echo Pastikan 'tesseract-ocr-w64-setup-5.5.0.20241111.exe' sudah anda copy manual ke folder 'packages' jika belum ada.
python -m pip download -r requirements.txt -d packages
echo.
echo ===================================================
echo   DOWNLOAD SELESAI!
echo   Folder 'packages' kini berisi file resource offline.
echo   Anda bisa memutuskan koneksi internet sekarang.
echo   Lanjut ke file '2_install_offline.bat'
echo ===================================================
pause
