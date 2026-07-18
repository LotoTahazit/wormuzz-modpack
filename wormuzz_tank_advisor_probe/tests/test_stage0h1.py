# -*- coding: utf-8 -*-
"""Stage 0H.1 — session cache lifecycle, scan/cohort split, perf counters."""
from __future__ import print_function
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import stage0h as s0h


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _peer(int_cd, vclass, level, battles, **kw):
    d = {
        u'int_cd': int_cd, u'vehicle_class': vclass, u'level': level,
        u'battles': battles, u'mode': u'random', u'dossier_ok': True,
    }
    d.update(kw)
    return d


def _sel(int_cd, vclass, level, battles, **kw):
    return _peer(int_cd, vclass, level, battles, **kw)


class _FakeInventory(object):
    def __init__(self, vehicles):
        self.vehicles = vehicles
        self.get_vehicles_calls = 0
        self.dossier_calls = []

    def getVehicles(self, _crit):
        self.get_vehicles_calls += 1
        return dict((v[u'int_cd'], v) for v in self.vehicles)

    def getVehicleDossier(self, int_cd):
        self.dossier_calls.append(int_cd)
        return {u'_fake': True, u'int_cd': int_cd}


def _fill_from_list(cache, peers, inventory_counter):
    """Simulate build_session_vehicle_cache without WoT client."""
    inventory_counter[0] += 1
    for p in peers:
        cache.put(p[u'int_cd'], dict(p), from_dossier_read=True)
    cache.vehicles_seen = len(peers)
    cache.dossiers_available = len(peers)
    cache.eligible = sum(1 for p in peers if (p.get(u'battles') or 0) >= 20)
    return len(cache.entries) > 0


def test_empty_cache_identity():
    shared = {}
    c = s0h.BaselineSessionCache(shared)
    _assert(c.entries is shared, 'identity')
    c2 = s0h.BaselineSessionCache(None)
    _assert(isinstance(c2.entries, dict), 'created')
    # empty shared must not be replaced
    c.put(1, _peer(1, u'MT', 8, 40, win_rate=50.0))
    _assert(1 in shared, 'wrote_into_shared')
    print('OK: empty_cache_identity')


def test_no_cache_or_empty_pattern():
    path = s0h.__file__.replace('.pyc', '.py')
    src = open(path, 'rb').read()
    _assert(b'cache = cache or {}' not in src, 'stage0h')
    _assert(b'entries is None' in src, 'none_check')
    mod = os.path.join(
        ROOT, 'src', 'res', 'scripts', 'client', 'gui', 'mods',
        'mod_wormuzz_tank_advisor_probe.py',
    )
    msrc = open(mod, 'rb').read()
    _assert(b'cache = cache or {}' not in msrc, 'mod')
    print('OK: no_or_empty')


def test_initial_then_reuse_call_counts():
    peers = [
        _peer(i, u'MT', 8, 40, win_rate=50.0 + i, damage_avg=1500.0, frags_avg=1.0,
              survival_rate=30.0, xp_avg=400.0)
        for i in range(2, 12)
    ]
    inv = [0]
    cache = s0h.BaselineSessionCache()
    cache.begin_query()
    _assert(cache.state == s0h.CACHE_UNINITIALIZED, 'uninit')
    ok = cache.ensure_built(lambda c: _fill_from_list(c, peers, inv))
    _assert(ok and cache.state == s0h.CACHE_READY, 'ready')
    _assert(inv[0] == 1, 'one_scan')
    _assert(cache.inventory_scans == 1, 'inv1')
    _assert(cache.dossiers_read == len(peers), 'dossiers')
    _assert(cache.cache_misses == len(peers), 'misses')
    _assert(cache.cache_hits == 0, 'hits0')
    sel = _sel(1, u'MT', 8, 50, win_rate=55.0, damage_avg=1600.0, frags_avg=1.1,
               survival_rate=32.0, xp_avg=420.0)
    m1 = s0h.build_selected_vehicle_baseline(sel, cache, perf=cache.perf_dict())
    _assert(m1[u'cohort'][u'selected_excluded'] is True or 1 not in [
        p.get(u'int_cd') for p in peers
    ], 'excl')
    # second query — reuse
    cache.begin_query()
    ok2 = cache.ensure_built(lambda c: _fill_from_list(c, peers, inv))
    _assert(ok2, 'reuse_ok')
    _assert(inv[0] == 1, 'no_second_scan')
    _assert(cache.inventory_scans == 0, 'inv0')
    _assert(cache.dossiers_read == 0, 'dossiers0')
    _assert(cache.phase == u'cache_reuse', 'phase')
    m2 = s0h.build_selected_vehicle_baseline(sel, cache)
    perf = cache.perf_dict()
    _assert(perf[u'cache_hits'] > 0, 'hits')
    _assert(perf[u'cache_misses'] == 0, 'miss0')
    _assert(m1[u'cohort'][u'kind'] == m2[u'cohort'][u'kind'], 'kind')
    _assert(m1[u'cohort'][u'peers_eligible'] == m2[u'cohort'][u'peers_eligible'], 'elig')
    print('OK: initial_reuse_counts')


