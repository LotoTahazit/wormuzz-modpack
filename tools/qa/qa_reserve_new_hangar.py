# -*- coding: utf-8 -*-
"""QA wormuzz.reserve_filter: новый ангар WG 2.4.2 (список танков карусели — два VehiclesFilterComponent у RandomHangar).

Заглушки повторяют поведение игровых классов (gui.impl.lobby.hangar.base.vehicles_filter_component). Python 2.7.
"""
from __future__ import print_function

import imp
import os
import shutil
import sys
import tempfile
import types


def run(src, res):
    pkgs = ('gui', 'gui.impl', 'gui.impl.lobby', 'gui.impl.lobby.hangar', 'gui.impl.lobby.hangar.base')
    vfc_name = 'gui.impl.lobby.hangar.base.vehicles_filter_component'
    names = ('BigWorld', 'CurrentVehicle', vfc_name) + pkgs
    saved = dict((n, sys.modules.get(n)) for n in names)
    cwd = os.getcwd()
    tmp = tempfile.mkdtemp(prefix='qa_reserve_nh_')
    mod = None
    try:
        bw = types.ModuleType('BigWorld')

        class _P(object):
            databaseID = 5
        bw.player = lambda: _P()
        bw.callback = lambda t, f: 1
        sys.modules['BigWorld'] = bw
        for n in pkgs:
            m = types.ModuleType(n)
            m.__path__ = []
            sys.modules[n] = m

        class _V(object):
            def __init__(self, cd, inv):
                self.intCD = cd
                self.invID = inv
        everything = dict((i, _V(i, 100 + i)) for i in (1, 2, 3, 4, 5))

        class _Event(object):
            def __init__(self):
                self.h = []

            def __iadd__(self, f):
                self.h.append(f)
                return self

            def __isub__(self, f):
                self.h.remove(f)
                return self

            def __call__(self, *a):
                for h in list(self.h):
                    h(*a)

        class VehiclesFilterComponent(object):
            def __init__(self, criteria):
                self.__criteria = criteria
                self.onDiff = _Event()
                self._vehicles = {}

            @property
            def criteria(self):
                return self.__criteria

            @property
            def vehicles(self):
                return self._vehicles

            def initialize(self):
                self.__createVehiclesDict()

            def _setCriteria(self, criteria):
                old = set(self._vehicles)
                self.__criteria = criteria
                self.__createVehiclesDict()
                self.onDiff(old ^ set(self._vehicles))

            def __createVehiclesDict(self):
                self._vehicles = dict((k, v) for k, v in everything.items() if self.__criteria(v))

        vm = types.ModuleType(vfc_name)
        vm.VehiclesFilterComponent = VehiclesFilterComponent
        sys.modules[vfc_name] = vm

        class RandomHangar(object):
            def __init__(self):
                self.a = VehiclesFilterComponent(lambda v: True)
                self.b = VehiclesFilterComponent(lambda v: v.intCD != 5)

        class SelectVehicleDialog(object):
            def __init__(self):
                self.a = VehiclesFilterComponent(lambda v: True)

        cv = types.ModuleType('CurrentVehicle')

        class _CV(object):
            invID = 101
            onChanged = _Event()
        cv.g_currentVehicle = _CV()
        sys.modules['CurrentVehicle'] = cv

        os.chdir(tmp)
        mod = imp.load_source('_qa_reserve_nh', src)
        mod.init()
        if not mod._hooked.get('vfc'):
            res.fail('reserve_filter new hangar: hook not installed')
            return
        hangar = RandomHangar()
        other = SelectVehicleDialog()
        diffs = []
        hangar.a.onDiff += lambda d: diffs.append(sorted(d))
        hangar.a.initialize()
        hangar.b.initialize()
        other.a.initialize()

        def keys(comp):
            return sorted(comp.vehicles)
        if keys(hangar.a) != [1, 2, 3, 4, 5] or len(mod._comps) != 2:
            res.fail('reserve_filter new hangar: both lists of RandomHangar must be hooked, nothing hidden yet')
        if getattr(other.a, '_wormuzz_reserve', False):
            res.fail('reserve_filter new hangar: a foreign vehicle list must stay untouched')
        mod.toggle_vehicle(3)
        if keys(hangar.a) != [1, 2, 4, 5] or keys(hangar.b) != [1, 2, 4]:
            res.fail('reserve_filter new hangar: marked tank must leave both lists: %s %s' % (keys(hangar.a), keys(hangar.b)))
        if not diffs or diffs[-1] != [3]:
            res.fail('reserve_filter new hangar: carousel must get a normal diff for the hidden tank: %s' % diffs)
        if keys(other.a) != [1, 2, 3, 4, 5]:
            res.fail('reserve_filter new hangar: foreign list changed')
        mod.toggle_vehicle(1)
        if keys(hangar.a) != [1, 2, 4, 5]:
            res.fail('reserve_filter new hangar: current tank must stay in the list: %s' % keys(hangar.a))
        mod.set_view(True)
        if keys(hangar.a) != [1, 3]:
            res.fail('reserve_filter new hangar: reserve view must list reserve tanks: %s' % keys(hangar.a))
        _CV.invID = 102
        cv.g_currentVehicle.onChanged()
        if keys(hangar.a) != [1, 3]:
            res.fail('reserve_filter new hangar: reserve view must not list a current tank that is not in reserve: %s' % keys(hangar.a))
        mod.set_view(False)
        if keys(hangar.a) != [2, 4, 5]:
            res.fail('reserve_filter new hangar: back to normal view: %s' % keys(hangar.a))
        mod.toggle_vehicle(1)
        mod.toggle_vehicle(3)
        if keys(hangar.a) != [1, 2, 3, 4, 5] or mod.view_reserve():
            res.fail('reserve_filter new hangar: empty reserve must show everything: %s' % keys(hangar.a))
        mod.fini()
        if getattr(VehiclesFilterComponent, '_wormuzz_reserve_hooked', False) or cv.g_currentVehicle.onChanged.h:
            res.fail('reserve_filter new hangar: fini must unhook')
    except Exception as ex:
        res.fail('reserve_filter new hangar test crashed: %s' % ex)
    finally:
        os.chdir(cwd)
        shutil.rmtree(tmp, ignore_errors=True)
        for n, m in saved.items():
            if m is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = m
