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
from __future__ import print_function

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
PY_REL = 'res/scripts/client/gui/mods/mod_wormuzz_random_vehicle.py'


def _die(msg):
    print(msg, file=sys.stderr)
    sys.exit(1)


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
    os.makedirs(os.path.dirname(pyc_dst), exist_ok=True)
    py_src = os.path.abspath(py_src)
    pyc_dst = os.path.abspath(pyc_dst)
    ver = _py27_version_line(python_exe)
    allow = os.environ.get('WORMUZZ_ALLOW_HOST_PYTHON') == '1'
    if ver != '2.7':
        if not allow:
            _die('Ожидался Python 2.7, получено %r из %s' % (ver or '?', python_exe))
        try:
            major = int(ver.split('.')[0])
        except (ValueError, IndexError):
            major = 0
        if major < 3:
            _die('WORMUZZ_ALLOW_HOST_PYTHON: нужен Py3.x для отладки, получено %r' % (ver,))
    if ver == '2.7':
        cod = 'import py_compile\npy_compile.compile(%r, cfile=%r, doraise=True)\n' % (
            py_src,
            pyc_dst,
        )
    else:
        cod = (
            'import py_compile\n'
            'try:\n'
            '    from py_compile import PycInvalidationMode as _M\n'
            '    py_compile.compile(%r, cfile=%r, doraise=True, invalidation_mode=_M.TIMESTAMP)\n'
            'except Exception:\n'
            '    py_compile.compile(%r, cfile=%r, doraise=True)\n'
            % (py_src, pyc_dst, py_src, pyc_dst)
        )
    subprocess.check_call([python_exe, '-c', cod])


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
        print('[wormuzz] interpreter:', ver.decode('utf-8', 'replace').strip()[:120])
    except Exception as ex:
        print('[wormuzz] warning: could not read python version:', ex)

    os.makedirs(OUT_DIR, exist_ok=True)
    staging = tempfile.mkdtemp(prefix='wormuzz_random_mtmod_')
    try:
        shutil.copy2(os.path.join(SRC, 'meta.xml'), os.path.join(staging, 'meta.xml'))
        pyc_rel = PY_REL.replace('.py', '.pyc')
        pyc_abs = os.path.join(staging, pyc_rel.replace('/', os.sep))
        compile_to_pyc(py_path, pyc_abs, compiler)
        zip_stored(staging, OUT_MTMOD)
    finally:
        shutil.rmtree(staging, ignore_errors=True)

    print('OK:', OUT_MTMOD)
    with zipfile.ZipFile(OUT_MTMOD, 'r') as z:
        for info in z.infolist():
            how = {0: 'STORED', 8: 'DEFLATE'}.get(info.compress_type, str(info.compress_type))
            print('  ->', info.filename, info.file_size, '/', info.compress_size, '[' + how + ']')


if __name__ == '__main__':
    main(sys.argv)
