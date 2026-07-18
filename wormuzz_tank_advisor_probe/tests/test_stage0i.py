# -*- coding: utf-8 -*-
"""Stage 0I — vehicle fit signal tests (deterministic, no UI advice)."""
from __future__ import print_function
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import stage0i as s0i
from core import stage0h as s0h
from core import snapshot as sn


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _m(name, percentile, relevant=True, status=u'ok', peer_count=5, delta_pct=10.0):
    return {
        u'metric': name,
        u'relevant': relevant,
        u'status': status,
        u'peer_count': peer_count,
        u'percentile': percentile,
        u'delta_percent': delta_pct,
        u'selected_value': 1.0,
        u'peer_median': 1.0,
    }


def _baseline(battles, vclass=u'HT', cohort=u'primary_exact_tier',
              comp_conf=u'reliable', metrics=None, tier_mixed=False):
    return {
        u'status': u'ok',
        u'selected': {
            u'int_cd': 1,
            u'vehicle_class': vclass,
            u'level': 8,
            u'battles': battles,
            u'sample_confidence': (
                u'insufficient' if battles < 20 else (
                    u'limited' if battles < 50 else u'reliable'
                )
            ),
        },
        u'cohort': {
            u'kind': cohort,
            u'tier_mixed': tier_mixed,
            u'confidence': (
                u'limited' if cohort == u'fallback_tier_band' else (
                    u'insufficient' if cohort == u'none' else u'reliable'
                )
            ),
            u'selected_excluded': True,
        },
        u'metrics': metrics or [],
        u'comparison_confidence': comp_conf,
        u'reason': u'ok',
    }


def _ht_perf(pos=None, neg=None, neu=None, wr=None):
    """Build HT-relevant metric rows. pos/neg/neu are percentile maps."""
    pos = pos or {}
    neg = neg or {}
    neu = neu or {}
    rows = []
    defaults = {
        u'damage_avg': 50, u'frags_avg': 50, u'survival_rate': 50,
        u'xp_avg': 50, u'win_rate': 50, u'blocked_avg': 50,
        u'assist_avg': 50, u'spotted_avg': 50, u'hit_rate': 50,
    }
    defaults.update(neu)
    defaults.update(pos)
    defaults.update(neg)
    # apply polarity overrides last for listed keys
    for k, v in pos.items():
        defaults[k] = v
    for k, v in neg.items():
        defaults[k] = v
    relevant = {
        u'damage_avg': True, u'frags_avg': True, u'survival_rate': True,
        u'xp_avg': True, u'win_rate': True, u'blocked_avg': True,
        u'assist_avg': False, u'spotted_avg': False, u'hit_rate': False,
    }
    for name, pct in defaults.items():
        rows.append(_m(name, pct, relevant=relevant.get(name, True)))
    if wr is not None:
        for r in rows:
            if r[u'metric'] == u'win_rate':
                r[u'percentile'] = wr
    return rows


def test_battles_0_unknown():
    fit = s0i.build_vehicle_fit(_baseline(0, metrics=_ht_perf(pos={u'damage_avg': 90})))
    _assert(fit[u'signal'] == u'unknown', 'sig')
    _assert(fit[u'status'] == u'insufficient_data', 'st')
    _assert(u'selected_sample_below_20' in fit[u'reason_codes'], 'rc')
    print('OK: battles_0')


def test_battles_19_unknown():
    fit = s0i.build_vehicle_fit(_baseline(19, metrics=_ht_perf(pos={u'damage_avg': 90})))
    _assert(fit[u'signal'] == u'unknown', 'sig')
    print('OK: battles_19')


def test_battles_20_limited():
    metrics = _ht_perf(pos={u'damage_avg': 80, u'blocked_avg': 80, u'survival_rate': 75})
    fit = s0i.build_vehicle_fit(_baseline(20, comp_conf=u'limited', metrics=metrics))
    _assert(fit[u'signal'] != u'unknown', 'gated')
    _assert(fit[u'confidence'] == u'limited', 'conf')
    _assert(fit[u'signal'] != u'strong_fit', 'no_strong')
    print('OK: battles_20_limited')


