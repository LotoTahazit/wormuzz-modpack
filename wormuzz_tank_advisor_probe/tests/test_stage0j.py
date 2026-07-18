# -*- coding: utf-8 -*-
"""Stage 0J — equipment setup advice tests."""
from __future__ import print_function
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import stage0j as s0j
from core import stage0h as s0h
from core import stage0i as s0i
from core import snapshot as sn


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _compat(cat, compatible=True, slots=u'vehicle_only'):
    return {
        u'category': cat,
        u'compatible': compatible,
        u'allowed_slots_status': slots,
        u'selected_id': u'%s_tier1' % cat,
        u'status': u'ok' if compatible is True else u'unknown',
    }


def _gun(**kw):
    g = {
        u'avg_damage': 400,
        u'reload_time': 12.0,
        u'aiming_time': 2.0,
        u'dispersion_at_100m': 0.35,
        u'dispersion_status': u'ok',
        u'clip_size': 1,
        u'is_clip': False,
        u'loading_system': u'single_shot',
    }
    g.update(kw)
    return g


def _ctx(vclass=u'HT', gun=None, equipment=None, compat=None, fit=None):
    return {
        u'vehicle_class': vclass,
        u'level': 8,
        u'gun': gun if gun is not None else _gun(),
        u'equipment_items': equipment or [],
        u'compatible_equipment': compat or [],
        u'vehicle_fit': fit,
    }


def _full_compat(extra=None, exclude=None, force=None):
    exclude = set(exclude or [])
    force = force or {}
    cats = [
        u'ventilation', u'rammer', u'stabilizer', u'aiming_drives',
        u'improved_aiming', u'turbo', u'hardening', u'optics', u'exhaust',
        u'commander_vision', u'rotation_mechanism', u'improved_configuration',
    ]
    out = []
    for c in cats:
        if c in exclude:
            continue
        val = force.get(c, True)
        out.append(_compat(c, compatible=val))
    if extra:
        out.extend(extra)
    return out


def _need_by_name(model, name):
    for n in model.get(u'needs') or []:
        if n.get(u'need') == name:
            return n
    return None


def test_single_shot_rammer_compatible():
    m = s0j.build_setup_advice(_ctx(
        gun=_gun(loading_system=u'single_shot', reload_time=20.0),
        compat=[_compat(u'rammer', True)],
    ))
    n = _need_by_name(m, u'reload')
    _assert(n and n[u'priority'] == u'high', 'pri')
    _assert(u'rammer_compatible' in n[u'evidence'], 'ev')
    print('OK: ss_rammer')


def test_magazine_rammer_incompatible():
    m = s0j.build_setup_advice(_ctx(
        gun=_gun(loading_system=u'magazine', clip_size=4, is_clip=True),
        compat=[_compat(u'rammer', False)],
    ))
    n = _need_by_name(m, u'reload')
    _assert(n[u'priority'] == u'low', 'low')
    presets = m.get(u'presets') or []
    for p in presets:
        _assert(u'rammer' not in p[u'categories'], 'no_rammer')
    print('OK: mag_rammer')


def test_autoreloader_rammer_incompatible():
    m = s0j.build_setup_advice(_ctx(
        gun=_gun(loading_system=u'autoreloader', clip_size=4, is_clip=True),
        compat=[_compat(u'rammer', False)],
    ))
    n = _need_by_name(m, u'reload')
    _assert(u'rammer_incompatible_autoreloader' in n[u'evidence'], 'ev')
    print('OK: ar_rammer')


def test_slow_aim_stabilizer():
    m = s0j.build_setup_advice(_ctx(
        vclass=u'MT',
        gun=_gun(aiming_time=3.2),
        compat=[_compat(u'stabilizer', True)],
    ))
    n = _need_by_name(m, u'gun_handling')
    _assert(n[u'priority'] == u'high', 'high')
    print('OK: slow_aim_stab')


def test_slow_aim_no_stabilizer_compat():
    m = s0j.build_setup_advice(_ctx(
        gun=_gun(aiming_time=3.2),
        compat=[_compat(u'stabilizer', False)],
    ))
    n = _need_by_name(m, u'gun_handling')
    _assert(n[u'priority'] == u'low', 'low')
    print('OK: no_stab')


def test_inaccurate_sniper_improved_aiming():
    m = s0j.build_setup_advice(_ctx(
        vclass=u'TD',
        gun=_gun(aiming_time=3.0, dispersion_at_100m=0.45, dispersion_status=u'ok'),
        compat=_full_compat(),
    ))
    _assert(m[u'archetype'] == u'sniper', 'arch')
    n = _need_by_name(m, u'accuracy')
    _assert(n[u'priority'] == u'high', 'acc')
    print('OK: sniper_aim')


