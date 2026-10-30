@echo off
chcp 65001 >nul
set "PYTHONIOENCODING=cp1251"
set "HERE=%~dp0"
call "%HERE%sync_expromt.cmd" || exit /b 1
if not defined WORMUZZ_MT_PY27 if exist "C:\Python27\python.exe" set "WORMUZZ_MT_PY27=C:\Python27\python.exe"
if not defined WORMUZZ_MT_PY27 if exist "%HERE%.cache\py27\tools\python.exe" set "WORMUZZ_MT_PY27=%HERE%.cache\py27\tools\python.exe"
if not defined WORMUZZ_MT_PY27 call "%HERE%fetch_python27.cmd" || exit /b 1
"%WORMUZZ_MT_PY27%" "%HERE%_sync_mods_payload.py" || exit /b 1
if not defined WORMUZZ_MT_PY27 if exist "C:\Python27\python.exe" set "WORMUZZ_MT_PY27=C:\Python27\python.exe"
if not defined WORMUZZ_MT_PY27 if exist "%HERE%.cache\py27\tools\python.exe" set "WORMUZZ_MT_PY27=%HERE%.cache\py27\tools\python.exe"
if not defined WORMUZZ_MT_PY27 call "%HERE%fetch_python27.cmd" || exit /b 1
"%WORMUZZ_MT_PY27%" "%HERE%_pack_f10.py" || exit /b 1
"%WORMUZZ_MT_PY27%" "%HERE%_pack_random_ui.py" || exit /b 1
set "PY27=%HERE%.cache\py27\tools\python.exe"
if exist "%PY27%" (
  "%PY27%" "%HERE%..\wormuzz_xp_convert_filter\_pack.py" || exit /b 1
  copy /Y "%HERE%..\wormuzz_xp_convert_filter\output\wormuzz.xp_convert_filter.wotmod" "%HERE%wormuzz.xp_convert_filter.wotmod" >nul
  "%PY27%" "%HERE%..\wormuzz_ballistic_reticle\_pack.py" || exit /b 1
  copy /Y "%HERE%..\wormuzz_ballistic_reticle\output\wormuzz.ballistic_reticle.wotmod" "%HERE%wormuzz.ballistic_reticle.wotmod" >nul
  "%PY27%" "%HERE%..\wormuzz_no_elevate\_pack.py" || exit /b 1
  copy /Y "%HERE%..\wormuzz_no_elevate\output\wormuzz.no_elevate.wotmod" "%HERE%wormuzz.no_elevate.wotmod" >nul
  "%PY27%" "%HERE%..\wormuzz_clear_shot\_pack.py" || exit /b 1
  copy /Y "%HERE%..\wormuzz_clear_shot\output\wormuzz.clear_shot.wotmod" "%HERE%wormuzz.clear_shot.wotmod" >nul
  "%PY27%" "%HERE%..\wormuzz_dispersion\_pack.py" || exit /b 1
  copy /Y "%HERE%..\wormuzz_dispersion\output\wormuzz.dispersion.wotmod" "%HERE%wormuzz.dispersion.wotmod" >nul
  rem wormuzz.responsive_reticle 0.2.0: vanilla marker position (0.1.x broke sniper/arcade sync)
  "%PY27%" "%HERE%..\wormuzz_responsive_reticle\_pack.py" || exit /b 1
  copy /Y "%HERE%..\wormuzz_responsive_reticle\output\wormuzz.responsive_reticle.wotmod" "%HERE%wormuzz.responsive_reticle.wotmod" >nul
  "%PY27%" "%HERE%..\wormuzz_capture_sound\_pack.py" || exit /b 1
  copy /Y "%HERE%..\wormuzz_capture_sound\output\wormuzz.capture_sound.wotmod" "%HERE%wormuzz.capture_sound.wotmod" >nul
  "%PY27%" "%HERE%..\wormuzz_voice_retry\_pack.py" || exit /b 1
  copy /Y "%HERE%..\wormuzz_voice_retry\output\wormuzz.voice_retry.wotmod" "%HERE%wormuzz.voice_retry.wotmod" >nul
  "%PY27%" "%HERE%_pack_nidin_mt.py" || exit /b 1
  "%PY27%" "%HERE%..\wormuzz_tank_advisor_probe\_pack.py" || exit /b 1
  copy /Y "%HERE%..\wormuzz_tank_advisor_probe\diag_output\wormuzz.tank_advisor.wotmod" "%HERE%wormuzz.tank_advisor.wotmod" >nul || exit /b 1
)
set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=C:\Program Files\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (echo ISCC not found. Install Inno Setup 6. & exit /b 1)
if not exist "%PY27%" if exist "C:\Python27\python.exe" set "PY27=C:\Python27\python.exe"
if not exist "%PY27%" if exist "%HERE%.cache\py27\tools\python.exe" set "PY27=%HERE%.cache\py27\tools\python.exe"
if exist "%PY27%" (
  "%PY27%" "%HERE%..\tools\qa\run_smart_coach_qa.py" --platform wg --release
  if errorlevel 1 (
    echo QA FAIL - installer build blocked.
    echo See tools/qa/reports/smart_coach_qa_report.txt
    exit /b 1
  )
)
if not exist "%HERE%Output" mkdir "%HERE%Output"
del /q "%HERE%Output\wormuZZ_ModPack_v*_Installer.exe" 2>nul
"%ISCC%" "%HERE%installer.iss"
