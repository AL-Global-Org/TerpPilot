@echo off
rem Takes TerpPilot off this PC. It asks about each thing first. All in one line, because this file goes as well.
setlocal & set "PSModulePath=" & cd /d "%TEMP%" & powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0src\remove.ps1" & call set code=%%errorlevel%% & pause & call exit /b %%code%%