def test_battles_49_limited():
    metrics = _ht_perf(pos={u'damage_avg': 80, u'blocked_avg': 80, u'survival_rate': 75})
    fit = s0i.build_vehicle_fit(_baseline(49, comp_conf=u'reliable', metrics=metrics))
    _assert(fit[u'confidence'] == u'limited', 'conf')
    _assert(fit[u'signal'] != u'strong_fit', 'no_strong')
    print('OK: battles_49')


def test_battles_50_reliable():
    metrics = _ht_perf(pos={
        u'damage_avg': 80, u'blocked_avg': 80, u'survival_rate': 75, u'frags_avg': 72,
    })
    fit = s0i.build_vehicle_fit(_baseline(50, comp_conf=u'reliable', metrics=metrics))
    _assert(fit[u'confidence'] == u'reliable', 'conf')
    _assert(fit[u'signal'] == u'strong_fit', 'strong')
    print('OK: battles_50_reliable')


def test_comparison_insufficient():
    fit = s0i.build_vehicle_fit(_baseline(50, comp_conf=u'insufficient', metrics=_ht_perf()))
    _assert(fit[u'signal'] == u'unknown', 'sig')
    _assert(u'comparison_insufficient' in fit[u'reason_codes'], 'rc')
    print('OK: comparison_insufficient')


def test_cohort_none():
    fit = s0i.build_vehicle_fit(_baseline(
        50, cohort=u'none', comp_conf=u'reliable', metrics=_ht_perf(),
    ))
    _assert(fit[u'signal'] == u'unknown', 'sig')
    _assert(u'cohort_none' in fit[u'reason_codes'], 'rc')
    print('OK: cohort_none')


def test_fallback_no_strong():
    metrics = _ht_perf(pos={
        u'damage_avg': 85, u'blocked_avg': 85, u'survival_rate': 85, u'frags_avg': 85,
    })
    # absolute metrics may be skipped in real 0H; keep rates usable
    for r in metrics:
        if r[u'metric'] in (u'damage_avg', u'frags_avg', u'blocked_avg', u'xp_avg'):
            r[u'status'] = u'tier_mixed_not_comparable'
            r[u'percentile'] = None
    # only survival + win rates usable — ensure enough for possible but not strong via rates
    fit = s0i.build_vehicle_fit(_baseline(
        60, cohort=u'fallback_tier_band', comp_conf=u'reliable',
        metrics=metrics, tier_mixed=True,
    ))
    _assert(fit[u'confidence'] == u'limited', 'conf')
    _assert(fit[u'signal'] not in (u'strong_fit', u'strong_mismatch'), 'no_strong')
    _assert(u'fallback_limited' in fit[u'reason_codes'], 'rc')
    print('OK: fallback_no_strong')


def test_one_positive_damage_neutral():
    metrics = _ht_perf(pos={u'damage_avg': 80})
    fit = s0i.build_vehicle_fit(_baseline(60, metrics=metrics))
    _assert(fit[u'signal'] == u'neutral', 'sig')
    print('OK: one_positive')


def test_one_negative_winrate_neutral():
    metrics = _ht_perf(wr=20)
    fit = s0i.build_vehicle_fit(_baseline(60, metrics=metrics))
    _assert(fit[u'signal'] == u'neutral', 'sig')
    _assert(u'win_rate_not_decisive' in fit[u'reason_codes'], 'rc')
    print('OK: one_neg_wr')


def test_win_rate_alone_never_decisive():
    metrics = _ht_perf(wr=95)
    fit = s0i.build_vehicle_fit(_baseline(80, metrics=metrics))
    _assert(fit[u'signal'] not in (u'strong_fit', u'possible_fit'), 'no_fit')
    print('OK: wr_alone')


