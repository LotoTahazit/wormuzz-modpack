# -*- coding: utf-8 -*-
"""Unit tests for Stage 0B advisor core."""
from __future__ import print_function
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import advisor as adv
from core import snapshot as sn


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _gun(**kw):
    base = {
        u'avg_damage': 320,
        u'reload_time': 10.0,
        u'aiming_time': 2.0,
        u'dispersion': 0.35,
        u'clip_size': 1,
        u'is_clip': False,
        u'source': u'descriptor',
    }
    base.update(kw)
    return base


def _report(vclass, gun, equipment=None, pp_pairs=None):
    raw = {
        u'has_vehicle': True,
        u'compactDescr': 1,
        u'vehicle_class': vclass,
        u'tags': [],
        u'gun_present': gun is not None,
        u'equipment_present': equipment is not None,
        u'post_progression_present': pp_pairs is not None,
    }
    if gun:
        raw[u'gun_avg_damage'] = gun.get(u'avg_damage')
        raw[u'gun_reload_time'] = gun.get(u'reload_time')
        raw[u'gun_aiming_time'] = gun.get(u'aiming_time')
        raw[u'gun_dispersion'] = gun.get(u'dispersion')
        raw[u'gun_clip_size'] = gun.get(u'clip_size')
        raw[u'gun_is_clip'] = gun.get(u'is_clip')
        raw[u'gun_source'] = gun.get(u'source')
        raw[u'gun_damage_status'] = u'ok'
    if equipment is not None:
        raw[u'equipment_items'] = equipment
    if pp_pairs is not None:
        raw[u'pp_step_count'] = 5
        raw[u'pp_pair_step_count'] = len(pp_pairs)
        raw[u'pp_selected_pairs'] = pp_pairs
    return sn.build_probe_report(raw)


def test_ht_high_alpha_long_reload():
    r = adv.analyze(_report(u'HT', _gun(avg_damage=850, reload_time=22.0, aiming_time=2.5)))
    _assert(r[u'role'][u'primary'] == u'heavy', 'role')
    _assert(r[u'role'][u'confidence'] == u'confirmed', 'conf')
    _assert(u'vehicle_class=HT' in r[u'role'][u'reasons'], 'reason role')
    ids = [t[u'id'] for t in r[u'traits']]
    _assert(u'very_high_alpha' in ids, 'vha')
    _assert(u'long_reload' in ids, 'lr')
    reasons = {t[u'id']: t[u'reason'] for t in r[u'traits']}
    _assert(reasons[u'very_high_alpha'] == u'avg_dmg=850', 'vha reason')
    _assert(reasons[u'long_reload'] == u'reload=22.0' or reasons[u'long_reload'].startswith(u'reload=22'), 'lr reason')
    pids = [p[u'id'] for p in r[u'priorities']]
    _assert(u'reload_management' in pids, 'prio reload')
    _assert(u'gun_handling' in pids, 'prio gun')
    _assert(u'survivability' in pids, 'prio surv')
    for p in r[u'priorities']:
        if p[u'id'] == u'survivability':
            _assert(p[u'reason'] == u'vehicle_class=HT', 'surv reason')
        if p[u'id'] == u'reload_management':
            _assert(u'trait=long_reload' in p[u'reason'], 'rm reason')
        if p[u'id'] == u'gun_handling':
            _assert(p[u'reason'] == u'trait=very_high_alpha', 'gh reason')
    print('OK: ht_high_alpha_long_reload')


def test_magazine_ht():
    r = adv.analyze(_report(u'HT', _gun(avg_damage=460, clip_size=2, is_clip=True, reload_time=30.0)))
    ids = [t[u'id'] for t in r[u'traits']]
    _assert(u'magazine' in ids, 'mag')
    mag = [t for t in r[u'traits'] if t[u'id'] == u'magazine'][0]
    _assert(u'is_clip=True' in mag[u'reason'] or u'clip=2' in mag[u'reason'], 'mag reason')
    pids = [p[u'id'] for p in r[u'priorities']]
    _assert(u'reload_management' in pids, 'rm')
    rm = [p for p in r[u'priorities'] if p[u'id'] == u'reload_management'][0]
    _assert(u'trait=magazine' in rm[u'reason'], 'rm from mag')
    print('OK: magazine_ht')


