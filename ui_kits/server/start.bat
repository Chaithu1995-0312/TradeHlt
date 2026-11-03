@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0server.ps1" -Action Start %*
exit /b %errorlevel%
