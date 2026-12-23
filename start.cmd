@echo off
rem Starts TerpPilot. Then press Ctrl+Alt+L and talk.
if not exist "%~dp0.venv\Scripts\pythonw.exe" goto missing
if exist "%~dp0.venv\unfinished" goto missing
"%~dp0.venv\Scripts\python.exe" -c "" >nul 2>nul || goto missing
start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0src\start.py"
exit /b 0
:missing
echo.
echo   TerpPilot is not set up yet, or its setup was cut off. Run install.cmd, it goes on from there.
echo.
pause
exit /b 1
