# -*- coding: utf-8 -*-
"""Stage 0D.1 — descriptor selection, hardening family, dispersion, slots."""
from __future__ import print_function
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import stage0d as s0d
from core import equipment as eq
from core import advisor as adv
from core import snapshot as sn


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def test_tier_first_incompatible_second_compatible():
    rows = [
        {u'id': u'improvedVentilation_tier1', u'compatible': False, u'reason': u'not for this vehicle type'},
        {u'id': u'improvedVentilation_tier2', u'compatible': True, u'reason': u'ok'},
        {u'id': u'improvedVentilation_tier3', u'compatible': False, u'reason': u'level'},
    ]
    sel = s0d.select_category_compatibility(rows)
    _assert(sel[u'compatible'] is True, 'any ok')
    _assert(sel[u'selected_id'] == u'improvedVentilation_tier2', 'pick tier2')
    _assert(sel[u'candidates_count'] == 3 and sel[u'checked_count'] == 3, 'counts')
    _assert(u'improvedVentilation_tier2' in sel[u'compatible_ids'], 'ids')
    _assert(len(sel[u'rejected_ids']) == 2, 'rej')
    _assert(sel[u'selection_reason'] == u'vehicle_compatibility', 'reason')
    print('OK: tier_select_after_check')


def test_category_true_if_any():
    sel = s0d.select_category_compatibility([
        {u'id': u'a_tier1', u'compatible': False, u'reason': u'x'},
        {u'id': u'a_tier2', u'compatible': True, u'reason': u'ok'},
    ])
    _assert(sel[u'compatible'] is True, 'true')
    print('OK: any_compatible')


def test_category_false_if_all():
    sel = s0d.select_category_compatibility([
        {u'id': u'a_tier1', u'compatible': False, u'reason': u'x'},
        {u'id': u'a_tier2', u'compatible': False, u'reason': u'y'},
    ])
    _assert(sel[u'compatible'] is False, 'false')
    _assert(sel[u'selection_reason'] == u'all_rejected', 'rej')
    print('OK: all_incompatible')


def test_unknown_when_unverifiable():
    sel = s0d.select_category_compatibility([
        {u'id': u'a_tier1', u'compatible': u'unknown', u'reason': u'api'},
    ])
    _assert(sel[u'compatible'] == u'unknown', 'unk')
    sel2 = s0d.select_category_compatibility([])
    _assert(sel2[u'compatible'] == u'unknown', 'empty')
    _assert(sel2[u'reason'] == u'no_standard_descriptor_found', 'nofound')
    print('OK: unknown')


def test_select_tier2_when_tier1_bad():
    sel = s0d.select_category_compatibility([
        {u'id': u'improvedVentilation_tier1', u'compatible': False, u'reason': u'not for this vehicle type'},
        {u'id': u'improvedVentilation_tier2', u'compatible': True, u'reason': u'ok'},
    ])
    _assert(sel[u'selected_id'] == u'improvedVentilation_tier2', 't2')
    print('OK: prefer_compatible_tier2')


def test_extra_health_reserve_tier1():
    _assert(s0d.is_standard_family_id(u'extraHealthReserve_tier1', u'extraHealthReserve'), 't1')
    r = eq.classify_equipment_item({u'id': u'extraHealthReserve_tier1', u'name': u'Закалка'})
    _assert(r[u'category'] == u'hardening', 'cat')
    _assert(u'extraHealthReserve' in s0d.CANDIDATE_ID_STEMS[u'hardening'], 'stem')
    print('OK: hardening_tier1')


def test_extra_health_reserve_tier2():
    r = eq.classify_equipment_item({u'id': u'extraHealthReserve_tier2', u'name': u'Закалка'})
    _assert(r[u'category'] == u'hardening', 'cat')
    _assert(s0d.is_standard_family_id(u'extraHealthReserve_tier2', u'extraHealthReserve'), 'fam')
    print('OK: hardening_tier2')


def test_exclude_trophy_hardening():
    _assert(s0d.is_special_equipment_id(u'trophyExtraHealthReserve') is True, 'trophy')
    _assert(s0d.is_standard_family_id(u'trophyExtraHealthReserve', u'extraHealthReserve') is False, 'not std')
    print('OK: exclude_trophy')