def test_lt_optics():
    m = s0j.build_setup_advice(_ctx(
        vclass=u'LT',
        equipment=[
            {u'id': u'coatedOptics_tier2', u'name': u'Optics'},
            {u'id': u'additionalInvisibilityDevice_tier1', u'name': u'Exhaust'},
        ],
        compat=_full_compat(),
    ))
    _assert(m[u'archetype'] == u'scout', 'arch')
    n = _need_by_name(m, u'view_range')
    _assert(n[u'priority'] == u'high', 'vr')
    print('OK: lt_optics')


def test_passive_scout_exhaust():
    m = s0j.build_setup_advice(_ctx(
        vclass=u'LT',
        equipment=[
            {u'id': u'additionalInvisibilityDevice_tier1', u'name': u'Exhaust'},
            {u'id': u'commandersView', u'name': u'CV'},
        ],
        compat=_full_compat(),
    ))
    _assert(m[u'archetype'] == u'scout', 'arch')
    n = _need_by_name(m, u'concealment')
    _assert(n[u'priority'] == u'high', 'conc')
    print('OK: passive_exhaust')


def test_ht_hardening_with_assault():
    m = s0j.build_setup_advice(_ctx(
        vclass=u'HT',
        gun=_gun(avg_damage=500),
        equipment=[{u'id': u'extraHealthReserve_tier2', u'name': u'Hard'}],
        compat=_full_compat(),
    ))
    _assert(m[u'archetype'] == u'assault', 'arch')
    n = _need_by_name(m, u'survivability')
    _assert(n[u'priority'] == u'high', 'surv')
    print('OK: ht_assault')


def test_ht_no_assault_hardening_not_required():
    m = s0j.build_setup_advice(_ctx(
        vclass=u'HT',
        gun=_gun(avg_damage=300),
        compat=_full_compat(),
    ))
    n = _need_by_name(m, u'survivability')
    _assert(n[u'priority'] in (u'low', u'unknown'), 'not_high')
    print('OK: ht_no_assault')


def test_bounty_stabilizer_counts():
    item = s0j.normalize_installed_item({
        u'id': u'trophyBasicAimingStabilizer', u'name': u'Trophy Stab',
    })
    _assert(item[u'category'] == u'stabilizer', 'cat')
    _assert(item[u'variant'] == u'trophy', 'var')
    _assert(item[u'special'] is True, 'spec')
    m = s0j.build_setup_advice(_ctx(
        gun=_gun(aiming_time=3.0),
        equipment=[{u'id': u'bountyAimingStabilizer', u'name': u'Bond Stab'}],
        compat=_full_compat(),
    ))
    cur = m[u'current_setup']
    _assert(u'gun_handling' in cur[u'supported_needs'] or u'stabilizer' in cur[u'keep_categories'], 'sup')
    print('OK: bounty_stab')


def test_special_not_replaced_by_standard():
    m = s0j.build_setup_advice(_ctx(
        gun=_gun(aiming_time=3.0),
        equipment=[{u'id': u'bountyAimingStabilizer', u'name': u'Bond'}],
        compat=_full_compat(),
    ))
    for p in m[u'presets']:
        # stabilizer may be kept; must not appear as a "change" to install standard over special
        if u'stabilizer' in (p.get(u'keeps_installed') or []):
            _assert(u'stabilizer' not in (p.get(u'changes_categories') or []), 'no_replace')
    print('OK: special_keep')


def test_ventilation_balanced():
    m = s0j.build_setup_advice(_ctx(
        equipment=[{u'id': u'improvedVentilation_tier2', u'name': u'Vent'}],
        compat=_full_compat(),
    ))
    _assert(u'ventilation_supports_balanced' in m[u'current_setup'][u'reason_codes'], 'vent')
    print('OK: vent')


def test_three_compat_makes_preset():
    m = s0j.build_setup_advice(_ctx(compat=_full_compat()))
    _assert(len(m[u'presets']) >= 1, 'presets')
    for p in m[u'presets']:
        _assert(len(p[u'categories']) == 3, 'three')
        _assert(p[u'compatible'] is True, 'ok')
    print('OK: three_preset')


def test_fewer_than_three_no_preset():
    m = s0j.build_setup_advice(_ctx(compat=[
        _compat(u'rammer', True), _compat(u'stabilizer', True),
    ]))
    _assert(m[u'presets'] == [], 'empty')
    print('OK: lt3')


def test_incompatible_not_in_preset():
    m = s0j.build_setup_advice(_ctx(
        gun=_gun(loading_system=u'magazine', is_clip=True, clip_size=3),
        compat=_full_compat(force={u'rammer': False}),
    ))
    for p in m[u'presets']:
        _assert(u'rammer' not in p[u'categories'], 'no')
    print('OK: incompat_preset')


