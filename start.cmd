@echo off
rem Starts TerpPilot. Then press Ctrl+Alt+L and talk.
if not exist "%~dp0.venv\Scripts\pythonw.exe" (
  echo TerpPilot is not set up yet. Run install.cmd first.
  pause
  exit /b 1
)
start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0src\app.py"
