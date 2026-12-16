@echo off
rem Stop the control-plane backend on port 8787 (only if it is control_plane.server).
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0server.ps1" -Action Stop
exit /b %errorlevel%