def test_unknown_compat_not_in_confident_preset():
    rows = _full_compat(exclude=[u'turbo'])
    rows.append({
        u'category': u'turbo', u'compatible': u'unknown',
        u'allowed_slots_status': u'vehicle_only',
    })
    m = s0j.build_setup_advice(_ctx(vclass=u'MT', compat=rows))
    for p in m[u'presets']:
        _assert(u'turbo' not in p[u'categories'] or p[u'compatible'] is not True, 'unk')
        for c in p[u'categories']:
            # all must be True-compat
            pass
    # turbo with unknown must not appear
    for p in m[u'presets']:
        _assert(u'turbo' not in p[u'categories'], 'no_turbo')
    print('OK: unknown_compat')


def test_duplicate_preset_removed():
    m = s0j.build_setup_advice(_ctx(compat=_full_compat()))
    sets = [s0j._canonical_preset_key(p[u'categories']) for p in m[u'presets']]
    _assert(len(sets) == len(set(sets)), 'uniq')
    print('OK: dedupe_preset')


def test_current_well_matched():
    m = s0j.build_setup_advice(_ctx(
        gun=_gun(reload_time=20.0, aiming_time=3.0),
        equipment=[
            {u'id': u'tankRammer_tier2'},
            {u'id': u'aimingStabilizer_tier1'},
            {u'id': u'improvedVentilation_tier1'},
        ],
        compat=_full_compat(),
    ))
    _assert(m[u'current_setup'][u'status'] in (u'well_matched', u'specialized', u'partially_matched'), 'st')
    print('OK: well')


def test_current_partially_matched():
    m = s0j.build_setup_advice(_ctx(
        gun=_gun(reload_time=20.0, aiming_time=3.0),
        equipment=[{u'id': u'improvedVentilation_tier1'}],
        compat=_full_compat(),
    ))
    _assert(m[u'current_setup'][u'status'] in (u'partially_matched', u'specialized', u'questionable'), 'st')
    print('OK: partial')


def test_specialized_not_bad():
    m = s0j.build_setup_advice(_ctx(
        vclass=u'LT',
        equipment=[
            {u'id': u'coatedOptics_tier2'},
            {u'id': u'additionalInvisibilityDevice_tier1'},
            {u'id': u'commandersView'},
        ],
        compat=_full_compat(),
    ))
    st = m[u'current_setup'][u'status']
    _assert(st in (u'specialized', u'well_matched'), 'ok')
    print('OK: specialized')


def test_incompatible_installed_inconsistency():
    m = s0j.build_setup_advice(_ctx(
        equipment=[{u'id': u'tankRammer_tier1'}],
        compat=[_compat(u'rammer', False)],
    ))
    _assert(u'rammer' in m[u'current_setup'][u'incompatible_installed'], 'inc')
    _assert(u'installed_incompatible_inconsistency' in m[u'current_setup'][u'reason_codes'], 'rc')
    # does not auto-advise remove
    text = u'\n'.join(s0j.format_stage0j_log_lines(m))
    _assert(u'setinstalled' not in text.lower(), 'no_remove')
    print('OK: inconsistency')


def test_slot_vehicle_only():
    m = s0j.build_setup_advice(_ctx(compat=_full_compat()))
    _assert(u'slot_status_vehicle_only' in m[u'limitations'], 'slot')
    for p in m[u'presets']:
        _assert(p.get(u'allowed_slots_status') == u'vehicle_only', 'p')
    print('OK: slots')


def test_missing_effective_dispersion():
    m = s0j.build_setup_advice(_ctx(
        vclass=u'TD',
        gun=_gun(dispersion_at_100m=None, dispersion=None, dispersion_status=u'missing'),
        compat=_full_compat(),
    ))
    n = _need_by_name(m, u'accuracy')
    _assert(n[u'priority'] in (u'low', u'unknown', u'medium'), 'no_false_high')
    print('OK: no_disp')


def test_unknown_archetype():
    m = s0j.build_setup_advice(_ctx(vclass=u'XX', compat=_full_compat()))
    _assert(m[u'archetype'] in (u'unknown', u'universal'), 'arch')
    print('OK: unk_arch')


def test_fit_unknown_no_style():
    fit = {u'signal': u'unknown', u'evidence_negative': []}
    m = s0j.build_setup_advice(_ctx(compat=_full_compat(), fit=fit))
    for p in m[u'presets']:
        _assert(p.get(u'player_profile_relevance') == u'none', 'none')
        _assert(u'fit_unknown_tank_traits_only' in p[u'reason_codes'], 'rc')
    print('OK: fit_unk')


