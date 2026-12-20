@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (python ark_install.py) else (py -3 ark_install.py)
pause
