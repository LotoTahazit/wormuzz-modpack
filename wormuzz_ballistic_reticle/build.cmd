@echo off
chcp 65001 >nul
cd /d "%~dp0"
python _pack.py || exit /b 1
echo.
echo Скопируй output\wormuzz.ballistic_reticle.wotmod в World_of_Tanks\mods\^<версия^>\
pause