def test_exclude_bond_deluxe():
    _assert(s0d.is_special_equipment_id(u'improvedVentilation_delux') is True, 'delux')
    _assert(s0d.is_special_equipment_id(u'bountyRammer') is True, 'bond')
    _assert(s0d.is_standard_family_id(u'improvedVentilation_delux', u'improvedVentilation') is False, 'no')
    print('OK: exclude_bond_deluxe')


def test_exclude_experimental():
    _assert(s0d.is_special_equipment_id(u'experimentalOptics') is True, 'exp')
    print('OK: exclude_experimental')


def test_installed_consistency_ok():
    rows = [
        {u'id': u'improvedVentilation_tier1', u'compatible': False, u'reason': u'x'},
        {u'id': u'improvedVentilation_tier2', u'compatible': True, u'reason': u'ok'},
    ]
    sel = s0d.select_category_compatibility(rows, installed_id=u'improvedVentilation_tier2')
    _assert(sel[u'installed_consistency'] == u'confirmed', 'ok')
    print('OK: installed_consistency')


def test_installed_api_conflict_inconsistent():
    rows = [
        {u'id': u'improvedVentilation_tier1', u'compatible': False, u'reason': u'x'},
        {u'id': u'improvedVentilation_tier2', u'compatible': False, u'reason': u'y'},
    ]
    sel = s0d.select_category_compatibility(rows, installed_id=u'improvedVentilation_tier2')
    _assert(sel[u'compatible'] is False, 'api false stays')
    _assert(sel[u'status'] == u'inconsistent', 'inconsistent')
    _assert(sel[u'installed_consistency'] == u'inconsistent', 'ic')
    print('OK: installed_conflict')


def test_rammer_ss_true():
    m = s0d.rammer_consistency(True, u'single_shot')
    _assert(m[u'consistency'] == u'confirmed', 'c')
    r = s0d.build_compatibility_record(
        u'tankRammer_tier1', u'rammer', True, u'api', u'ok',
        allowed_slots=[], allowed_slots_status=u'vehicle_only',
        rammer_meta=m,
    )
    _assert(r[u'compatible'] is True and r[u'consistency'] == u'confirmed', 'ss')
    print('OK: rammer_ss')


def test_rammer_magazine_false():
    m = s0d.rammer_consistency(False, u'magazine')
    _assert(m[u'consistency'] == u'confirmed', 'c')
    _assert(m[u'loading_system_expectation'] == u'incompatible', 'e')
    print('OK: rammer_mag')


def test_rammer_autoreloader_false():
    m = s0d.rammer_consistency(False, u'autoreloader')
    _assert(m[u'consistency'] == u'confirmed', 'c')
    print('OK: rammer_ar')


def test_rammer_api_conflict():
    m = s0d.rammer_consistency(True, u'magazine')
    _assert(m[u'consistency'] == u'conflict', 'conflict')
    print('OK: rammer_conflict')


def test_effective_dispersion_signature():
    # dualAccuracy: first=afterShot, second=standard (WG 2.3.1 tuple order)
    angle = s0d.pick_dispersion_angle_from_client_values(
        [0.01, 0.0038], gun_tags=(u'dualAccuracy',),
    )
    _assert(abs(angle - 0.0038) < 1e-9, 'std')
    eff = s0d.normalize_effective_dispersion_angle(angle)
    _assert(abs(eff - 0.38) < 1e-6, 'x100')
    f = s0d.build_param_field(
        u'dispersion', base=0.38, effective=eff, status=u'MIXED',
        base_unit=u'm_per_100m', effective_unit=u'm_per_100m',
        effective_source=s0d.DISPERSION_EFFECTIVE_FORMULA,
        effective_reason=u'ok', comparison=u'confirmed',
    )
    _assert(f[u'effective'] == eff and f[u'comparison'] == u'confirmed', 'field')
    print('OK: dispersion_signature')


def test_effective_dispersion_units():
    eff = s0d.normalize_effective_dispersion_angle(0.0038)
    _assert(abs(eff - 0.38) < 1e-6, 'm100')
    # must not *100 again
    _assert(eff < 10.0, 'not_double')
    print('OK: dispersion_units')


