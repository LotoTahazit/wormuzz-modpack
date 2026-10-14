# -*- coding: utf-8 -*-
"""
Stage 0I — deterministic vehicle-fit signal from Stage 0H baseline.
Pure / read-only / no UI / no AI / no global ratings / no final user advice.
"""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

# Future product copy (NOT emitted at runtime Stage 0I):
# strong_mismatch → «По накопленной статистике этот танк даётся тебе сложнее похожих машин».
# limited → «Пока мало данных для уверенного вывода».
# mixed → «Результаты неоднозначны: одни показатели выше твоего обычного уровня, другие ниже».
# Forbidden: «Ты плохо играешь»; «Этот танк не для тебя» as fact; «Не играй на нём».
FUTURE_USER_COPY = {
    u'strong_mismatch': (
        u'По накопленной статистике этот танк даётся тебе сложнее похожих машин'
    ),
    u'limited': u'Пока мало данных для уверенного вывода',
    u'mixed': (
        u'Результаты неоднозначны: одни показатели выше твоего обычного уровня, '
        u'другие ниже'
    ),
}

FIT_THRESHOLDS = {
    u'positive_percentile': 70,
    u'negative_percentile': 30,
    u'neutral_low': 40,
    u'neutral_high': 60,
    u'strong_positive_min_metrics': 3,
    u'strong_negative_min_metrics': 3,
    u'min_core_metrics': 3,
    u'min_selected_battles': 20,
    u'reliable_selected_battles': 50,
}

# Performance metrics (win_rate is outcome / secondary — never sole decider)
PERFORMANCE_METRICS = frozenset((
    u'damage_avg', u'frags_avg', u'assist_avg', u'blocked_avg',
    u'spotted_avg', u'hit_rate', u'survival_rate', u'xp_avg',
))

CLASS_KEY_METRICS = {
    u'HT': (u'damage_avg', u'blocked_avg', u'survival_rate'),
    u'MT': (u'damage_avg', u'assist_avg', u'spotted_avg'),
    u'LT': (u'assist_avg', u'spotted_avg', u'survival_rate'),
    u'TD': (u'damage_avg', u'frags_avg', u'hit_rate'),
    # SPG: assist/stun only when Stage 0H marks the metric usable (relevant+ok)
    u'SPG': (u'damage_avg', u'assist_avg'),
}

REASON_METRIC = {
    u'damage_avg': (u'positive_damage', u'negative_damage'),
    u'blocked_avg': (u'positive_blocked', u'negative_blocked'),
    u'assist_avg': (u'positive_assist', u'negative_assist'),
    u'spotted_avg': (u'positive_spotting', u'negative_spotting'),
    u'survival_rate': (u'positive_survival', u'negative_survival'),
    u'frags_avg': (u'positive_frags', u'negative_frags'),
    u'hit_rate': (u'positive_hit_rate', u'negative_hit_rate'),
    u'xp_avg': (u'positive_xp', u'negative_xp'),
    u'win_rate': (u'win_rate_supports_positive', u'win_rate_supports_negative'),
}

_PII_MARKERS = (
    u'accountdbid', u'databaseid', u'playerdbid', u'sessionid', u'token',
    u'nickname=', u'clandbname', u'realname',
)

_FORBIDDEN_ADVICE = (
    u'играй', u'не играй', u'плохо играешь', u'не для тебя',
    u'купи', u'wn8', u'wtr',
)

STATUS_OK = u'ok'
STATUS_INSUFFICIENT = u'insufficient_data'
STATUS_MIXED = u'mixed'
STATUS_UNAVAILABLE = u'unavailable'
STATUS_ERROR = u'error'

SIGNAL_STRONG_FIT = u'strong_fit'
SIGNAL_POSSIBLE_FIT = u'possible_fit'
SIGNAL_NEUTRAL = u'neutral'
SIGNAL_MIXED = u'mixed'
SIGNAL_POSSIBLE_MISMATCH = u'possible_mismatch'
SIGNAL_STRONG_MISMATCH = u'strong_mismatch'
SIGNAL_UNKNOWN = u'unknown'