def test_three_positive_strong_fit():
    metrics = _ht_perf(pos={
        u'damage_avg': 80, u'blocked_avg': 80, u'survival_rate': 80,
    })
    fit = s0i.build_vehicle_fit(_baseline(60, metrics=metrics))
    _assert(fit[u'signal'] == u'strong_fit', 'sig')
    _assert(u'reliable_multi_metric_positive' in fit[u'reason_codes'], 'rc')
    print('OK: strong_fit')


def test_three_negative_strong_mismatch():
    metrics = _ht_perf(neg={
        u'damage_avg': 20, u'blocked_avg': 20, u'survival_rate': 20,
    })
    fit = s0i.build_vehicle_fit(_baseline(60, metrics=metrics))
    _assert(fit[u'signal'] == u'strong_mismatch', 'sig')
    print('OK: strong_mismatch')


def test_limited_possible_fit():
    metrics = _ht_perf(pos={
        u'damage_avg': 80, u'blocked_avg': 80, u'survival_rate': 55,
    })
    fit = s0i.build_vehicle_fit(_baseline(40, comp_conf=u'limited', metrics=metrics))
    _assert(fit[u'signal'] == u'possible_fit', 'sig')
    _assert(fit[u'signal'] != u'strong_fit', 'no_strong')
    print('OK: limited_possible_fit')


def test_limited_possible_mismatch():
    metrics = _ht_perf(neg={
        u'damage_avg': 20, u'blocked_avg': 20, u'survival_rate': 50,
    })
    fit = s0i.build_vehicle_fit(_baseline(40, comp_conf=u'limited', metrics=metrics))
    _assert(fit[u'signal'] == u'possible_mismatch', 'sig')
    print('OK: limited_possible_mismatch')


def test_mixed_2_and_2():
    metrics = _ht_perf(
        pos={u'damage_avg': 80, u'frags_avg': 80},
        neg={u'blocked_avg': 20, u'survival_rate': 20},
    )
    fit = s0i.build_vehicle_fit(_baseline(70, metrics=metrics))
    _assert(fit[u'signal'] == u'mixed', 'sig')
    _assert(fit[u'status'] == u'mixed', 'st')
    print('OK: mixed')


def test_unavailable_skipped():
    metrics = _ht_perf(pos={u'damage_avg': 80, u'blocked_avg': 80})
    for r in metrics:
        if r[u'metric'] == u'survival_rate':
            r[u'status'] = u'unavailable'
            r[u'percentile'] = None
    fit = s0i.build_vehicle_fit(_baseline(60, metrics=metrics))
    skipped = [s[u'metric'] for s in fit[u'metrics_skipped']]
    _assert(u'survival_rate' in skipped, 'skip')
    print('OK: unavailable_skipped')


def test_irrelevant_skipped():
    metrics = _ht_perf()
    for r in metrics:
        if r[u'metric'] == u'hit_rate':
            r[u'relevant'] = False
            r[u'percentile'] = 90
            r[u'status'] = u'ok'
    fit = s0i.build_vehicle_fit(_baseline(60, metrics=metrics))
    skipped = [s for s in fit[u'metrics_skipped'] if s[u'metric'] == u'hit_rate']
    _assert(skipped and skipped[0][u'reason'] == u'irrelevant', 'irr')
    print('OK: irrelevant')


def test_mixed_tier_absolute_skipped():
    metrics = _ht_perf(pos={u'survival_rate': 80, u'win_rate': 80})
    for r in metrics:
        if r[u'metric'] == u'damage_avg':
            r[u'status'] = u'tier_mixed_not_comparable'
            r[u'percentile'] = None
    fit = s0i.build_vehicle_fit(_baseline(
        60, cohort=u'fallback_tier_band', metrics=metrics, tier_mixed=True,
    ))
    reasons = [s[u'reason'] for s in fit[u'metrics_skipped'] if s[u'metric'] == u'damage_avg']
    _assert(u'tier_mixed_not_comparable' in reasons, 'tm')
    print('OK: mixed_tier_skip')


