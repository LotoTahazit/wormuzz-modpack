@echo off
chcp 65001 >nul
set "HERE=%~dp0"
set "DEST=%HERE%.cache\py312embed"
set "ZIP=%TEMP%\python-3.12.8-embed-amd64.zip"
if exist "%DEST%\python.exe" (echo [wormuzz] OK: %DEST%\python.exe & exit /b 0)
mkdir "%DEST%" 2>nul
echo [wormuzz] Downloading Python 3.12.8 embed-amd64...
curl -fsSL -o "%ZIP%" "https://www.python.org/ftp/python/3.12.8/python-3.12.8-embed-amd64.zip" || exit /b 1
tar -xf "%ZIP%" -C "%DEST%" 2>nul
if exist "%DEST%\python.exe" (echo [wormuzz] Extracted to %DEST% & exit /b 0)
powershell -NoProfile -Command "Expand-Archive -Force -LiteralPath '%ZIP%' -DestinationPath '%DEST%'" || exit /b 1
if not exist "%DEST%\python.exe" (echo [wormuzz] ERR: python.exe missing & exit /b 1)
echo [wormuzz] OK: %DEST%\python.exe