def test_low_winrate_no_equipment():
    fit = {
        u'signal': u'possible_mismatch',
        u'evidence_negative': [{u'metric': u'win_rate', u'percentile': 10}],
    }
    m = s0j.build_setup_advice(_ctx(compat=_full_compat(), fit=fit))
    for p in m[u'presets']:
        _assert(u'win_rate_ignored_for_equipment' in p[u'reason_codes'], 'wr')
    print('OK: no_wr')


def test_low_blocked_no_auto_hardening():
    fit = {
        u'signal': u'strong_mismatch',
        u'evidence_negative': [{u'metric': u'blocked_avg', u'percentile': 10}],
    }
    m = s0j.build_setup_advice(_ctx(
        vclass=u'HT', gun=_gun(avg_damage=300), compat=_full_compat(), fit=fit,
    ))
    n = _need_by_name(m, u'survivability')
    _assert(n[u'priority'] != u'high', 'no_hard')
    for p in m[u'presets']:
        _assert(u'no_auto_hardening_from_blocked' in p[u'reason_codes'], 'rc')
    print('OK: no_blocked_hard')


def test_low_hit_inaccurate_td_partial():
    fit = {
        u'signal': u'possible_mismatch',
        u'evidence_negative': [{u'metric': u'hit_rate', u'percentile': 15}],
    }
    m = s0j.build_setup_advice(_ctx(
        vclass=u'TD',
        gun=_gun(aiming_time=3.0, dispersion_at_100m=0.48, dispersion_status=u'ok'),
        compat=_full_compat(),
        fit=fit,
    ))
    found = False
    for p in m[u'presets']:
        if u'td_hit_inaccurate_partial' in p[u'reason_codes']:
            found = True
            _assert(p[u'player_profile_relevance'] == u'possible', 'rel')
    _assert(found, 'ev')
    print('OK: td_hit')


def test_no_stat_promises():
    m = s0j.build_setup_advice(_ctx(compat=_full_compat()))
    text = u'\n'.join(s0j.format_stage0j_log_lines(m))
    for bad in (u'win rate', u'поднимет', u'вырастет', u'+wn8'):
        _assert(bad not in text.lower(), bad)
    print('OK: no_promise')


def test_no_mutators_network():
    path = s0j.__file__.replace('.pyc', '.py')
    src = open(path, 'rb').read().lower()
    for bad in (
        b'installoptionaldevice(', b'mayinstalloptionaldevice(',
        b'removeoptionaldevice(', b'setinstalled(', b'.buy(',
    ):
        _assert(bad not in src, bad)
    for bad in (b'import urllib', b'import requests', b'import openai'):
        _assert(bad not in src, bad)
    print('OK: mutator_net')


def test_log_pii_forbidden():
    m = s0j.build_setup_advice(_ctx(compat=_full_compat()))
    text = u'\n'.join(s0j.format_stage0j_log_lines(m))
    _assert(u'setup_advice_summary' in text, 'sum')
    _assert(u'final_user_advice=no' in text, 'adv')
    _assert(u'equipment_mutation=no' in text, 'mut')
    _assert(not s0j.log_has_pii(text), 'pii')
    _assert(not s0j.log_has_forbidden(text), 'forb')
    print('OK: log')


def test_snapshot_integration():
    m = s0j.build_setup_advice(_ctx(compat=_full_compat()))
    r = sn.build_probe_report({
        u'has_vehicle': True, u'compactDescr': 1, u'vehicle_class': u'HT',
        u'gun_present': True, u'gun_avg_damage': 400, u'gun_damage_status': u'ok',
        u'gun_reload_time': 12.0, u'gun_source': u'descriptor',
        u'gun_clip_size': 1, u'gun_is_clip': False,
        u'setup_advice': m,
    })
    text = u'\n'.join(sn.format_log_lines(r))
    _assert(u'setup_advice_summary' in text, 'in')
    print('OK: snapshot')


def test_cache_regression():
    c = s0h.BaselineSessionCache()
    _assert(c.state == s0h.CACHE_UNINITIALIZED, 'st')
    src = open(s0j.__file__.replace('.pyc', '.py'), 'rb').read()
    _assert(b'BaselineSessionCache' not in src, 'no_touch')
    print('OK: cache')


def test_stage0i_regression():
    # fit still works independently
    from core.stage0i import build_vehicle_fit, FIT_THRESHOLDS
    _assert(FIT_THRESHOLDS[u'min_selected_battles'] == 20, 'th')
    fit = build_vehicle_fit({
        u'selected': {u'battles': 5, u'vehicle_class': u'HT'},
        u'cohort': {u'kind': u'none'},
        u'metrics': [],
        u'comparison_confidence': u'insufficient',
    })
    _assert(fit[u'signal'] == u'unknown', 'unk')
    print('OK: 0i')


