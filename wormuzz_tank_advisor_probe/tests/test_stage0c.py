# -*- coding: utf-8 -*-
"""Stage 0C gun model + equipment classification tests."""
from __future__ import print_function
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import snapshot as sn
from core import advisor as adv
from core import equipment as eq


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


class _Gun(object):
    def __init__(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)


class _AR(object):
    def __init__(self, times):
        self.reloadTime = times


def test_single_shot_gun():
    g = _Gun(clip=(1, 0.0), reloadTime=8.5, shotDispersionAngle=0.35, burst=(1, 0.0),
             autoreload=_AR((0.0,)))
    clip = sn.read_clip_pair(g)
    _assert(clip[u'clip_size'] == 1, 'size')
    _assert(clip[u'intra_clip_status'] == u'not_applicable', 'intra na')
    ls = sn.classify_loading_system(1, 1, False)
    _assert(ls == u'single_shot', 'ls')
    _assert(sn.classify_reload_kind(ls) == u'single_shot', 'rk')
    print('OK: single_shot')


def test_magazine_2():
    g = _Gun(clip=(2, 3.5), reloadTime=25.0, shotDispersionAngle=0.4, burst=(1, 0.0),
             autoreload=_AR((0.0,)))
    clip = sn.read_clip_pair(g)
    _assert(clip[u'clip_size'] == 2 and clip[u'intra_clip_reload'] == 3.5, 'clip2')
    _assert(clip[u'intra_clip_status'] == u'ok', 'intra ok')
    ls = sn.classify_loading_system(2, 1, False)
    _assert(ls == u'magazine', 'mag')
    _assert(sn.classify_reload_kind(ls) == u'magazine_reload', 'rk')
    _assert(sn.read_autoreload_proven(g) is False, 'not ar')
    print('OK: magazine_2')


def test_magazine_5_8():
    for n in (5, 8):
        g = _Gun(clip=(n, 2.0), reloadTime=40.0, shotDispersionAngle=0.38,
                 burst=(1, 0.0), autoreload=_AR((0.0,)))
        clip = sn.read_clip_pair(g)
        _assert(clip[u'clip_size'] == n, 'n=%s' % n)
        _assert(sn.classify_loading_system(n, 1, False) == u'magazine', 'ls')
    print('OK: magazine_5_8')


def test_intra_missing():
    g = _Gun(clip=(3,), reloadTime=20.0)
    clip = sn.read_clip_pair(g)
    _assert(clip[u'clip_size'] == 3, 'size')
    _assert(clip[u'intra_clip_status'] == u'missing', 'missing')
    print('OK: intra_missing')


def test_dispersion_missing():
    d = sn.read_gun_dispersion(_Gun(reloadTime=1.0))
    _assert(d[u'status'] == u'missing' and d[u'value'] is None, 'miss')
    print('OK: dispersion_missing')


def test_dispersion_bad_shape():
    d = sn.parse_dispersion_value(object(), u'shotDispersionAngle')
    _assert(d[u'status'] == u'unsupported' and d[u'value'] is None, 'bad')
    print('OK: dispersion_bad')


def test_dispersion_angle_ok():
    d = sn.read_gun_dispersion(_Gun(shotDispersionAngle=0.0038))
    _assert(d[u'status'] == u'ok', 'ok')
    _assert(d[u'source'] == u'shotDispersionAngle', 'src')
    _assert(d[u'formula'] == sn.DISPERSION_FORMULA_ANGLE_X100, 'formula')
    _assert(d[u'unit'] == u'm_per_100m', 'unit')
    _assert(abs(d[u'at_100m'] - 0.38) < 0.005, 'norm')
    _assert(d[u'value'] == d[u'at_100m'], 'compat')
    print('OK: dispersion_angle')


def test_not_autoreloader_from_clip_only():
    ls = sn.classify_loading_system(4, 1, False)
    _assert(ls == u'magazine', 'mag not ar')
    _assert(ls != u'autoreloader', 'no ar')
    g = _Gun(clip=(4, 2.0), autoreload=_AR((0.0,)))
    _assert(sn.read_autoreload_proven(g) is False, 'default ar')
    g2 = _Gun(clip=(4, 2.0), autoreload=_AR((8.0, 6.0)))
    _assert(sn.read_autoreload_proven(g2) is True, 'proven ar')
    _assert(sn.classify_loading_system(4, 1, True) == u'autoreloader', 'ar ls')
    print('OK: not_autoreloader_without_proof')


