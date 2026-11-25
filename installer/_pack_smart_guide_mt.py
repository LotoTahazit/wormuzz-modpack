# -*- coding: utf-8 -*-
"""Сборка wormuzz.smart_guide.mtmod (Lesta). Все .py → .pyc py2.7."""
from __future__ import print_function

import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'wormuzz_smart_guide', 'src')
OUT_DIR = os.path.join(HERE, 'mir_tanki_mods', 'smart_guide', 'mods', 'payload')
OUT_MTMOD = os.path.join(OUT_DIR, 'wormuzz.smart_guide.mtmod')
# API для Lesta — из Винтика (Светофор снят из модпака).
_LESTA_DEPS = (
    os.path.join(HERE, u'\u0412\u0438\u043d\u0442\u0438\u043a', 'Lesta', 'mods', 'payload',
                 'izeberg.modssettingsapi_1.7.0.mtmod'),
    os.path.join(HERE, u'\u0412\u0438\u043d\u0442\u0438\u043a', 'Lesta', 'mods', 'payload',
                 'me.poliroid.modslistapi_1.6.01.mtmod'),
)


def _die(msg):
    print(msg, file=sys.stderr)
    sys.exit(1)


def _compiler():
    for exe in (
        os.environ.get('WORMUZZ_MT_PY27'),
        os.path.join(HERE, '.cache', 'py27', 'tools', 'python.exe'),
        r'C:\Python27\python.exe',
    ):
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
    if not os.path.isfile(meta):
        _die('meta.xml missing')
    py27 = _compiler()
    print('[smart_guide_mt] compiler:', py27)
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)
    staging = tempfile.mkdtemp(prefix='wormuzz_smart_guide_mt_')
    try:
        shutil.copy2(meta, os.path.join(staging, 'meta.xml'))
        cfg_names = (
            'smart_guide.json',
            'smart_coach_settings.json',
            'smart_coach_rules.json',
            'tactical_maps.json',
            'tactical_maps_user.json',
            'hawg_positions.json',
            'tank_traits.json',
        )
        for name in cfg_names:
            cfg_src = os.path.join(SRC, 'res', 'configs', 'wormuzz', name)
            cfg_dst = os.path.join(staging, 'res', 'configs', 'wormuzz', name)
            if os.path.isfile(cfg_src):
                if not os.path.isdir(os.path.dirname(cfg_dst)):
                    os.makedirs(os.path.dirname(cfg_dst))
                shutil.copy2(cfg_src, cfg_dst)
        gui_root = os.path.join(SRC, 'res', 'gui')
        if os.path.isdir(gui_root):
            for root, _, files in os.walk(gui_root):
                for name in files:
                    src_f = os.path.join(root, name)
                    rel = os.path.relpath(src_f, SRC).replace('\\', '/')
                    dst_f = os.path.join(staging, rel.replace('/', os.sep))
                    if not os.path.isdir(os.path.dirname(dst_f)):
                        os.makedirs(os.path.dirname(dst_f))
                    shutil.copy2(src_f, dst_f)
        res_root = os.path.join(SRC, 'res', 'scripts')
        for root, _, files in os.walk(res_root):
            for name in files:
                if not name.endswith('.py'):
                    continue
                py_src = os.path.join(root, name)
                rel = os.path.relpath(py_src, SRC).replace('\\', '/')
                pyc_rel = rel[:-3] + '.pyc'
                pyc_abs = os.path.join(staging, pyc_rel.replace('/', os.sep))
                _compile(py_src, pyc_abs, py27)
        if os.path.isfile(OUT_MTMOD):
            os.remove(OUT_MTMOD)
        with zipfile.ZipFile(OUT_MTMOD, 'w', compression=zipfile.ZIP_STORED) as z:
            for r, ds, files in os.walk(staging):
                ds.sort()
                for fn in sorted(files):
                    full = os.path.join(r, fn)
                    # фиксированная дата → одинаковый MD5 при одинаковом содержимом
                    zi = zipfile.ZipInfo(os.path.relpath(full, staging).replace('\\', '/'), (2026, 1, 1, 0, 0, 0))
                    with open(full, 'rb') as f:
                        z.writestr(zi, f.read())
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    for dep in _LESTA_DEPS:
        if os.path.isfile(dep):
            dst = os.path.join(OUT_DIR, os.path.basename(dep))
            shutil.copy2(dep, dst)
            print('OK dep:', dst)
        else:
            print('WARN missing Lesta dep:', dep, file=sys.stderr)
    print('OK:', OUT_MTMOD)


if __name__ == '__main__':
    main()
