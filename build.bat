@echo off
setlocal
cd /d "%~dp0"
set PY=py
where py >nul 2>nul || set PY=python
%PY% -c "import PyInstaller" >nul 2>nul
if errorlevel 1 (
  echo PyInstaller is not installed.
  echo Install once with: %PY% -m pip install pyinstaller
  echo Internet is required for the one-time PyInstaller installation.
  pause
  exit /b 1
)
%PY% -m PyInstaller --onefile --windowed --clean --name NextGen-Routers-LemurLab-Installer --add-data "qm_s.tar.gz;." qm_installer.py
if errorlevel 1 goto err
echo.
echo Build complete: dist\NextGen-Routers-LemurLab-Installer.exe
pause
exit /b 0
:err
echo Build failed. Check Python and PyInstaller installation.
pause
exit /b 1
