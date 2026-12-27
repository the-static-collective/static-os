@echo off
cd /d "%~dp0"
where py >nul 2>&1
if %errorlevel% equ 0 (
 py -3 ring_body_demo.py %*
) else (
 python ring_body_demo.py %*
)
pause
