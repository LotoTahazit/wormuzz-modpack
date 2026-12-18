@echo off
chcp 65001 >nul
set "PYTHONIOENCODING=cp1251"
set "HERE=%~dp0"
if not defined WORMUZZ_MT_PY27 if exist "C:\Python27\python.exe" set "WORMUZZ_MT_PY27=C:\Python27\python.exe"
if not defined WORMUZZ_MT_PY27 if exist "%HERE%.cache\py27\tools\python.exe" set "WORMUZZ_MT_PY27=%HERE%.cache\py27\tools\python.exe"
if not defined WORMUZZ_MT_PY27 call "%HERE%fetch_python27.cmd" || exit /b 1
if not defined WORMUZZ_MT_PY27 if exist "%HERE%.cache\py27\tools\python.exe" set "WORMUZZ_MT_PY27=%HERE%.cache\py27\tools\python.exe"
"%WORMUZZ_MT_PY27%" "%HERE%_pack_f10.py" || exit /b 1
"%WORMUZZ_MT_PY27%" "%HERE%_pack_random_ui.py" || exit /b 1
"%WORMUZZ_MT_PY27%" "%HERE%_pack_xp_filter_mt.py" || exit /b 1
rem wormuzz.ballistic_reticle снят из модпака — не паковать
"%WORMUZZ_MT_PY27%" "%HERE%..\wormuzz_reserve_filter\_pack.py" --mt || exit /b 1
"%WORMUZZ_MT_PY27%" "%HERE%..\wormuzz_capture_sound\_pack.py" --mt || exit /b 1
"%WORMUZZ_MT_PY27%" "%HERE%..\wormuzz_voice_retry\_pack.py" --mt || exit /b 1
"%WORMUZZ_MT_PY27%" "%HERE%..\wormuzz_clear_shot\_pack.py" --mt || exit /b 1
"%WORMUZZ_MT_PY27%" "%HERE%..\wormuzz_dispersion\_pack.py" --mt || exit /b 1
"%WORMUZZ_MT_PY27%" "%HERE%..\wormuzz_responsive_reticle\_pack.py" --mt || exit /b 1
"%WORMUZZ_MT_PY27%" "%HERE%_pack_nidin_mt.py" || exit /b 1
call "%HERE%sync_expromt.cmd" || exit /b 1
"%WORMUZZ_MT_PY27%" "%HERE%_sync_mods_payload.py" || exit /b 1
"%WORMUZZ_MT_PY27%" "%HERE%_migrate_mir_mods_payload.py" || exit /b 1
set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=C:\Program Files\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (echo ISCC not found. Install Inno Setup 6. & exit /b 1)
if exist "%WORMUZZ_MT_PY27%" (
  "%WORMUZZ_MT_PY27%" "%HERE%..\tools\qa\run_smart_coach_qa.py" --platform lesta --release
  if errorlevel 1 (
    echo QA FAIL — installer build blocked.
    echo See tools/qa/reports/smart_coach_qa_report.txt
    exit /b 1
  )
)
if not exist "%HERE%Output" mkdir "%HERE%Output"
del /q "%HERE%Output\wormuZZ_ModPack_MirTanks_v*_Installer.exe" 2>nul
"%ISCC%" "%HERE%installer_mirtanks.iss"
if defined WORMUZZ_SIGN_PFX call "%HERE%sign_output.cmd" mirtanks
