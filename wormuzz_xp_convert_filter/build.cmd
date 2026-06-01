@echo off
chcp 65001 >nul
cd /d "%~dp0"
python _pack.py || exit /b 1
echo.
echo Скопируй output\wormuzz.xp_convert_filter.wotmod в mods\<версия из version.xml>\
pause
