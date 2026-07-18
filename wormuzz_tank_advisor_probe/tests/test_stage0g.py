# -*- coding: utf-8 -*-
"""Stage 0G — vehicle stats model tests."""
from __future__ import print_function
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import stage0g as s0g
from core import snapshot as sn


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _raw(**kw):
    base = {
        u'mode': u'random',
        u'block_kind': u'random',
        u'source': s0g.SOURCE_VEHICLE_DOSSIER_RANDOM,
    }
    base.update(kw)
    return base


def test_zero_battles():
    m = s0g.build_vehicle_stats_model(_raw(
        battles=0, wins=0, losses=0, draws=0,
        damage_total=0, frags_total=0, survived=0, spotted_total=0,
        assist_radio_total=0, assist_track_total=0, assist_stun_total=0,
        blocked_total=0, shots=0, hits=0, piercings=0,
        xp_total=0, capture_points=0, defense_points=0,
    ))
    _assert(m[u'status'] == u'ok', 'st')
    _assert(m[u'battles'] == 0, 'b')
    _assert(m[u'win_rate'] is None, 'wr')
    _assert(m[u'damage_avg'] is None, 'da')
    _assert(m[u'hit_rate'] is None, 'hr')
    _assert(m[u'damage_total'] == 0, 'dt0')
    print('OK: zero_battles')


def test_one_battle():
    m = s0g.build_vehicle_stats_model(_raw(
        battles=1, wins=1, losses=0, draws=0,
        damage_total=1000, frags_total=2, survived=1, spotted_total=3,
        assist_radio_total=100, assist_track_total=50, assist_stun_total=10,
        blocked_total=200, shots=10, hits=7, piercings=5, xp_total=500,
    ))
    _assert(m[u'win_rate'] == 100.0, 'wr')
    _assert(m[u'damage_avg'] == 1000.0, 'da')
    _assert(m[u'frags_avg'] == 2.0, 'fa')
    _assert(m[u'assist'][u'combined_total'] == 150, 'assist')
    _assert(m[u'assist'][u'stun_total'] == 10, 'stun')
    _assert(m[u'assist'][u'combination_status'] == u'confirmed', 'comb')
    print('OK: one_battle')


def test_normal_stats():
    m = s0g.build_vehicle_stats_model(_raw(
        battles=100, wins=55, losses=40, draws=5,
        damage_total=150000, frags_total=120, survived=40, spotted_total=200,
        assist_radio_total=30000, assist_track_total=10000, assist_stun_total=5000,
        blocked_total=80000, shots=2000, hits=1300, piercings=900, xp_total=80000,
        max_xp=2000, max_damage=5000, max_frags=7, last_battle_time=1700000000,
    ))
    _assert(abs(m[u'win_rate'] - 55.0) < 1e-9, 'wr')
    _assert(abs(m[u'damage_avg'] - 1500.0) < 1e-9, 'da')
    _assert(m[u'assist'][u'combined_total'] == 40000, 'c')
    _assert(m[u'records'][u'max_frags'] == 7, 'mf')
    print('OK: normal')


def test_wins_zero():
    m = s0g.build_vehicle_stats_model(_raw(battles=10, wins=0, losses=10, draws=0, damage_total=1))
    _assert(m[u'win_rate'] == 0.0, 'wr0')
    print('OK: wins_zero')


def test_damage_zero():
    m = s0g.build_vehicle_stats_model(_raw(battles=5, wins=2, losses=3, draws=0, damage_total=0))
    _assert(m[u'damage_total'] == 0, 'dt')
    _assert(m[u'damage_avg'] == 0.0, 'da')
    print('OK: damage_zero')


def test_shots_zero_hit_rate_none():
    m = s0g.build_vehicle_stats_model(_raw(battles=3, wins=1, losses=2, draws=0, shots=0, hits=0))
    _assert(m[u'hit_rate'] is None, 'hr')
    print('OK: shots_zero')


def test_hits_zero_shots_positive():
    m = s0g.build_vehicle_stats_model(_raw(battles=3, wins=1, losses=2, draws=0, shots=10, hits=0))
    _assert(m[u'hit_rate'] == 0.0, 'hr0')
    print('OK: hits_zero')


def test_draws():
    m = s0g.build_vehicle_stats_model(_raw(battles=10, wins=4, losses=5, draws=1))
    _assert(m[u'draws'] == 1, 'd')
    print('OK: draws')


def test_derive_losses():
    m = s0g.build_vehicle_stats_model(_raw(battles=10, wins=4, draws=1))
    _assert(m[u'losses'] == 5, 'l')
    print('OK: derive_losses')


