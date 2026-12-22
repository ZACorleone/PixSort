@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer\uninstall-local.ps1" %*
exit /b %errorlevel%