def test_insufficient_core_metrics():
    # SPG: only damage usable, assist missing
    metrics = [
        _m(u'damage_avg', 80, relevant=True),
        _m(u'assist_avg', None, relevant=False, status=u'unavailable', peer_count=0),
        _m(u'win_rate', 50, relevant=True),
        _m(u'frags_avg', 50, relevant=True),
        _m(u'survival_rate', 50, relevant=True),
        _m(u'xp_avg', 50, relevant=True),
    ]
    fit = s0i.build_vehicle_fit(_baseline(60, vclass=u'SPG', metrics=metrics))
    _assert(u'insufficient_core_metrics' in fit[u'reason_codes'], 'rc')
    _assert(fit[u'confidence'] != u'reliable' or fit[u'signal'] == u'unknown', 'down')
    print('OK: insufficient_core')


def test_class_keys():
    _assert(s0i.CLASS_KEY_METRICS[u'HT'] == (u'damage_avg', u'blocked_avg', u'survival_rate'), 'ht')
    _assert(s0i.CLASS_KEY_METRICS[u'MT'][1] == u'assist_avg', 'mt')
    _assert(u'spotted_avg' in s0i.CLASS_KEY_METRICS[u'LT'], 'lt')
    _assert(u'hit_rate' in s0i.CLASS_KEY_METRICS[u'TD'], 'td')
    _assert(u'damage_avg' in s0i.CLASS_KEY_METRICS[u'SPG'], 'spg')
    print('OK: class_keys')


def test_spg_missing_assist():
    metrics = [
        _m(u'damage_avg', 75, relevant=True),
        _m(u'assist_avg', None, relevant=False, status=u'unavailable', peer_count=0),
        _m(u'win_rate', 55, relevant=True),
        _m(u'frags_avg', 55, relevant=True),
        _m(u'survival_rate', 55, relevant=True),
        _m(u'xp_avg', 55, relevant=True),
    ]
    fit = s0i.build_vehicle_fit(_baseline(55, vclass=u'SPG', metrics=metrics))
    skipped = [s[u'metric'] for s in fit[u'metrics_skipped']]
    _assert(u'assist_avg' in skipped, 'assist_skip')
    _assert(fit[u'signal'] != u'strong_fit', 'no_strong')
    print('OK: spg_assist')


def test_percentile_boundaries():
    _assert(s0i.classify_percentile(30) == u'negative', '30')
    _assert(s0i.classify_percentile(70) == u'positive', '70')
    _assert(s0i.classify_percentile(40) == u'neutral', '40')
    _assert(s0i.classify_percentile(60) == u'neutral', '60')
    _assert(s0i.classify_percentile(35) == u'weak_neutral', '35')
    _assert(s0i.classify_percentile(65) == u'weak_neutral', '65')
    print('OK: percentile_bounds')


def test_deterministic_equal():
    metrics = _ht_perf(pos={u'damage_avg': 80, u'blocked_avg': 80})
    b = _baseline(60, metrics=metrics)
    a = s0i.build_vehicle_fit(b)
    c = s0i.build_vehicle_fit(b)
    _assert(a[u'signal'] == c[u'signal'], 'sig')
    _assert(a[u'reason_codes'] == c[u'reason_codes'], 'rc')
    print('OK: deterministic')


def test_reason_codes_stable():
    metrics = _ht_perf(pos={u'damage_avg': 80, u'blocked_avg': 80, u'survival_rate': 80})
    fit = s0i.build_vehicle_fit(_baseline(60, metrics=metrics))
    for code in fit[u'reason_codes']:
        _assert(isinstance(code, (str, unicode)), 'type')
        _assert(u' ' not in code, 'space')
    print('OK: reason_stable')


