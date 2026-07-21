# -*- coding: utf-8 -*-
"""Local deterministic per-tank progress tracker (pure, no PII)."""
from __future__ import print_function

import json
import os
import time

try:
    unicode
except NameError:
    unicode = str

try:
    from core import player_style_profile as psp
except Exception:
    try:
        import player_style_profile as psp
    except Exception:
        psp = None

SCHEMA_VERSION = 2
STORE_VERSION = SCHEMA_VERSION
MIN_NEW_BATTLES = 5
NOTABLE_PCT = 5
MAX_PROGRESS_LINES = 3
MAX_TANK_BASELINES = 500
RESET_ACK_LINE = u'Новый отсчёт начат. Прогресс появится после ещё 5 боёв.'
CORRUPT_LOG_LINE = (
    u'tank_progress store corrupt or invalid; backup saved; started empty store'
)

BASELINE_METRICS = (
    u'damage_avg', u'frags_avg', u'assist_avg', u'survival_rate',
    u'blocked_avg', u'spotted_avg', u'hit_rate', u'win_rate',
)

_METRIC_RU = {
    u'damage_avg': u'средний урон',
    u'frags_avg': u'уничтожения',
    u'assist_avg': u'помощь',
    u'survival_rate': u'выживаемость',
    u'blocked_avg': u'блокирование',
    u'spotted_avg': u'засвет',
    u'hit_rate': u'точность',
    u'win_rate': u'win rate',
}

_RATE_METRICS = frozenset((u'survival_rate', u'win_rate', u'hit_rate'))


def _t(v):
    if v is None:
        return u''
    try:
        if isinstance(v, unicode):
            return v
        return unicode(v)
    except Exception:
        return u'%s' % v


