@echo off
chcp 65001 >nul
set "HERE=%~dp0"
set "DEST=%HERE%.cache\py27"
set "NUPKG=%TEMP%\python2.2.7.18.nupkg"
set "ZIP=%TEMP%\python2.2.7.18.zip"
if exist "%DEST%\tools\python.exe" (echo [wormuzz] OK: %DEST%\tools\python.exe & exit /b 0)
mkdir "%DEST%" 2>nul
echo [wormuzz] Downloading python2 2.7.18 (NuGet, CPython amd64)...
curl -fsSL -o "%NUPKG%" "https://www.nuget.org/api/v2/package/python2/2.7.18" || exit /b 1
copy /Y "%NUPKG%" "%ZIP%" >nul || exit /b 1
tar -xf "%ZIP%" -C "%DEST%" 2>nul
if exist "%DEST%\tools\python.exe" (echo [wormuzz] Extracted to %DEST% & exit /b 0)
powershell -NoProfile -Command "Expand-Archive -Force -LiteralPath '%ZIP%' -DestinationPath '%DEST%'" || exit /b 1
if not exist "%DEST%\tools\python.exe" (echo [wormuzz] ERR: tools\python.exe missing & exit /b 1)
echo [wormuzz] OK: %DEST%\tools\python.exe
