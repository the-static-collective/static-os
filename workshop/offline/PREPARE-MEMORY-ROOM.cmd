@echo off
cd /d "%~dp0"
where py >nul 2>&1
if %errorlevel% equ 0 (
 py -3 memory_room.py %*
) else (
 python memory_room.py %*
)
pause
