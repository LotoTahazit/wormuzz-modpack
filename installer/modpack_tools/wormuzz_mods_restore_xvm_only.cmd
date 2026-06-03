@echo off
setlocal
set "GAME=%~1"
if "%GAME%"=="" set "GAME=C:\Games\World_of_Tanks_EU"
set "MODS=%GAME%\mods\2.3.0.0"
set "OFF=%GAME%\modpack_disabled\all_wotmods_off"
set "STG=%~dp0..\xvm\wg\mods\2.3.0.0"
if not exist "%MODS%" mkdir "%MODS%"
if exist "%OFF%\com.modxvm.xvm_13.1.0.0026.wotmod" move /y "%OFF%\com.modxvm.xvm_13.1.0.0026.wotmod" "%MODS%\"
if exist "%OFF%\com.modxvm.xfw" xcopy /e /i /y "%OFF%\com.modxvm.xfw" "%MODS%\com.modxvm.xfw\"
if exist "%OFF%\net.openwg" xcopy /e /i /y "%OFF%\net.openwg" "%MODS%\net.openwg\"
if exist "%STG%\com.modxvm.xvm_13.1.0.0026.wotmod" copy /y "%STG%\com.modxvm.xvm_13.1.0.0026.wotmod" "%MODS%\"
if exist "%STG%\com.modxvm.xfw" xcopy /e /i /y "%STG%\com.modxvm.xfw" "%MODS%\com.modxvm.xfw\"
if exist "%STG%\net.openwg" xcopy /e /i /y "%STG%\net.openwg" "%MODS%\net.openwg\"
echo XVM-only restore done. Start the game and check python.log for mods_init com.modxvm.xvm