def test_selected_change_keeps_cache():
    peers = [_peer(i, u'HT', 8, 40, win_rate=50.0, damage_avg=2000.0, survival_rate=40.0,
                   frags_avg=1.0, xp_avg=500.0) for i in range(10, 20)]
    inv = [0]
    cache = s0h.BaselineSessionCache()
    cache.begin_query()
    cache.ensure_built(lambda c: _fill_from_list(c, peers, inv))
    entries_id = id(cache.entries)
    cache.begin_query()
    cache.ensure_built(lambda c: _fill_from_list(c, peers, inv))
    sel_a = _sel(100, u'HT', 8, 50, win_rate=60.0, damage_avg=2200.0, survival_rate=45.0,
                 frags_avg=1.2, xp_avg=550.0)
    sel_b = _sel(101, u'HT', 8, 50, win_rate=40.0, damage_avg=1800.0, survival_rate=35.0,
                 frags_avg=0.8, xp_avg=450.0)
    # inject selected into cache as peer baseline (stale), fresh selected differs
    cache.entries[100] = _peer(100, u'HT', 8, 40, win_rate=10.0, damage_avg=100.0,
                               survival_rate=10.0, frags_avg=0.1, xp_avg=100.0)
    m_a = s0h.build_selected_vehicle_baseline(sel_a, cache)
    by = {x[u'metric']: x for x in m_a[u'metrics']}
    _assert(by[u'win_rate'][u'selected_value'] == 60.0, 'fresh_selected')
    _assert(id(cache.entries) == entries_id, 'same_entries')
    cache.begin_query()
    m_b = s0h.build_selected_vehicle_baseline(sel_b, cache)
    _assert(m_b[u'selected'][u'int_cd'] == 101, 'sel_b')
    _assert(inv[0] == 1, 'still_one_scan')
    print('OK: selected_change')


def test_intcd_key_normalization():
    cache = s0h.BaselineSessionCache()
    cache.put(42, _peer(42, u'MT', 6, 30))
    _assert(cache.get(42) is not None, 'int')
    cache.begin_query()
    # string key must normalize — no duplicate
    cache.put(u'42', _peer(42, u'MT', 6, 31, win_rate=1.0))
    _assert(len(cache.entries) == 1, 'no_dup')
    _assert(normalize_ok(cache), 'keys_int')
    print('OK: intcd_key')


def normalize_ok(cache):
    for k in cache.entries:
        if type(k) is not int:
            return False
    return True


def test_cache_scalars_only():
    class VehicleItem(object):
        pass

    class VehicleDossier(object):
        pass

    cache = s0h.BaselineSessionCache()
    snap = _peer(1, u'LT', 5, 25, win_rate=50.0)
    cache.put(1, snap)
    for k, v in cache.entries.items():
        _assert(isinstance(k, int), 'k')
        _assert(isinstance(v, dict), 'v')
        for vv in v.values():
            _assert(not isinstance(vv, VehicleItem), 'no_item')
            _assert(not isinstance(vv, VehicleDossier), 'no_dos')
            _assert(not callable(vv), 'no_call')
    blob = repr(cache.entries).lower()
    for bad in (u'nickname', u'accountdbid', u'databaseid', u'token'):
        _assert(bad not in blob, bad)
    print('OK: scalars_only')


def test_fini_clears_and_new_session():
    cache = s0h.BaselineSessionCache()
    inv = [0]
    peers = [_peer(i, u'TD', 8, 40, win_rate=50.0, damage_avg=2000.0, frags_avg=1.0,
                   hit_rate=50.0, survival_rate=20.0, xp_avg=400.0) for i in range(2, 8)]
    cache.begin_query()
    cache.ensure_built(lambda c: _fill_from_list(c, peers, inv))
    _assert(len(cache.entries) > 0, 'filled')
    cache.clear()
    _assert(cache.state == s0h.CACHE_UNINITIALIZED, 'uninit')
    _assert(len(cache.entries) == 0, 'empty')
    cache.begin_query()
    cache.ensure_built(lambda c: _fill_from_list(c, peers, inv))
    _assert(inv[0] == 2, 'new_session_scan')
    print('OK: fini_clear')


