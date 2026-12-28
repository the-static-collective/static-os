@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python longwave_workshop.py
) else (
  py -3 longwave_workshop.py
)
if errorlevel 1 pause