def test_deterministic_order():
    ctx = _ctx(compat=_full_compat())
    a = s0j.build_setup_advice(ctx)
    b = s0j.build_setup_advice(ctx)
    _assert([p[u'preset_id'] for p in a[u'presets']] == [p[u'preset_id'] for p in b[u'presets']], 'id')
    _assert([n[u'need'] for n in a[u'needs']] == [n[u'need'] for n in b[u'needs']], 'needs')
    print('OK: det')


def test_read_only_flags():
    m = s0j.build_setup_advice(_ctx(compat=_full_compat()))
    _assert(m[u'read_only'] is True, 'ro')
    _assert(m[u'no_final_user_advice'] is True, 'nf')
    print('OK: flags')


# --- Stage 0J.1 regression (0.1.19) ---

def test_dedupe_permutations_one_preset():
    """Three orderings of the same set must collapse to one canonical preset."""
    cats_a = [u'ventilation', u'rammer', u'aiming_drives']
    cats_b = [u'aiming_drives', u'rammer', u'ventilation']
    cats_c = [u'rammer', u'ventilation', u'aiming_drives']
    _assert(
        s0j._canonical_preset_key(cats_a)
        == s0j._canonical_preset_key(cats_b)
        == s0j._canonical_preset_key(cats_c),
        'canon',
    )
    # SPG-like: balanced/role/alt used to emit three permutations
    m = s0j.build_setup_advice(_ctx(
        vclass=u'SPG',
        gun=_gun(reload_time=46.0, aiming_time=6.0, avg_damage=1000),
        equipment=[
            {u'id': u'tankRammer_tier1'},
            {u'id': u'improvedVentilation_tier1'},
            {u'id': u'enhancedAimDrives_tier1'},
        ],
        compat=_full_compat(),
    ))
    keys = [s0j._canonical_preset_key(p[u'categories']) for p in m[u'presets']]
    _assert(len(keys) == len(set(keys)), 'uniq_runtime')
    _assert(len(m[u'presets']) <= 3, 'cap')
    print('OK: dedupe_perm')


def test_lt_scout_trio_preserved():
    eq = [
        {u'id': u'commandersView', u'name': u'CV'},
        {u'id': u'coatedOptics_tier1', u'name': u'Optics'},
        {u'id': u'additionalInvisibilityDevice_tier1', u'name': u'Exhaust'},
    ]
    m = s0j.build_setup_advice(_ctx(vclass=u'LT', equipment=eq, compat=_full_compat()))
    _assert(m[u'archetype'] == u'scout', 'arch')
    _assert(m[u'archetype_confidence'] == u'confirmed', 'conf')
    for need in (u'view_range', u'concealment', u'scouting_control'):
        n = _need_by_name(m, need)
        _assert(n and n[u'priority'] == u'high', need)
    role = None
    for p in m[u'presets']:
        if p[u'preset_id'] == u'role_focused':
            role = p
    _assert(role is not None, 'role')
    _assert(set(role[u'categories']) == set(s0j.SCOUT_EQUIPMENT_CATEGORIES), 'trio')
    _assert(role[u'changes_categories'] == [], 'no_changes')
    _assert(m[u'current_setup'][u'status'] in (u'specialized', u'well_matched'), 'cur')
    print('OK: scout_trio')


def test_scout_not_replaced_by_fit_mismatch():
    eq = [
        {u'id': u'commandersView'},
        {u'id': u'coatedOptics_tier1'},
        {u'id': u'additionalInvisibilityDevice_tier1'},
    ]
    fit = {
        u'signal': u'possible_mismatch',
        u'evidence_negative': [{u'metric': u'win_rate', u'percentile': 5}],
    }
    m = s0j.build_setup_advice(_ctx(
        vclass=u'LT', equipment=eq, compat=_full_compat(), fit=fit,
    ))
    role = [p for p in m[u'presets'] if p[u'preset_id'] == u'role_focused'][0]
    _assert(role[u'changes_categories'] == [], 'keep')
    _assert(u'scout_not_replaced_by_fit' in role[u'reason_codes'], 'rc')
    _assert(u'win_rate_ignored_for_equipment' in role[u'reason_codes'], 'wr')
    print('OK: scout_fit')


def test_lt_class_alone_unknown():
    m = s0j.build_setup_advice(_ctx(vclass=u'LT', equipment=[], compat=_full_compat()))
    _assert(m[u'archetype'] == u'unknown', 'arch')
    ids = [p[u'preset_id'] for p in m[u'presets']]
    _assert(u'role_focused' not in ids, 'no_role')
    print('OK: lt_alone')


