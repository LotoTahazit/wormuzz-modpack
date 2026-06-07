# -*- coding: utf-8 -*-

"""Сборка wormuzz.random_vehicle.ui.wotmod / .mtmod (Python 2.7 .pyc)."""

from __future__ import print_function, unicode_literals



import os

import shutil

import subprocess

import sys

import tempfile

import zipfile



HERE = os.path.dirname(os.path.abspath(__file__))

SRC = os.path.join(HERE, 'mir_tanki_mods', 'Рандомный танк ui', 'src')

ICON_SRC = os.path.join(HERE, '..', 'МОДЫ_ПО_КАТЕГОРИЯМ', '01_XVM_Конфиги', 'xvm',
                        'EXPROMT_MAX', 'img', 'wormuzz_icon.png')

GF_ICON_REL = 'res/gui/gameface/mods/wormuzz_random/btn.png'

OUT_MT = os.path.join(HERE, 'mir_tanki_mods', 'Рандомный танк ui', 'mods', 'payload')

OUT_MTMOD = os.path.join(OUT_MT, 'wormuzz.random_vehicle.ui.mtmod')

OUT_WGMOD = os.path.join(HERE, 'wormuzz.random_vehicle.ui.wotmod')

PY_REL = 'res/scripts/client/gui/mods/mod_wormuzz_random_vehicle_ui.py'


def _mkdirs(path):
    if not os.path.isdir(path):
        os.makedirs(path)





def _die(msg):

    if isinstance(msg, unicode):
        msg = msg.encode('utf-8', 'replace')
    print(msg, file=sys.stderr)

    sys.exit(1)


def _say(msg):
    if isinstance(msg, unicode):
        msg = msg.encode('utf-8', 'replace')
    print(msg)





def _py27(argv):

    seen = []

    if os.environ.get('WORMUZZ_MT_PY27'):

        seen.append(os.environ.get('WORMUZZ_MT_PY27'))

    if len(argv) > 1 and argv[1].lower().endswith('.exe'):

        seen.append(argv[1])

    seen.append(os.path.join(HERE, '.cache', 'py27', 'tools', 'python.exe'))

    seen.append(r'C:\Python27\python.exe')

    for exe in seen:

        if not exe or not os.path.isfile(exe):

            continue

        try:

            ver = subprocess.check_output(

                [exe, '-c', 'import sys; print("%d.%d" % sys.version_info[:2])'],

                stderr=subprocess.STDOUT,

            ).strip()
            if isinstance(ver, bytes):
                ver = ver.decode('utf-8', 'replace')

        except Exception:

            continue

        if ver == '2.7':

            return exe

    _die('Need Python 2.7.x (WORMUZZ_MT_PY27 or installer\\.cache\\py27)')





def _compile(py_src, pyc_dst, py27):

    _mkdirs(os.path.dirname(pyc_dst))
    py_src = os.path.abspath(py_src)
    pyc_dst = os.path.abspath(pyc_dst)
    import py_compile
    try:
        py_compile.compile(py_src, cfile=pyc_dst, doraise=True)
        return
    except py_compile.PyCompileError:
        pass
    fd, tmp = tempfile.mkstemp(suffix='.py', prefix='wormuzz_ui_')
    os.close(fd)
    try:
        with open(py_src, 'rb') as src_f:
            data = src_f.read()
        with open(tmp, 'wb') as tmp_f:
            tmp_f.write(data)
        py_compile.compile(tmp, cfile=pyc_dst, doraise=True)
    finally:
        try:
            os.remove(tmp)
        except Exception:
            pass





def _zip(staging, zpath):

    if os.path.isfile(zpath):

        os.remove(zpath)

    with zipfile.ZipFile(zpath, 'w', compression=zipfile.ZIP_STORED) as z:

        for root, _, files in os.walk(staging):

            for name in files:

                full = os.path.join(root, name)

                arc = os.path.relpath(full, staging).replace('\\', '/')

                z.write(full, arcname=arc)





def _copy_tree(src_sub, staging):

    src_root = os.path.join(SRC, src_sub)

    if not os.path.isdir(src_root):

        return

    for root, _, files in os.walk(src_root):

        for name in files:

            full = os.path.join(root, name)

            rel = os.path.relpath(full, SRC).replace('\\', '/')

            dst = os.path.join(staging, rel.replace('/', os.sep))

            _mkdirs(os.path.dirname(dst))

            shutil.copy2(full, dst)





def main(argv):

    py_src = os.path.join(SRC, PY_REL.replace('/', os.sep))

    if not os.path.isfile(py_src):

        _die('ERR: ' + py_src)

    py27 = _py27(argv)

    _mkdirs(OUT_MT)

    staging = tempfile.mkdtemp(prefix='wormuzz_random_ui_')

    try:

        shutil.copy2(os.path.join(SRC, 'meta.xml'), os.path.join(staging, 'meta.xml'))

        _copy_tree('res', staging)

        _copy_tree('mods', staging)

        if os.path.isfile(ICON_SRC):

            gf_dst = os.path.join(staging, GF_ICON_REL.replace('/', os.sep))

            _mkdirs(os.path.dirname(gf_dst))

            shutil.copy2(ICON_SRC, gf_dst)

            hangar_dst = os.path.join(

                staging, 'res', 'gui', 'gameface', 'mods', 'wormuzz_random', 'btn.png')

            if os.path.abspath(gf_dst) != os.path.abspath(hangar_dst):

                _mkdirs(os.path.dirname(hangar_dst))

                shutil.copy2(ICON_SRC, hangar_dst)

        pyc = os.path.join(staging, PY_REL.replace('.py', '.pyc').replace('/', os.sep))

        _compile(py_src, pyc, py27)

        _zip(staging, OUT_MTMOD)

        _zip(staging, OUT_WGMOD)

    finally:

        shutil.rmtree(staging, ignore_errors=True)

    _say('OK: ' + OUT_MTMOD)

    _say('OK: ' + OUT_WGMOD)





if __name__ == '__main__':

    main(sys.argv)


