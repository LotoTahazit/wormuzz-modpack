# -*- coding: utf-8 -*-
"""Stage 0H — own-vehicle comparative baseline (pure, deterministic, no PII)."""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

# --- Configurable thresholds (conservative starters; not game truth) ---
# min_selected_battles: below this, selected sample is insufficient for comparison.
# reliable_selected_battles: at/above this, selected sample is treated as reliable.
# min_baseline_battles: peer must have at least this many random battles to enter cohort.
# min_primary_peers: exact class+tier peers required for reliable primary cohort.
# min_fallback_peers: class + tier±1 peers required when primary is too small.
THRESHOLDS = {
    u'min_selected_battles': 20,
    u'reliable_selected_battles': 50,
    u'min_baseline_battles': 20,
    u'min_primary_peers': 3,
    u'min_fallback_peers': 5,
}

CONF_INSUFFICIENT = u'insufficient'
CONF_LIMITED = u'limited'
CONF_RELIABLE = u'reliable'
_CONF_RANK = {
    CONF_INSUFFICIENT: 0,
    CONF_LIMITED: 1,
    CONF_RELIABLE: 2,
}

STATUS_OK = u'ok'
STATUS_LIMITED = u'limited'
STATUS_INSUFFICIENT = u'insufficient_data'
STATUS_UNAVAILABLE = u'unavailable'
STATUS_ERROR = u'error'

COHORT_PRIMARY = u'primary_exact_tier'
COHORT_FALLBACK = u'fallback_tier_band'
COHORT_NONE = u'none'

METRIC_COMMON = (
    u'win_rate', u'damage_avg', u'frags_avg', u'survival_rate', u'xp_avg',
)
# Extra relevance by class (union with COMMON). Not scoring weights.
METRIC_EXTRA = {
    u'LT': (u'spotted_avg', u'assist_avg'),
    u'HT': (u'blocked_avg',),
    u'MT': (u'damage_avg', u'assist_avg', u'spotted_avg'),
    u'TD': (u'damage_avg', u'frags_avg', u'hit_rate'),
    u'SPG': (u'damage_avg',),
}
ALL_METRICS = (
    u'win_rate', u'damage_avg', u'frags_avg', u'survival_rate', u'spotted_avg',
    u'assist_avg', u'blocked_avg', u'hit_rate', u'xp_avg',
)
# Relative rates safer across ±1 tier; absolute HP metrics not comparable when mixed.
MIXED_TIER_OK_METRICS = frozenset((u'win_rate', u'survival_rate', u'hit_rate'))

_PII_MARKERS = (
    u'accountdbid', u'databaseid', u'playerdbid', u'sessionid', u'token',
    u'nickname=', u'clandbname', u'realname',
)

# Session cache lifecycle states (Stage 0H.1)
CACHE_UNINITIALIZED = u'uninitialized'
CACHE_BUILDING = u'building'
CACHE_READY = u'ready'
CACHE_FAILED = u'failed'


def normalize_cache_key(int_cd):
    """Single key type for session cache — always int."""
    if int_cd is None or isinstance(int_cd, bool):
        return None
    try:
        return int(int_cd)
    except Exception:
        return None


