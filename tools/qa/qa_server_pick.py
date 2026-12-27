# -*- coding: utf-8 -*-
"""QA wormuzz.server_pick (WG): автовыбор сервера только EU1-EU3; в установщике всегда. Python 2.7."""
from __future__ import print_function

import imp
import io
import os
import sys
import types

_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
_SRC = os.path.join(_ROOT, 'wormuzz_server_pick', 'src', 'res', 'scripts', 'client', 'gui', 'mods',
                    'mod_wormuzz_server_pick.py')


def run(res):
    for rel, needle in (('installer/installer.iss', u'Source: "{#ServerPickMod}"'),
                        ('installer/build_installer.cmd', u'wormuzz_server_pick')):
        try:
            with io.open(os.path.join(_ROOT, rel), encoding='utf-8-sig') as f:
                if needle not in f.read():
                    res.fail('server_pick: %s must contain %s' % (rel, needle))
        except Exception as ex:
            res.fail('server_pick: cannot read %s: %s' % (rel, ex))
    if not os.path.isfile(os.path.join(_ROOT, 'installer', 'wormuzz.server_pick.wotmod')) and \
            not os.path.isfile(os.path.join(_ROOT, 'wormuzz_server_pick', 'output', 'wormuzz.server_pick.wotmod')):
        res.fail('server_pick: package is not built')
    # лог полученного урона: поле шире последней колонки табуляции (580), иначе колонка урона обрезается
    try:
        with io.open(os.path.join(_ROOT, 'installer', 'EXPROMT_MAX', 'battleLabelsTemplates.xc'), encoding='utf-8-sig') as f:
            src = f.read()
        i = src.index(u'"damageLog": {')
        j = src.index(u'"width":', i)
        width = int(src[j + 8:src.index(u',', j)].strip())
        if width < 580:
            res.fail('damageLog: label width %d clips the damage column (need >= 580)' % width)
    except Exception as ex:
        res.fail('damageLog width check failed: %s' % ex)
    saved = sys.modules.get('predefined_hosts')
    try:
        class H(object):
            def __init__(self, pid):
                self.peripheryID = pid
                self.shortName = 'EU%d' % (pid - 200)

        class _PreDefinedHostList(object):
            def __init__(self, routing, ping):
                self.__availablePeripheriesByRoutingGroup = routing
                self._all = [H(i) for i in (201, 202, 203, 204, 205)]
                self.ping = ping

            def peripheries(self):
                r = self.__availablePeripheriesByRoutingGroup
                return [h for h in self._all if h.peripheryID in r] if r else list(self._all)

            def _determineRecommendHost(self):
                return min(self.peripheries(), key=lambda h: self.ping[h.peripheryID])

            def routing(self):
                return self.__availablePeripheriesByRoutingGroup
        m = types.ModuleType('predefined_hosts')
        m._PreDefinedHostList = _PreDefinedHostList
        sys.modules['predefined_hosts'] = m
        mod = imp.load_source('_qa_server_pick', _SRC)
        mod.init()
        a = _PreDefinedHostList([203, 204, 205], {201: 90, 202: 80, 203: 50, 204: 40, 205: 20})
        if a._determineRecommendHost().shortName != 'EU3' or a.routing() != [203, 204, 205]:
            res.fail('server_pick: EU5 must not be chosen while EU3 is available (and state restored)')
        b = _PreDefinedHostList(None, {201: 30, 202: 25, 203: 50, 204: 10, 205: 5})
        if b._determineRecommendHost().shortName != 'EU2' or b.routing() is not None:
            res.fail('server_pick: with no routing group the best of EU1-EU3 must win')
        c = _PreDefinedHostList([204, 205], {204: 40, 205: 20})
        if c._determineRecommendHost().shortName != 'EU5':
            res.fail('server_pick: when EU1-EU3 are unavailable the client choice must stay')
        mod.fini()
        d = _PreDefinedHostList([203, 205], {203: 50, 205: 20})
        if d._determineRecommendHost().shortName != 'EU5':
            res.fail('server_pick: fini must restore the client behaviour')
    except Exception as ex:
        res.fail('server_pick test crashed: %s' % ex)
    finally:
        if saved is None:
            sys.modules.pop('predefined_hosts', None)
        else:
            sys.modules['predefined_hosts'] = saved
