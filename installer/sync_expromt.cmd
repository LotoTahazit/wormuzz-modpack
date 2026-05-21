@echo off
chcp 65001 >nul
set "SRC=%~dp0..\МОДЫ_ПО_КАТЕГОРИЯМ\01_XVM_Конфиги\xvm\EXPROMT_MAX"
set "DST=%~dp0EXPROMT_MAX"
if not exist "%SRC%" (echo No source: %SRC% & exit /b 1)
if exist "%DST%" rmdir /s /q "%DST%"
xcopy /E /I /H /Y "%SRC%" "%DST%\"
if errorlevel 1 exit /b 1
echo OK: EXPROMT_MAX synced in installer\
