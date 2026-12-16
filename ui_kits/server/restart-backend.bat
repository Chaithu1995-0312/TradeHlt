@echo off
rem Stop the backend on port 8787, wait for the port to free, start it again (loads code changes).
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0server.ps1" -Action Restart -NoBrowser
exit /b %errorlevel%
