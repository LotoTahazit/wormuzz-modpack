# -*- coding: utf-8 -*-
"""Stage 0H — own-vehicle baseline tests."""
from __future__ import print_function
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import stage0h as s0h
from core import snapshot as sn


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _peer(cd, cls, level, battles, **metrics):
    row = {
        u'int_cd': cd,
        u'vehicle_class': cls,
        u'level': level,
        u'battles': battles,
        u'mode': u'random',
        u'dossier_ok': True,
    }
    row.update(metrics)
    return row


def _sel(cd, cls, level, battles, **metrics):
    row = _peer(cd, cls, level, battles, **metrics)
    return row


def test_confidence_thresholds():
    _assert(s0h.sample_confidence(0) == u'insufficient', '0')
    _assert(s0h.sample_confidence(1) == u'insufficient', '1')
    _assert(s0h.sample_confidence(19) == u'insufficient', '19')
    _assert(s0h.sample_confidence(20) == u'limited', '20')
    _assert(s0h.sample_confidence(49) == u'limited', '49')
    _assert(s0h.sample_confidence(50) == u'reliable', '50')
    print('OK: confidence')


def test_primary_excludes_selected_and_other_class():
    sel = _sel(1, u'HT', 8, 60, win_rate=50.0, damage_avg=2000.0)
    peers = [
        sel,
        _peer(2, u'HT', 8, 40, win_rate=55.0, damage_avg=2100.0),
        _peer(3, u'HT', 8, 40, win_rate=45.0, damage_avg=1900.0),
        _peer(4, u'HT', 8, 40, win_rate=52.0, damage_avg=2050.0),
        _peer(5, u'MT', 8, 80, win_rate=60.0, damage_avg=2200.0),
        _peer(6, u'HT', 10, 80, win_rate=58.0, damage_avg=2500.0),
    ]
    cohort, eligible = s0h.select_cohort(sel, peers)
    _assert(cohort[u'kind'] == u'primary_exact_tier', 'kind')
    cds = [p[u'int_cd'] for p in eligible]
    _assert(1 not in cds, 'excluded')
    _assert(5 not in cds and 6 not in cds, 'class/tier')
    _assert(len(eligible) == 3, 'n=3')
    print('OK: primary_exclude')


def test_low_battles_peer_excluded():
    sel = _sel(1, u'MT', 6, 50, win_rate=50.0)
    peers = [
        _peer(2, u'MT', 6, 19, win_rate=90.0),
        _peer(3, u'MT', 6, 20, win_rate=40.0),
        _peer(4, u'MT', 6, 20, win_rate=45.0),
        _peer(5, u'MT', 6, 20, win_rate=50.0),
    ]
    cohort, eligible = s0h.select_cohort(sel, peers)
    _assert(all(p[u'battles'] >= 20 for p in eligible), 'min')
    _assert(2 not in [p[u'int_cd'] for p in eligible], 'low')
    print('OK: low_battles_peer')


def test_no_dossier_excluded():
    sel = _sel(1, u'TD', 8, 50, win_rate=50.0)
    peers = [
        _peer(2, u'TD', 8, 40, win_rate=40.0),
        dict(_peer(3, u'TD', 8, 40, win_rate=40.0), dossier_ok=False),
        _peer(4, u'TD', 8, 40, win_rate=40.0),
        _peer(5, u'TD', 8, 40, win_rate=40.0),
    ]
    _, eligible = s0h.select_cohort(sel, peers)
    _assert(3 not in [p[u'int_cd'] for p in eligible], 'no dossier')
    print('OK: no_dossier')


def test_fallback_band():
    sel = _sel(1, u'LT', 8, 50, win_rate=50.0, spotted_avg=2.0)
    peers = [
        _peer(2, u'LT', 7, 30, win_rate=48.0, spotted_avg=2.1),
        _peer(3, u'LT', 7, 30, win_rate=49.0, spotted_avg=2.0),
        _peer(4, u'LT', 8, 30, win_rate=51.0, spotted_avg=1.9),
        _peer(5, u'LT', 9, 30, win_rate=52.0, spotted_avg=2.2),
        _peer(6, u'LT', 9, 30, win_rate=47.0, spotted_avg=1.8),
        _peer(7, u'LT', 10, 80, win_rate=60.0, spotted_avg=3.0),
    ]
    cohort, eligible = s0h.select_cohort(sel, peers)
    _assert(cohort[u'kind'] == u'fallback_tier_band', 'fb')
    _assert(cohort[u'tier_mixed'] is True, 'mixed')
    _assert(all(abs(p[u'tier_delta']) <= 1 for p in eligible), 'pm1')
    _assert(7 not in [p[u'int_cd'] for p in eligible], 'tier+2')
    print('OK: fallback')


