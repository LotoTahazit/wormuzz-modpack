# -*- coding: utf-8 -*-
"""QA wormuzz.random_vehicle: танки из резерва (wormuzz.reserve_filter) не попадают в случайный выбор F10. Python 2.7."""
from __future__ import print_function

import imp
import os
import sys
import types

_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'installer', 'mir_tanki_mods',
                    u'Рандомный танк', 'src', 'res', 'scripts', 'client', 'gui', 'mods',
                    'mod_wormuzz_random_vehicle.py')


def run(res):
    names = ('BigWorld', 'Keys', 'gui.mods.mod_wormuzz_reserve_filter')
    saved = dict((n, sys.modules.get(n)) for n in names)
    try:
        for n in ('BigWorld', 'Keys'):
            sys.modules[n] = types.ModuleType(n)
        sys.modules['Keys'].KEY_F10 = 1
        sys.modules['BigWorld'].player = lambda: None
        mod = imp.load_source('_qa_random_reserve', _SRC.encode(sys.getfilesystemencoding() or 'utf-8'))
        mod._veh_int_cd = lambda i: {1: 101, 2: 102, 3: 103, 4: 104}.get(i)
        r = types.ModuleType('gui.mods.mod_wormuzz_reserve_filter')
        r._st = {'cds': set([102, 104]), 'view': False}
        r._ensure_loaded = lambda: None
        sys.modules[r.__name__] = r
        if mod._apply_reserve([1, 2, 3, 4]) != [1, 3]:
            res.fail('random_vehicle: reserve tanks must be excluded from the F10 pool')
        r._st['view'] = True
        if mod._apply_reserve([1, 2, 3, 4]) != [2, 4]:
            res.fail('random_vehicle: with reserve view on, F10 must pick only reserve tanks')
        r._st['cds'] = set()
        r._st['view'] = False
        if mod._apply_reserve([1, 2, 3, 4]) != [1, 2, 3, 4]:
            res.fail('random_vehicle: empty reserve must not change the pool')
    except Exception as ex:
        res.fail('random_vehicle reserve test crashed: %s' % ex)
    finally:
        for n, m in saved.items():
            if m is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = m
