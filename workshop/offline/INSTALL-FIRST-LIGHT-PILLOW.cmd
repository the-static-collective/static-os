@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
 set "PYTHON=python"
) else (
 set "PYTHON=py -3"
)
if exist "%~dp0pillow-wheels\requirements-offline.txt" (
 echo Offline Windows x64 Pillow wheel kit found. No internet will be used.
 choice /M "Install the matching verified Pillow 12.3.0 wheel now"
 if errorlevel 2 exit /b 0
 %PYTHON% -m pip install --no-index --no-deps --require-hashes --find-links "%~dp0pillow-wheels" -r "%~dp0pillow-wheels\requirements-offline.txt"
) else (
 echo No offline wheel kit found. Optional online installation of Quarry's original Pillow dependency.
 choice /M "Connect to pip and install Pillow now"
 if errorlevel 2 exit /b 0
 %PYTHON% -m pip install -r donors\quarry-041\requirements.txt
)
pause
