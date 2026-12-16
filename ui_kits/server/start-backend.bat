@echo off
rem Start the control-plane backend on 127.0.0.1:8787 without opening a browser.
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0server.ps1" -Action Start -NoBrowser
exit /b %errorlevel%
