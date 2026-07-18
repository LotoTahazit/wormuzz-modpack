# -*- coding: utf-8 -*-
"""Stage 0C.1 — dispersion units + aiming/optics split."""
from __future__ import print_function
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import snapshot as sn
from core import equipment as eq


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _approx(a, b, eps=0.005):
    return abs(float(a) - float(b)) < eps


class _Gun(object):
    def __init__(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)


def test_formula_id():
    _assert(sn.DISPERSION_FORMULA_ANGLE_X100 == u'shotDispersionAngle_x100', 'id')
    _assert(_approx(sn.normalize_dispersion_angle_rad(0.0038), 0.38), 'fn')
    print('OK: formula')


def test_0038():
    d = sn.read_gun_dispersion(_Gun(shotDispersionAngle=0.00379998))
    _assert(_approx(d[u'at_100m'], 0.38), '0.38 got %s' % d[u'at_100m'])
    print('OK: 0.0038')


def test_0042():
    d = sn.read_gun_dispersion(_Gun(shotDispersionAngle=0.00419997))
    _assert(_approx(d[u'at_100m'], 0.42), '0.42')
    print('OK: 0.0042')


def test_zero_angle():
    d = sn.read_gun_dispersion(_Gun(shotDispersionAngle=0.0))
    _assert(d[u'status'] == u'ok' and d[u'at_100m'] == 0.0, 'zero')
    _assert(d[u'angle'] == 0.0, 'raw0')
    print('OK: zero')


def test_none_angle():
    d = sn.read_gun_dispersion(_Gun())
    _assert(d[u'status'] == u'missing' and d[u'at_100m'] is None, 'none')
    print('OK: none')


def test_bad_type():
    d = sn.read_gun_dispersion(_Gun(shotDispersionAngle=object()))
    _assert(d[u'status'] == u'unsupported' and d[u'at_100m'] is None, 'bad')
    print('OK: bad_type')


def test_keeps_raw_angle():
    d = sn.read_gun_dispersion(_Gun(shotDispersionAngle=0.00339998))
    _assert(_approx(d[u'angle'], 0.00339998, 1e-8), 'raw')
    _assert(_approx(d[u'at_100m'], 0.34), '0.34')
    _assert(d[u'value'] == d[u'at_100m'], 'compat')
    print('OK: raw_kept')


def test_unit_explicit():
    d = sn.read_gun_dispersion(_Gun(shotDispersionAngle=0.00399998))
    _assert(d[u'unit'] == u'm_per_100m', 'unit')
    _assert(_approx(d[u'at_100m'], 0.40), '0.40')
    print('OK: unit')


def test_improved_sights_id():
    r = eq.classify_equipment_item({
        u'id': u'improvedSights_tier1',
        u'name': u'Улучшенный прицел (Класс 1)',
    })
    _assert(r[u'category'] == u'improved_aiming', 'cat')
    _assert(r[u'match_source'] == u'internal_id', 'src')
    print('OK: improved_sights_id')


def test_improved_sights_name():
    r = eq.classify_equipment_item(u'Улучшенный прицел')
    _assert(r[u'category'] == u'improved_aiming', 'fb')
    _assert(r[u'confidence'] == u'fallback', 'conf')
    print('OK: improved_sights_name')


def test_coated_optics_tier():
    r = eq.classify_equipment_item({
        u'id': u'coatedOptics_tier1',
        u'name': u'Просветлённая оптика (Класс 1)',
    })
    _assert(r[u'category'] == u'optics', 'optics')
    print('OK: coated_tier')


def test_delux_coated():
    r = eq.classify_equipment_item({
        u'id': u'deluxCoatedOptics',
        u'name': u'Юстированная оптика',
    })
    _assert(r[u'category'] == u'optics', 'delux')
    print('OK: delux_coated')


def test_trophy_coated():
    r = eq.classify_equipment_item({
        u'id': u'trophyUpgradedCoatedOptics',
        u'name': u'Трофейная оптика',
    })
    _assert(r[u'category'] == u'optics', 'trophy')
    print('OK: trophy_coated')


def test_aiming_drives_separate():
    r = eq.classify_equipment_item({u'id': u'enhancedAimDrives_tier1', u'name': u'x'})
    _assert(r[u'category'] == u'aiming_drives', 'drives')
    _assert(r[u'category'] != u'improved_aiming', 'not aim')
    print('OK: aiming_drives')


def test_stabilizer_separate():
    r = eq.classify_equipment_item({u'id': u'aimingStabilizer_tier1', u'name': u'x'})
    _assert(r[u'category'] == u'stabilizer', 'stab')
    _assert(r[u'category'] != u'improved_aiming', 'not aim')
    print('OK: stabilizer')


def test_id_over_misleading_name():
    r = eq.classify_equipment_item({
        u'id': u'improvedSights_tier1',
        u'name': u'Просветлённая оптика',
    })
    _assert(r[u'category'] == u'improved_aiming', 'id wins')
    _assert(r[u'match_source'] == u'internal_id', 'src')
    print('OK: id_over_name')


def test_scope_legacy_constants():
    _assert(eq.SCOPE_LEGACY_CATEGORY == u'scope', 'legacy')
    _assert(eq.SCOPE_MIGRATED_TO == u'improved_aiming', 'migrated')
    print('OK: scope_migration_meta')


def test_log_dispersion_fields():
    raw = {
        u'has_vehicle': True, u'compactDescr': 1, u'vehicle_class': u'MT',
        u'gun_present': True, u'gun_dispersion_angle': 0.00379998,
        u'gun_dispersion': 0.379998, u'gun_dispersion_at_100m': 0.379998,
        u'gun_dispersion_unit': u'm_per_100m', u'gun_dispersion_status': u'ok',
        u'gun_dispersion_source': u'shotDispersionAngle',
        u'gun_dispersion_formula': u'shotDispersionAngle_x100',
        u'gun_source': u'descriptor', u'gun_avg_damage': 300,
        u'gun_damage_status': u'ok', u'gun_clip_size': 1, u'gun_is_clip': False,
        u'gun_reload_kind': u'single_shot', u'gun_loading_system': u'single_shot',
        u'gun_intra_clip_status': u'not_applicable',
    }
    text = u'\n'.join(sn.format_log_lines(sn.build_probe_report(raw)))
    _assert(u'dispersion_angle=0.00379998' in text, 'angle log')
    _assert(u'dispersion=0.38' in text, 'norm log')
    _assert(u'dispersion_unit=m_per_100m' in text, 'unit log')
    _assert(u'dispersion_formula=shotDispersionAngle_x100' in text, 'formula log')
    print('OK: log_fields')


def main():
    test_formula_id()
    test_0038()
    test_0042()
    test_zero_angle()
    test_none_angle()
    test_bad_type()
    test_keeps_raw_angle()
    test_unit_explicit()
    test_improved_sights_id()
    test_improved_sights_name()
    test_coated_optics_tier()
    test_delux_coated()
    test_trophy_coated()
    test_aiming_drives_separate()
    test_stabilizer_separate()
    test_id_over_misleading_name()
    test_scope_legacy_constants()
    test_log_dispersion_fields()
    print('=== stage 0C.1 tests passed ===')
    return 0


if __name__ == '__main__':
    sys.exit(main())