CONF_INSUFFICIENT = u'insufficient'
CONF_LIMITED = u'limited'
CONF_RELIABLE = u'reliable'


def _as_text(v):
    if v is None:
        return u''
    try:
        if isinstance(v, unicode):
            return v
    except Exception:
        pass
    try:
        return unicode(v)
    except Exception:
        return u'%s' % v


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


def classify_percentile(percentile, thresholds=None):
    """Return positive|negative|neutral|weak_neutral|None."""
    th = thresholds or FIT_THRESHOLDS
    pct = _safe_float(percentile)
    if pct is None:
        return None
    if pct >= th[u'positive_percentile']:
        return u'positive'
    if pct <= th[u'negative_percentile']:
        return u'negative'
    if th[u'neutral_low'] <= pct <= th[u'neutral_high']:
        return u'neutral'
    return u'weak_neutral'


def _metric_reason(metric, side):
    pair = REASON_METRIC.get(metric)
    if not pair:
        return u'%s_%s' % (side, metric)
    return pair[0] if side == u'positive' else pair[1]


def _empty_fit(status, signal, confidence, reason_codes, **extra):
    out = {
        u'status': status,
        u'signal': signal,
        u'confidence': confidence,
        u'evidence_positive': [],
        u'evidence_negative': [],
        u'evidence_neutral': [],
        u'metrics_used': [],
        u'metrics_skipped': [],
        u'reason_codes': list(reason_codes),
        u'no_final_user_advice': True,
    }
    out.update(extra)
    return out


def _skip_row(metric, reason):
    return {u'metric': metric, u'reason': reason}


def _evidence_row(side, metric_row, reason):
    return {
        u'side': side,
        u'metric': metric_row.get(u'metric'),
        u'percentile': metric_row.get(u'percentile'),
        u'delta_pct': metric_row.get(u'delta_percent'),
        u'relevant': True,
        u'reason': reason,
        u'secondary': metric_row.get(u'metric') == u'win_rate',
    }


def _usable_metric_row(row):
    if not isinstance(row, dict):
        return False
    if not row.get(u'relevant'):
        return False
    if row.get(u'status') != u'ok':
        return False
    if _safe_float(row.get(u'percentile')) is None:
        return False
    pc = _safe_int(row.get(u'peer_count'))
    if pc is None or pc < 2:
        return False
    return True


def _skip_reason_for_row(row):
    if not isinstance(row, dict):
        return u'unavailable'
    if not row.get(u'relevant'):
        return u'irrelevant'
    st = row.get(u'status')
    if st == u'tier_mixed_not_comparable':
        return u'tier_mixed_not_comparable'
    if st in (u'insufficient_peers', u'baseline_zero'):
        return u'insufficient_peers'
    if st in (u'unavailable', None):
        return u'unavailable'
    if _safe_float(row.get(u'percentile')) is None:
        return u'unavailable'
    return u'unavailable'


