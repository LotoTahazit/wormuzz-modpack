# -*- coding: utf-8 -*-
"""ZIP-сборка MirTanks: копирование в папку игры без .exe (обход Smart App Control)."""
from __future__ import print_function

import glob
import os
import re
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ISS = os.path.join(HERE, 'installer_mirtanks.iss')
OUT_DIR = os.path.join(HERE, 'Output')

INSTALL_TXT = u"""wormuZZ ModPack — Мир танков (Lesta)
============================================================

АВТО:
  1. «Извлечь всё» из ZIP → INSTALL_MIRTANKS.cmd
  2. Скрипт ищет путь в реестре (как установщик .exe)
  3. Если не нашёл: B — выбор папки мышью, или вставить путь вручную

ВРУЧНУЮ:
  Скопируйте папки mods и res_mods в каталог игры (где Tanki.exe).

Папка mods\\{mods_ver}\\ — если версия клиента другая, скрипт перенесёт .mtmod
в актуальную подпапку mods (из version.xml).

В игре авто-установки нет — только файлы в mods\\ и res_mods\\.

Сайт: https://wormuzz-modpack.org/
"""

INSTALL_CMD = u"""@echo off
chcp 65001 >nul 2>&1
setlocal EnableDelayedExpansion
cd /d "%~dp0"
echo %~dp0| findstr /i /c:".zip" >nul
if not errorlevel 1 (
  echo.
  echo [ERR] Do not run from inside the ZIP preview.
  echo Right-click the ZIP - Extract All - open that folder - run this script again.
  echo.
  pause
  exit /b 1
)
set "SRC=%~dp0"
if exist "%~dp0copy_into_game\\mods" set "SRC=%~dp0copy_into_game"
set "BUNDLE_VER={mods_ver}"
if not exist "%SRC%\\mods" (
  echo.
  echo [ERR] mods folder not found.
  echo Extract the FULL ZIP to a normal folder ^(Desktop, Downloads^).
  echo Same folder must contain: INSTALL_MIRTANKS.cmd, mods, res_mods
  echo.
  echo Script dir: %~dp0
  pause
  exit /b 1
)
call :DetectGame
if errorlevel 1 call :AskGame
if errorlevel 1 exit /b 1
echo.
echo Target: !GAME!
echo Close the game client before continue.
set /p "OK=Continue Y/N? "
if /i not "!OK!"=="Y" exit /b 0
set "MODSVER=%BUNDLE_VER%"
if exist "!GAME!\\version.xml" (
  for /f "usebackq tokens=2 delims=<>" %%V in (`findstr /i "<version>" "!GAME!\\version.xml"`) do set "MODSVER=%%V"
)
echo mods version: !MODSVER!
robocopy "%SRC%\\mods" "!GAME!\\mods" /E /NFL /NDL /NJH /NJS /NC /NS /NP >nul
if not "!MODSVER!"=="%BUNDLE_VER%" (
  if exist "!GAME!\\mods\\%BUNDLE_VER%" (
    if not exist "!GAME!\\mods\\!MODSVER!" mkdir "!GAME!\\mods\\!MODSVER!"
    robocopy "!GAME!\\mods\\%BUNDLE_VER%" "!GAME!\\mods\\!MODSVER!" *.mtmod /MOV /NFL /NDL /NJH /NJS >nul
  )
)
if exist "%SRC%\\res_mods" robocopy "%SRC%\\res_mods" "!GAME!\\res_mods" /E /NFL /NDL /NJH /NJS /NC /NS /NP >nul
if exist "%SRC%\\modpack_tools" robocopy "%SRC%\\modpack_tools" "!GAME!\\modpack_tools" /E /NFL /NDL /NJH /NJS /NC /NS /NP >nul
echo.
echo [OK] Modpack installed.
pause
exit /b 0

:DetectGame
set "GAME="
call :TryReg "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\MT.RU.PRODUCTION" InstallLocation
if "!GAME!"=="" call :TryReg "HKCU\\Software\\Lesta\\Launcher\\Apps\\mt" InstDir
if "!GAME!"=="" call :TryReg "HKLM\\Software\\Lesta\\Launcher\\Apps\\mt" InstDir
if "!GAME!"=="" call :TryReg "HKLM\\SOFTWARE\\Lesta\\WorldOfTanks" InstallLocation
if "!GAME!"=="" call :TryReg "HKLM\\SOFTWARE\\Lesta\\WorldOfTanks" InstPath
if "!GAME!"=="" call :TryReg "HKCU\\SOFTWARE\\Lesta\\WorldOfTanks" InstallLocation
if "!GAME!"=="" call :TryReg "HKCU\\SOFTWARE\\Lesta\\WorldOfTanks" InstPath
if "!GAME!"=="" exit /b 1
echo.
echo Found in registry: !GAME!
set /p "OK=Use this folder? Y=Yes, N=choose another: "
if /i "!OK!"=="Y" call :ValidateGame && exit /b 0
if /i "!OK!"=="N" exit /b 1
call :ValidateGame && exit /b 0
exit /b 1

:TryReg
set "_RG="
for /f "tokens=2,*" %%A in ('reg query "%~1" /v "%~2" 2^>nul ^| findstr /i REG_SZ') do set "_RG=%%B"
if "!_RG!"=="" exit /b 0
set "_RG=!_RG:"=!"
if /i "!_RG:~-4!"==".exe" (
  for %%F in ("!_RG!") do set "GAME=%%~dpF"
  if "!GAME:~-1!"=="\\" set "GAME=!GAME:~0,-1!"
) else set "GAME=!_RG!"
call :FixWin64
exit /b 0

:BrowseGame
set "GAME="
for /f "delims=" %%I in ('powershell -NoProfile -STA -Command "Add-Type -AssemblyName System.Windows.Forms; $d=New-Object System.Windows.Forms.FolderBrowserDialog; $d.Description='Mir Tanks - folder with Tanki.exe'; if($d.ShowDialog() -eq 'OK'){{Write-Output $d.SelectedPath}}"') do set "GAME=%%I"
if not "!GAME!"=="" call :FixWin64
exit /b 0

:AskGame
echo.
echo Game folder not auto-detected.
echo  B = browse (click folder in dialog^)
echo  or paste path to folder with Tanki.exe
:AskGameLoop
set "CHO="
set /p "CHO=B / path / Q=quit: "
if /i "!CHO!"=="Q" exit /b 1
if /i "!CHO!"=="B" (
  call :BrowseGame
  if not "!GAME!"=="" call :ValidateGame && exit /b 0
  echo Browse cancelled.
  goto AskGameLoop
)
set "GAME=!CHO!"
set "GAME=!GAME:"=!"
call :FixWin64
call :ValidateGame && exit /b 0
echo Error: Tanki.exe not found in that folder.
goto AskGameLoop

:FixWin64
if exist "!GAME!\\Tanki.exe" exit /b 0
if exist "!GAME!\\WorldOfTanks.exe" exit /b 0
if exist "!GAME!\\win64\\Tanki.exe" set "GAME=!GAME!\\win64" & exit /b 0
if exist "!GAME!\\win64\\WorldOfTanks.exe" set "GAME=!GAME!\\win64" & exit /b 0
exit /b 0

:ValidateGame
if "!GAME!"=="" exit /b 1
if exist "!GAME!\\Tanki.exe" exit /b 0
if exist "!GAME!\\WorldOfTanks.exe" exit /b 0
if exist "!GAME!\\game_info.xml" exit /b 0
exit /b 1
"""