def test_random_vs_total_block():
    ok = s0g.build_vehicle_stats_model(_raw(battles=1, wins=1, mode=u'random', block_kind=u'random'))
    _assert(ok[u'mode'] == u'random', 'r')
    bad = s0g.build_vehicle_stats_model(_raw(
        battles=99, wins=50, mode=u'random', block_kind=u'total',
    ))
    _assert(bad[u'status'] == u'error', 'err')
    _assert(u'total_not_substituted' in (bad[u'reason'] or u''), 'reason')
    total = s0g.build_vehicle_stats_model(_raw(
        battles=99, wins=50, losses=49, draws=0, mode=u'total', block_kind=u'total',
    ))
    _assert(total[u'mode'] == u'total', 'total mode kept')
    print('OK: random_vs_total')


def test_loading_unavailable():
    m1 = s0g.build_vehicle_stats_model({u'status': u'loading', u'reason': u'wait'}, status=u'loading')
    _assert(m1[u'status'] == u'loading', 'load')
    m2 = s0g.build_vehicle_stats_model({u'status': u'unavailable', u'reason': u'none'}, status=u'unavailable')
    _assert(m2[u'status'] == u'unavailable', 'un')
    print('OK: loading_unavailable')


def test_partial_missing_battles():
    m = s0g.build_vehicle_stats_model(_raw(wins=1, damage_total=100))
    _assert(m[u'status'] == u'partial', 'partial')
    _assert(m[u'win_rate'] is None, 'wr')
    print('OK: partial')


def test_raw_zero_not_unknown():
    m = s0g.build_vehicle_stats_model(_raw(battles=2, wins=0, losses=2, draws=0, damage_total=0, frags_total=0))
    _assert(m[u'wins'] == 0 and m[u'damage_total'] == 0, 'zeros')
    print('OK: raw_zero')


def test_no_div_zero():
    m = s0g.build_vehicle_stats_model(_raw(battles=0, wins=0, shots=0, hits=0, damage_total=0))
    _assert(m[u'win_rate'] is None and m[u'hit_rate'] is None, 'none')
    print('OK: no_div_zero')


def test_assist_no_double_count():
    m = s0g.build_vehicle_stats_model(_raw(
        battles=10, wins=5, losses=5, draws=0,
        assist_radio_total=100, assist_track_total=40, assist_stun_total=25,
    ))
    _assert(m[u'assist'][u'combined_total'] == 140, 'no stun in combined')
    _assert(m[u'assist'][u'stun_total'] == 25, 'stun separate')
    print('OK: assist_no_double')


def test_assist_partial():
    m = s0g.build_vehicle_stats_model(_raw(
        battles=10, wins=5, losses=5, draws=0,
        assist_radio_total=100, assist_track_total=None,
    ))
    _assert(m[u'assist'][u'combined_total'] is None, 'none')
    _assert(m[u'assist'][u'combination_status'] == u'partial', 'partial')
    print('OK: assist_partial')


def test_blocked_and_records_none():
    m = s0g.build_vehicle_stats_model(_raw(battles=1, wins=1, losses=0, draws=0, blocked_total=None))
    _assert(m[u'blocked_total'] is None and m[u'blocked_avg'] is None, 'blk')
    _assert(m[u'records'][u'max_xp'] is None, 'rec')
    print('OK: blocked_records_none')


def test_large_counters():
    m = s0g.build_vehicle_stats_model(_raw(
        battles=100000, wins=50000, losses=50000, draws=0,
        damage_total=10 ** 12, frags_total=10 ** 9,
    ))
    _assert(m[u'damage_total'] == 10 ** 12, 'big')
    _assert(m[u'damage_avg'] == 10 ** 12 / 100000.0, 'avg')
    print('OK: large')


def test_round_pct_log():
    _assert(s0g.round_pct_for_log(55.555) == 55.56, 'r')
    _assert(s0g.round_pct_for_log(None) is None, 'n')
    print('OK: round')


def test_dedupe_and_switch():
    _assert(sn.should_emit(1, 1) is False, 'same')
    _assert(sn.should_emit(1, 2) is True, 'switch')
    print('OK: dedupe_switch')


def test_account_wide_rejected_via_error():
    m = s0g.build_vehicle_stats_model({}, error=u'vehicle_cd_mismatch')
    _assert(m[u'status'] == u'error', 'err')
    print('OK: account_wide_reject')


def test_other_mode():
    m = s0g.build_vehicle_stats_model(_raw(battles=1, wins=1, mode=u'other', block_kind=u'other'))
    _assert(m[u'mode'] == u'other', 'o')
    print('OK: other_mode')


