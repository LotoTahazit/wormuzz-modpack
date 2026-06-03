@echo off
setlocal
set "GAME=%~1"
if "%GAME%"=="" set "GAME=C:\Games\World_of_Tanks_EU"
set "MODS=%GAME%\mods\2.3.0.0"
set "OFF=%GAME%\modpack_disabled\all_wotmods_off"
if not exist "%MODS%" (
  echo mods folder not found: %MODS%
  exit /b 1
)
mkdir "%OFF%" 2>nul
for /r "%MODS%" %%F in (*.wotmod) do (
  set "F=%%F"
  call :moveone "%%F"
)
echo All .wotmod moved to %OFF%
exit /b 0
:moveone
set "SRC=%~1"
for %%A in ("%SRC%") do set "NAME=%%~nxA"
move /y "%SRC%" "%OFF%\%NAME%" >nul 2>&1
exit /b 0