def test_plain_mt():
    r = adv.analyze(_report(u'MT', _gun(avg_damage=320, reload_time=8.5, aiming_time=2.0)))
    _assert(r[u'role'][u'primary'] == u'medium', 'mt')
    _assert(r[u'traits'] == [], 'no traits')
    _assert(r[u'priorities'] == [], 'no prio')
    _assert(u'insufficient_data' not in r[u'limitations'] or r[u'status'] == u'ok', 'status ok')
    print('OK: plain_mt')


def test_gun_none_fields():
    r = adv.analyze(_report(u'MT', _gun(
        avg_damage=None, reload_time=None, aiming_time=None, dispersion=None,
    )))
    lim = r[u'limitations']
    _assert(u'avg_dmg_unavailable' in lim, 'dmg lim')
    _assert(u'reload_unavailable' in lim, 'rl lim')
    _assert(u'aim_unavailable' in lim, 'aim lim')
    _assert(u'dispersion_unavailable' in lim, 'disp lim')
    _assert(r[u'traits'] == [], 'no traits from none')
    print('OK: gun_none_fields')


def test_unknown_class():
    r = adv.analyze(_report(u'WTF', _gun()))
    _assert(r[u'role'][u'primary'] == u'unknown', 'unk')
    _assert(u'vehicle_class=WTF' in r[u'role'][u'reasons'], 'reason')
    _assert(u'vehicle_class_unknown' in r[u'limitations'], 'lim')
    print('OK: unknown_class')


def test_empty_equipment():
    r = adv.analyze(_report(u'MT', _gun(), equipment=[]))
    _assert(r[u'installed_equipment'] == [], 'empty')
    _assert(u'equipment_empty' in r[u'limitations'], 'lim')
    print('OK: empty_equipment')


def test_known_equipment_categories():
    names = [
        u'Улучшенная вентиляция',
        u'Досылатель',
        u'Стабилизатор вертикальной наводки',
        u'Усиленные приводы наводки',
        u'Улучшенный прицел',
        u'Улучшенная закалка',
        u'Турбонагнетатель',
    ]
    expect = [
        u'ventilation', u'rammer', u'stabilizer', u'aiming_drives',
        u'improved_aiming', u'hardening', u'turbo',
    ]
    r = adv.analyze(_report(u'HT', _gun(), equipment=names))
    cats = [e[u'category'] for e in r[u'installed_equipment']]
    _assert(cats == expect, 'cats %s' % cats)
    print('OK: known_equipment')


def test_unknown_equipment():
    r = adv.analyze(_report(u'MT', _gun(), equipment=[u'Секретный модуль X']))
    _assert(len(r[u'installed_equipment']) == 1, 'len')
    _assert(r[u'installed_equipment'][0][u'category'] == u'unknown', 'unk')
    _assert(r[u'installed_equipment'][0][u'name'] == u'Секретный модуль X', 'name')
    print('OK: unknown_equipment')


def test_priority_dedupe():
    # magazine + long_reload must yield one reload_management
    r = adv.analyze(_report(u'MT', _gun(
        avg_damage=320, clip_size=3, is_clip=True, reload_time=20.0,
    )))
    pids = [p[u'id'] for p in r[u'priorities']]
    _assert(pids.count(u'reload_management') == 1, 'dedupe %s' % pids)
    rm = [p for p in r[u'priorities'] if p[u'id'] == u'reload_management'][0]
    _assert(u'trait=magazine' in rm[u'reason'], 'mag')
    _assert(u'trait=long_reload' in rm[u'reason'], 'lr')
    print('OK: priority_dedupe')


def test_priority_max_three():
    # HT + magazine + long_reload + slow_aim + very_high_alpha → 4 candidates, keep 3
    r = adv.analyze(_report(u'HT', _gun(
        avg_damage=850, reload_time=22.0, aiming_time=3.0, clip_size=3, is_clip=True,
    )))
    _assert(len(r[u'priorities']) <= 3, 'max3=%d' % len(r[u'priorities']))
    pids = [p[u'id'] for p in r[u'priorities']]
    _assert(pids == [u'reload_management', u'aiming_comfort', u'gun_handling'], 'order %s' % pids)
    print('OK: priority_max_three')


def test_equipment_keeps_original_truncated():
    raw_name = u'Улучшенная вентиляция (Класс'
    r = adv.analyze(_report(u'MT', _gun(), equipment=[raw_name]))
    e = r[u'installed_equipment'][0]
    _assert(e[u'name'] == raw_name, 'keep original')
    _assert(e[u'category'] == u'ventilation', 'cat from fragment')
    print('OK: equipment_original_name')