def test_state_machine_and_building_guard():
    peers = [_peer(i, u'MT', 8, 40, win_rate=50.0, damage_avg=1500.0) for i in range(2, 6)]
    inv = [0]
    cache = s0h.BaselineSessionCache()
    states = []

    def slow_build(c):
        states.append(c.state)
        # reentrant ensure during building
        nested = c.ensure_built(lambda cc: _fill_from_list(cc, peers, inv))
        _assert(nested is False, 'no_nested')
        return _fill_from_list(c, peers, inv)

    cache.begin_query()
    _assert(cache.state == s0h.CACHE_UNINITIALIZED, 'u')
    ok = cache.ensure_built(slow_build)
    _assert(ok and cache.state == s0h.CACHE_READY, 'r')
    _assert(inv[0] == 1, 'one')
    _assert(s0h.CACHE_BUILDING in states, 'saw_building')
    print('OK: state_guard')


def test_failed_no_infinite_retry():
    inv = [0]

    def fail_build(c):
        inv[0] += 1
        return False

    cache = s0h.BaselineSessionCache()
    cache.begin_query()
    _assert(cache.ensure_built(fail_build) is False, 'f1')
    _assert(cache.state == s0h.CACHE_FAILED, 'failed')
    cache.begin_query()
    _assert(cache.ensure_built(fail_build) is False, 'f2_retry')
    _assert(inv[0] == 2, 'one_retry')
    cache.begin_query()
    _assert(cache.ensure_built(fail_build) is False, 'f3')
    _assert(inv[0] == 2, 'no_more')
    print('OK: failed_retry')


def test_partial_cache_honest():
    inv = [0]

    def partial(c):
        inv[0] += 1
        c.put(1, _peer(1, u'MT', 8, 40, win_rate=50.0))
        return False  # report failure despite partial fill

    cache = s0h.BaselineSessionCache()
    cache.begin_query()
    ok = cache.ensure_built(partial)
    _assert(ok is False, 'not_ready')
    _assert(cache.state == s0h.CACHE_FAILED, 'failed')
    _assert(len(cache.entries) == 1, 'partial_kept')
    cache.begin_query()
    cache.ensure_built(partial)  # one retry
    _assert(inv[0] == 2, 'retry_once')
    print('OK: partial')


def test_cohort_identical_to_direct():
    sel = _sel(1, u'MT', 8, 50, win_rate=55.0, damage_avg=1600.0, frags_avg=1.1,
               survival_rate=32.0, xp_avg=420.0, assist_avg=300.0, spotted_avg=1.2)
    peers = [
        _peer(i, u'MT', 8, 40, win_rate=50.0 + i, damage_avg=1400.0 + i * 10,
              frags_avg=1.0, survival_rate=30.0, xp_avg=400.0, assist_avg=280.0, spotted_avg=1.0)
        for i in range(2, 8)
    ]
    direct = s0h.build_player_baseline(sel, peers)
    cache = s0h.BaselineSessionCache()
    for p in peers:
        cache.entries[p[u'int_cd']] = dict(p)
    cache.state = s0h.CACHE_READY
    cache.begin_query()
    via = s0h.build_selected_vehicle_baseline(sel, cache)
    _assert(direct[u'cohort'][u'kind'] == via[u'cohort'][u'kind'], 'kind')
    _assert(direct[u'cohort'][u'peers_eligible'] == via[u'cohort'][u'peers_eligible'], 'pe')
    dby = {m[u'metric']: m for m in direct[u'metrics']}
    vby = {m[u'metric']: m for m in via[u'metrics']}
    for name in s0h.ALL_METRICS:
        _assert(dby[name][u'peer_median'] == vby[name][u'peer_median'], 'med_' + name)
        _assert(dby[name][u'peer_mean'] == vby[name][u'peer_mean'], 'mean_' + name)
        _assert(dby[name][u'percentile'] == vby[name][u'percentile'], 'pct_' + name)
    print('OK: cohort_identical')


def test_thresholds_unchanged():
    _assert(s0h.THRESHOLDS[u'min_selected_battles'] == 20, 'min_sel')
    _assert(s0h.THRESHOLDS[u'reliable_selected_battles'] == 50, 'rel')
    _assert(s0h.THRESHOLDS[u'min_baseline_battles'] == 20, 'min_base')
    _assert(s0h.THRESHOLDS[u'min_primary_peers'] == 3, 'prim')
    _assert(s0h.THRESHOLDS[u'min_fallback_peers'] == 5, 'fb')
    _assert(u'win_rate' in s0h.MIXED_TIER_OK_METRICS, 'mixed')
    print('OK: thresholds')


