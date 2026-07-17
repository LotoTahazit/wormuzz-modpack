# -*- coding: utf-8 -*-
"""Копирует содержимое mods/<самая новая версия>/ → mods/payload для сборки Inno."""
from __future__ import print_function

import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VER = re.compile(r'^\d+(?:\.\d+)*$')


def _fix_stdout():
    enc = (getattr(sys.stdout, 'encoding', None) or '').lower()
    try:
        if enc:
            import codecs
            codecs.lookup(enc)
    except LookupError:
        import codecs
        sys.stdout = codecs.getwriter('cp1251')(sys.stdout)


_fix_stdout()

STAGING_MODS = (
    # xvm\wg\mods НЕ синкается в payload: installer.iss читает актуальный XVM 0033
    # напрямую из xvm\wg\mods\2.3.1.0\ (индирекция через payload давала стейл-0030).
    os.path.join(u'\u0412\u0438\u043d\u0442\u0438\u043a', 'WG', 'mods'),
    os.path.join(u'\u0421\u0432\u0435\u0442\u043e\u0444\u043e\u0440', 'WG', 'mods'),
    os.path.join(u'\u041e\u0442\u043c\u0435\u0442\u043a\u0438 \u043d\u0430 \u0441\u0442\u0432\u043e\u043b', 'WG', 'mods'),
    os.path.join('xvm', 'lesta', 'mods'),
    os.path.join(u'\u0412\u0438\u043d\u0442\u0438\u043a', 'Lesta', 'mods'),
    os.path.join(u'\u0421\u0432\u0435\u0442\u043e\u0444\u043e\u0440', 'Lesta', 'mods'),
    os.path.join(u'\u041e\u0442\u043c\u0435\u0442\u043a\u0438 \u043d\u0430 \u0441\u0442\u0432\u043e\u043b', 'Lesta', 'mods'),
)


def _ver_key(name):
    parts = []
    for p in name.split('.'):
        try:
            parts.append(int(p))
        except ValueError:
            parts.append(0)
    return tuple(parts)


def _latest_version_dir(mods_dir):
    best = ''
    try:
        names = os.listdir(mods_dir)
    except OSError:
        return ''
    for name in names:
        if name == 'payload' or name == 'configs':
            continue
        path = os.path.join(mods_dir, name)
        if not os.path.isdir(path) or not VER.match(name):
            continue
        if not best or _ver_key(name) > _ver_key(best):
            best = name
    return best


def _clear_dir(path):
    if not os.path.isdir(path):
        os.makedirs(path)
        return
    for name in os.listdir(path):
        p = os.path.join(path, name)
        if os.path.isdir(p):
            shutil.rmtree(p)
        else:
            os.remove(p)


def _copy_contents(src, dst):
    _clear_dir(dst)
    for name in os.listdir(src):
        s = os.path.join(src, name)
        d = os.path.join(dst, name)
        if os.path.isdir(s):
            shutil.copytree(s, d)
        else:
            shutil.copy2(s, d)


def sync_one(rel):
    mods_dir = os.path.join(HERE, rel)
    if not os.path.isdir(mods_dir):
        return False
    latest = _latest_version_dir(mods_dir)
    if not latest:
        return False
    src = os.path.join(mods_dir, latest)
    payload = os.path.join(mods_dir, 'payload')
    _copy_contents(src, payload)
    try:
        print('OK payload <= %s  (%s)' % (latest, rel))
    except UnicodeEncodeError:
        print('OK payload <= %s' % latest)
    return True


def main():
    n = 0
    for rel in STAGING_MODS:
        if sync_one(rel):
            n += 1
    if not n:
        print('no mods/<version> staging folders to sync')
    return 0


if __name__ == '__main__':
    sys.exit(main())