def test_effective_dispersion_none_reason():
    f = s0d.build_param_field(
        u'dispersion', base=0.38, effective=None, status=u'MIXED',
        base_unit=u'm_per_100m', effective_unit=None,
        effective_reason=u'exception:TypeError', comparison=u'base_only',
    )
    _assert(f[u'effective'] is None, 'none')
    _assert(f[u'effective_reason'], 'reason')
    _assert(f[u'comparison'] == u'base_only', 'cmp')
    print('OK: dispersion_none_reason')


def test_no_base_as_effective():
    f = s0d.build_param_field(u'dispersion', base=0.38, effective=None, status=u'MIXED')
    _assert(f[u'effective'] is None, 'not_base')
    _assert(f[u'comparison'] == u'base_only', 'cmp')
    print('OK: no_base_substitute')


def test_slots_confirmed():
    sl = s0d.resolve_allowed_slots(True, [0, 1, 2], slot_probe=u'confirmed')
    # when indexes provided with non-vehicle_only — use confirmed path via slot_probe hack
    # resolve_allowed_slots: if slot_probe == vehicle_only → vehicle_only
    sl = s0d.resolve_allowed_slots(True, [0, 1], slot_probe=u'ok')
    _assert(sl[u'allowed_slots_status'] == u'confirmed', 'conf')
    r = s0d.build_compatibility_record(
        u'x', u'ventilation', True, u'api', u'ok',
        allowed_slots=[0, 1], allowed_slots_status=u'confirmed',
    )
    _assert(r[u'allowed_slots'] == [0, 1] and r[u'allowed_slots_status'] == u'confirmed', 'rec')
    print('OK: slots_confirmed')


def test_slots_vehicle_only():
    sl = s0d.resolve_allowed_slots(True, slot_probe=u'vehicle_only')
    _assert(sl[u'allowed_slots'] == [] and sl[u'allowed_slots_status'] == u'vehicle_only', 'vo')
    r = s0d.build_compatibility_record(
        u'improvedVentilation_tier2', u'ventilation', True, u'api', u'ok',
        allowed_slots=[], allowed_slots_status=u'vehicle_only',
        allowed_slots_reason=u'read_only_no_slot_mutation',
    )
    _assert(r[u'compatible'] is True, 'compat')
    _assert(r[u'allowed_slots_status'] == u'vehicle_only', 'status')
    print('OK: slots_vehicle_only')


def test_slots_none_available():
    sl = s0d.resolve_allowed_slots(True, [], slot_probe=u'ok')
    _assert(sl[u'allowed_slots_status'] == u'none_available', 'none')
    print('OK: slots_none')


def test_empty_slots_always_status():
    r = s0d.build_compatibility_record(u'x', u'optics', True, u'api', u'ok', [])
    _assert(r[u'allowed_slots_status'], 'must have status')
    _assert(r[u'allowed_slots_status'] == u'vehicle_only', 'default vo')
    print('OK: empty_slots_status')


def test_occupied_slot_not_false_compat():
    # vehicle True + empty slots (occupied) must stay compatible
    r = s0d.build_compatibility_record(
        u'tankRammer_tier1', u'rammer', True, u'api', u'ok',
        allowed_slots=[], allowed_slots_status=u'vehicle_only',
    )
    _assert(r[u'compatible'] is True, 'still true')
    print('OK: occupied_not_incompatible')


def test_slot_api_exception_safe():
    sl = s0d.resolve_allowed_slots(True, slot_probe=u'error', reason=u'slot_boom')
    _assert(sl[u'allowed_slots_status'] == u'error', 'err')
    r = s0d.build_compatibility_record(
        u'x', u'optics', True, u'api', u'ok',
        allowed_slots=[], allowed_slots_status=u'error',
        allowed_slots_reason=u'slot_boom',
    )
    _assert(r[u'compatible'] is True, 'compat intact')
    print('OK: slot_exception_safe')