class BaselineSessionCache(object):
    """
    Session-memory cache for own-vehicle baseline peers.
    Lives until clear()/fini. Never written to disk.
    Empty dict `entries` is a valid shared store — never replace via falsy-or new dict.
    """

    def __init__(self, entries=None):
        # None → create; existing dict (even empty) is reused (identity preserved)
        if entries is None:
            self.entries = {}
        else:
            self.entries = entries
        self.state = CACHE_UNINITIALIZED
        self.vehicles_seen = 0
        self.dossiers_available = 0
        self.eligible = 0
        self._retry_used = False
        # per-query phase counters (reset in begin_query)
        self.phase = u'uninitialized'
        self.inventory_scans = 0
        self.dossiers_read = 0
        self.cache_hits = 0
        self.cache_misses = 0
        self.elapsed_ms = 0

    def begin_query(self):
        self.inventory_scans = 0
        self.dossiers_read = 0
        self.cache_hits = 0
        self.cache_misses = 0
        self.elapsed_ms = 0
        if self.state == CACHE_READY:
            self.phase = u'cache_reuse'
        elif self.state == CACHE_BUILDING:
            self.phase = u'building'
        elif self.state == CACHE_FAILED:
            self.phase = u'failed'
        else:
            self.phase = u'initial_scan'

    def clear(self):
        """fini / new session — wipe entries in place if possible, reset state."""
        try:
            self.entries.clear()
        except Exception:
            self.entries = {}
        self.state = CACHE_UNINITIALIZED
        self.vehicles_seen = 0
        self.dossiers_available = 0
        self.eligible = 0
        self._retry_used = False
        self.begin_query()
        self.phase = u'uninitialized'

    def is_ready(self):
        return self.state == CACHE_READY and isinstance(self.entries, dict)

    def put(self, int_cd, snap, from_dossier_read=False):
        key = normalize_cache_key(int_cd)
        if key is None or not isinstance(snap, dict):
            return None
        # Insert during initial scan = miss (never treat as hit)
        self.cache_misses += 1
        if from_dossier_read:
            self.dossiers_read += 1
        self.entries[key] = snap
        return snap

    def get(self, int_cd):
        key = normalize_cache_key(int_cd)
        if key is None:
            return None
        if key in self.entries:
            self.cache_hits += 1
            return self.entries[key]
        self.cache_misses += 1
        return None

    def peer_list(self):
        """All cached snaps for cohort (no dossier I/O). Hits only on cache_reuse."""
        out = []
        if not isinstance(self.entries, dict):
            return out
        count_hits = self.phase == u'cache_reuse'
        for key, snap in self.entries.items():
            if count_hits:
                self.cache_hits += 1
            out.append(snap)
        return out

    def ensure_built(self, build_fn):
        """
        build_fn(cache) fills cache via put()/entries.
        Ready → no rebuild. Building → no second scan. Failed → one controlled retry max.
        """
        if self.state == CACHE_READY:
            self.phase = u'cache_reuse'
            return True
        if self.state == CACHE_BUILDING:
            # concurrent/reentrant callback — do not start second scan
            self.phase = u'building'
            return False
        if self.state == CACHE_FAILED:
            if self._retry_used:
                self.phase = u'failed'
                return False
            self._retry_used = True
            # fall through to one retry
        self.state = CACHE_BUILDING
        self.phase = u'initial_scan'
        self.inventory_scans = 1
        ok = False
        try:
            ok = bool(build_fn(self))
        except Exception:
            ok = False
        if ok and len(self.entries) > 0:
            self.state = CACHE_READY
            self.phase = u'initial_scan'
            return True
        self.state = CACHE_FAILED
        self.phase = u'failed'
        return False

    def perf_dict(self):
        return {
            u'phase': self.phase,
            u'inventory_scans': self.inventory_scans,
            u'dossiers_read': self.dossiers_read,
            u'vehicles_seen': self.vehicles_seen,
            u'dossiers_available': self.dossiers_available,
            u'eligible': self.eligible,
            u'elapsed_ms': self.elapsed_ms,
            u'cache_entries': len(self.entries) if isinstance(self.entries, dict) else 0,
            u'cache_hits': self.cache_hits,
            u'cache_misses': self.cache_misses,
            u'cache_state': self.state,
        }


def build_selected_vehicle_baseline(selected, cache, thresholds=None, perf=None):
    """
    Cohort + metrics from session cache only.
    Does not scan inventory or read peer dossiers.
    """
    peers = []
    if isinstance(cache, BaselineSessionCache):
        peers = cache.peer_list()
        if perf is None:
            perf = cache.perf_dict()
    elif isinstance(cache, dict):
        # raw entries dict — valid shared store, do not replace
        peers = list(cache.values())
    return build_player_baseline(selected, peers, thresholds=thresholds, perf=perf)


def _as_text(v):
    if v is None:
        return u''
    try:
        if isinstance(v, unicode):
            return v
        return unicode(v)
    except Exception:
        try:
            return unicode(str(v))
        except Exception:
            return u''


