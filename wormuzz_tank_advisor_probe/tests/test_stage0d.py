# -*- coding: utf-8 -*-
"""Stage 0D unit tests."""
from __future__ import print_function
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import stage0d as s0d
from core import snapshot as sn
from core import advisor as adv


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def test_safe_missing_effective():
    ps = s0d.build_parameter_sources({
        u'reload': {u'base': 10.0, u'effective': None, u'status': u'MIXED', u'source': u'gun.reloadTime'},
    }, effective_ok=False)
    f = ps[u'gun'][u'fields'][u'reload']
    _assert(f[u'comparison_status'] == u'base_only', 'base_only')
    _assert(ps[u'gun'][u'effective_available'] is False, 'eff')
    print('OK: missing_effective')


def test_configuration_value_status():
    ps = s0d.build_parameter_sources({}, gun_status=s0d.PARAM_GUN_STATUS_CONFIGURATION)
    _assert(ps[u'gun'][u'status'] == u'configuration_value', 'cfg')
    _assert(u'descriptor.gun' in ps[u'gun'][u'evidence'] or u'fitted' in ps[u'gun'][u'evidence'], 'ev')
    print('OK: configuration_value')


def test_base_and_effective():
    ps = s0d.build_parameter_sources({
        u'reload': {
            u'base': 10.0, u'effective': 9.1, u'status': u'MIXED',
            u'source': u'gun.reloadTime+getReloadTime',
        },
    }, effective_ok=True)
    f = ps[u'gun'][u'fields'][u'reload']
    _assert(f[u'base'] == 10.0 and f[u'effective'] == 9.1, 'vals')
    _assert(f[u'comparison_status'] == u'confirmed', 'cmp')
    print('OK: base_and_effective')


def test_empty_slot():
    s = s0d.build_slot_record(1, None, u'firepower', False, True)
    _assert(s[u'installed_item_id'] is None, 'empty')
    _assert(s[u'slot_index'] == 1, 'idx')
    print('OK: empty_slot')


def test_filled_slot():
    s = s0d.build_slot_record(0, u'tankRammer_tier1', u'firepower', False, True)
    _assert(s[u'installed_item_id'] == u'tankRammer_tier1', 'id')
    print('OK: filled_slot')


def test_bonus_category():
    cat, src = s0d.map_slot_bonus_category([u'firepower'])
    _assert(cat == u'firepower' and src == u'slot.categories', 'fp')
    cat2, _ = s0d.map_slot_bonus_category([u'stealth'])
    _assert(cat2 == u'scouting', 'scout')
    print('OK: bonus_category')


def test_unknown_bonus():
    cat, reason = s0d.map_slot_bonus_category([u'weirdTag'])
    _assert(cat == u'unknown', 'unk')
    print('OK: unknown_bonus')


def test_locked_slot():
    s = s0d.build_slot_record(2, None, u'unknown', True, False, u'locked')
    _assert(s[u'locked'] is True, 'locked')
    print('OK: locked_slot')


def test_compatible():
    r = s0d.build_compatibility_record(
        u'tankRammer_tier1', u'rammer', True, u'checkCompatibilityWithVehicle',
        u'ok', [0, 1, 2],
    )
    _assert(r[u'compatible'] is True, 'ok')
    _assert(r[u'allowed_slots'] == [0, 1, 2], 'slots')
    print('OK: compatible')


def test_incompatible():
    r = s0d.build_compatibility_record(
        u'tankRammer_tier1', u'rammer', False, u'OptionalDevice.mayInstall',
        u'not for clip gun', [],
        loading_system_restriction=u'confirmed_magazine_blocks_or_client_reject',
    )
    _assert(r[u'compatible'] is False, 'no')
    _assert(u'magazine' in r[u'loading_system_restriction'], 'ls')
    print('OK: incompatible')


def test_unknown_compat():
    r = s0d.build_compatibility_record(None, u'optics', u'unknown', u'cache_lookup', u'missing')
    _assert(r[u'compatible'] == u'unknown', 'unk')
    print('OK: unknown_compat')


def test_rammer_single_shot_reason():
    r = s0d.build_compatibility_record(
        u'tankRammer_tier1', u'rammer', True, u'mayInstall', u'ok', [0],
        loading_system_restriction=u'confirmed_single_shot_allows_or_client_ok',
    )
    _assert(r[u'compatible'] is True, 'ss')
    print('OK: rammer_ss')


