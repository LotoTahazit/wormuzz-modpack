# -*- coding: utf-8 -*-
"""Сборка wormuzz.tank_advisor.wotmod (MVP 0.2.41; не для installer)."""
from __future__ import print_function

import os
import shutil
import struct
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
    ('equipment_what_if.py', 'CORE_EQWI'),
    ('equipment_optimizer.py', 'CORE_EQOPT'),
    ('equipment_set_optimizer.py', 'CORE_EQSET'),
    ('player_style_profile.py', 'CORE_STYLE'),
    ('tank_recommendations.py', 'CORE_REC'),
    ('tank_progress.py', 'CORE_TPROG'),
    ('td_combat_profile.py', 'CORE_TD'),
    ('ht_combat_profile.py', 'CORE_HT'),
    ('mt_combat_profile.py', 'CORE_MT'),
    ('lt_combat_profile.py', 'CORE_LT'),
    ('spg_combat_profile.py', 'CORE_SPG'),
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
    ('post_battle_refresh.py', 'CORE_PBR'),
    ('stage0_shells.py', 'CORE_S0SH'),
    ('ammo_advice.py', 'CORE_AMMO'),
)
OUT_DIR = os.path.join(HERE, 'diag_output')
OUT = os.path.join(OUT_DIR, 'wormuzz.tank_advisor.wotmod')

# Reproducible artifact: fixed .pyc mtime + ZIP metadata (ADVISOR-REPRODUCIBLE-PACK-1).
PYC_TIMESTAMP = 0
ZIP_DATE_TIME = (1980, 1, 1, 0, 0, 0)
ZIP_EXTERNAL_ATTR = (0o644 & 0xFFFF) << 16

PY_FILES = (
    'res/scripts/client/gui/mods/mod_wormuzz_tank_advisor.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/__init__.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/snapshot.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/advisor.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/advisor_mvp.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/advisor_actionable.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/advisor_delta.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/equipment.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/equipment_what_if.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/equipment_optimizer.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/equipment_set_optimizer.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/player_style_profile.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/tank_recommendations.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/tank_progress.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/td_combat_profile.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/ht_combat_profile.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/mt_combat_profile.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/lt_combat_profile.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/spg_combat_profile.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/stage0d.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/stage0e.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/stage0f.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/stage0g.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/stage0h.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/stage0i.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/stage0j.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/stage0k.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/stage0k_advice.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/stage0l.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/post_battle_refresh.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/stage0_shells.py',
    'res/scripts/client/gui/mods/wormuzz_tank_advisor/ammo_advice.py',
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
    _normalize_pyc_header(pyc_dst)


def _normalize_pyc_header(pyc_path, mtime=PYC_TIMESTAMP):
    """Python 2.7 .pyc: magic (4) + source mtime (4) + marshalled code."""
    with open(pyc_path, 'rb') as f:
        data = f.read()
    if len(data) < 8:
        _die('invalid pyc: ' + pyc_path)
    normalized = data[:4] + struct.pack('<I', int(mtime) & 0xFFFFFFFF) + data[8:]
    with open(pyc_path, 'wb') as f:
        f.write(normalized)


def _zip_info(arcname):
    info = zipfile.ZipInfo(arcname)
    info.date_time = ZIP_DATE_TIME
    info.compress_type = zipfile.ZIP_STORED
    info.create_system = 3
    info.external_attr = ZIP_EXTERNAL_ATTR
    info.flag_bits = 0
    return info


def _write_repro_zip(out_path, entries):
    entries = sorted(entries, key=lambda item: item[0])
    with zipfile.ZipFile(out_path, 'w', compression=zipfile.ZIP_STORED) as z:
        for arcname, full in entries:
            with open(full, 'rb') as f:
                data = f.read()
            z.writestr(_zip_info(arcname), data)


def _collect_staged_entries(staging_root):
    entries = []
    for root, _, files in os.walk(staging_root):
        for name in files:
            full = os.path.join(root, name)
            arc = os.path.relpath(full, staging_root).replace('\\', '/')
            entries.append((arc, full))
    return entries


def _assert_zip_inventory(z):
    names = z.namelist()
    bad = z.testzip()
    if bad is not None:
        _die('zip integrity fail: ' + bad)
    for n in names:
        low = n.lower().replace('\\', '/')
        if 'probe' in low:
            _die('probe path in wotmod: ' + n)
        if low.endswith('.py'):
            _die('source .py in wotmod: ' + n)
        for token in ('/tests/', '/diag/', '/backups/', 'diag_output', 'backups/'):
            if token in low:
                _die('forbidden path in wotmod: ' + n)
    if not any(n.endswith('mod_wormuzz_tank_advisor.pyc') for n in names):
        _die('missing mod_wormuzz_tank_advisor.pyc')
    if not any('/wormuzz_tank_advisor/' in n for n in names):
        _die('missing wormuzz_tank_advisor package')
    if not any(n.endswith('tank_advisor.json') for n in names):
        _die('missing tank_advisor.json')


def build(out_path=None):
    out_path = out_path or OUT
    meta = os.path.join(SRC, 'meta.xml')
    cfg_mvp = os.path.join(SRC, 'res', 'configs', 'wormuzz', 'tank_advisor.json')
    if not os.path.isfile(meta):
        _die('meta.xml missing')
    if not os.path.isfile(cfg_mvp):
        _die('tank_advisor.json missing')

    pkg_dir = os.path.join(
        SRC, 'res', 'scripts', 'client', 'gui', 'mods',
        'wormuzz_tank_advisor'
    )
    for fname, _label in CORE_FILES:
        src = os.path.join(HERE, 'core', fname)
        if not os.path.isfile(src):
            _die('missing core/' + fname)
        shutil.copy2(src, os.path.join(pkg_dir, fname))

    py27 = _find_py27()
    out_dir = os.path.dirname(out_path)
    if out_dir and not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    if os.path.isfile(out_path):
        os.remove(out_path)

    staging = tempfile.mkdtemp(prefix='wormuzz_ta_')
    try:
        shutil.copy2(meta, os.path.join(staging, 'meta.xml'))
        cfg_dst = os.path.join(staging, 'res', 'configs', 'wormuzz')
        os.makedirs(cfg_dst)
        shutil.copy2(cfg_mvp, os.path.join(cfg_dst, 'tank_advisor.json'))
        for rel in PY_FILES:
            src_py = os.path.join(SRC, rel.replace('/', os.sep))
            if not os.path.isfile(src_py):
                _die('missing ' + rel)
            pyc_rel = rel.replace('.py', '.pyc')
            pyc_abs = os.path.join(staging, pyc_rel.replace('/', os.sep))
            _compile(src_py, pyc_abs, py27)
        _write_repro_zip(out_path, _collect_staged_entries(staging))
    finally:
        shutil.rmtree(staging, ignore_errors=True)

    with zipfile.ZipFile(out_path, 'r') as z:
        _assert_zip_inventory(z)
    return out_path


def main():
    print('[pack] compiler:', _find_py27())
    out = build(OUT)
    print('OK:', out)
    with zipfile.ZipFile(out, 'r') as z:
        for i in sorted(z.infolist(), key=lambda x: x.filename):
            print(' ', i.filename, i.file_size)


if __name__ == '__main__':
    main()
