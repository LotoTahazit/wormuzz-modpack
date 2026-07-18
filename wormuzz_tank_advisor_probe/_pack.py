# -*- coding: utf-8 -*-
"""Сборка wormuzz.tank_advisor.wotmod (MVP 0.2.1; не для installer)."""
from __future__ import print_function

import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'src')
CORE_FILES = (
    ('snapshot.py', 'CORE_SNAP'),
    ('advisor.py', 'CORE_ADV'),
    ('advisor_mvp.py', 'CORE_MVP'),
    ('advisor_actionable.py', 'CORE_ACT'),
    ('advisor_delta.py', 'CORE_DELTA'),
    ('equipment.py', 'CORE_EQ'),
    ('stage0d.py', 'CORE_S0D'),
    ('stage0e.py', 'CORE_S0E'),
    ('stage0f.py', 'CORE_S0F'),
    ('stage0g.py', 'CORE_S0G'),
    ('stage0h.py', 'CORE_S0H'),
    ('stage0i.py', 'CORE_S0I'),
    ('stage0j.py', 'CORE_S0J'),
    ('stage0k.py', 'CORE_S0K'),
    ('stage0k_advice.py', 'CORE_S0KA'),
    ('stage0l.py', 'CORE_S0L'),
)
OUT_DIR = os.path.join(HERE, 'diag_output')
OUT = os.path.join(OUT_DIR, 'wormuzz.tank_advisor.wotmod')

PY_FILES = (
    'res/scripts/client/gui/mods/mod_wormuzz_tank_advisor_probe.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor_probe/__init__.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor_probe/snapshot.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor_probe/advisor.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor_probe/advisor_mvp.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor_probe/advisor_actionable.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor_probe/advisor_delta.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor_probe/equipment.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor_probe/stage0d.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor_probe/stage0e.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor_probe/stage0f.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor_probe/stage0g.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor_probe/stage0h.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor_probe/stage0i.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor_probe/stage0j.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor_probe/stage0k.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor_probe/stage0k_advice.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor_probe/stage0l.py',
)


def _die(msg):
    print(msg, file=sys.stderr)
    sys.exit(1)


def _find_py27():
    seen = [
        os.environ.get('WORMUZZ_MT_PY27'),
        os.path.join(HERE, '..', 'installer', '.cache', 'py27', 'tools', 'python.exe'),
        r'C:\Python27\python.exe',
    ]
    for exe in seen:
        if not exe or not os.path.isfile(exe):
            continue
        try:
            ver = subprocess.check_output(
                [exe, '-c', 'import sys; print("%d.%d" % sys.version_info[:2])'],
                stderr=subprocess.STDOUT,
            ).decode('utf-8', 'replace').strip()
        except Exception:
            continue
        if ver == '2.7':
            return os.path.abspath(exe)
    _die('Need Python 2.7.x')


def _compile(py_src, pyc_dst, python_exe):
    d = os.path.dirname(pyc_dst)
    if not os.path.isdir(d):
        os.makedirs(d)
    code = (
        'import py_compile\n'
        'py_compile.compile(%r, cfile=%r, doraise=True)\n'
        % (os.path.abspath(py_src), os.path.abspath(pyc_dst))
    )
    subprocess.check_call([python_exe, '-c', code])


def main():
    meta = os.path.join(SRC, 'meta.xml')
    cfg_mvp = os.path.join(SRC, 'res', 'configs', 'wormuzz', 'tank_advisor.json')
    if not os.path.isfile(meta):
        _die('meta.xml missing')
    if not os.path.isfile(cfg_mvp):
        _die('tank_advisor.json missing')

    pkg_dir = os.path.join(
        SRC, 'res', 'scripts', 'client', 'gui', 'mods',
        'wormuzz_tank_advisor_probe'
    )
    for fname, _label in CORE_FILES:
        src = os.path.join(HERE, 'core', fname)
        if not os.path.isfile(src):
            _die('missing core/' + fname)
        shutil.copy2(src, os.path.join(pkg_dir, fname))

    py27 = _find_py27()
    print('[pack] compiler:', py27)
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)
    if os.path.isfile(OUT):
        os.remove(OUT)

    staging = tempfile.mkdtemp(prefix='wormuzz_ta_')
    try:
        shutil.copy2(meta, os.path.join(staging, 'meta.xml'))
        cfg_dst = os.path.join(staging, 'res', 'configs', 'wormuzz')
        os.makedirs(cfg_dst)
        shutil.copy2(cfg_mvp, os.path.join(cfg_dst, 'tank_advisor.json'))
        cfg_probe = os.path.join(SRC, 'res', 'configs', 'wormuzz', 'tank_advisor_probe.json')
        if os.path.isfile(cfg_probe):
            shutil.copy2(cfg_probe, os.path.join(cfg_dst, 'tank_advisor_probe.json'))
        for rel in PY_FILES:
            src_py = os.path.join(SRC, rel.replace('/', os.sep))
            if not os.path.isfile(src_py):
                _die('missing ' + rel)
            pyc_rel = rel.replace('.py', '.pyc')
            pyc_abs = os.path.join(staging, pyc_rel.replace('/', os.sep))
            _compile(src_py, pyc_abs, py27)
        with zipfile.ZipFile(OUT, 'w', compression=zipfile.ZIP_STORED) as z:
            for root, _, files in os.walk(staging):
                for name in files:
                    full = os.path.join(root, name)
                    arc = os.path.relpath(full, staging).replace('\\', '/')
                    z.write(full, arcname=arc)
    finally:
        shutil.rmtree(staging, ignore_errors=True)

    print('OK:', OUT)
    with zipfile.ZipFile(OUT, 'r') as z:
        for i in z.infolist():
            print(' ', i.filename, i.file_size)


if __name__ == '__main__':
    main()
