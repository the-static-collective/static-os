@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel% equ 0 (
 py -3 workshop.py --correspondence %*
) else (
 python workshop.py --correspondence %*
)
pause
