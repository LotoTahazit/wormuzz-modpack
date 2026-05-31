@echo off
setlocal
set "DIR=%~dp0"
set "CLIENT=%~1"
if "%CLIENT%"=="" set "CLIENT=Lesta"
set "EXTRA="
if /i "%~2"=="Install" set "EXTRA=-Install"
powershell -NoProfile -ExecutionPolicy Bypass -File "%DIR%wormuzz_apply_reticle_preset.ps1" -Client %CLIENT% %EXTRA% -PresetDir "%DIR%"
exit /b %ERRORLEVEL%