def test_reload_kind_distinction():
    _assert(sn.classify_reload_kind(u'single_shot') == u'single_shot', 'ss')
    _assert(sn.classify_reload_kind(u'magazine') == u'magazine_reload', 'mr')
    print('OK: reload_kind')


def test_clip_is_clip_compat():
    raw = {
        u'has_vehicle': True, u'compactDescr': 1, u'vehicle_class': u'HT',
        u'gun_present': True, u'gun_clip_size': 2, u'gun_is_clip': True,
        u'gun_reload_time': 25.0, u'gun_reload_kind': u'magazine_reload',
        u'gun_loading_system': u'magazine', u'gun_intra_clip_reload': 3.0,
        u'gun_intra_clip_status': u'ok', u'gun_dispersion': 0.4,
        u'gun_dispersion_at_100m': 0.4, u'gun_dispersion_angle': 0.004,
        u'gun_dispersion_unit': u'm_per_100m',
        u'gun_dispersion_status': u'ok', u'gun_dispersion_source': u'shotDispersionAngle',
        u'gun_dispersion_formula': u'shotDispersionAngle_x100',
        u'gun_avg_damage': 460, u'gun_damage_status': u'ok', u'gun_source': u'descriptor',
    }
    r = sn.build_probe_report(raw)
    g = r[u'fields'][u'gun'][u'value']
    _assert(g[u'clip_size'] == 2 and g[u'is_clip'] is True, 'compat')
    _assert(g[u'reload_kind'] == u'magazine_reload', 'rk')
    _assert(g[u'intra_clip_reload'] == 3.0, 'intra')
    text = u'\n'.join(sn.format_log_lines(r))
    _assert(u'reload_kind=magazine_reload' in text, 'log rk')
    _assert(u'intra_clip_reload=3.0' in text or u'intra_clip_reload=3' in text, 'log intra')
    _assert(u'dispersion=0.4' in text, 'log disp')
    _assert(u'dispersion_unit=m_per_100m' in text, 'log unit')
    print('OK: clip_compat')


def test_eq_by_internal_id():
    r = eq.classify_equipment_item({
        u'id': u'deluxCoatedOptics',
        u'name': u'Юстированная оптика',
    })
    _assert(r[u'category'] == u'optics', 'optics')
    _assert(r[u'match_source'] == u'internal_id', 'src')
    _assert(r[u'confidence'] == u'confirmed', 'conf')
    print('OK: eq_internal_id')


def test_eq_fallback_localized():
    r = eq.classify_equipment_item(u'Малошумная система выхлопа')
    _assert(r[u'category'] == u'exhaust', 'ex')
    _assert(r[u'match_source'] == u'localized_name', 'src')
    _assert(r[u'confidence'] == u'fallback', 'fb')
    print('OK: eq_fallback')


def test_eq_id_over_name():
    # misleading RU name, id wins
    r = eq.classify_equipment_item({
        u'id': u'tankRammer',
        u'name': u'Что-то похожее на стабилизатор',
    })
    _assert(r[u'category'] == u'rammer', 'id wins')
    _assert(r[u'match_source'] == u'internal_id', 'src')
    print('OK: eq_id_over_name')


def test_eq_trophy():
    r = eq.classify_equipment_item({
        u'id': u'trophyUpgradedAdditionalInvisibilityDevice',
        u'name': u'Система отвода пороховых газов',
    })
    _assert(r[u'category'] == u'exhaust', 'trophy exhaust')
    _assert(r[u'confidence'] == u'confirmed', 'conf')
    print('OK: eq_trophy')


def test_eq_bond_deluxe():
    r = eq.classify_equipment_item({
        u'id': u'deluxRammer',
        u'name': u'Досылатель',
    })
    _assert(r[u'category'] == u'rammer', 'bond')
    print('OK: eq_bond')


def test_eq_optics_name():
    r = eq.classify_equipment_item(u'Юстированная оптика')
    _assert(r[u'category'] == u'optics', 'optics name')
    print('OK: eq_optics_name')


def test_eq_exhaust_name():
    # powder-gas system = deluxe ventilation (not camouflage exhaust)
    r = eq.classify_equipment_item(u'Система отвода пороховых газов')
    _assert(r[u'category'] == u'ventilation', 'powder')
    r2 = eq.classify_equipment_item(u'Малошумная система выхлопа')
    _assert(r2[u'category'] == u'exhaust', 'exhaust')
    print('OK: eq_exhaust_name')


def test_eq_commander():
    r = eq.classify_equipment_item({
        u'id': u'commandersView',
        u'name': u'Командирский обзорный прибор',
    })
    _assert(r[u'category'] == u'commander_vision', 'cv')
    r2 = eq.classify_equipment_item(u'Командирский обзорный прибор')
    _assert(r2[u'category'] == u'commander_vision', 'cv name')
    print('OK: eq_commander')