def test_log_no_pii():
    m = s0g.build_vehicle_stats_model(_raw(
        battles=2, wins=1, losses=1, draws=0, damage_total=10,
        assist_radio_total=1, assist_track_total=1, assist_stun_total=0,
    ))
    text = u'\n'.join(s0g.format_stage0g_log_lines(m))
    _assert(u'vehicle_stats_summary' in text, 'sum')
    _assert(u'vehicle_stats_provenance' in text, 'prov')
    _assert(u'network_request=no' in text, 'net')
    _assert(u'cache_mutation=no' in text, 'cache')
    _assert(not s0g.log_has_pii(text), 'pii')
    _assert(u'accountDBID' not in text and u'nickname' not in text.lower(), 'ids')
    print('OK: log_pii')


def test_snapshot_integration():
    m = s0g.build_vehicle_stats_model(_raw(battles=1, wins=1, losses=0, draws=0, damage_total=100))
    r = sn.build_probe_report({
        u'has_vehicle': True, u'compactDescr': 42, u'vehicle_class': u'MT',
        u'gun_present': True, u'gun_avg_damage': 100, u'gun_damage_status': u'ok',
        u'gun_reload_time': 5.0, u'gun_source': u'descriptor',
        u'gun_clip_size': 1, u'gun_is_clip': False,
        u'vehicle_stats': m,
    })
    text = u'\n'.join(sn.format_log_lines(r))
    _assert(u'vehicle_stats_summary' in text, 'in log')
    _assert(not s0g.log_has_pii(text), 'pii')
    print('OK: snapshot_integration')


def test_no_network_deps_in_source():
    path = s0g.__file__.replace('.pyc', '.py')
    src = open(path, 'rb').read().lower()
    for bad in (b'import urllib', b'import requests', b'from urllib', b'bigworld.fetchurl('):
        _assert(bad not in src, bad)
    for bad in (b'import xvm', b'import openwg', b'gameface'):
        _assert(bad not in src, bad)
    print('OK: no_network_deps')


def test_mutator_scan():
    path = s0g.__file__.replace('.pyc', '.py')
    src = open(path, 'rb').read().lower()
    for bad in (b'requestdossier(', b'updatedossier(', b'setdossier(', b'resetdossier('):
        _assert(bad not in src, bad)
    mod = os.path.join(
        ROOT, 'src', 'res', 'scripts', 'client', 'gui', 'mods',
        'mod_wormuzz_tank_advisor_probe.py',
    )
    msrc = open(mod, 'rb').read().lower().replace(b' ', b'')
    _assert(b'requestdossier(' not in msrc, 'mod req')
    _assert(b'fetchurl(' not in msrc, 'mod fetch')
    _assert(
        b'getvehicledossier(int_cd)' in msrc or b'getvehicledossier(int(int_cd))' in msrc,
        'local call',
    )
    _assert(b'getvehicledossier(int_cd,' not in msrc and b'getvehicledossier(int(int_cd),' not in msrc, 'no dbid arg')
    print('OK: mutator_scan')


def test_fini_still_unsub():
    mod = os.path.join(
        ROOT, 'src', 'res', 'scripts', 'client', 'gui', 'mods',
        'mod_wormuzz_tank_advisor_probe.py',
    )
    src = open(mod, 'rb').read()
    _assert(b'onChanged -=' in src, 'unsub')
    _assert(b'def fini' in src, 'fini')
    print('OK: fini')


def test_matrix_present():
    keys = set([row[0] for row in s0g.AVAILABILITY_MATRIX])
    for k in (u'battles', u'wins', u'assist_total', u'last_battle_time', u'stats_mode'):
        _assert(k in keys, k)
    print('OK: matrix')


def test_error_one_field_survives():
    # model still builds when some fields None
    m = s0g.build_vehicle_stats_model(_raw(
        battles=4, wins=2, losses=2, draws=0,
        damage_total=400, frags_total=None, piercings=None,
    ))
    _assert(m[u'status'] == u'ok', 'ok')
    _assert(m[u'frags_total'] is None, 'frag none')
    _assert(m[u'damage_avg'] == 100.0, 'dmg')
    print('OK: partial_field')


def main():
    test_zero_battles()
    test_one_battle()
    test_normal_stats()
    test_wins_zero()
    test_damage_zero()
    test_shots_zero_hit_rate_none()
    test_hits_zero_shots_positive()
    test_draws()
    test_derive_losses()
    test_random_vs_total_block()
    test_loading_unavailable()
    test_partial_missing_battles()
    test_raw_zero_not_unknown()
    test_no_div_zero()
    test_assist_no_double_count()
    test_assist_partial()
    test_blocked_and_records_none()
    test_large_counters()
    test_round_pct_log()
    test_dedupe_and_switch()
    test_account_wide_rejected_via_error()
    test_other_mode()
    test_log_no_pii()
    test_snapshot_integration()
    test_no_network_deps_in_source()
    test_mutator_scan()
    test_fini_still_unsub()
    test_matrix_present()
    test_error_one_field_survives()
    print('ALL Stage 0G TESTS PASSED')


if __name__ == '__main__':
    main()
