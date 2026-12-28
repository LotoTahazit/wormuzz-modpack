# -*- coding: utf-8 -*-
"""QA wormuzz.reserve_filter: синхронизация со встроенным резервом XVM (общий список для карусели и F10). Python 2.7."""
from __future__ import print_function

import imp
import json
import os
import shutil
import sys
import tempfile
import types


def run(src, res):
    names = ('BigWorld', 'xvm_main', 'xvm_main.reserve')
    saved = dict((n, sys.modules.get(n)) for n in names)
    cwd = os.getcwd()
    tmp = tempfile.mkdtemp(prefix='qa_reserve_sync_')
    try:
        bw = types.ModuleType('BigWorld')

        class _P(object):
            databaseID = 5
        bw.player = lambda: _P()
        bw.callback = lambda t, f: 1
        sys.modules['BigWorld'] = bw

        class _R(object):
            accountDBID = 5
            reserve_cache = [2, 3]
        calls = []
        xr = types.ModuleType('xvm_main.reserve')
        xr._reserve = _R()

        def set_reserved(cd, flag):
            calls.append((cd, flag))
            if flag and cd not in _R.reserve_cache:
                _R.reserve_cache.append(cd)
            if not flag and cd in _R.reserve_cache:
                _R.reserve_cache.remove(cd)
        xr.set_reserved = set_reserved
        pkg = types.ModuleType('xvm_main')
        pkg.__path__ = []
        pkg.reserve = xr
        sys.modules['xvm_main'] = pkg
        sys.modules['xvm_main.reserve'] = xr

        d = os.path.join(tmp, 'res_mods', 'configs', 'wormuzz')
        os.makedirs(d)
        with open(os.path.join(d, 'reserve_tanks.json'), 'wb') as f:
            f.write(json.dumps({'5': [1, 2]}).encode('utf-8'))
        os.chdir(tmp)
        mod = imp.load_source('_qa_reserve_sync', src)
        mod._ensure_loaded()
        if mod._st['cds'] != set([1, 2, 3]):
            res.fail('reserve sync: XVM-only tank must join our list, got %s' % sorted(mod._st['cds']))
        if sorted(_R.reserve_cache) != [1, 2, 3]:
            res.fail('reserve sync: our-only tank must be pushed to XVM, got %s' % sorted(_R.reserve_cache))
        with open(os.path.join(d, 'reserve_tanks.json'), 'rb') as f:
            if sorted(json.loads(f.read().decode('utf-8'))['5']) != [1, 2, 3]:
                res.fail('reserve sync: merged list must be saved to our file')
        try:
            mod.toggle_vehicle(3)
        except Exception:
            pass
        if 3 in mod._st['cds'] or 3 in _R.reserve_cache:
            res.fail('reserve sync: unmarking must remove the tank from both lists')
        mod._st['loaded'] = False
        mod._ensure_loaded()
        if 3 in mod._st['cds']:
            res.fail('reserve sync: unmarked tank must not come back from XVM')
    except Exception as ex:
        res.fail('reserve sync test crashed: %s' % ex)
    finally:
        os.chdir(cwd)
        shutil.rmtree(tmp, ignore_errors=True)
        for n, m in saved.items():
            if m is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = m
