# -*- coding: utf-8 -*-
"""Поднимает содержимое mir_tanki_mods\\...\\mods\\<версия>\\ в mods\\payload (один раз)."""
from __future__ import print_function

import os
import re
import shutil
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mir_tanki_mods')
VER = re.compile(r'^\d+(?:\.\d+)*$')


def main():
    moved = 0
    for dirpath, dirnames, _filenames in os.walk(ROOT):
        if os.path.basename(dirpath) != 'mods':
            continue
        vers = [d for d in dirnames if VER.match(d)]
        if not vers:
            continue
        payload = os.path.join(dirpath, 'payload')
        if not os.path.isdir(payload):
            os.makedirs(payload)
        for v in vers:
            src = os.path.join(dirpath, v)
            for name in os.listdir(src):
                s = os.path.join(src, name)
                d = os.path.join(payload, name)
                if os.path.isdir(s):
                    if os.path.exists(d):
                        shutil.rmtree(d)
                    shutil.move(s, d)
                else:
                    if os.path.exists(d):
                        os.remove(d)
                    shutil.move(s, d)
                moved += 1
            shutil.rmtree(src, ignore_errors=True)
        print('OK', payload)
    if not moved:
        print('nothing to migrate (no mods/<version> folders)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
