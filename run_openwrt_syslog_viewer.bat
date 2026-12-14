@echo off
cd /d "%~dp0"
if exist "%~dp0.venv\Scripts\pythonw.exe" (
    start "" "%~dp0.venv\Scripts\pythonw.exe" "openwrt syslog viewer.py"
) else (
    start "" pythonw "openwrt syslog viewer.py"
)