def _read_define(name, default=''):
    try:
        with open(ISS, 'rb') as f:
            text = f.read().decode('utf-8', 'replace')
    except Exception:
        return default
    m = re.search(r'#define\s+' + re.escape(name) + r'\s+"([^"]+)"', text)
    return m.group(1) if m else default


def _copy_glob(src_glob, dst_dir, excludes=()):
    n = 0
    for src in glob.glob(src_glob):
        base = os.path.basename(src)
        if base in excludes:
            continue
        if os.path.isdir(src):
            if not os.path.isdir(dst_dir):
                os.makedirs(dst_dir)
            for root, dirs, files in os.walk(src):
                rel = os.path.relpath(root, src)
                if rel == '.':
                    rel = ''
                for d in list(dirs):
                    if d in excludes or d == '__pycache__':
                        dirs.remove(d)
                for fn in files:
                    if fn.endswith('.pyc') or fn in excludes:
                        continue
                    s = os.path.join(root, fn)
                    r = rel
                    dpath = os.path.join(dst_dir, r, fn) if r else os.path.join(dst_dir, fn)
                    if not os.path.isdir(os.path.dirname(dpath)):
                        os.makedirs(os.path.dirname(dpath))
                    shutil.copy2(s, dpath)
                    n += 1
        else:
            if not os.path.isdir(dst_dir):
                os.makedirs(dst_dir)
            shutil.copy2(src, os.path.join(dst_dir, base))
            n += 1
    return n