def test_eq_unknown_keeps_name():
    raw = u'Секретный модуль X'
    r = eq.classify_equipment_item(raw)
    _assert(r[u'category'] == u'unknown', 'unk')
    _assert(r[u'name'] == raw, 'name')
    _assert(r[u'confidence'] == u'unknown', 'conf')
    print('OK: eq_unknown')


def test_no_rammer_recommendation():
    report = sn.build_probe_report({
        u'has_vehicle': True, u'compactDescr': 1, u'vehicle_class': u'HT',
        u'gun_present': True, u'gun_avg_damage': 460, u'gun_damage_status': u'ok',
        u'gun_reload_time': 30.0, u'gun_clip_size': 2, u'gun_is_clip': True,
        u'gun_reload_kind': u'magazine_reload', u'gun_loading_system': u'magazine',
        u'gun_aiming_time': 2.0, u'gun_dispersion': 0.4,
        u'gun_dispersion_status': u'ok', u'gun_intra_clip_status': u'ok',
        u'gun_intra_clip_reload': 3.0, u'gun_source': u'descriptor',
    })
    a = adv.analyze(report)
    blob = u'%s' % a
    _assert(u'досылател' not in blob.lower(), 'no ru rammer')
    _assert(u'поставить досылатель' not in blob.lower(), 'no advice')
    for p in a[u'priorities']:
        _assert(u'rammer' not in _as(p.get(u'reason')), 'no rammer reason')
    print('OK: no_rammer_advice')


def _as(v):
    try:
        return unicode(v).lower()
    except NameError:
        return str(v).lower()


def test_reload_reasons_differ():
    g1 = {
        u'avg_damage': 320, u'reload_time': 20.0, u'aiming_time': 2.0,
        u'dispersion': 0.35, u'dispersion_status': u'ok', u'clip_size': 1,
        u'is_clip': False, u'loading_system': u'single_shot',
        u'reload_kind': u'single_shot', u'intra_clip_status': u'not_applicable',
    }
    g2 = {
        u'avg_damage': 460, u'reload_time': 25.0, u'aiming_time': 2.0,
        u'dispersion': 0.35, u'dispersion_status': u'ok', u'clip_size': 2,
        u'is_clip': True, u'loading_system': u'magazine',
        u'reload_kind': u'magazine_reload', u'intra_clip_status': u'ok',
        u'intra_clip_reload': 3.0,
    }
    a1 = adv.analyze({u'has_vehicle': True, u'vehicle_class': u'MT', u'gun': g1})
    a2 = adv.analyze({u'has_vehicle': True, u'vehicle_class': u'HT', u'gun': g2})
    r1 = [p for p in a1[u'priorities'] if p[u'id'] == u'reload_management'][0][u'reason']
    r2 = [p for p in a2[u'priorities'] if p[u'id'] == u'reload_management'][0][u'reason']
    _assert(u'reload_kind=single_shot' in r1, 'ss reason %s' % r1)
    _assert(u'reload_kind=magazine_reload' in r2, 'mr reason %s' % r2)
    _assert(r1 != r2, 'differ')
    print('OK: reload_reasons_differ')


def test_no_forbidden_in_equipment_module():
    path = eq.__file__.replace('.pyc', '.py')
    src = open(path, 'rb').read().lower()
    _assert(b'import bigworld' not in src, 'bw')
    _assert(b'openwg' not in src and b'gameface' not in src, 'deps')
    _assert(b'urllib' not in src and b'requests' not in src, 'net')
    print('OK: equipment_no_forbidden')


def main():
    test_single_shot_gun()
    test_magazine_2()
    test_magazine_5_8()
    test_intra_missing()
    test_dispersion_missing()
    test_dispersion_bad_shape()
    test_dispersion_angle_ok()
    test_not_autoreloader_from_clip_only()
    test_reload_kind_distinction()
    test_clip_is_clip_compat()
    test_eq_by_internal_id()
    test_eq_fallback_localized()
    test_eq_id_over_name()
    test_eq_trophy()
    test_eq_bond_deluxe()
    test_eq_optics_name()
    test_eq_exhaust_name()
    test_eq_commander()
    test_eq_unknown_keeps_name()
    test_no_rammer_recommendation()
    test_reload_reasons_differ()
    test_no_forbidden_in_equipment_module()
    print('=== stage 0C tests passed ===')
    return 0


if __name__ == '__main__':
    sys.exit(main())
