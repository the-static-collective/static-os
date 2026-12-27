@echo off
cd /d "%~dp0"
where py >nul 2>&1
if %errorlevel% equ 0 (
 py -3 whole_body_demo.py %*
) else (
 python whole_body_demo.py %*
)
pause