def _copy_tree(src, dst, skip_names=()):
    if not os.path.isdir(src):
        return 0
    n = 0
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in skip_names and d != '__pycache__']
        rel = os.path.relpath(root, src)
        if rel == '.':
            rel = ''
        for fn in files:
            if fn.endswith('.pyc') or fn in skip_names:
                continue
            if fn == 'xvm.xc.sample':
                continue
            s = os.path.join(root, fn)
            d = os.path.join(dst, rel, fn) if rel else os.path.join(dst, fn)
            if not os.path.isdir(os.path.dirname(d)):
                os.makedirs(os.path.dirname(d))
            shutil.copy2(s, d)
            n += 1
    return n


def _stage(root, mods_ver):
    mods = os.path.join(root, 'mods', mods_ver)
    res = os.path.join(root, 'res_mods')
    tools = os.path.join(root, 'modpack_tools')
    cfg_prot = os.path.join(root, 'mods', 'configs', 'protanki')
    os.makedirs(mods)
    os.makedirs(res)
    os.makedirs(tools)

    ex_gf = ('net.openwg.gameface_1.0.0.0.mtmod',)

    def mt(glob_pat):
        return _copy_glob(os.path.join(HERE, glob_pat), mods)

    mt(r'mir_tanki_mods\Рандомный танк\mods\payload\*')
    mt(r'mir_tanki_mods\Рандомный танк ui\mods\payload\*')
    mt(r'mir_tanki_mods\xp_convert_filter\mods\payload\*')
    mt(r'mir_tanki_mods\ballistic_reticle\mods\payload\*')
    mt(r'mir_tanki_mods\nidin_setup\mods\payload\*')
    mt(r'mir_tanki_mods\smart_guide\mods\payload\*')
    _copy_glob(os.path.join(HERE, r'xvm\lesta\mods\payload\*'), mods)
    _copy_glob(os.path.join(HERE, r'Винтик\Lesta\mods\payload\*'), mods)
    _copy_glob(os.path.join(HERE, r'Светофор\Lesta\mods\payload\*'), mods)
    _copy_glob(os.path.join(HERE, r'Отметки на ствол\Lesta\mods\payload\*'), mods)

    for gf in ex_gf:
        p = os.path.join(mods, gf)
        if os.path.isfile(p):
            os.remove(p)

    _copy_tree(os.path.join(HERE, r'xvm\lesta\res_mods'), res, skip_names=(mods_ver,))
    for rel in (
        r'shared\py_macro\wormuzz_pack_update.py',
        r'shared\py_macro\wormuzz_reticle_preset.py',
        r'mir_tanki_mods\xvm\lesta\res_mods\configs\xvm\py_macro\wormuzz_random_hangar.py',
        r'mir_tanki_mods\Тащометр\wormuzz_tach.py',
        r'mir_tanki_mods\Тащометр\battleLabels.xc',
        r'mir_tanki_mods\lesta_expromt\carousel.xc',
        r'boot_xvm.xc',
    ):
        src = os.path.join(HERE, rel)
        if not os.path.isfile(src):
            continue
        name = 'xvm.xc' if rel.endswith('boot_xvm.xc') else os.path.basename(src)
        if 'battleLabels' in rel or 'carousel' in rel:
            dst = os.path.join(res, 'configs', 'xvm', 'EXPROMT_MAX', name)
        elif rel.endswith('boot_xvm.xc'):
            dst = os.path.join(res, 'configs', 'xvm', name)
        else:
            dst = os.path.join(res, 'configs', 'xvm', 'py_macro', name)
        if not os.path.isdir(os.path.dirname(dst)):
            os.makedirs(os.path.dirname(dst))
        shutil.copy2(src, dst)

    _copy_tree(os.path.join(HERE, 'EXPROMT_MAX'), os.path.join(res, 'configs', 'xvm', 'EXPROMT_MAX'))

    os.makedirs(cfg_prot)
    for rel in (
        r'Wintik\mods\configs\protanki\smartRepair.json',
        r'Светофор\Lesta\mods\configs\protanki\enemyAnnouncer.json',
        r'Отметки на ствол\Lesta\mods\configs\protanki\gunMarksCalculator.json',
    ):
        src = os.path.join(HERE, rel)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(cfg_prot, os.path.basename(src)))

    nidin_json = os.path.join(HERE, '..', 'wormuzz_nidin_setup', 'src', 'res', 'configs', 'wormuzz', 'nidin_presets.json')
    sg_json = os.path.join(HERE, '..', 'wormuzz_smart_guide', 'src', 'res', 'configs', 'wormuzz', 'smart_guide.json')
    wormuzz_cfg = os.path.join(res, 'configs', 'wormuzz')
    if os.path.isfile(nidin_json):
        if not os.path.isdir(wormuzz_cfg):
            os.makedirs(wormuzz_cfg)
        shutil.copy2(nidin_json, os.path.join(wormuzz_cfg, 'nidin_presets.json'))
    if os.path.isfile(sg_json):
        if not os.path.isdir(wormuzz_cfg):
            os.makedirs(wormuzz_cfg)
        shutil.copy2(sg_json, os.path.join(wormuzz_cfg, 'smart_guide.json'))

    reticle = os.path.join(tools, 'reticle_preset')
    os.makedirs(reticle)
    for rel in (
        r'Прицел Леста\reticle_preset_lesta.xml',
        r'modpack_tools\reticle_preset\wormuzz_apply_reticle_preset.ps1',
        r'modpack_tools\reticle_preset\wormuzz_apply_reticle_preset.cmd',
    ):
        src = os.path.join(HERE, rel)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(reticle, os.path.basename(src)))

    upd = os.path.join(tools, 'update_check')
    os.makedirs(upd)
    for rel in (
        r'ModPackUpdateChecker\wormuZZ_check_update.cmd',
        r'ModPackUpdateChecker\wormuZZ_check_update.ps1',
    ):
        src = os.path.join(HERE, rel)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(upd, os.path.basename(src)))

    with open(os.path.join(root, 'INSTALL.txt'), 'wb') as f:
        f.write(INSTALL_TXT.format(mods_ver=mods_ver).encode('utf-8'))
    cmd = INSTALL_CMD.format(mods_ver=mods_ver).replace(u'\r\n', u'\n').replace(u'\n', u'\r\n')
    with open(os.path.join(root, 'INSTALL_MIRTANKS.cmd'), 'wb') as f:
        f.write(cmd.encode('utf-8'))


def main():
    ver = _read_define('ModPackVersion', '0.0.0')
    mods_ver = _read_define('LestaClientVersion', '1.43.0.0')
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)
    staging = os.path.join(OUT_DIR, '_zip_stage_mirtanks')
    if os.path.isdir(staging):
        shutil.rmtree(staging, ignore_errors=True)
    bundle = os.path.join(staging, 'wormuZZ_ModPack_MirTanks_v%s' % ver)
    os.makedirs(bundle)
    _stage(bundle, mods_ver)
    zip_path = os.path.join(OUT_DIR, 'wormuZZ_ModPack_MirTanks_v%s.zip' % ver)
    if os.path.isfile(zip_path):
        os.remove(zip_path)
    with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(bundle):
            for fn in files:
                full = os.path.join(root, fn)
                arc = os.path.relpath(full, staging).replace('\\', '/')
                z.write(full, arc)
    shutil.rmtree(staging, ignore_errors=True)
    print('OK:', zip_path)
    return 0


if __name__ == '__main__':
    sys.exit(main())
