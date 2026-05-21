@echo off
chcp 65001 >nul
set "HERE=%~dp0"
call "%HERE%sync_expromt.cmd" || exit /b 1
set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=C:\Program Files\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (echo ISCC not found. Install Inno Setup 6. & exit /b 1)
if not exist "%HERE%Output" mkdir "%HERE%Output"
del /q "%HERE%Output\wormuZZ_ModPack_v*_Installer.exe" 2>nul
"%ISCC%" "%HERE%installer.iss"