def build_vehicle_fit(baseline, thresholds=None):
    """
    deterministic fit signal from Stage 0H baseline model.
    No hidden scalar score — signal reconstructible from reason_codes + evidence.
    """
    th = dict(FIT_THRESHOLDS)
    if isinstance(thresholds, dict):
        th.update(thresholds)

    if not isinstance(baseline, dict):
        return _empty_fit(
            STATUS_UNAVAILABLE, SIGNAL_UNKNOWN, CONF_INSUFFICIENT,
            [u'no_baseline'],
        )

    selected = baseline.get(u'selected') or {}
    cohort = baseline.get(u'cohort') or {}
    metrics = baseline.get(u'metrics') or []
    battles = _safe_int(selected.get(u'battles'))
    if battles is None:
        battles = 0
    vclass = _as_text(selected.get(u'vehicle_class'))
    comp_conf = _as_text(baseline.get(u'comparison_confidence') or CONF_INSUFFICIENT)
    cohort_kind = _as_text(cohort.get(u'kind') or u'none')

    # --- Gate ---
    if battles < th[u'min_selected_battles']:
        return _empty_fit(
            STATUS_INSUFFICIENT, SIGNAL_UNKNOWN, CONF_INSUFFICIENT,
            [u'selected_sample_below_20'],
            selected_battles=battles, cohort=cohort_kind,
        )
    if comp_conf == CONF_INSUFFICIENT:
        return _empty_fit(
            STATUS_INSUFFICIENT, SIGNAL_UNKNOWN, CONF_INSUFFICIENT,
            [u'comparison_insufficient'],
            selected_battles=battles, cohort=cohort_kind,
        )
    if cohort_kind in (u'', u'none'):
        return _empty_fit(
            STATUS_INSUFFICIENT, SIGNAL_UNKNOWN, CONF_INSUFFICIENT,
            [u'cohort_none'],
            selected_battles=battles, cohort=u'none',
        )

    decision_conf = comp_conf
    reason_codes = []
    if cohort_kind == u'fallback_tier_band':
        decision_conf = CONF_LIMITED
        reason_codes.append(u'fallback_limited')
    if decision_conf == CONF_RELIABLE and battles < th[u'reliable_selected_battles']:
        # selected sample still limited → never strong
        decision_conf = CONF_LIMITED

    allow_strong = decision_conf == CONF_RELIABLE

    # --- Collect evidence ---
    evidence_positive = []
    evidence_negative = []
    evidence_neutral = []
    metrics_used = []
    metrics_skipped = []
    by_name = {}

    for row in metrics:
        if not isinstance(row, dict):
            continue
        name = row.get(u'metric')
        if not name:
            continue
        by_name[name] = row
        if not _usable_metric_row(row):
            metrics_skipped.append(_skip_row(name, _skip_reason_for_row(row)))
            continue
        band = classify_percentile(row.get(u'percentile'), th)
        metrics_used.append(name)
        if band == u'positive':
            rc = _metric_reason(name, u'positive')
            evidence_positive.append(_evidence_row(u'positive', row, rc))
            reason_codes.append(rc)
        elif band == u'negative':
            rc = _metric_reason(name, u'negative')
            evidence_negative.append(_evidence_row(u'negative', row, rc))
            reason_codes.append(rc)
        else:
            # neutral + weak_neutral — not strong evidence
            evidence_neutral.append(_evidence_row(u'neutral', row, u'neutral_band'))
            if name == u'win_rate':
                reason_codes.append(u'win_rate_not_decisive')

    # Win-rate never sole evidence on a side
    pos_perf = [e for e in evidence_positive if e[u'metric'] in PERFORMANCE_METRICS]
    neg_perf = [e for e in evidence_negative if e[u'metric'] in PERFORMANCE_METRICS]
    pos_wr = [e for e in evidence_positive if e[u'metric'] == u'win_rate']
    neg_wr = [e for e in evidence_negative if e[u'metric'] == u'win_rate']

    if pos_wr and not pos_perf:
        reason_codes.append(u'win_rate_not_decisive')
        # demote sole win_rate positive → neutral evidence
        for e in pos_wr:
            e[u'side'] = u'neutral'
            evidence_neutral.append(e)
        evidence_positive = [e for e in evidence_positive if e[u'metric'] != u'win_rate']
        pos_wr = []
    if neg_wr and not neg_perf:
        reason_codes.append(u'win_rate_not_decisive')
        for e in neg_wr:
            e[u'side'] = u'neutral'
            evidence_neutral.append(e)
        evidence_negative = [e for e in evidence_negative if e[u'metric'] != u'win_rate']
        neg_wr = []

    # At 20–49 battles win_rate is secondary (already flagged); never outweighs perf
    if battles < th[u'reliable_selected_battles'] and (pos_wr or neg_wr):
        if u'win_rate_not_decisive' not in reason_codes:
            # keep support codes but mark secondary weight
            pass

    n_pos = len(pos_perf)
    n_neg = len(neg_perf)

    # Class key metrics
    keys = CLASS_KEY_METRICS.get(vclass, (u'damage_avg', u'frags_avg', u'survival_rate'))
    key_pos = 0
    key_neg = 0
    key_usable = 0
    for km in keys:
        row = by_name.get(km)
        if row is None:
            metrics_skipped.append(_skip_row(km, u'unavailable'))
            continue
        if not _usable_metric_row(row):
            # already skipped above if in metrics list; ensure key absence noted
            if not any(s.get(u'metric') == km for s in metrics_skipped):
                metrics_skipped.append(_skip_row(km, _skip_reason_for_row(row)))
            continue
        key_usable += 1
        band = classify_percentile(row.get(u'percentile'), th)
        if band == u'positive':
            key_pos += 1
        elif band == u'negative':
            key_neg += 1

    if key_usable < th[u'min_core_metrics']:
        reason_codes.append(u'insufficient_core_metrics')
        if decision_conf == CONF_RELIABLE:
            decision_conf = CONF_LIMITED
            allow_strong = False
        # too few core metrics overall → cannot form fit/mismatch confidently
        usable_perf = n_pos + n_neg + len([
            e for e in evidence_neutral if e[u'metric'] in PERFORMANCE_METRICS
        ])
        if key_usable == 0 and usable_perf < th[u'min_core_metrics']:
            return _empty_fit(
                STATUS_INSUFFICIENT, SIGNAL_UNKNOWN, CONF_INSUFFICIENT,
                _dedupe_reasons(reason_codes + [u'insufficient_core_metrics']),
                selected_battles=battles, cohort=cohort_kind,
                metrics_used=metrics_used, metrics_skipped=metrics_skipped,
                evidence_positive=evidence_positive,
                evidence_negative=evidence_negative,
                evidence_neutral=evidence_neutral,
            )

    key_diverge = key_pos >= 1 and key_neg >= 1

    # --- Signal (no hidden score) ---
    signal = SIGNAL_NEUTRAL
    status = STATUS_OK

    if n_pos >= 2 and n_neg >= 2:
        signal = SIGNAL_MIXED
        status = STATUS_MIXED
        reason_codes.append(u'mixed_performance')
    elif key_diverge:
        signal = SIGNAL_MIXED
        status = STATUS_MIXED
        reason_codes.append(u'mixed_performance')
    elif allow_strong and n_pos >= th[u'strong_positive_min_metrics'] and n_neg <= 1 and key_pos >= 1:
        signal = SIGNAL_STRONG_FIT
        reason_codes.append(u'reliable_multi_metric_positive')
    elif allow_strong and n_neg >= th[u'strong_negative_min_metrics'] and n_pos <= 1 and key_neg >= 1:
        signal = SIGNAL_STRONG_MISMATCH
        reason_codes.append(u'reliable_multi_metric_negative')
    elif n_pos >= 2 and n_neg < n_pos:
        signal = SIGNAL_POSSIBLE_FIT
    elif n_neg >= 2 and n_pos < n_neg:
        signal = SIGNAL_POSSIBLE_MISMATCH
    elif decision_conf == CONF_LIMITED and n_pos >= 2 and n_neg <= 1:
        signal = SIGNAL_POSSIBLE_FIT
    elif decision_conf == CONF_LIMITED and n_neg >= 2 and n_pos <= 1:
        signal = SIGNAL_POSSIBLE_MISMATCH
    else:
        signal = SIGNAL_NEUTRAL
        status = STATUS_OK

    # Hard ban strong under limited / fallback
    if not allow_strong and signal in (SIGNAL_STRONG_FIT, SIGNAL_STRONG_MISMATCH):
        if signal == SIGNAL_STRONG_FIT:
            signal = SIGNAL_POSSIBLE_FIT
        else:
            signal = SIGNAL_POSSIBLE_MISMATCH
        reason_codes.append(u'fallback_limited' if u'fallback_limited' in reason_codes else u'comparison_limited_no_strong')

    if signal == SIGNAL_MIXED:
        status = STATUS_MIXED
    elif signal == SIGNAL_UNKNOWN:
        status = STATUS_INSUFFICIENT
    elif signal in (SIGNAL_STRONG_MISMATCH, SIGNAL_POSSIBLE_MISMATCH) and status == STATUS_OK:
        status = STATUS_OK
    elif signal in (SIGNAL_STRONG_FIT, SIGNAL_POSSIBLE_FIT, SIGNAL_NEUTRAL):
        status = STATUS_OK

    return {
        u'status': status,
        u'signal': signal,
        u'confidence': decision_conf,
        u'evidence_positive': evidence_positive,
        u'evidence_negative': evidence_negative,
        u'evidence_neutral': evidence_neutral,
        u'metrics_used': metrics_used,
        u'metrics_skipped': metrics_skipped,
        u'reason_codes': _dedupe_reasons(reason_codes),
        u'no_final_user_advice': True,
        u'selected_battles': battles,
        u'cohort': cohort_kind,
        u'vehicle_class': vclass,
    }


