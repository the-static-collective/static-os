@echo off
cd /d "%~dp0"
where py >nul 2>&1
if %errorlevel% equ 0 (
 py -3 ghot_home.py %*
) else (
 python ghot_home.py %*
)
pause