def test_mixed_tier_damage_not_compared():
    sel = _sel(1, u'HT', 8, 50, win_rate=50.0, damage_avg=2000.0, survival_rate=40.0)
    peers = [
        _peer(2, u'HT', 7, 30, win_rate=48.0, damage_avg=1500.0, survival_rate=35.0),
        _peer(3, u'HT', 7, 30, win_rate=49.0, damage_avg=1600.0, survival_rate=36.0),
        _peer(4, u'HT', 8, 30, win_rate=51.0, damage_avg=1900.0, survival_rate=38.0),
        _peer(5, u'HT', 9, 30, win_rate=52.0, damage_avg=2200.0, survival_rate=42.0),
        _peer(6, u'HT', 9, 30, win_rate=47.0, damage_avg=2100.0, survival_rate=41.0),
    ]
    model = s0h.build_player_baseline(sel, peers)
    by = {m[u'metric']: m for m in model[u'metrics']}
    _assert(by[u'damage_avg'][u'status'] == u'tier_mixed_not_comparable', 'dmg')
    _assert(by[u'win_rate'][u'status'] in (u'ok', u'baseline_zero', u'insufficient_peers'), 'wr')
    _assert(by[u'survival_rate'][u'status'] in (u'ok', u'baseline_zero', u'insufficient_peers'), 'sr')
    print('OK: mixed_tier')


def test_median_mean_percentile():
    _assert(s0h.median([1, 3, 2]) == 2, 'odd')
    _assert(s0h.median([1, 2, 3, 4]) == 2.5, 'even')
    _assert(abs(s0h.mean([1, 2, 3]) - 2.0) < 1e-9, 'mean')
    # extreme peer does not break median
    _assert(s0h.median([10, 11, 12, 1000]) == 11.5, 'robust')
    # mid-rank ties
    peers = [10.0, 20.0, 20.0, 30.0]
    p20 = s0h.percentile_midrank(20.0, peers)
    # less=1 equal=2 → (1+1)/4*100 = 50
    _assert(abs(p20 - 50.0) < 1e-9, 'mid')
    _assert(s0h.percentile_midrank(20.0, [10.0]) is None, 'one peer')
    print('OK: median_mean_pct')


def test_delta_percent_zero_median():
    m = s0h.compare_metric(u'win_rate', 10.0, [{u'win_rate': 0.0}, {u'win_rate': 0.0}], vehicle_class=u'MT')
    _assert(m[u'status'] == u'baseline_zero', 'bz')
    _assert(m[u'delta_percent'] is None, 'dp')
    print('OK: delta_zero_median')


def test_metric_relevance_classes():
    _assert(s0h.is_metric_relevant(u'spotted_avg', u'LT'), 'lt spot')
    _assert(s0h.is_metric_relevant(u'blocked_avg', u'HT'), 'ht blk')
    _assert(s0h.is_metric_relevant(u'assist_avg', u'MT'), 'mt as')
    _assert(s0h.is_metric_relevant(u'hit_rate', u'TD'), 'td hit')
    _assert(not s0h.is_metric_relevant(u'spotted_avg', u'SPG'), 'spg no spot')
    print('OK: relevance')


def test_spg_not_mixed_with_ht():
    sel = _sel(1, u'SPG', 8, 50, win_rate=50.0, damage_avg=2000.0)
    peers = [
        _peer(2, u'HT', 8, 40, win_rate=55.0, damage_avg=2100.0),
        _peer(3, u'HT', 8, 40, win_rate=45.0, damage_avg=1900.0),
        _peer(4, u'HT', 8, 40, win_rate=52.0, damage_avg=2050.0),
        _peer(5, u'SPG', 8, 40, win_rate=48.0, damage_avg=1800.0),
        _peer(6, u'SPG', 8, 40, win_rate=51.0, damage_avg=1900.0),
        _peer(7, u'SPG', 8, 40, win_rate=49.0, damage_avg=1850.0),
    ]
    cohort, eligible = s0h.select_cohort(sel, peers)
    _assert(all(p[u'vehicle_class'] == u'SPG' for p in eligible), 'spg only')
    print('OK: spg_isolated')


def test_total_mode_rejected():
    sel = _sel(1, u'MT', 8, 50, win_rate=50.0)
    sel[u'mode'] = u'total'
    model = s0h.build_player_baseline(sel, [])
    _assert(model[u'status'] == u'error', 'err')
    print('OK: total_rejected')


def test_insufficient_selected():
    sel = _sel(1, u'MT', 8, 10, win_rate=50.0, damage_avg=1000.0)
    peers = [_peer(i, u'MT', 8, 40, win_rate=50.0, damage_avg=1000.0) for i in range(2, 6)]
    model = s0h.build_player_baseline(sel, peers)
    _assert(model[u'status'] == u'insufficient_data', 'ins')
    _assert(model[u'comparison_confidence'] == u'insufficient', 'cc')
    print('OK: insufficient_selected')