def _dedupe_reasons(codes):
    out = []
    seen = set()
    for c in codes:
        if c in seen:
            continue
        seen.add(c)
        out.append(c)
    return out


def format_stage0i_log_lines(model):
    lines = []
    if not isinstance(model, dict):
        lines.append(
            u'vehicle_fit_summary status=unavailable signal=unknown confidence=insufficient '
            u'selected_battles=None cohort=none positive_count=0 negative_count=0 '
            u'neutral_count=0 reason=no_model'
        )
        return lines
    pos = model.get(u'evidence_positive') or []
    neg = model.get(u'evidence_negative') or []
    neu = model.get(u'evidence_neutral') or []
    reasons = model.get(u'reason_codes') or []
    reason = u','.join([_as_text(r) for r in reasons[:8]]) if reasons else u''
    lines.append(
        u'vehicle_fit_summary status=%s signal=%s confidence=%s selected_battles=%s '
        u'cohort=%s positive_count=%s negative_count=%s neutral_count=%s reason=%s' % (
            model.get(u'status'),
            model.get(u'signal'),
            model.get(u'confidence'),
            model.get(u'selected_battles'),
            model.get(u'cohort'),
            len(pos),
            len(neg),
            len(neu),
            reason[:96],
        )
    )
    for e in pos + neg + neu:
        if not isinstance(e, dict):
            continue
        lines.append(
            u'vehicle_fit_evidence side=%s metric=%s percentile=%s delta_pct=%s '
            u'relevant=True reason=%s' % (
                e.get(u'side'),
                e.get(u'metric'),
                e.get(u'percentile'),
                e.get(u'delta_pct'),
                e.get(u'reason'),
            )
        )
    for s in model.get(u'metrics_skipped') or []:
        if not isinstance(s, dict):
            continue
        lines.append(
            u'vehicle_fit_skipped metric=%s reason=%s' % (
                s.get(u'metric'), s.get(u'reason'),
            )
        )
    lines.append(
        u'vehicle_fit_provenance comparison_scope=own_vehicles mode=random '
        u'deterministic=yes ai=no global_benchmark=no final_user_advice=no'
    )
    return lines


def log_has_pii(text):
    t = _as_text(text).lower().replace(u'_', u'').replace(u'-', u'')
    for m in _PII_MARKERS:
        mm = m.replace(u'_', u'').replace(u'-', u'')
        if mm and mm in t:
            return True
    return False


def log_has_forbidden_advice(text):
    t = _as_text(text).lower()
    for bad in _FORBIDDEN_ADVICE:
        if bad in t:
            return True
    return False


def has_hidden_score(model):
    """Guard: Stage 0I must not expose a scalar score field."""
    if not isinstance(model, dict):
        return False
    for k in (u'score', u'total_score', u'fit_score', u'hidden_score', u'wn8', u'wtr'):
        if k in model:
            return True
    return False
