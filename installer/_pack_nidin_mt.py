# -*- coding: utf-8 -*-

"""Сборка wormuzz.nidin_setup.mtmod (Lesta) + .wotmod (WG). Py2.7 .pyc + presets.json, ZIP STORED."""

from __future__ import print_function



import os

import shutil

import subprocess

import sys

import tempfile

import zipfile



HERE = os.path.dirname(os.path.abspath(__file__))

ROOT = os.path.join(HERE, '..', 'wormuzz_nidin_setup')

SRC = os.path.join(ROOT, 'src')

OUT_DIR = os.path.join(HERE, 'mir_tanki_mods', 'nidin_setup', 'mods', 'payload')

OUT_MTMOD = os.path.join(OUT_DIR, 'wormuzz.nidin_setup.mtmod')
OUT_WGMOD = os.path.join(HERE, 'wormuzz.nidin_setup.wotmod')

PY_REL = 'res/scripts/client/gui/mods/mod_wormuzz_nidin_setup.py'

PRESETS = os.path.join(SRC, 'res', 'configs', 'wormuzz', 'nidin_presets.json')





def _die(msg):

    print(msg, file=sys.stderr)

    sys.exit(1)





def _py27(python_exe):

    try:

        ver = subprocess.check_output(

            [python_exe, '-c', 'import sys; print("%d.%d" % sys.version_info[:2])'],

            stderr=subprocess.STDOUT,

        ).decode('utf-8', 'replace').strip()

    except Exception:

        return False

    return ver == '2.7'





def _compiler():

    for exe in (

        os.environ.get('WORMUZZ_MT_PY27'),

        os.path.join(HERE, '.cache', 'py27', 'tools', 'python.exe'),

        r'C:\Python27\python.exe',

    ):

        if exe and os.path.isfile(exe) and _py27(exe):

            return os.path.abspath(exe)

    _die('Need Python 2.7.x (WORMUZZ_MT_PY27 or installer\\.cache\\py27)')





def _compile(py_src, pyc_dst, python_exe):

    d = os.path.dirname(pyc_dst)

    if not os.path.isdir(d):

        os.makedirs(d)

    code = 'import py_compile\npy_compile.compile(%r, cfile=%r, doraise=True)\n' % (

        os.path.abspath(py_src), os.path.abspath(pyc_dst))

    subprocess.check_call([python_exe, '-c', code])





def main():

    sync = os.path.join(ROOT, 'sync_nidin_presets.py')

    meta = os.path.join(SRC, 'meta.xml')

    py_src = os.path.join(SRC, PY_REL.replace('/', os.sep))

    if not os.path.isfile(meta) or not os.path.isfile(py_src):

        _die('ERR: nidin_setup src missing')

    if not os.path.isfile(PRESETS):

        print('[nidin_mt] presets missing — running sync…')

        py27 = _compiler()

        subprocess.check_call([py27, sync])



    py27 = _compiler()

    print('[nidin_mt] compiler:', py27)

    if not os.path.isdir(OUT_DIR):

        os.makedirs(OUT_DIR)

    staging = tempfile.mkdtemp(prefix='wormuzz_nidin_mt_')

    try:

        shutil.copy2(meta, os.path.join(staging, 'meta.xml'))

        presets_dst = os.path.join(staging, 'res', 'configs', 'wormuzz')

        if not os.path.isdir(presets_dst):

            os.makedirs(presets_dst)

        shutil.copy2(PRESETS, os.path.join(presets_dst, 'nidin_presets.json'))

        pyc_abs = os.path.join(staging, PY_REL.replace('.py', '.pyc').replace('/', os.sep))

        _compile(py_src, pyc_abs, py27)

        if os.path.isfile(OUT_MTMOD):
            os.remove(OUT_MTMOD)
        if os.path.isfile(OUT_WGMOD):
            os.remove(OUT_WGMOD)

        def _write_zip(path):
            with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_STORED) as z:
                for root, _, files in os.walk(staging):
                    for name in files:
                        full = os.path.join(root, name)
                        z.write(full, arcname=os.path.relpath(full, staging).replace('\\', '/'))

        _write_zip(OUT_MTMOD)
        _write_zip(OUT_WGMOD)

    finally:

        shutil.rmtree(staging, ignore_errors=True)

    print('OK:', OUT_MTMOD)
    print('OK:', OUT_WGMOD)





if __name__ == '__main__':

    main()