def test_unavailable_metric_partial_peers():
    sel = _sel(1, u'MT', 8, 50, win_rate=50.0, damage_avg=2000.0, assist_avg=500.0)
    peers = [
        _peer(2, u'MT', 8, 40, win_rate=55.0, damage_avg=2100.0, assist_avg=None),
        _peer(3, u'MT', 8, 40, win_rate=45.0, damage_avg=1900.0, assist_avg=400.0),
        _peer(4, u'MT', 8, 40, win_rate=52.0, damage_avg=2050.0, assist_avg=450.0),
    ]
    model = s0h.build_player_baseline(sel, peers)
    by = {m[u'metric']: m for m in model[u'metrics']}
    _assert(by[u'assist_avg'][u'peer_count'] == 2, 'pc')
    print('OK: partial_metric')


def test_zero_raw_not_unknown():
    sel = _sel(1, u'TD', 8, 50, win_rate=0.0, damage_avg=0.0, frags_avg=0.0, hit_rate=0.0)
    peers = [
        _peer(2, u'TD', 8, 40, win_rate=10.0, damage_avg=100.0, frags_avg=0.5, hit_rate=40.0),
        _peer(3, u'TD', 8, 40, win_rate=20.0, damage_avg=200.0, frags_avg=0.6, hit_rate=50.0),
        _peer(4, u'TD', 8, 40, win_rate=30.0, damage_avg=300.0, frags_avg=0.7, hit_rate=60.0),
    ]
    model = s0h.build_player_baseline(sel, peers)
    by = {m[u'metric']: m for m in model[u'metrics']}
    _assert(by[u'win_rate'][u'selected_value'] == 0.0, 'wr0')
    print('OK: zero_raw')


def test_log_and_provenance():
    sel = _sel(1, u'HT', 8, 50, win_rate=50.0, damage_avg=2000.0, survival_rate=40.0, frags_avg=1.0, xp_avg=500.0)
    peers = [_peer(i, u'HT', 8, 40, win_rate=50.0 + i, damage_avg=2000.0, survival_rate=40.0, frags_avg=1.0, xp_avg=500.0) for i in range(2, 6)]
    model = s0h.build_player_baseline(sel, peers, perf={
        u'phase': u'cache_reuse', u'inventory_scans': 0, u'dossiers_read': 0,
        u'vehicles_seen': 10, u'dossiers_available': 8, u'eligible': 4,
        u'elapsed_ms': 12, u'cache_entries': 10, u'cache_hits': 3, u'cache_misses': 0,
        u'cache_state': s0h.CACHE_READY,
    })
    text = u'\n'.join(s0h.format_stage0h_log_lines(model))
    _assert(u'player_baseline_summary' in text, 'sum')
    _assert(u'player_baseline_metric' in text, 'met')
    _assert(u'player_baseline_perf' in text, 'perf')
    _assert(u'phase=cache_reuse' in text, 'phase')
    _assert(u'player_baseline_cache' in text, 'cache_line')
    _assert(u'network_request=no' in text and u'persistent_storage=no' in text, 'prov')
    _assert(u'подходит' not in text and u'не для тебя' not in text, 'no advice')
    _assert(not s0h.log_has_pii(text), 'pii')
    print('OK: log')


def test_snapshot_integration():
    sel = _sel(1, u'MT', 8, 50, win_rate=50.0, damage_avg=1500.0, frags_avg=1.0, survival_rate=30.0, xp_avg=400.0)
    peers = [_peer(i, u'MT', 8, 40, win_rate=48.0, damage_avg=1400.0, frags_avg=0.9, survival_rate=28.0, xp_avg=380.0) for i in range(2, 6)]
    model = s0h.build_player_baseline(sel, peers)
    r = sn.build_probe_report({
        u'has_vehicle': True, u'compactDescr': 1, u'vehicle_class': u'MT',
        u'gun_present': True, u'gun_avg_damage': 100, u'gun_damage_status': u'ok',
        u'gun_reload_time': 5.0, u'gun_source': u'descriptor',
        u'gun_clip_size': 1, u'gun_is_clip': False,
        u'player_baseline': model,
    })
    text = u'\n'.join(sn.format_log_lines(r))
    _assert(u'player_baseline_summary' in text, 'in')
    print('OK: snapshot')