def test_rammer_magazine():
    r = s0d.build_compatibility_record(
        u'tankRammer_tier1', u'rammer', False, u'mayInstall', u'clip', [],
        loading_system_restriction=u'confirmed_magazine_blocks_or_client_reject',
    )
    _assert(r[u'compatible'] is False, 'mag')
    print('OK: rammer_mag')


def test_rammer_autoreloader():
    r = s0d.build_compatibility_record(
        u'tankRammer_tier1', u'rammer', False, u'mayInstall', u'autoreload', [],
        loading_system_restriction=u'confirmed_autoreloader_blocks_or_client_reject',
    )
    _assert(r[u'compatible'] is False, 'ar')
    print('OK: rammer_ar')


def test_optics_lt():
    r = s0d.build_compatibility_record(
        u'coatedOptics_tier1', u'optics', True, u'mayInstall', u'ok', [0, 1, 2],
    )
    _assert(r[u'category'] == u'optics' and r[u'compatible'] is True, 'lt')
    print('OK: optics_lt')


def test_inventory_missing_not_incompatible():
    r = s0d.build_compatibility_record(
        u'tankRammer_tier1', u'rammer', u'unknown',
        u'gui_item_missing_not_inventory', u'descriptor_ok_gui_none', [],
    )
    _assert(r[u'compatible'] == u'unknown', 'not false')
    _assert(u'inventory' in r[u'compatibility_source'] or u'inventory' in r[u'reason'], 'src')
    print('OK: inventory_not_incompatible')


def test_multi_level_reason():
    r = s0d.build_compatibility_record(
        u'improvedVentilation_tier2', u'ventilation', True, u'cache',
        u'ok|matches=3|picked=improvedVentilation_tier2', [0],
    )
    _assert(u'matches=3' in r[u'reason'], 'multi')
    print('OK: multi_level')


def test_snapshot_survives_missing_stage0d():
    raw = {
        u'has_vehicle': True, u'compactDescr': 1, u'vehicle_class': u'HT',
        u'gun_present': True, u'gun_avg_damage': 400, u'gun_damage_status': u'ok',
        u'gun_reload_time': 10.0, u'gun_source': u'descriptor',
        u'gun_clip_size': 1, u'gun_is_clip': False,
    }
    r = sn.build_probe_report(raw)
    _assert(r[u'fields'][u'gun'][u'status'] == u'ok', 'gun')
    _assert(r.get(u'parameter_sources') is None, 'no ps')
    text = u'\n'.join(sn.format_log_lines(r))
    _assert(u'avg_dmg=400' in text or u'avg_dmg=400' in text.replace(u' ', u''), 'log')
    print('OK: snapshot_without_stage0d')


def test_catalog_limited():
    _assert(u'rammer' in s0d.CANDIDATE_CATEGORIES, 'rammer')
    _assert(len(s0d.CANDIDATE_CATEGORIES) == 12, '12')
    for banned in (u'bounty', u'trophy', u'deluxe', u'directive'):
        _assert(banned not in s0d.CANDIDATE_CATEGORIES, banned)
    print('OK: catalog_limited')


def test_no_prices_in_log():
    lines = s0d.format_stage0d_log_lines(
        s0d.build_parameter_sources({
            u'reload': {u'base': 8.0, u'effective': 7.5, u'status': u'MIXED'},
        }, effective_ok=True),
        [s0d.build_slot_record(0, u'x', u'firepower')],
        [s0d.build_compatibility_record(u'tankRammer_tier1', u'rammer', True, u'api', u'ok', [0])],
    )
    blob = u'\n'.join(lines)
    _assert(not s0d.log_has_forbidden_account_data(blob), 'pii')
    _assert(u'gold' not in blob.lower() and u'credits' not in blob.lower(), 'currency')
    print('OK: no_prices')


