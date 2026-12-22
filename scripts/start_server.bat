@echo off
setlocal
set "PORT=%~1"
if "%PORT%"=="" set "PORT=8088"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_server.ps1" -Port %PORT%
exit /b %ERRORLEVEL%