def test_magazine_intra_clip_available():
    m = s0j.build_setup_advice(_ctx(
        gun=_gun(
            loading_system=u'magazine', is_clip=True, clip_size=6,
            reload_time=42.0,
            intra_clip_reload=3.5, intra_clip_status=u'ok',
        ),
        compat=_full_compat(force={u'rammer': False}),
    ))
    _assert(u'intra_clip_reload_unavailable' not in (m.get(u'limitations') or []), 'avail')
    for p in m[u'presets']:
        _assert(u'rammer' not in p[u'categories'], 'no_rammer')
    print('OK: mag_intra_ok')


def test_magazine_intra_none_unavailable():
    m = s0j.build_setup_advice(_ctx(
        gun=_gun(
            loading_system=u'magazine', is_clip=True, clip_size=4,
            intra_clip_reload=None, intra_clip_status=None,
        ),
        compat=_full_compat(force={u'rammer': False}),
    ))
    _assert(u'intra_clip_reload_unavailable' in (m.get(u'limitations') or []), 'unavail')
    print('OK: mag_intra_none')


def test_magazine_intra_zero_not_none():
    # 0.0 with status=ok must not be treated as missing
    lim = []
    gun = _gun(
        loading_system=u'magazine', is_clip=True, clip_size=4,
        intra_clip_reload=0.0, intra_clip_status=u'ok',
    )
    from core.advisor import detect_gun_traits
    detect_gun_traits(gun, lim)
    s0j._sanitize_gun_limitations(gun, lim)
    _assert(u'intra_clip_reload_unavailable' not in lim, 'zero_ok')
    print('OK: mag_intra_zero')


def test_setup_current_category_reasons():
    m = s0j.build_setup_advice(_ctx(
        vclass=u'SPG',
        gun=_gun(reload_time=46.0, aiming_time=6.0),
        equipment=[
            {u'id': u'tankRammer_tier1'},
            {u'id': u'improvedVentilation_tier1'},
            {u'id': u'enhancedAimDrives_tier1'},
        ],
        compat=_full_compat(),
    ))
    by_cat = {}
    for it in m[u'current_setup'][u'installed']:
        by_cat[it[u'category']] = it.get(u'reason') or u''
    _assert(by_cat.get(u'rammer'), 'rammer_r')
    _assert(u'ventilation' not in by_cat[u'rammer'] or by_cat[u'rammer'].startswith(u'reload'), 'rammer_not_vent')
    _assert(u'reload' in by_cat[u'rammer'], 'rammer_reload')
    _assert(u'ventilation_supports_balanced' in by_cat.get(u'ventilation', u''), 'vent')
    _assert(u'aiming_speed' in by_cat.get(u'aiming_drives', u''), 'drives')
    text = u'\n'.join(s0j.format_stage0j_log_lines(m))
    _assert(u'reason=' in text, 'log')
    for line in text.split(u'\n'):
        if line.startswith(u'setup_current'):
            _assert(u'reason=' in line and not line.endswith(u'reason='), 'nonempty')
    print('OK: reasons')


def test_scout_current_reasons_nonempty():
    m = s0j.build_setup_advice(_ctx(
        vclass=u'LT',
        equipment=[
            {u'id': u'commandersView'},
            {u'id': u'coatedOptics_tier1'},
            {u'id': u'additionalInvisibilityDevice_tier1'},
        ],
        compat=_full_compat(),
    ))
    for it in m[u'current_setup'][u'installed']:
        _assert(it.get(u'reason'), it[u'category'])
        if it[u'category'] == u'optics':
            _assert(u'view_range' in it[u'reason'], 'opt')
        if it[u'category'] == u'exhaust':
            _assert(u'concealment' in it[u'reason'], 'ex')
        if it[u'category'] == u'commander_vision':
            _assert(u'scouting_control' in it[u'reason'], 'cv')
    print('OK: scout_reasons')


def test_special_variants_trophy_improved():
    cases = [
        (u'trophyBasicCoatedOptics', u'trophy', u'optics'),
        (u'trophyUpgradedAdditionalInvisibilityDevice', u'trophy', u'exhaust'),
        (u'trophyUpgradedImprovedVentilation', u'trophy', u'ventilation'),
        (u'modernizedImprovedSightsEnhancedAimDrives3', u'improved', u'aiming_drives'),
    ]
    for eid, var, cat in cases:
        it = s0j.normalize_installed_item({u'id': eid, u'name': u'x'})
        _assert(it[u'variant'] == var, eid)
        _assert(it[u'special'] is True, eid + '_s')
        _assert(it[u'category'] == cat, eid + '_c')
    m = s0j.build_setup_advice(_ctx(
        equipment=[{u'id': u'trophyBasicCoatedOptics'}],
        compat=_full_compat(),
    ))
    for p in m[u'presets']:
        _assert(u'optics' not in (p.get(u'changes_categories') or []), 'no_down')
    print('OK: special_var')