def _i(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        return int(v)
    except Exception:
        return None


def _f(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        val = float(v)
    except Exception:
        return None
    if val != val or val in (float('inf'), float('-inf')):
        return None
    return val


def empty_store():
    return {u'schema_version': SCHEMA_VERSION, u'v': SCHEMA_VERSION, u'tanks': {}}


def _cd_key(int_cd):
    try:
        return unicode(int(int_cd))
    except Exception:
        return None


def _role_metrics(role):
    if psp is not None and role in (psp.PROFILE_ROLES or {}):
        return tuple((psp.PROFILE_ROLES.get(role) or {}).get(u'metrics') or ())
    return (u'damage_avg', u'assist_avg', u'survival_rate')


def baseline_from_snap(snap):
    row = {u'battles': _i((snap or {}).get(u'battles'))}
    for m in BASELINE_METRICS:
        row[m] = _f((snap or {}).get(m))
    return row


def _normalize_metric(metric, val):
    val = _f(val)
    if val is None:
        return None
    if val < 0:
        return None
    if metric in _RATE_METRICS and val > 100.0:
        return 100.0
    return val


def _normalize_baseline_row(row, key):
    if not isinstance(row, dict):
        return None
    out = {}
    battles = _i(row.get(u'battles'))
    if battles is None or battles < 0:
        return None
    out[u'battles'] = battles
    for m in BASELINE_METRICS:
        out[m] = _normalize_metric(m, row.get(m))
    if row.get(u'just_reset') is True:
        out[u'just_reset'] = True
    ts = _i(row.get(u'baseline_ts'))
    if ts is not None and ts >= 0:
        out[u'baseline_ts'] = ts
    elif key is not None:
        out[u'baseline_ts'] = int(time.time())
    return out


def _trim_tanks(tanks):
    if len(tanks) <= MAX_TANK_BASELINES:
        return tanks
    items = sorted(
        tanks.items(),
        key=lambda kv: (_i((kv[1] or {}).get(u'baseline_ts')) or 0, kv[0]),
    )
    drop = len(items) - MAX_TANK_BASELINES
    return dict(items[drop:])


def _migrate_raw(obj):
    if not isinstance(obj, dict):
        return None
    ver = _i(obj.get(u'schema_version'))
    if ver is None:
        ver = _i(obj.get(u'v'))
    if ver is None:
        ver = 1
    if ver > SCHEMA_VERSION:
        return None
    tanks = obj.get(u'tanks')
    if not isinstance(tanks, dict):
        return None
    return {u'schema_version': SCHEMA_VERSION, u'v': SCHEMA_VERSION, u'tanks': dict(tanks)}


def validate_store(obj):
    if not isinstance(obj, dict):
        return empty_store()
    migrated = _migrate_raw(obj)
    if migrated is None:
        return empty_store()
    tanks = migrated.get(u'tanks')
    if not isinstance(tanks, dict):
        return empty_store()
    clean = {}
    for k, v in tanks.items():
        key = _cd_key(k)
        if key is None:
            continue
        row = _normalize_baseline_row(v, key)
        if row is None:
            continue
        clean[key] = row
    clean = _trim_tanks(clean)
    return {u'schema_version': SCHEMA_VERSION, u'v': SCHEMA_VERSION, u'tanks': clean}


def _backup_corrupt(path, raw_bytes):
    if not path:
        return None
    stamp = time.strftime('%Y%m%d_%H%M%S')
    bak = u'%s.corrupt_%s' % (path, stamp)
    try:
        with open(bak, 'wb') as f:
            f.write(raw_bytes)
            try:
                f.flush()
                os.fsync(f.fileno())
            except Exception:
                pass
        return bak
    except Exception:
        return None


def load_store(path, log_callback=None):
    if not path:
        return empty_store()
    if not os.path.isfile(path):
        return empty_store()
    try:
        with open(path, 'rb') as f:
            raw = f.read()
    except Exception:
        return empty_store()
    if not raw or not raw.strip():
        return empty_store()
    payload = raw[3:] if raw.startswith('\xef\xbb\xbf') else raw
    try:
        obj = json.loads(payload.decode('utf-8'))
    except Exception:
        _backup_corrupt(path, raw)
        if log_callback:
            try:
                log_callback(CORRUPT_LOG_LINE)
            except Exception:
                pass
        return empty_store()
    migrated = _migrate_raw(obj)
    if migrated is None:
        _backup_corrupt(path, raw)
        if log_callback:
            try:
                log_callback(CORRUPT_LOG_LINE)
            except Exception:
                pass
        return empty_store()
    store = validate_store(migrated)
    if not isinstance((store.get(u'tanks') or {}), dict):
        _backup_corrupt(path, raw)
        if log_callback:
            try:
                log_callback(CORRUPT_LOG_LINE)
            except Exception:
                pass
        return empty_store()
    return store


def save_store_atomic(path, store):
    if not path:
        return False
    st = validate_store(store)
    data = json.dumps(st, sort_keys=True, separators=(',', ':'))
    if isinstance(data, unicode):
        payload = data.encode('utf-8')
    else:
        payload = data
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        try:
            os.makedirs(d)
        except Exception:
            return False
    tmp = path + u'.tmp'
    try:
        with open(tmp, 'wb') as f:
            f.write(payload)
            try:
                f.flush()
                os.fsync(f.fileno())
            except Exception:
                pass
        try:
            if os.path.isfile(path):
                os.remove(path)
        except Exception:
            pass
        os.rename(tmp, path)
        return True
    except Exception:
        try:
            if os.path.isfile(tmp):
                os.remove(tmp)
        except Exception:
            pass
        return False


def ensure_baseline(store, int_cd, snap):
    """Save baseline on first sight of int_cd. Returns (store, created)."""
    st = store if isinstance(store, dict) else empty_store()
    key = _cd_key(int_cd)
    if key is None or not isinstance(snap, dict):
        return st, False
    tanks = dict(st.get(u'tanks') or {})
    if key in tanks:
        return st, False
    row = baseline_from_snap(snap)
    if row.get(u'battles') is None:
        return st, False
    row[u'baseline_ts'] = int(time.time())
    tanks[key] = row
    out = validate_store({u'schema_version': SCHEMA_VERSION, u'v': SCHEMA_VERSION, u'tanks': tanks})
    return out, True


def reset_baseline(store, int_cd, snap):
    """Replace baseline for one intCD; other tanks unchanged."""
    st = store if isinstance(store, dict) else empty_store()
    key = _cd_key(int_cd)
    if key is None or not isinstance(snap, dict):
        return st, False
    tanks = dict(st.get(u'tanks') or {})
    row = baseline_from_snap(snap)
    if row.get(u'battles') is None:
        return st, False
    row[u'just_reset'] = True
    row[u'baseline_ts'] = int(time.time())
    tanks[key] = row
    out = validate_store({u'schema_version': SCHEMA_VERSION, u'v': SCHEMA_VERSION, u'tanks': tanks})
    return out, True


def _maybe_clear_reset_flag(store, int_cd, new_b):
    if new_b <= 0:
        return store, False
    key = _cd_key(int_cd)
    if key is None:
        return store, False
    tanks = dict((store or {}).get(u'tanks') or {})
    row = tanks.get(key)
    if not isinstance(row, dict) or not row.get(u'just_reset'):
        return store, False
    row = dict(row)
    row.pop(u'just_reset', None)
    tanks[key] = row
    out = validate_store({u'schema_version': SCHEMA_VERSION, u'v': SCHEMA_VERSION, u'tanks': tanks})
    return out, True


def _pct_delta(base, cur):
    if base is None or cur is None:
        return None
    if abs(base) < 1e-9:
        return None
    return (cur - base) / abs(base) * 100.0


def _fmt_value(metric, val):
    if val is None:
        return None
    if metric in _RATE_METRICS:
        return u'%.0f%%' % val
    if metric == u'frags_avg':
        return u'%.1f' % val
    return u'%d' % int(round(val))


def _fmt_metric_clause(metric, base, cur):
    label = _METRIC_RU.get(metric) or metric
    pct = _pct_delta(base, cur)
    if pct is None:
        return u'%s без заметного изменения' % label
    if abs(pct) < NOTABLE_PCT:
        return u'%s без заметного изменения' % label
    cur_txt = _fmt_value(metric, cur)
    if cur_txt is None:
        return u'%s без заметного изменения' % label
    sign = u'+' if pct >= 0 else u''
    return u'%s %s (%s%d%%)' % (label, cur_txt, sign, int(round(pct)))


def build_progress_model(store, int_cd, snap, role=None):
    key = _cd_key(int_cd)
    if key is None or not isinstance(snap, dict):
        return {u'status': u'unavailable'}
    tanks = (store or {}).get(u'tanks') or {}
    baseline = tanks.get(key)
    if not isinstance(baseline, dict):
        return {u'status': u'no_baseline'}

    cur_b = _i(snap.get(u'battles'))
    base_b = _i(baseline.get(u'battles'))
    if cur_b is None or base_b is None:
        return {u'status': u'unavailable'}

    new_b = cur_b - base_b
    if new_b < 0:
        new_b = 0
    if baseline.get(u'just_reset') and new_b == 0:
        return {
            u'status': u'reset_ack',
            u'new_battles': 0,
            u'remaining': MIN_NEW_BATTLES,
        }
    if new_b < MIN_NEW_BATTLES:
        return {
            u'status': u'pending',
            u'new_battles': new_b,
            u'remaining': int(MIN_NEW_BATTLES - new_b),
        }

    role_key = role
    if not role_key and psp is not None:
        role_key = psp.classify_profile_role(snap) or snap.get(u'profile_role')

    metrics = []
    for m in _role_metrics(role_key):
        if m == u'win_rate':
            continue
        if m in BASELINE_METRICS:
            metrics.append(m)
    if len(metrics) < 2:
        for m in (u'damage_avg', u'assist_avg', u'survival_rate'):
            if m not in metrics:
                metrics.append(m)

    clauses = []
    for m in metrics[:3]:
        clauses.append(_fmt_metric_clause(
            m, _f(baseline.get(m)), _f(snap.get(m))))

    wr_clause = None
    wr_pct = _pct_delta(_f(baseline.get(u'win_rate')), _f(snap.get(u'win_rate')))
    if wr_pct is not None and abs(wr_pct) >= NOTABLE_PCT:
        wr_clause = _fmt_metric_clause(
            u'win_rate', _f(baseline.get(u'win_rate')), _f(snap.get(u'win_rate')))

    return {
        u'status': u'ok',
        u'new_battles': new_b,
        u'clauses': clauses,
        u'win_rate_clause': wr_clause,
    }


def format_progress_lines(model, max_lines=MAX_PROGRESS_LINES):
    if not isinstance(model, dict):
        return []
    st = model.get(u'status')
    if st == u'reset_ack':
        return [RESET_ACK_LINE][:max_lines]
    if st == u'pending':
        rem = model.get(u'remaining')
        try:
            rem = int(rem)
        except Exception:
            rem = MIN_NEW_BATTLES
        return [u'Прогресс появится после ещё %d боёв.' % rem][:max_lines]
    if st != u'ok':
        return []

    clauses = [c for c in (model.get(u'clauses') or []) if c]
    if not clauses:
        return []
    new_b = model.get(u'new_battles')
    try:
        new_b = int(new_b)
    except Exception:
        new_b = MIN_NEW_BATTLES
    line = u'За %d новых боёв: %s.' % (new_b, u', '.join(clauses[:3]))
    lines = [line]
    wr = model.get(u'win_rate_clause')
    if wr and len(lines) < max_lines:
        lines.append(u'%s.' % wr.rstrip(u'.'))
    return lines[:max_lines]


def apply_after_resync(store, int_cd, snap, role=None):
    """Ensure baseline + build progress from an already-refreshed snap."""
    st, created = ensure_baseline(store, int_cd, snap)
    dirty = created
    key = _cd_key(int_cd)
    baseline = ((st or {}).get(u'tanks') or {}).get(key) or {}
    cur_b = _i((snap or {}).get(u'battles'))
    base_b = _i(baseline.get(u'battles'))
    new_b = max(0, cur_b - base_b) if cur_b is not None and base_b is not None else 0
    st, cleared = _maybe_clear_reset_flag(st, int_cd, new_b)
    if cleared:
        dirty = True
    model = build_progress_model(st, int_cd, snap, role=role)
    lines = format_progress_lines(model)
    return st, model, lines, created, dirty