def test_perf_1000_call_counts_not_wallclock():
    peers = []
    for i in range(2, 1002):
        peers.append(_peer(
            i, u'MT', 8, 40, win_rate=40.0 + (i % 20), damage_avg=1000.0 + i,
            frags_avg=0.8, survival_rate=25.0, xp_avg=350.0,
        ))
    inv = [0]
    cache = s0h.BaselineSessionCache()
    t0 = time.time()
    cache.begin_query()
    cache.ensure_built(lambda c: _fill_from_list(c, peers, inv))
    t_scan = time.time() - t0
    sel = _sel(1, u'MT', 8, 60, win_rate=50.0, damage_avg=1500.0, frags_avg=1.0,
               survival_rate=30.0, xp_avg=400.0)
    s0h.build_selected_vehicle_baseline(sel, cache)
    t1 = time.time()
    cache.begin_query()
    cache.ensure_built(lambda c: _fill_from_list(c, peers, inv))
    s0h.build_selected_vehicle_baseline(sel, cache)
    t_reuse = time.time() - t1
    _assert(inv[0] == 1, 'one_scan')
    _assert(cache.dossiers_read == 0, 'no_dossier_reuse')
    _assert(cache.inventory_scans == 0, 'no_inv_reuse')
    _assert(cache.cache_hits > 0 and cache.cache_misses == 0, 'reuse_counters')
    # soft check only — call counts are the contract
    _assert(t_reuse < t_scan + 1.0, 'reuse_not_slower_absurd')
    print('OK: perf_1000 inv=%s scan=%.4f reuse=%.4f' % (inv[0], t_scan, t_reuse))


def test_source_scans_clean():
    path = s0h.__file__.replace('.pyc', '.py')
    src = open(path, 'rb').read().lower()
    for bad in (b'import urllib', b'import requests', b'bigworld.fetchurl(', b'pickle'):
        _assert(bad not in src, bad)
    for bad in (b'import xvm', b'openwg', b'gameface'):
        _assert(bad not in src, bad)
    # no disk write of cache
    _assert(b'open(' not in src, 'no_open')
    mod = os.path.join(
        ROOT, 'src', 'res', 'scripts', 'client', 'gui', 'mods',
        'mod_wormuzz_tank_advisor_probe.py',
    )
    msrc = open(mod, 'rb').read().lower()
    _assert(b'persistent_storage=no' in msrc, 'persist')
    _assert(b'requestdossier(' not in msrc, 'req')
    print('OK: scans_clean')


def test_perf_log_semantics():
    cache = s0h.BaselineSessionCache()
    peers = [_peer(i, u'HT', 8, 40, win_rate=50.0, damage_avg=2000.0, survival_rate=40.0,
                   frags_avg=1.0, xp_avg=500.0) for i in range(2, 6)]
    inv = [0]
    cache.begin_query()
    cache.ensure_built(lambda c: _fill_from_list(c, peers, inv))
    sel = _sel(1, u'HT', 8, 50, win_rate=55.0, damage_avg=2100.0, survival_rate=42.0,
               frags_avg=1.1, xp_avg=520.0)
    model = s0h.build_selected_vehicle_baseline(sel, cache)
    text = u'\n'.join(s0h.format_stage0h_log_lines(model))
    _assert(u'phase=initial_scan' in text, 'init_phase')
    _assert(u'inventory_scans=1' in text, 'inv')
    cache.begin_query()
    cache.ensure_built(lambda c: False)
    model2 = s0h.build_selected_vehicle_baseline(sel, cache)
    text2 = u'\n'.join(s0h.format_stage0h_log_lines(model2))
    _assert(u'phase=cache_reuse' in text2, 'reuse_phase')
    _assert(u'inventory_scans=0' in text2, 'inv0')
    _assert(u'dossiers_read=0' in text2, 'dr0')
    _assert(u'cache_hits=' in text2 and u'cache_misses=0' in text2, 'hits')
    print('OK: perf_log')


def main():
    test_empty_cache_identity()
    test_no_cache_or_empty_pattern()
    test_initial_then_reuse_call_counts()
    test_selected_change_keeps_cache()
    test_intcd_key_normalization()
    test_cache_scalars_only()
    test_fini_clears_and_new_session()
    test_state_machine_and_building_guard()
    test_failed_no_infinite_retry()
    test_partial_cache_honest()
    test_cohort_identical_to_direct()
    test_thresholds_unchanged()
    test_perf_1000_call_counts_not_wallclock()
    test_source_scans_clean()
    test_perf_log_semantics()
    print('ALL Stage 0H.1 OK')


if __name__ == '__main__':
    main()
