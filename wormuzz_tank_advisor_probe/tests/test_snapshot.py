# -*- coding: utf-8 -*-
"""Unit tests for tank advisor probe core (Stage 0A.4)."""
from __future__ import print_function
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import snapshot as sn


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


class _Shot(object):
    def __init__(self, shell=None, piercing=None):
        self.shell = shell
        self.piercingPower = piercing


class _Shell(object):
    def __init__(self, armorDamage=None, damage=None, kind=None, type=None, shellType=None, name=None):
        if armorDamage is not None:
            self.armorDamage = armorDamage
        if damage is not None:
            self.damage = damage
        if kind is not None:
            self.kind = kind
        if type is not None:
            self.type = type
        if shellType is not None:
            self.shellType = shellType
        if name is not None:
            self.name = name


class _Mod(object):
    def __init__(self, actionID, received=False, purchased=False, selected=False):
        self.actionID = actionID
        self._received = received
        self._purchased = purchased
        self._selected = selected

    def isReceived(self):
        return self._received

    def isPurchased(self):
        return self._purchased

    def isSelected(self):
        return self._selected


class _Action(object):
    def __init__(self, mods, purchased=None, purchased_idx=None, multi=True):
        self.modifications = mods
        self._purchased = purchased
        self._purchased_idx = purchased_idx
        self._multi = multi

    def isMultiAction(self):
        return self._multi

    def getPurchasedID(self):
        return self._purchased

    def getPurchasedIdx(self):
        return self._purchased_idx


class _Step(object):
    def __init__(self, action, locked=None, received=None):
        self.action = action
        self._locked = locked
        self._received = received

    def isLocked(self):
        if self._locked is None:
            raise AttributeError('no isLocked')
        return self._locked

    def isReceived(self):
        if self._received is None:
            raise AttributeError('no isReceived')
        return self._received


def test_damage_number():
    d = sn.parse_shell_damage(_Shell(armorDamage=390))
    _assert(d[u'status'] == u'ok' and d[u'value'] == 390 and d[u'attr'] == u'armorDamage', 'num armor')
    d2 = sn.parse_shell_damage(_Shell(damage=160))
    _assert(d2[u'status'] == u'ok' and d2[u'value'] == 160 and d2[u'attr'] == u'damage', 'num damage')
    print('OK: damage_number')


def test_damage_sequence():
    # XVM uses [0] only — not average
    d = sn.parse_shell_damage(_Shell(armorDamage=(320, 160)))
    _assert(d[u'status'] == u'ok' and d[u'value'] == 320, 'seq0')
    _assert(d[u'value'] != 240, 'not_avg')
    print('OK: damage_sequence')


def test_damage_unsupported():
    class Weird(object):
        pass
    d = sn.parse_shell_damage(_Shell(damage=Weird()))
    _assert(d[u'status'] == u'unsupported_shape' and d[u'value'] is None, 'weird')
    print('OK: damage_unsupported')


def test_damage_missing():
    d = sn.parse_shell_damage(None)
    _assert(d[u'status'] == u'missing' and d[u'value'] is None, 'none')
    d2 = sn.parse_shell_damage(_Shell())
    _assert(d2[u'status'] == u'missing', 'no attrs')
    print('OK: damage_missing')


def test_shell_kinds():
    for field, raw, expect in (
        (u'kind', u'armor_piercing', u'armor_piercing'),
        (u'kind', u'ARMOR_PIERCING_CR', u'armor_piercing_cr'),
        (u'kind', u'hollow_charge', u'hollow_charge'),
        (u'kind', u'high_explosive', u'high_explosive'),
        (u'type', u'armor_piercing', u'armor_piercing'),
        (u'shellType', u'hollow_charge', u'hollow_charge'),
        (u'name', u'armor_piercing_cr', u'armor_piercing_cr'),
    ):
        kw = {str(field): raw}
        shell = _Shell(**kw)
        r = sn.read_shell_kind(shell)
        _assert(r[u'status'] == u'ok' and r[u'value'] == expect, 'kind %s' % field)
        _assert(r[u'source_field'] == field, 'field %s' % field)
    print('OK: shell_kinds')


def test_shell_kind_unknown():
    r = sn.read_shell_kind(_Shell(kind=u'plasma_beam'))
    _assert(r[u'status'] == u'unknown' and r[u'value'] is None, 'unk')
    _assert(r[u'raw'] == u'plasma_beam', 'raw')
    print('OK: shell_kind_unknown')


def test_resolve_shell_from_shot():
    shell = _Shell(armorDamage=(100,), kind=u'armor_piercing')
    shot = _Shot(shell=shell, piercing=(200,))
    s, src = sn.resolve_shell_from_shot(shot)
    _assert(s is shell and src == u'shot.shell', 'resolve')
    print('OK: resolve_shell')


def test_pp_left_right():
    mods = [_Mod(10), _Mod(20)]
    left = sn.classify_pp_pair(_Step(_Action(mods, purchased=10), locked=False, received=True), 1)
    _assert(left[u'state'] == u'left' and left[u'choice'] == 1, 'left')
    right = sn.classify_pp_pair(_Step(_Action(mods, purchased=20), locked=False, received=True), 1)
    _assert(right[u'state'] == u'right' and right[u'choice'] == 2, 'right')
    print('OK: pp_left_right')


def test_pp_none():
    mods = [_Mod(10), _Mod(20)]
    r = sn.classify_pp_pair(_Step(_Action(mods, purchased=None), locked=False, received=True), 1)
    _assert(r[u'state'] == u'none', 'none')
    print('OK: pp_none')