def test_no_descriptor_mutation_in_mod():
    mod = os.path.join(
        ROOT, 'src', 'res', 'scripts', 'client', 'gui', 'mods',
        'mod_wormuzz_tank_advisor_probe.py',
    )
    src = open(mod, 'rb').read().lower()
    _assert(b'mayinstalloptionaldevice(' not in src, 'no mayInstallOptionalDevice')
    _assert(b'.mayinstall(' not in src, 'no mayInstall')
    _assert(b'.installoptionaldevice(' not in src, 'no install')
    _assert(b'checkcompatibilitywithvehicle' in src, 'uses check')
    print('OK: no_mutation')


def test_advisor_no_equipment_advice():
    raw = {
        u'has_vehicle': True, u'compactDescr': 9, u'vehicle_class': u'MT',
        u'gun_present': True, u'gun_avg_damage': 320, u'gun_damage_status': u'ok',
        u'gun_reload_time': 8.0, u'gun_aiming_time': 2.0,
        u'gun_dispersion': 0.38, u'gun_dispersion_at_100m': 0.38,
        u'gun_dispersion_angle': 0.0038, u'gun_dispersion_unit': u'm_per_100m',
        u'gun_dispersion_status': u'ok', u'gun_source': u'descriptor',
        u'gun_clip_size': 1, u'gun_is_clip': False, u'gun_loading_system': u'single_shot',
        u'compatible_equipment': [
            s0d.build_compatibility_record(
                u'tankRammer_tier2', u'rammer', True, u'api', u'ok',
                allowed_slots=[], allowed_slots_status=u'vehicle_only',
                selected_id=u'tankRammer_tier2', selection_reason=u'vehicle_compatibility',
            ),
        ],
    }
    r = sn.build_probe_report(raw)
    a = adv.analyze(r)
    blob = u'%s' % a
    for bad in (u'поставь', u'установи', u'досылател', u'вентиляц', u'закалк'):
        _assert(bad not in blob.lower(), bad)
    print('OK: advisor_no_advice')


def test_family_stems_complete():
    expect = {
        u'ventilation': u'improvedVentilation',
        u'hardening': u'extraHealthReserve',
        u'rammer': u'tankRammer',
        u'stabilizer': u'aimingStabilizer',
        u'aiming_drives': u'enhancedAimDrives',
        u'improved_aiming': u'improvedSights',
        u'turbo': u'turbocharger',
        u'optics': u'coatedOptics',
        u'exhaust': u'additionalInvisibilityDevice',
        u'commander_vision': u'commandersView',
        u'rotation_mechanism': u'improvedRotationMechanism',
        u'improved_configuration': u'improvedConfiguration',
    }
    for cat, stem in expect.items():
        _assert(stem in s0d.CANDIDATE_ID_STEMS[cat], cat)
    print('OK: family_stems')


def test_py27_syntax_stage0d():
    path = s0d.__file__.replace('.pyc', '.py')
    src = open(path, 'rb').read()
    _assert(b'f"' not in src and b"f'" not in src, 'no f-string')
    _assert(b'asyncio' not in src, 'no asyncio')
    print('OK: py27_stage0d')


def main():
    test_tier_first_incompatible_second_compatible()
    test_category_true_if_any()
    test_category_false_if_all()
    test_unknown_when_unverifiable()
    test_select_tier2_when_tier1_bad()
    test_extra_health_reserve_tier1()
    test_extra_health_reserve_tier2()
    test_exclude_trophy_hardening()
    test_exclude_bond_deluxe()
    test_exclude_experimental()
    test_installed_consistency_ok()
    test_installed_api_conflict_inconsistent()
    test_rammer_ss_true()
    test_rammer_magazine_false()
    test_rammer_autoreloader_false()
    test_rammer_api_conflict()
    test_effective_dispersion_signature()
    test_effective_dispersion_units()
    test_effective_dispersion_none_reason()
    test_no_base_as_effective()
    test_slots_confirmed()
    test_slots_vehicle_only()
    test_slots_none_available()
    test_empty_slots_always_status()
    test_occupied_slot_not_false_compat()
    test_slot_api_exception_safe()
    test_no_descriptor_mutation_in_mod()
    test_advisor_no_equipment_advice()
    test_family_stems_complete()
    test_py27_syntax_stage0d()
    print('=== stage 0D.1 tests passed ===')
    return 0


if __name__ == '__main__':
    sys.exit(main())