def test_no_hidden_score():
    metrics = _ht_perf(pos={u'damage_avg': 80, u'blocked_avg': 80, u'survival_rate': 80})
    fit = s0i.build_vehicle_fit(_baseline(60, metrics=metrics))
    _assert(not s0i.has_hidden_score(fit), 'score')
    print('OK: no_score')


def test_log_and_audit():
    metrics = _ht_perf(pos={u'damage_avg': 80, u'blocked_avg': 80, u'survival_rate': 80})
    fit = s0i.build_vehicle_fit(_baseline(60, metrics=metrics))
    text = u'\n'.join(s0i.format_stage0i_log_lines(fit))
    _assert(u'vehicle_fit_summary' in text, 'sum')
    _assert(u'vehicle_fit_evidence' in text, 'ev')
    _assert(u'final_user_advice=no' in text, 'adv')
    _assert(u'ai=no' in text and u'global_benchmark=no' in text, 'prov')
    _assert(not s0i.log_has_pii(text), 'pii')
    _assert(not s0i.log_has_forbidden_advice(text), 'forbid')
    _assert(u'играй' not in text.lower(), 'play')
    print('OK: log_audit')


def test_snapshot_integration():
    metrics = _ht_perf(pos={u'damage_avg': 80, u'blocked_avg': 80})
    fit = s0i.build_vehicle_fit(_baseline(60, metrics=metrics))
    r = sn.build_probe_report({
        u'has_vehicle': True, u'compactDescr': 1, u'vehicle_class': u'HT',
        u'gun_present': True, u'gun_avg_damage': 100, u'gun_damage_status': u'ok',
        u'gun_reload_time': 5.0, u'gun_source': u'descriptor',
        u'gun_clip_size': 1, u'gun_is_clip': False,
        u'vehicle_fit': fit,
    })
    text = u'\n'.join(sn.format_log_lines(r))
    _assert(u'vehicle_fit_summary' in text, 'in')
    print('OK: snapshot')


def test_fixture_6_battles():
    metrics = _ht_perf(pos={
        u'damage_avg': 90, u'blocked_avg': 90, u'survival_rate': 90, u'win_rate': 90,
    })
    fit = s0i.build_vehicle_fit(_baseline(6, metrics=metrics))
    _assert(fit[u'signal'] == u'unknown' and fit[u'status'] == u'insufficient_data', 'f')
    print('OK: fixture_6')


def test_fixture_47_high_wr_weak_damage():
    metrics = _ht_perf(
        pos={u'win_rate': 85, u'survival_rate': 80},
        neg={u'damage_avg': 20, u'frags_avg': 25},
    )
    fit = s0i.build_vehicle_fit(_baseline(47, comp_conf=u'limited', metrics=metrics))
    _assert(fit[u'confidence'] == u'limited', 'conf')
    _assert(fit[u'signal'] in (u'mixed', u'neutral', u'possible_mismatch'), 'sig')
    _assert(fit[u'signal'] != u'strong_fit', 'no_strong')
    print('OK: fixture_47')


def test_fixture_59_strong_possible():
    metrics = _ht_perf(pos={
        u'damage_avg': 80, u'blocked_avg': 78, u'survival_rate': 75, u'frags_avg': 72,
    })
    fit = s0i.build_vehicle_fit(_baseline(59, metrics=metrics))
    _assert(fit[u'signal'] == u'strong_fit', 'strong')
    print('OK: fixture_59')


def test_fixture_73_mixed():
    metrics = _ht_perf(
        pos={u'frags_avg': 80, u'survival_rate': 55},
        neg={u'damage_avg': 25, u'blocked_avg': 50},
    )
    # damage neg, frags pos, blocked neutral, survival weak/neutral → need 2+2
    metrics = _ht_perf(
        pos={u'frags_avg': 80, u'xp_avg': 75},
        neg={u'damage_avg': 20, u'blocked_avg': 25},
    )
    fit = s0i.build_vehicle_fit(_baseline(73, metrics=metrics))
    _assert(fit[u'signal'] == u'mixed', 'mixed')
    _assert(fit[u'signal'] not in (u'strong_fit', u'strong_mismatch'), 'no_strong')
    print('OK: fixture_73')


