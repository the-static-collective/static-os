@echo off
cd /d "%~dp0"
where py >nul 2>&1
if %errorlevel% equ 0 (
 py -3 workshop.py --covenant %*
) else (
 python workshop.py --covenant %*
)
pause
