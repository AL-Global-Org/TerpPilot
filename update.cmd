@echo off
rem Brings this copy of TerpPilot up to date. Your settings, sign-ins and history stay.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0get.ps1" & pause & exit /b