def _safe_int(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        return int(v)
    except Exception:
        return None


def _safe_float(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        return float(v)
    except Exception:
        return None


def sample_confidence(battles, thresholds=None):
    th = thresholds or THRESHOLDS
    b = _safe_int(battles)
    if b is None or b < int(th[u'min_selected_battles']):
        return CONF_INSUFFICIENT
    if b < int(th[u'reliable_selected_battles']):
        return CONF_LIMITED
    return CONF_RELIABLE


def min_confidence(a, b):
    ra = _CONF_RANK.get(a, 0)
    rb = _CONF_RANK.get(b, 0)
    return a if ra <= rb else b


def relevant_metrics(vehicle_class):
    cls = _as_text(vehicle_class)
    out = list(METRIC_COMMON)
    for m in METRIC_EXTRA.get(cls, ()):
        if m not in out:
            out.append(m)
    return out


def is_metric_relevant(metric, vehicle_class):
    return metric in relevant_metrics(vehicle_class)


def median(values):
    vals = [_safe_float(v) for v in values]
    vals = [v for v in vals if v is not None]
    n = len(vals)
    if n == 0:
        return None
    vals.sort()
    mid = n // 2
    if n % 2 == 1:
        return vals[mid]
    return (vals[mid - 1] + vals[mid]) / 2.0


def mean(values):
    vals = [_safe_float(v) for v in values]
    vals = [v for v in vals if v is not None]
    if not vals:
        return None
    return float(sum(vals)) / float(len(vals))


def percentile_midrank(value, peer_values):
    """
    Percentile of value vs peers only (selected not in peer list).
    Mid-rank for ties. Requires >= 2 peers. Range 0..100.
    """
    v = _safe_float(value)
    peers = [_safe_float(x) for x in peer_values]
    peers = [x for x in peers if x is not None]
    if v is None or len(peers) < 2:
        return None
    less = 0
    equal = 0
    for p in peers:
        if p < v:
            less += 1
        elif p == v:
            equal += 1
    return (float(less) + 0.5 * float(equal)) * 100.0 / float(len(peers))


def peer_snapshot_ok(snap, thresholds=None):
    th = thresholds or THRESHOLDS
    if not isinstance(snap, dict):
        return False
    if snap.get(u'mode') != u'random':
        return False
    if snap.get(u'dossier_ok') is False:
        return False
    b = _safe_int(snap.get(u'battles'))
    if b is None or b < int(th[u'min_baseline_battles']):
        return False
    if not snap.get(u'vehicle_class') or _safe_int(snap.get(u'level')) is None:
        return False
    return True


def select_cohort(selected, peers, thresholds=None):
    """
    selected/peers: dict snaps with int_cd, vehicle_class, level, battles, metrics...
    Returns cohort dict + list of eligible peer snaps (selected excluded).
    """
    th = thresholds or THRESHOLDS
    sel_cd = _safe_int(selected.get(u'int_cd'))
    sel_cls = _as_text(selected.get(u'vehicle_class'))
    sel_lvl = _safe_int(selected.get(u'level'))
    seen = 0
    primary = []
    fallback = []
    for p in list(peers or []):
        if not isinstance(p, dict):
            continue
        seen += 1
        pcd = _safe_int(p.get(u'int_cd'))
        if sel_cd is not None and pcd == sel_cd:
            continue
        if not peer_snapshot_ok(p, th):
            continue
        if _as_text(p.get(u'vehicle_class')) != sel_cls:
            continue
        plvl = _safe_int(p.get(u'level'))
        if plvl is None or sel_lvl is None:
            continue
        delta = plvl - sel_lvl
        row = dict(p)
        row[u'tier_delta'] = delta
        if delta == 0:
            primary.append(row)
        if abs(delta) <= 1:
            fallback.append(row)

    min_p = int(th[u'min_primary_peers'])
    min_f = int(th[u'min_fallback_peers'])
    if len(primary) >= min_p:
        return {
            u'kind': COHORT_PRIMARY,
            u'vehicle_class': sel_cls,
            u'selected_level': sel_lvl,
            u'tier_min': sel_lvl,
            u'tier_max': sel_lvl,
            u'tier_mixed': False,
            u'peers_seen': seen,
            u'peers_eligible': len(primary),
            u'selected_excluded': True,
            u'confidence': CONF_RELIABLE,
            u'reason': u'primary_exact_tier',
        }, primary
    if len(fallback) >= min_f:
        levels = [_safe_int(x.get(u'level')) for x in fallback]
        levels = [x for x in levels if x is not None]
        return {
            u'kind': COHORT_FALLBACK,
            u'vehicle_class': sel_cls,
            u'selected_level': sel_lvl,
            u'tier_min': min(levels) if levels else None,
            u'tier_max': max(levels) if levels else None,
            u'tier_mixed': True,
            u'peers_seen': seen,
            u'peers_eligible': len(fallback),
            u'selected_excluded': True,
            u'confidence': CONF_LIMITED,
            u'reason': u'fallback_tier_band',
        }, fallback
    return {
        u'kind': COHORT_NONE,
        u'vehicle_class': sel_cls,
        u'selected_level': sel_lvl,
        u'tier_min': sel_lvl,
        u'tier_max': sel_lvl,
        u'tier_mixed': False,
        u'peers_seen': seen,
        u'peers_eligible': max(len(primary), len(fallback)),
        u'selected_excluded': True,
        u'confidence': CONF_INSUFFICIENT,
        u'reason': u'no_suitable_cohort primary=%s fallback=%s' % (
            len(primary), len(fallback),
        ),
    }, []


def _metric_values(peers, metric):
    out = []
    for p in peers:
        v = _safe_float(p.get(metric))
        if v is not None:
            out.append(v)
    return out


def compare_metric(metric, selected_value, peers, tier_mixed=False, vehicle_class=None):
    relevant = is_metric_relevant(metric, vehicle_class)
    selected_value = _safe_float(selected_value)
    if tier_mixed and metric not in MIXED_TIER_OK_METRICS:
        return {
            u'metric': metric,
            u'relevant': relevant,
            u'selected_value': selected_value,
            u'peer_count': 0,
            u'peer_median': None,
            u'peer_mean': None,
            u'delta_absolute': None,
            u'delta_percent': None,
            u'percentile': None,
            u'status': u'tier_mixed_not_comparable',
            u'reason': u'absolute_metric_mixed_tier',
        }
    vals = _metric_values(peers, metric)
    peer_count = len(vals)
    if peer_count == 0:
        return {
            u'metric': metric,
            u'relevant': relevant,
            u'selected_value': selected_value,
            u'peer_count': 0,
            u'peer_median': None,
            u'peer_mean': None,
            u'delta_absolute': None,
            u'delta_percent': None,
            u'percentile': None,
            u'status': u'unavailable' if selected_value is None else u'insufficient_peers',
            u'reason': u'no_peer_values',
        }
    med = median(vals)
    mn = mean(vals)
    if selected_value is None:
        return {
            u'metric': metric,
            u'relevant': relevant,
            u'selected_value': None,
            u'peer_count': peer_count,
            u'peer_median': med,
            u'peer_mean': mn,
            u'delta_absolute': None,
            u'delta_percent': None,
            u'percentile': None,
            u'status': u'unavailable',
            u'reason': u'selected_metric_missing',
        }
    if med is None:
        return {
            u'metric': metric,
            u'relevant': relevant,
            u'selected_value': selected_value,
            u'peer_count': peer_count,
            u'peer_median': None,
            u'peer_mean': mn,
            u'delta_absolute': None,
            u'delta_percent': None,
            u'percentile': None,
            u'status': u'unavailable',
            u'reason': u'median_missing',
        }
    if med == 0.0:
        delta_pct = None
        st = u'baseline_zero'
        reason = u'median_zero'
    else:
        delta_pct = (selected_value - med) * 100.0 / med
        st = u'ok'
        reason = u'ok'
    pct = percentile_midrank(selected_value, vals)
    if pct is None and peer_count < 2:
        if st == u'ok':
            st = u'insufficient_peers'
            reason = u'percentile_needs_two_peers'
    return {
        u'metric': metric,
        u'relevant': relevant,
        u'selected_value': selected_value,
        u'peer_count': peer_count,
        u'peer_median': med,
        u'peer_mean': mn,
        u'delta_absolute': selected_value - med,
        u'delta_percent': delta_pct,
        u'percentile': pct,
        u'status': st,
        u'reason': reason,
    }


def metrics_from_stats_model(stats_model):
    """Map Stage 0G vehicle_stats → comparison metric scalars."""
    if not isinstance(stats_model, dict):
        return {}
    assist = stats_model.get(u'assist') or {}
    return {
        u'win_rate': stats_model.get(u'win_rate'),
        u'damage_avg': stats_model.get(u'damage_avg'),
        u'frags_avg': stats_model.get(u'frags_avg'),
        u'survival_rate': stats_model.get(u'survival_rate'),
        u'spotted_avg': stats_model.get(u'spotted_avg'),
        u'assist_avg': assist.get(u'combined_avg'),
        u'blocked_avg': stats_model.get(u'blocked_avg'),
        u'hit_rate': stats_model.get(u'hit_rate'),
        u'xp_avg': stats_model.get(u'xp_avg'),
        u'battles': stats_model.get(u'battles'),
        u'mode': stats_model.get(u'mode'),
    }


def build_player_baseline(selected, peers, thresholds=None, perf=None):
    """
    selected: {int_cd, vehicle_class, level, battles, mode, metrics...}
    peers: list of same-shaped snaps (may include selected; will be excluded)
    """
    th = thresholds or THRESHOLDS
    if not isinstance(selected, dict):
        return {
            u'status': STATUS_ERROR,
            u'selected': {},
            u'cohort': {u'kind': COHORT_NONE, u'selected_excluded': True},
            u'metrics': [],
            u'comparison_confidence': CONF_INSUFFICIENT,
            u'reason': u'bad_selected',
            u'perf': perf or {},
        }
    if selected.get(u'mode') != u'random':
        return {
            u'status': STATUS_ERROR,
            u'selected': {
                u'int_cd': selected.get(u'int_cd'),
                u'vehicle_class': selected.get(u'vehicle_class'),
                u'level': selected.get(u'level'),
                u'battles': selected.get(u'battles'),
                u'sample_confidence': CONF_INSUFFICIENT,
            },
            u'cohort': {u'kind': COHORT_NONE, u'selected_excluded': True},
            u'metrics': [],
            u'comparison_confidence': CONF_INSUFFICIENT,
            u'reason': u'non_random_selected',
            u'perf': perf or {},
        }

    battles = _safe_int(selected.get(u'battles'))
    sel_conf = sample_confidence(battles, th)
    selected_block = {
        u'int_cd': _safe_int(selected.get(u'int_cd')),
        u'vehicle_class': _as_text(selected.get(u'vehicle_class')),
        u'level': _safe_int(selected.get(u'level')),
        u'battles': battles,
        u'sample_confidence': sel_conf,
    }

    cohort, eligible = select_cohort(selected, peers, th)
    base_conf = cohort.get(u'confidence') or CONF_INSUFFICIENT
    comp_conf = min_confidence(sel_conf, base_conf)

    if sel_conf == CONF_INSUFFICIENT:
        status = STATUS_INSUFFICIENT
        reason = u'selected_sample_insufficient'
    elif cohort.get(u'kind') == COHORT_NONE:
        status = STATUS_INSUFFICIENT
        reason = cohort.get(u'reason') or u'no_cohort'
    elif cohort.get(u'kind') == COHORT_FALLBACK or sel_conf == CONF_LIMITED:
        status = STATUS_LIMITED
        reason = cohort.get(u'reason') or u'limited'
    else:
        status = STATUS_OK
        reason = u'ok'

    tier_mixed = bool(cohort.get(u'tier_mixed'))
    metrics = []
    for metric in ALL_METRICS:
        metrics.append(compare_metric(
            metric,
            selected.get(metric),
            eligible,
            tier_mixed=tier_mixed,
            vehicle_class=selected_block[u'vehicle_class'],
        ))
    # stable order
    metrics.sort(key=lambda m: ALL_METRICS.index(m[u'metric']) if m[u'metric'] in ALL_METRICS else 99)

    return {
        u'status': status,
        u'selected': selected_block,
        u'cohort': cohort,
        u'metrics': metrics,
        u'comparison_confidence': comp_conf,
        u'reason': reason,
        u'perf': perf or {},
    }


def format_stage0h_log_lines(model):
    lines = []
    if not isinstance(model, dict):
        lines.append(
            u'player_baseline_summary status=unavailable selected_class= selected_level= '
            u'selected_battles=None selected_confidence=insufficient cohort=none '
            u'peers_seen=0 peers_eligible=0 baseline_confidence=insufficient '
            u'comparison_confidence=insufficient reason=no_model'
        )
        return lines
    sel = model.get(u'selected') or {}
    cohort = model.get(u'cohort') or {}
    lines.append(
        u'player_baseline_summary status=%s selected_class=%s selected_level=%s '
        u'selected_battles=%s selected_confidence=%s cohort=%s peers_seen=%s '
        u'peers_eligible=%s baseline_confidence=%s comparison_confidence=%s reason=%s' % (
            model.get(u'status'),
            sel.get(u'vehicle_class'),
            sel.get(u'level'),
            sel.get(u'battles'),
            sel.get(u'sample_confidence'),
            cohort.get(u'kind'),
            cohort.get(u'peers_seen'),
            cohort.get(u'peers_eligible'),
            cohort.get(u'confidence'),
            model.get(u'comparison_confidence'),
            _as_text(model.get(u'reason'))[:64],
        )
    )
    for m in model.get(u'metrics') or []:
        if not isinstance(m, dict):
            continue
        lines.append(
            u'player_baseline_metric name=%s relevant=%s selected=%s peer_count=%s '
            u'median=%s mean=%s delta=%s delta_pct=%s percentile=%s status=%s reason=%s' % (
                m.get(u'metric'),
                m.get(u'relevant'),
                m.get(u'selected_value'),
                m.get(u'peer_count'),
                m.get(u'peer_median'),
                m.get(u'peer_mean'),
                m.get(u'delta_absolute'),
                m.get(u'delta_percent'),
                m.get(u'percentile'),
                m.get(u'status'),
                _as_text(m.get(u'reason'))[:48],
            )
        )
    perf = model.get(u'perf') or {}
    lines.append(
        u'player_baseline_perf phase=%s inventory_scans=%s dossiers_read=%s '
        u'vehicles_seen=%s dossiers_available=%s eligible=%s elapsed_ms=%s '
        u'cache_entries=%s cache_hits=%s cache_misses=%s' % (
            perf.get(u'phase'),
            perf.get(u'inventory_scans'),
            perf.get(u'dossiers_read'),
            perf.get(u'vehicles_seen'),
            perf.get(u'dossiers_available'),
            perf.get(u'eligible'),
            perf.get(u'elapsed_ms'),
            perf.get(u'cache_entries'),
            perf.get(u'cache_hits'),
            perf.get(u'cache_misses'),
        )
    )
    cs = perf.get(u'cache_state')
    initialized = u'yes' if (
        perf.get(u'initialized')
        or cs in (CACHE_READY, CACHE_FAILED, CACHE_BUILDING)
        or perf.get(u'phase') in (u'initial_scan', u'cache_reuse')
    ) else u'no'
    lines.append(
        u'player_baseline_cache lifecycle=session initialized=%s reused=%s '
        u'cleared_on_fini=%s persistent_storage=no' % (
            initialized,
            u'yes' if perf.get(u'phase') == u'cache_reuse' else u'no',
            perf.get(u'cleared_on_fini') or u'no',
        )
    )
    lines.append(
        u'player_baseline_provenance account_scope=self comparison_scope=own_vehicles '
        u'mode=random selected_excluded=yes network_request=no cache_mutation=no '
        u'persistent_storage=no'
    )
    return lines


def log_has_pii(text):
    t = _as_text(text).lower().replace(u'_', u'').replace(u'-', u'')
    for m in _PII_MARKERS:
        mm = m.replace(u'_', u'').replace(u'-', u'')
        if mm and mm in t:
            return True
    return False