def test_pp_passthrough_no_advice():
    pairs = [
        {u'idx': 1, u'state': u'right', u'reason': u'getPurchasedID'},
        {u'idx': 2, u'state': u'locked'},
        {u'idx': 3, u'state': u'none'},
        {u'idx': 4, u'state': u'unknown'},
    ]
    r = adv.analyze(_report(u'HT', _gun(), pp_pairs=pairs))
    states = [(p[u'idx'], p[u'state']) for p in r[u'post_progression']]
    _assert(states == [(1, u'right'), (2, u'locked'), (3, u'none'), (4, u'unknown')], 'pp')
    blob = u'%s' % r
    _assert(u'choose left' not in blob.lower() and u'выбирай' not in blob.lower(), 'no advice')
    lines = u'\n'.join(adv.format_advisor_log_lines(r))
    _assert(u'advisor pp=[1:right;2:locked;3:none;4:unknown]' in lines, 'log pp')
    print('OK: pp_passthrough')


def test_no_forbidden_imports():
    path = adv.__file__.replace('.pyc', '.py')
    src = open(path, 'rb').read().lower()
    # ban real dependency patterns; comments mentioning "no xvm" are ok if no import
    _assert(b'import bigworld' not in src and b'from bigworld' not in src, 'bw')
    _assert(b'import openwg' not in src and b'from openwg' not in src, 'ow')
    _assert(b'import gameface' not in src and b'gameface' not in src, 'gf')
    _assert(b'import xvm' not in src and b'from xvm' not in src, 'xvm')
    _assert(b'urllib' not in src and b'requests' not in src and b'httplib' not in src, 'net')
    _assert(b'import socket' not in src and b'from socket' not in src, 'sock')
    print('OK: no_forbidden_imports')


def test_thresholds_centralized():
    _assert(adv.THRESHOLDS[u'very_high_alpha'] == 600, 'vha')
    _assert(adv.THRESHOLDS[u'high_alpha_min'] == 450, 'ha')
    _assert(adv.THRESHOLDS[u'long_reload'] == 18.0, 'rl')
    _assert(adv.THRESHOLDS[u'slow_aim'] == 2.8, 'aim')
    # boundary: 599 → high_alpha, 600 → very_high
    r1 = adv.analyze(_report(u'MT', _gun(avg_damage=599)))
    r2 = adv.analyze(_report(u'MT', _gun(avg_damage=600)))
    _assert([t[u'id'] for t in r1[u'traits']] == [u'high_alpha'], '599')
    _assert([t[u'id'] for t in r2[u'traits']] == [u'very_high_alpha'], '600')
    r3 = adv.analyze(_report(u'MT', _gun(avg_damage=449)))
    _assert(r3[u'traits'] == [], '449 no praise')
    print('OK: thresholds')


def test_log_no_double_prefix():
    r = adv.analyze(_report(u'HT', _gun(avg_damage=850, reload_time=22.0)))
    for line in adv.format_advisor_log_lines(r):
        _assert(sn.log_prefix_ok(line), 'prefix body: %s' % line)
        _assert(not line.startswith(u'[wormuzz.tank_advisor.probe]'), 'no tag in body')
    print('OK: log_no_double_prefix')


def test_flat_snapshot_and_insufficient():
    r = adv.analyze({})
    _assert(r[u'status'] == u'insufficient_data', 'insuf')
    _assert(r[u'priorities'] == [], 'no prio')
    flat = {
        u'has_vehicle': True,
        u'vehicle_class': u'TD',
        u'gun': _gun(avg_damage=400),
        u'equipment': [u'Досылатель'],
    }
    r2 = adv.analyze(flat)
    _assert(r2[u'role'][u'primary'] == u'tank_destroyer', 'td')
    _assert(r2[u'installed_equipment'][0][u'category'] == u'rammer', 'rammer')
    print('OK: flat_and_insufficient')


def main():
    test_ht_high_alpha_long_reload()
    test_magazine_ht()
    test_plain_mt()
    test_gun_none_fields()
    test_unknown_class()
    test_empty_equipment()
    test_known_equipment_categories()
    test_unknown_equipment()
    test_priority_dedupe()
    test_priority_max_three()
    test_equipment_keeps_original_truncated()
    test_pp_passthrough_no_advice()
    test_no_forbidden_imports()
    test_thresholds_centralized()
    test_log_no_double_prefix()
    test_flat_snapshot_and_insufficient()
    print('=== advisor tests passed ===')
    return 0


if __name__ == '__main__':
    sys.exit(main())