def test_no_mutators():
    for name in (
        u'installOptionalDevice', u'buy', u'purchase', u'sell',
        u'removeOptionalDevice', u'setInstalled',
    ):
        _assert(s0d.is_forbidden_mutator_name(name) is True, name)
    _assert(s0d.is_forbidden_mutator_name(u'checkCompatibilityWithVehicle') is False, 'ok api')
    # Stage 0D.1: mayInstall* is a check API name but we forbid calling mayInstallOptionalDevice
    # (temp-mutates descriptor). Name alone is not a mutator for the static name filter.
    _assert(s0d.is_forbidden_mutator_name(u'mayInstall') is False, 'mayInstall name ok')
    mod = os.path.join(
        ROOT, 'src', 'res', 'scripts', 'client', 'gui', 'mods',
        'mod_wormuzz_tank_advisor_probe.py',
    )
    src = open(mod, 'rb').read().lower()
    _assert(b'.installoptionaldevice(' not in src, 'no install call')
    _assert(b'installcomponent(' not in src, 'no installComponent')
    _assert(b'.buy(' not in src and b'purchase(' not in src, 'no buy')
    _assert(b'mayinstalloptionaldevice(' not in src, 'no mayInstallOptionalDevice call')
    print('OK: no_mutators')


def test_structure_017_preserved():
    raw = {
        u'has_vehicle': True, u'compactDescr': 7, u'vehicle_class': u'MT',
        u'gun_present': True, u'gun_avg_damage': 320, u'gun_damage_status': u'ok',
        u'gun_reload_time': 8.0, u'gun_aiming_time': 2.0,
        u'gun_dispersion': 0.38, u'gun_dispersion_at_100m': 0.38,
        u'gun_dispersion_angle': 0.0038, u'gun_dispersion_unit': u'm_per_100m',
        u'gun_dispersion_status': u'ok', u'gun_dispersion_source': u'shotDispersionAngle',
        u'gun_dispersion_formula': u'shotDispersionAngle_x100',
        u'gun_clip_size': 1, u'gun_is_clip': False, u'gun_source': u'descriptor',
        u'gun_reload_kind': u'single_shot', u'gun_loading_system': u'single_shot',
        u'gun_intra_clip_status': u'not_applicable',
        u'equipment_present': True,
        u'equipment_items': [{u'id': u'coatedOptics_tier1', u'name': u'Просветлённая оптика'}],
        u'parameter_sources': s0d.build_parameter_sources({
            u'reload': {u'base': 8.0, u'effective': 7.5, u'status': u'MIXED'},
        }, effective_ok=True),
        u'equipment_slots': [s0d.build_slot_record(0, u'coatedOptics_tier1', u'scouting')],
        u'compatible_equipment': [
            s0d.build_compatibility_record(u'tankRammer_tier1', u'rammer', True, u'api', u'ok', [0, 1]),
        ],
    }
    r = sn.build_probe_report(raw)
    g = r[u'fields'][u'gun'][u'value']
    _assert(g[u'dispersion_unit'] == u'm_per_100m', 'unit')
    _assert(g[u'dispersion_formula'] == u'shotDispersionAngle_x100', 'formula')
    _assert(r[u'parameter_sources'][u'gun'][u'effective_available'] is True, 'ps')
    text = u'\n'.join(sn.format_log_lines(r))
    _assert(u'parameter_source gun=' in text, 'ps log')
    _assert(u'equipment_slots count=' in text, 'slots log')
    _assert(u'compatible_equipment category=' in text, 'compat log')
    a = adv.analyze(r)
    _assert(a[u'role'][u'primary'] == u'medium', 'role')
    _assert(u'досылател' not in (u'%s' % a).lower(), 'no rammer advice')
    print('OK: structure_017')


def test_stage0d_no_forbidden_imports():
    path = s0d.__file__.replace('.pyc', '.py')
    src = open(path, 'rb').read().lower()
    _assert(b'import bigworld' not in src, 'bw')
    _assert(b'openwg' not in src and b'gameface' not in src, 'deps')
    _assert(b'urllib' not in src and b'requests' not in src, 'net')
    print('OK: stage0d_imports')


def main():
    test_safe_missing_effective()
    test_configuration_value_status()
    test_base_and_effective()
    test_empty_slot()
    test_filled_slot()
    test_bonus_category()
    test_unknown_bonus()
    test_locked_slot()
    test_compatible()
    test_incompatible()
    test_unknown_compat()
    test_rammer_single_shot_reason()
    test_rammer_magazine()
    test_rammer_autoreloader()
    test_optics_lt()
    test_inventory_missing_not_incompatible()
    test_multi_level_reason()
    test_snapshot_survives_missing_stage0d()
    test_catalog_limited()
    test_no_prices_in_log()
    test_no_mutators()
    test_structure_017_preserved()
    test_stage0d_no_forbidden_imports()
    print('=== stage 0D tests passed ===')
    return 0


if __name__ == '__main__':
    sys.exit(main())
