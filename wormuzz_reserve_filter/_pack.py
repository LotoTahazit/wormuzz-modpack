# -*- coding: utf-8 -*-
"""Сборка wormuzz.reserve_filter — .pyc Python 2.7.

  _pack.py        -> output/wormuzz.reserve_filter.wotmod (WG; build_installer.cmd копирует в installer/)
  _pack.py --mt   -> installer/mir_tanki_mods/reserve_filter/mods/payload/wormuzz.reserve_filter.mtmod (Lesta)
"""
from __future__ import print_function

import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'src')
OUT_WG = os.path.join(HERE, 'output', 'wormuzz.reserve_filter.wotmod')
OUT_MT = os.path.join(HERE, '..', 'installer', 'mir_tanki_mods', 'reserve_filter', 'mods', 'payload',
                      'wormuzz.reserve_filter.mtmod')
PY_REL = 'res/scripts/client/gui/mods/mod_wormuzz_reserve_filter.py'
PYC_REL = PY_REL.replace('.py', '.pyc')


def _die(msg):
    print(msg, file=sys.stderr)
    sys.exit(1)


def _find_py27():
    for exe in (
        os.environ.get('WORMUZZ_MT_PY27'),
        os.path.join(HERE, '..', 'installer', '.cache', 'py27', 'tools', 'python.exe'),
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
    out = OUT_MT if '--mt' in sys.argv[1:] else OUT_WG
    meta = os.path.join(SRC, 'meta.xml')
    py_src = os.path.join(SRC, PY_REL.replace('/', os.sep))
    if not os.path.isfile(meta) or not os.path.isfile(py_src):
        _die('ERR: sources missing')
    py27 = _find_py27()
    print('[pack] compiler:', py27)
    out_dir = os.path.dirname(out)
    if not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    if os.path.isfile(out):
        os.remove(out)
    staging = tempfile.mkdtemp(prefix='wormuzz_reserve_filter_')
    try:
        shutil.copy2(meta, os.path.join(staging, 'meta.xml'))
        _compile(py_src, os.path.join(staging, PYC_REL.replace('/', os.sep)), py27)
        with zipfile.ZipFile(out, 'w', compression=zipfile.ZIP_STORED) as z:
            for root, _, files in os.walk(staging):
                for name in files:
                    full = os.path.join(root, name)
                    z.write(full, arcname=os.path.relpath(full, staging).replace('\\', '/'))
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    print('OK:', os.path.normpath(out))


if __name__ == '__main__':
    main()