def test_availability_unknown_not_owned():
    m = s0j.build_setup_advice(_ctx(compat=_full_compat()))
    for p in m[u'presets']:
        _assert(p.get(u'availability_status') == u'unknown', 'unk')
        _assert(p.get(u'category_candidates_only') is True, 'cand')
        _assert(u'owned' not in (p.get(u'reason_codes') or []), 'no_owned')
    print('OK: avail')


def test_unknown_archetype_limits_role_preset():
    m = s0j.build_setup_advice(_ctx(vclass=u'XX', compat=_full_compat()))
    _assert(m[u'archetype'] == u'unknown', 'arch')
    ids = [p[u'preset_id'] for p in m[u'presets']]
    _assert(u'role_focused' not in ids, 'no_role')
    keys = [s0j._canonical_preset_key(p[u'categories']) for p in m[u'presets']]
    _assert(len(keys) == len(set(keys)), 'uniq')
    print('OK: unk_limit')


def test_improves_needs_only():
    m = s0j.build_setup_advice(_ctx(vclass=u'MT', compat=_full_compat()))
    for p in m[u'presets']:
        for x in (p.get(u'improves_needs') or []):
            _assert(x in s0j.ALL_NEEDS, x)
        text = u','.join(p.get(u'improves_needs') or [])
        for bad in (u'ventilation', u'stabilizer', u'rammer'):
            _assert(bad not in text.split(u',') if text else True, bad)
    print('OK: improves')


def test_well_matched_unknown_reason():
    m = s0j.build_setup_advice(_ctx(
        vclass=u'XX',
        gun=_gun(reload_time=20.0, aiming_time=3.0),
        equipment=[
            {u'id': u'tankRammer_tier1'},
            {u'id': u'aimingStabilizer_tier1'},
            {u'id': u'improvedVentilation_tier1'},
        ],
        compat=_full_compat(),
    ))
    if m[u'current_setup'][u'status'] == u'well_matched':
        _assert(
            u'matched_confirmed_needs_only' in m[u'current_setup'][u'reason_codes'],
            'reason',
        )
    print('OK: well_unk')


# --- 0.1.20 log filter micro-fix ---

def test_filter_safe_reason_codes_not_redacted():
    safe_lines = [
        u'setup_advice_summary status=ok archetype=support confidence=partial '
        u'current_setup=well_matched presets=1 reason=duplicate_preset_removed,slot_status_vehicle_only',
        u'reason=special_variant_preserved,view_range_need',
        u'reason=category_candidates_only',
        u'reason=slot_status_vehicle_only',
        u'reason=matched_confirmed_needs_only',
        u'reason=class_unknown',
        u'reason=removed_by_dedupe',
        u'reason=removal_note',
        u'reason=commander_name_unread',
        u'reason=improved_configuration',  # category name must not false-positive
    ]
    for ln in safe_lines:
        _assert(not s0j.log_has_forbidden(ln), ln)
        _assert(not s0j.log_has_pii(ln), 'pii:' + ln)
    print('OK: filter_safe')


def test_filter_blocks_mutator_tokens():
    blocked = [
        u'remove',
        u'remove_equipment',
        u'equipment_remove',
        u'install',
        u'install_equipment',
        u'buy',
        u'sell',
        u'swap',
        u'setinstalled',
        u'please remove the rammer',
        u'reason=remove_equipment',
        u'reason=custom_remove_now',
    ]
    for ln in blocked:
        _assert(s0j.log_has_forbidden(ln), 'should_block:' + ln)
    print('OK: filter_mutator')


def test_filter_blocks_pii():
    blocked = [
        u'nickname=PlayerOne',
        u'accountDBID=12345',
        u'databaseID=999',
        u'playerDBID=1',
        u'sessionId=abc',
    ]
    for ln in blocked:
        _assert(s0j.log_has_pii(ln), 'pii:' + ln)
    print('OK: filter_pii')


def test_filter_no_substring_false_positives():
    # removed != remove; name in commander_name_unread is allowlisted
    ok = [
        u'duplicate_preset_removed',
        u'removed_by_dedupe',
        u'improved_configuration',
        u'commander_name_unread',
        u'ventilation_supports_balanced',
    ]
    for ln in ok:
        _assert(not s0j.log_has_forbidden(ln), ln)
    print('OK: filter_no_substr')


