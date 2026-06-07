# -*- coding: utf-8 -*-
"""Сборка wormuzz.random_vehicle.mtmod для Lesta MT.

1) Компиляция mod_*.py → .pyc только **Python 2.7**: в MT 1.42 gui/mods ждут
   заголовок `03 F3 0D 0A` и marshal Py2 (байт 0x63 после mtime). Сборка Py3
   (.pyc с magic `CB 0D 0D 0A` и т.д.) даёт ImportError «not a valid …».
2) ZIP только STORED + слэши / — иначе load error / compression not supported.

Переменные окружения (приоритет сверху вниз):
  WORMUZZ_MT_PY27  — полный путь к **python.exe 2.7** (рекомендуется)
  WORMUZZ_MT_PYTHON — устар.: путь к интерпретатору; принимается только если это 2.7.x

Аргументы командной строки:
  [1] путь к **python.exe 2.7** (опцион.; иначе авто-поиск)
"""
from __future__ import print_function, unicode_literals

import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'mir_tanki_mods', 'Рандомный танк', 'src')
OUT_DIR = os.path.join(HERE, 'mir_tanki_mods', 'Рандомный танк', 'mods', 'payload')
OUT_MTMOD = os.path.join(OUT_DIR, 'wormuzz.random_vehicle.mtmod')
OUT_WGMOD = os.path.join(HERE, 'wormuzz.random_vehicle.wotmod')
PY_REL = 'res/scripts/client/gui/mods/mod_wormuzz_random_vehicle.py'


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


def _py27_version_line(python_exe):
    try:
        return subprocess.check_output(
            [python_exe, '-c', 'import sys; print("%d.%d" % sys.version_info[:2])'],
            stderr=subprocess.STDOUT,
        ).decode('utf-8', 'replace').strip()
    except Exception:
        return ''


def resolve_compiler_py(argv):
    """Только CPython 2.7.x — иначе .pyc не грузится в gui/mods MT 1.42+."""
    seen = []
    if os.environ.get('WORMUZZ_MT_PY27'):
        seen.append(os.environ.get('WORMUZZ_MT_PY27'))
    if os.environ.get('WORMUZZ_MT_PYTHON'):
        seen.append(os.environ.get('WORMUZZ_MT_PYTHON'))
    if len(argv) > 1:
        arg = argv[1].strip('"')
        if os.path.isfile(arg) and arg.lower().endswith('.exe'):
            seen.append(arg)
    seen.append(os.path.join(HERE, '.cache', 'py27', 'tools', 'python.exe'))
    for root in (r'C:\Python27',):
        seen.append(os.path.join(root, 'python.exe'))

    for exe in seen:
        if not exe or not os.path.isfile(exe):
            continue
        ver = _py27_version_line(exe)
        if ver == '2.7':
            return exe

    if os.environ.get('WORMUZZ_ALLOW_HOST_PYTHON') == '1':
        print(
            '[wormuzz] WARNING: WORMUZZ_ALLOW_HOST_PYTHON=1 — MT gui/mods не примет Py3 .pyc; '
            'только отладка ZIP.',
            file=sys.stderr,
        )
        return sys.executable

    _die(
        'Нужен Python 2.7.x для компиляции mod_wormuzz_random_vehicle.py → .pyc.\n'
        'См. installer\\fetch_python27.cmd или установите CPython 2.7.18 и задайте:\n'
        '  set WORMUZZ_MT_PY27=C:\\Python27\\python.exe\n'
        'Либо: python _pack_f10.py "C:\\...\\python27\\python.exe"'
    )


def compile_to_pyc(py_src, pyc_dst, python_exe):
    _mkdirs(os.path.dirname(pyc_dst))
    py_src = os.path.abspath(py_src)
    pyc_dst = os.path.abspath(pyc_dst)
    import py_compile
    try:
        py_compile.compile(py_src, cfile=pyc_dst, doraise=True)
        return
    except py_compile.PyCompileError:
        pass
    fd, tmp = tempfile.mkstemp(suffix='.py', prefix='wormuzz_')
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


def zip_stored(src_dir, zpath):
    if os.path.exists(zpath):
        os.remove(zpath)
    with zipfile.ZipFile(zpath, 'w', compression=zipfile.ZIP_STORED) as z:
        for root, _, files in os.walk(src_dir):
            for name in files:
                full = os.path.join(root, name)
                arc = os.path.relpath(full, src_dir).replace('\\', '/')
                z.write(full, arcname=arc)


def main(argv):
    if not os.path.isdir(SRC):
        _die('ERR: src not found: ' + SRC)

    py_path = os.path.join(SRC, PY_REL.replace('/', os.sep))
    if not os.path.isfile(py_path):
        _die('ERR: mod .py not found: ' + py_path)

    compiler = resolve_compiler_py(argv)
    print('[wormuzz] compiler:', compiler)
    try:
        ver = subprocess.check_output([compiler, '-c', 'import sys; print(sys.version)'], stderr=subprocess.STDOUT)
        if isinstance(ver, bytes):
            ver = ver.decode('utf-8', 'replace')
        print('[wormuzz] interpreter:', ver.strip()[:120])
    except Exception as ex:
        print('[wormuzz] warning: could not read python version:', ex)

    _mkdirs(OUT_DIR)
    staging = tempfile.mkdtemp(prefix='wormuzz_random_mtmod_')
    try:
        shutil.copy2(os.path.join(SRC, 'meta.xml'), os.path.join(staging, 'meta.xml'))
        pyc_rel = PY_REL.replace('.py', '.pyc')
        pyc_abs = os.path.join(staging, pyc_rel.replace('/', os.sep))
        compile_to_pyc(py_path, pyc_abs, compiler)
        zip_stored(staging, OUT_MTMOD)
        zip_stored(staging, OUT_WGMOD)
    finally:
        shutil.rmtree(staging, ignore_errors=True)

    _say('OK: ' + OUT_MTMOD)
    _say('OK: ' + OUT_WGMOD)
    with zipfile.ZipFile(OUT_MTMOD, 'r') as z:
        for info in z.infolist():
            how = {0: 'STORED', 8: 'DEFLATE'}.get(info.compress_type, str(info.compress_type))
            print('  ->', info.filename, info.file_size, '/', info.compress_size, '[' + how + ']')


if __name__ == '__main__':
    main(sys.argv)
