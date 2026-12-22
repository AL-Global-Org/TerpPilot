@echo off
rem Sets TerpPilot up in this folder. Double-click it, or: install.cmd -Brain local -Voice local -Yes
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0src\install.ps1" %*
set code=%errorlevel%
echo %cmdcmdline% | find /i "/c" >nul && if "%~1"=="" pause
exit /b %code%
