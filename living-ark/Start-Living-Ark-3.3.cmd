@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (python ark_gui.py) else (py -3 ark_gui.py)
if errorlevel 1 pause
