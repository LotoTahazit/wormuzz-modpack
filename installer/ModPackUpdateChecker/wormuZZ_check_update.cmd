@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
set "ROOT=%~dp0"
powershell.exe -ExecutionPolicy Bypass -NoProfile ^
  -File "%ROOT%wormuZZ_check_update.ps1" -InstallerDir "%ROOT%"
exit /b %ERRORLEVEL%