def test_pp_locked():
    mods = [_Mod(10), _Mod(20)]
    r = sn.classify_pp_pair(_Step(_Action(mods), locked=True), 1)
    _assert(r[u'state'] == u'locked', 'locked')
    print('OK: pp_locked')


def test_pp_unknown():
    class OpaqueAction(object):
        modifications = [_Mod(1), _Mod(2)]

        def isMultiAction(self):
            return True

    class OpaqueStep(object):
        action = OpaqueAction()

    r = sn.classify_pp_pair(OpaqueStep(), 1)
    _assert(r[u'state'] == u'unknown', 'unknown')
    print('OK: pp_unknown')


def test_single_prefix():
    _assert(sn.log_prefix_ok(u'event=vehicle_selected') is True, 'ok body')
    _assert(sn.log_prefix_ok(u'[wormuzz.tank_advisor.probe] [wormuzz.tank_advisor.probe] x') is False, 'dup')
    print('OK: single_prefix')


def test_zero_not_unknown():
    r = sn.build_probe_report({
        u'has_vehicle': True,
        u'compactDescr': 0,
        u'level': 0,
        u'internal_name': u'x',
        u'tags': [],
        u'gun_present': True,
        u'gun_avg_damage': 0,
        u'gun_damage_status': u'ok',
        u'gun_piercing': 0,
        u'gun_is_clip': False,
        u'gun_clip_size': 0,
    })
    _assert(r[u'fields'][u'compactDescr'][u'value'] == 0, 'cd0')
    _assert(r[u'fields'][u'gun'][u'value'][u'avg_damage'] == 0, 'dmg0')
    print('OK: zero_not_unknown')


def test_partial_snapshot():
    r = sn.build_probe_report({u'has_vehicle': True, u'compactDescr': 7})
    _assert(r[u'fields'][u'gun'][u'status'] == sn.NOT_AVAILABLE, 'gun na')
    _assert(r[u'fields'][u'compactDescr'][u'value'] == 7, 'cd')
    print('OK: partial_snapshot')


def test_regression_identity_clip_eq_pp():
    r = sn.build_probe_report({
        u'has_vehicle': True,
        u'compactDescr': 52865,
        u'internal_name': u'sweden:S25_EMIL_51',
        u'user_name': u'EMIL 1951',
        u'nation_id': 8,
        u'nation_name': u'sweden',
        u'tags': [u'heavyTank'],
        u'level': 8,
        u'gun_present': True,
        u'gun_source': u'descriptor',
        u'gun_avg_damage': 390,
        u'gun_damage_status': u'ok',
        u'gun_damage_attr': u'armorDamage',
        u'gun_piercing': 217,
        u'gun_reload_time': 30.0,
        u'gun_aiming_time': 3.0,
        u'gun_shell_kind': u'armor_piercing',
        u'gun_shell_kind_field': u'kind',
        u'gun_shell_kind_status': u'ok',
        u'gun_clip_size': 3,
        u'gun_is_clip': True,
        u'equipment_present': True,
        u'equipment_items': [u'vent', u'scope', u'stab'],
        u'post_progression_present': True,
        u'pp_step_count': 13,
        u'pp_pair_step_count': 5,
        u'pp_selected_pairs': [
            {u'idx': 1, u'state': u'right', u'choice': 2},
            {u'idx': 2, u'state': u'unknown', u'choice': None},
        ],
    })
    f = r[u'fields']
    _assert(f[u'nation_id'][u'value'] == 8, 'nation')
    _assert(f[u'gun'][u'value'][u'is_clip'] is True, 'clip')
    _assert(f[u'gun'][u'value'][u'avg_damage'] == 390, 'dmg')
    eq0 = f[u'equipment'][u'value'][0]
    if isinstance(eq0, dict):
        _assert(eq0.get(u'name') == u'vent' or eq0.get(u'category') == u'ventilation', 'eq')
    else:
        _assert(eq0 == u'vent', 'eq')
    text = u'\n'.join(sn.format_log_lines(r))
    _assert(u'selected=[1:right;2:unknown]' in text, 'pp log')
    _assert(u'shell=armor_piercing' in text, 'shell log')
    print('OK: regression_identity_clip_eq_pp')


def test_no_xvm_openwg():
    src = open(sn.__file__.replace('.pyc', '.py'), 'rb').read().lower()
    _assert(b'openwg' not in src and b'gameface' not in src, 'deps')
    _assert(b'bigworld' not in src, 'no bw')
    print('OK: no_forbidden_deps')


def test_dedupe():
    _assert(sn.should_emit(None, 1) is True, 'a')
    _assert(sn.should_emit(1, 1) is False, 'b')
    _assert(sn.should_emit(1, 2) is True, 'c')
    print('OK: dedupe')


def main():
    test_damage_number()
    test_damage_sequence()
    test_damage_unsupported()
    test_damage_missing()
    test_shell_kinds()
    test_shell_kind_unknown()
    test_resolve_shell_from_shot()
    test_pp_left_right()
    test_pp_none()
    test_pp_locked()
    test_pp_unknown()
    test_single_prefix()
    test_zero_not_unknown()
    test_partial_snapshot()
    test_regression_identity_clip_eq_pp()
    test_no_xvm_openwg()
    test_dedupe()
    print('=== all tests passed ===')
    return 0


if __name__ == '__main__':
    sys.exit(main())