def test_conqueror_summary_not_redacted():
    """SPG fixture: support archetype, canonical dedupe → 1 preset, summary visible."""
    from core import snapshot as sn
    # Only three True-compat categories so alt cannot invent a distinct set.
    force = {}
    for c in (
        u'stabilizer', u'improved_aiming', u'turbo', u'hardening', u'optics',
        u'exhaust', u'commander_vision', u'rotation_mechanism', u'improved_configuration',
    ):
        force[c] = False
    m = s0j.build_setup_advice(_ctx(
        vclass=u'SPG',
        gun=_gun(avg_damage=1000, reload_time=46.0, aiming_time=6.1, dispersion_at_100m=1.08),
        equipment=[
            {u'id': u'tankRammer_tier1'},
            {u'id': u'improvedVentilation_tier1'},
            {u'id': u'enhancedAimDrives_tier1'},
        ],
        compat=_full_compat(force=force),
    ))
    _assert(m[u'archetype'] == u'support', 'arch')
    _assert(len(m[u'presets']) == 1, 'presets=%s' % len(m[u'presets']))
    _assert(u'duplicate_preset_removed' in (m.get(u'limitations') or []), 'dup_lim')
    lines = s0j.format_stage0j_log_lines(m)
    summary = [x for x in lines if x.startswith(u'setup_advice_summary')]
    _assert(len(summary) == 1, 'summary')
    _assert(u'archetype=support' in summary[0], summary[0])
    _assert(u'presets=1' in summary[0], summary[0])
    _assert(u'duplicate_preset_removed' in summary[0], summary[0])
    _assert(u'confidence=partial' in summary[0], summary[0])
    _assert(not s0j.log_has_forbidden(summary[0]), 'forb_summary')
    _assert(not s0j.log_has_pii(summary[0]), 'pii_summary')
    report = sn.build_probe_report({
        u'has_vehicle': True, u'compactDescr': 1, u'vehicle_class': u'SPG',
        u'gun_present': True, u'gun_avg_damage': 1000, u'gun_damage_status': u'ok',
        u'gun_reload_time': 46.0, u'gun_source': u'descriptor',
        u'gun_clip_size': 1, u'gun_is_clip': False,
        u'setup_advice': m,
    })
    text = u'\n'.join(sn.format_log_lines(report))
    _assert(u'setup_log_redacted' not in text, 'no_redact')
    _assert(u'setup_advice_summary' in text, 'sum_in_snap')
    _assert(u'archetype=support' in text, 'arch_in_snap')
    _assert(u'presets=1' in text, 'p1')
    _assert(u'duplicate_preset_removed' in text, 'dup_in_snap')
    print('OK: conqueror_summary')


def main():
    test_single_shot_rammer_compatible()
    test_magazine_rammer_incompatible()
    test_autoreloader_rammer_incompatible()
    test_slow_aim_stabilizer()
    test_slow_aim_no_stabilizer_compat()
    test_inaccurate_sniper_improved_aiming()
    test_lt_optics()
    test_passive_scout_exhaust()
    test_ht_hardening_with_assault()
    test_ht_no_assault_hardening_not_required()
    test_bounty_stabilizer_counts()
    test_special_not_replaced_by_standard()
    test_ventilation_balanced()
    test_three_compat_makes_preset()
    test_fewer_than_three_no_preset()
    test_incompatible_not_in_preset()
    test_unknown_compat_not_in_confident_preset()
    test_duplicate_preset_removed()
    test_current_well_matched()
    test_current_partially_matched()
    test_specialized_not_bad()
    test_incompatible_installed_inconsistency()
    test_slot_vehicle_only()
    test_missing_effective_dispersion()
    test_unknown_archetype()
    test_fit_unknown_no_style()
    test_low_winrate_no_equipment()
    test_low_blocked_no_auto_hardening()
    test_low_hit_inaccurate_td_partial()
    test_no_stat_promises()
    test_no_mutators_network()
    test_log_pii_forbidden()
    test_snapshot_integration()
    test_cache_regression()
    test_stage0i_regression()
    test_deterministic_order()
    test_read_only_flags()
    test_dedupe_permutations_one_preset()
    test_lt_scout_trio_preserved()
    test_scout_not_replaced_by_fit_mismatch()
    test_lt_class_alone_unknown()
    test_magazine_intra_clip_available()
    test_magazine_intra_none_unavailable()
    test_magazine_intra_zero_not_none()
    test_setup_current_category_reasons()
    test_scout_current_reasons_nonempty()
    test_special_variants_trophy_improved()
    test_availability_unknown_not_owned()
    test_unknown_archetype_limits_role_preset()
    test_improves_needs_only()
    test_well_matched_unknown_reason()
    test_filter_safe_reason_codes_not_redacted()
    test_filter_blocks_mutator_tokens()
    test_filter_blocks_pii()
    test_filter_no_substring_false_positives()
    test_conqueror_summary_not_redacted()
    print('ALL Stage 0J TESTS PASSED')


if __name__ == '__main__':
    main()
