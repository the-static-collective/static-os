@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel% equ 0 (
 py -3 -c "from PIL import Image" >nul 2>nul
 if errorlevel 1 (
  echo Pillow is missing. Run INSTALL-FIRST-LIGHT-PILLOW.cmd once if you want to install it.
  pause
  exit /b 1
 )
 py -3 workshop.py --first-light %*
) else (
 python -c "from PIL import Image" >nul 2>nul
 if errorlevel 1 (
  echo Python or Pillow missing. Install Python 3.10+ and run INSTALL-FIRST-LIGHT-PILLOW.cmd.
  pause
  exit /b 1
 )
 python workshop.py --first-light %*
)
pause