def test_perf_1000_mock():
    sel = _sel(1, u'MT', 8, 60, win_rate=50.0, damage_avg=1500.0, frags_avg=1.0, survival_rate=30.0, xp_avg=400.0, assist_avg=300.0, spotted_avg=1.0)
    peers = []
    for i in range(2, 1002):
        peers.append(_peer(
            i, u'MT' if i % 5 else u'HT', 8 if i % 3 else 7, 40 + (i % 10),
            win_rate=40.0 + (i % 20), damage_avg=1000.0 + i,
            frags_avg=0.8, survival_rate=25.0, xp_avg=350.0,
            assist_avg=250.0, spotted_avg=1.1, hit_rate=50.0, blocked_avg=100.0,
        ))
    t0 = time.time()
    model = s0h.build_player_baseline(sel, peers)
    elapsed = time.time() - t0
    _assert(model[u'cohort'][u'kind'] in (u'primary_exact_tier', u'fallback_tier_band', u'none'), 'kind')
    _assert(elapsed < 1.0, 'fast')
    print('OK: perf_1000 elapsed=%.4f' % elapsed)


def test_deterministic_metric_order():
    sel = _sel(1, u'TD', 8, 50, win_rate=50.0, damage_avg=2000.0, frags_avg=1.2, hit_rate=55.0, survival_rate=20.0, xp_avg=400.0)
    peers = [_peer(i, u'TD', 8, 40, win_rate=48.0, damage_avg=1900.0, frags_avg=1.1, hit_rate=50.0, survival_rate=18.0, xp_avg=380.0) for i in range(2, 6)]
    m1 = s0h.build_player_baseline(sel, peers)
    m2 = s0h.build_player_baseline(sel, list(reversed(peers)))
    names1 = [x[u'metric'] for x in m1[u'metrics']]
    names2 = [x[u'metric'] for x in m2[u'metrics']]
    _assert(names1 == names2 == list(s0h.ALL_METRICS), 'order')
    print('OK: order')


def test_exception_one_peer_ok():
    sel = _sel(1, u'MT', 8, 50, win_rate=50.0, damage_avg=1500.0)
    peers = [
        u'bad',
        _peer(2, u'MT', 8, 40, win_rate=55.0, damage_avg=1600.0),
        _peer(3, u'MT', 8, 40, win_rate=45.0, damage_avg=1400.0),
        _peer(4, u'MT', 8, 40, win_rate=52.0, damage_avg=1550.0),
    ]
    model = s0h.build_player_baseline(sel, peers)
    _assert(model[u'cohort'][u'peers_eligible'] == 3, 'ok')
    print('OK: bad_peer')


def test_source_scans():
    path = s0h.__file__.replace('.pyc', '.py')
    src = open(path, 'rb').read().lower()
    for bad in (b'import urllib', b'import requests', b'bigworld.fetchurl(', b'open(', b'pickle'):
        _assert(bad not in src, bad)
    for bad in (b'import xvm', b'openwg', b'gameface'):
        _assert(bad not in src, bad)
    mod = os.path.join(
        ROOT, 'src', 'res', 'scripts', 'client', 'gui', 'mods',
        'mod_wormuzz_tank_advisor_probe.py',
    )
    msrc = open(mod, 'rb').read().lower()
    _assert(b'requestdossier(' not in msrc, 'req')
    _assert(b'fetchurl(' not in msrc, 'fetch')
    _assert(b'_session_cache' in msrc, 'cache')
    _assert(b'cleared_on_fini=yes' in msrc, 'clear')
    _assert(b'def fini' in msrc, 'fini')
    _assert(b'cache = cache or {}' not in msrc, 'no_or_empty')
    _assert(b'build_session_vehicle_cache' in msrc, 'scan_fn')
    _assert(b'build_selected_vehicle_baseline' in msrc, 'cohort_fn')
    # no other-player databaseID on getVehicleDossier
    _assert(b'getvehicledossier(int(int_cd))' in msrc.replace(b' ', b'') or b'getvehicledossier(int_cd)' in msrc.replace(b' ', b''), 'local')
    print('OK: scans')


def test_thresholds_documented():
    for k in (
        u'min_selected_battles', u'reliable_selected_battles',
        u'min_baseline_battles', u'min_primary_peers', u'min_fallback_peers',
    ):
        _assert(k in s0h.THRESHOLDS, k)
    print('OK: thresholds')


def main():
    test_confidence_thresholds()
    test_primary_excludes_selected_and_other_class()
    test_low_battles_peer_excluded()
    test_no_dossier_excluded()
    test_fallback_band()
    test_mixed_tier_damage_not_compared()
    test_median_mean_percentile()
    test_delta_percent_zero_median()
    test_metric_relevance_classes()
    test_spg_not_mixed_with_ht()
    test_total_mode_rejected()
    test_insufficient_selected()
    test_unavailable_metric_partial_peers()
    test_zero_raw_not_unknown()
    test_log_and_provenance()
    test_snapshot_integration()
    test_perf_1000_mock()
    test_deterministic_metric_order()
    test_exception_one_peer_ok()
    test_source_scans()
    test_thresholds_documented()
    print('ALL Stage 0H TESTS PASSED')


if __name__ == '__main__':
    main()