def test_fixture_spg_no_cohort():
    fit = s0i.build_vehicle_fit(_baseline(
        55, vclass=u'SPG', cohort=u'none', comp_conf=u'insufficient',
        metrics=[_m(u'damage_avg', 80)],
    ))
    _assert(fit[u'signal'] == u'unknown', 'unk')
    print('OK: fixture_spg')


def test_source_scans():
    path = s0i.__file__.replace('.pyc', '.py')
    src = open(path, 'rb').read().lower()
    for bad in (b'import urllib', b'import requests', b'import openai', b'fetchurl('):
        _assert(bad not in src, bad)
    for bad in (b'import xvm', b'import openwg', b'import gameface'):
        _assert(bad not in src, bad)
    _assert(b'open(' not in src, 'no_open')
    raw = open(path, 'rb').read()
    _assert(b'no_final_user_advice' in raw, 'flag')
    # wn8/wtr may appear only as forbidden markers, never as computation
    _assert(b'wn8(' not in src and b'wtr(' not in src, 'no_rating_call')
    fit = s0i.build_vehicle_fit(_baseline(60, metrics=_ht_perf(
        neg={u'damage_avg': 20, u'blocked_avg': 20, u'survival_rate': 20},
    )))
    text = u'\n'.join(s0i.format_stage0i_log_lines(fit))
    _assert(u'не играй' not in text.lower(), 'no_play')
    _assert(u'плохо' not in text.lower(), 'no_insult')
    _assert(u'wn8' not in text.lower() and u'wtr' not in text.lower(), 'no_rating_log')
    print('OK: scans')


def test_cache_reuse_untouched():
    # Stage 0H.1 API still present; fit does not touch session cache
    c = s0h.BaselineSessionCache()
    _assert(c.state == s0h.CACHE_UNINITIALIZED, 'state')
    src = open(s0i.__file__.replace('.pyc', '.py'), 'rb').read()
    _assert(b'BaselineSessionCache' not in src, 'no_cache_touch')
    _assert(b'getVehicles' not in src, 'no_inv')
    print('OK: cache_untouched')


def test_future_copy_documented():
    _assert(u'strong_mismatch' in s0i.FUTURE_USER_COPY, 'doc')
    _assert(u'сложнее' in s0i.FUTURE_USER_COPY[u'strong_mismatch'], 'txt')
    print('OK: future_copy')


def main():
    test_battles_0_unknown()
    test_battles_19_unknown()
    test_battles_20_limited()
    test_battles_49_limited()
    test_battles_50_reliable()
    test_comparison_insufficient()
    test_cohort_none()
    test_fallback_no_strong()
    test_one_positive_damage_neutral()
    test_one_negative_winrate_neutral()
    test_win_rate_alone_never_decisive()
    test_three_positive_strong_fit()
    test_three_negative_strong_mismatch()
    test_limited_possible_fit()
    test_limited_possible_mismatch()
    test_mixed_2_and_2()
    test_unavailable_skipped()
    test_irrelevant_skipped()
    test_mixed_tier_absolute_skipped()
    test_insufficient_core_metrics()
    test_class_keys()
    test_spg_missing_assist()
    test_percentile_boundaries()
    test_deterministic_equal()
    test_reason_codes_stable()
    test_no_hidden_score()
    test_log_and_audit()
    test_snapshot_integration()
    test_fixture_6_battles()
    test_fixture_47_high_wr_weak_damage()
    test_fixture_59_strong_possible()
    test_fixture_73_mixed()
    test_fixture_spg_no_cohort()
    test_source_scans()
    test_cache_reuse_untouched()
    test_future_copy_documented()
    print('ALL Stage 0I TESTS PASSED')


if __name__ == '__main__':
    main()
