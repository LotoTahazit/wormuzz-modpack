# -*- coding: utf-8 -*-
"""
Single-slot equipment replacement ranking (debug / optimizer substrate).

Uses only equipment_what_if rows with calculation_status=complete and
recommendable=True. No hidden aggregate score — every decision exposes
priority_metric, gains, losses, critical_loss, decision, reason.

UI advice paths must not consume this model yet (0.2.17).
"""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

try:
    from core import equipment_what_if as ewi
except Exception:
    try:
        import equipment_what_if as ewi
    except Exception:
        ewi = None

DECISION_RECOMMENDED = u'recommended'
DECISION_TRADEOFF = u'tradeoff'
DECISION_REJECTED = u'rejected'
DECISION_KEEP = u'keep_current'

# Role → ordered equipment param priorities (what-if vector keys).
_ROLE_PRIORITY = {
    # Scout: view, camo, mobility
    u'active_scout': (u'view_range', u'concealment', u'speed_forward', u'engine_power'),
    u'passive_scout': (u'concealment', u'view_range', u'speed_forward'),
    u'passive_scout_clip': (u'concealment', u'view_range', u'speed_forward'),
    u'scout_clip': (u'view_range', u'concealment', u'speed_forward', u'engine_power'),
    u'combat_scout': (u'view_range', u'reload', u'stabilization', u'concealment'),
    u'wheeled_scout': (u'speed_forward', u'view_range', u'engine_power', u'concealment'),
    u'lt_universal': (u'view_range', u'concealment', u'speed_forward'),
    u'mt_scout_support': (u'view_range', u'concealment', u'speed_forward'),
    # Sniper: accuracy, aim, reload
    u'sniper_td': (u'dispersion', u'aiming_time', u'reload'),
    u'ambush_td': (u'concealment', u'dispersion', u'aiming_time', u'reload'),
    u'ht_turret': (u'dispersion', u'aiming_time', u'reload', u'hp'),
    u'ht_fire_support': (u'dispersion', u'aiming_time', u'reload'),
    u'mt_fire_support': (u'dispersion', u'aiming_time', u'reload'),
    u'td_universal': (u'dispersion', u'aiming_time', u'reload'),
    # Assault: hp, stabilization, reload
    u'ht_assault': (u'hp', u'stabilization', u'reload'),
    u'ht_front': (u'hp', u'stabilization', u'reload'),
    u'ht_superheavy': (u'hp', u'stabilization', u'reload'),
    u'mt_assault': (u'hp', u'stabilization', u'reload'),
    u'assault_td': (u'hp', u'stabilization', u'reload'),
    # Flank / mobile: speed, power, stab
    u'mt_flank': (u'speed_forward', u'engine_power', u'stabilization'),
    u'mobile_fire': (u'speed_forward', u'engine_power', u'stabilization', u'reload'),
    u'mobile_artillery': (u'speed_forward', u'engine_power', u'aiming_time'),
    # SPG: aim, accuracy, reload
    u'spg': (u'aiming_time', u'dispersion', u'reload'),
    u'spg_stun': (u'aiming_time', u'dispersion', u'reload'),
    u'spg_alpha': (u'aiming_time', u'dispersion', u'reload'),
    u'spg_rapid': (u'reload', u'aiming_time', u'dispersion'),
    u'spg_clip': (u'aiming_time', u'dispersion', u'reload'),
    u'universal_spg': (u'aiming_time', u'dispersion', u'reload'),
    # Clip / support / universal — subrole evidence
    u'clip_support': (u'aiming_time', u'stabilization', u'view_range', u'reload'),
    u'td_clip_support': (u'aiming_time', u'stabilization', u'reload'),
    u'ht_clip_support': (u'aiming_time', u'stabilization', u'reload'),
    u'ht_support': (u'reload', u'stabilization', u'aiming_time', u'hp'),
    u'ht_universal': (u'reload', u'hp', u'stabilization', u'aiming_time'),
    u'universal_mt': (u'reload', u'stabilization', u'aiming_time', u'speed_forward'),
}

_DEFAULT_PRIORITY = (u'reload', u'aiming_time', u'dispersion', u'hp', u'view_range')

# Player-stat weakness → equipment params (hint only; cannot alone force replace).
_WEAK_HINT = {
    u'damage_avg': (u'reload', u'aiming_time', u'dispersion', u'stabilization'),
    u'frags_avg': (u'reload', u'aiming_time', u'stabilization'),
    u'hit_rate': (u'aiming_time', u'dispersion', u'stabilization'),
    u'assist_avg': (u'view_range', u'concealment'),
    u'spotted_avg': (u'view_range', u'concealment', u'speed_forward'),
    u'survival_rate': (u'hp', u'speed_forward', u'module_hp'),
    u'blocked_avg': (u'hp',),
}

# Absolute floors — below this, change is noise (not significant).
_ABS_FLOOR = {
    u'reload': 0.12,
    u'aiming_time': 0.06,
    u'dispersion': 0.008,
    u'stabilization': 0.01,
    u'view_range': 4.0,
    u'speed_forward': 0.8,
    u'speed_backward': 0.5,
    u'engine_power': 15.0,
    u'hp': 40.0,
    u'concealment': 0.008,
    u'traverse': 0.8,
    u'module_hp': 20.0,
}

# Relative significance threshold (fraction of current).
_REL_MIN = 0.015  # 1.5%

# Role-protected metrics — worsening >= 5% blocks recommend/compromise (0.2.25).
PROTECTED_LOSS_THRESHOLD = 0.05

_ROLE_PROTECTED = {
    u'sniper_td': (u'dispersion', u'view_range', u'concealment'),
}

_SCOUT_ROLES = frozenset((
    u'active_scout', u'passive_scout', u'passive_scout_clip', u'scout_clip',
    u'combat_scout', u'wheeled_scout', u'lt_universal', u'mt_scout_support',
))

_ASSAULT_ROLES = frozenset((
    u'ht_assault', u'ht_front', u'ht_superheavy', u'mt_assault', u'assault_td',
    u'ht_support', u'ht_universal',
))

_SPG_ROLES = frozenset((
    u'spg', u'spg_stun', u'spg_alpha', u'spg_rapid', u'spg_clip', u'universal_spg',
    u'mobile_artillery',
))

_CLIP_SUPPORT_ROLES = frozenset((
    u'clip_support', u'td_clip_support', u'ht_clip_support',
))

_LOWER_BETTER_PARAMS = frozenset((
    u'reload', u'aiming_time', u'dispersion', u'stabilization', u'intra_clip_reload',
))


def role_protected_metrics(role_key):
    """Subrole metrics that must not worsen by >=5% in equipment advice."""
    rk = _t(role_key)
    if rk in _ROLE_PROTECTED:
        return frozenset(_ROLE_PROTECTED[rk])
    if rk in _SCOUT_ROLES:
        return frozenset((u'view_range', u'concealment', u'speed_forward'))
    if rk in _ASSAULT_ROLES:
        return frozenset((u'hp', u'stabilization', u'reload'))
    if rk in _SPG_ROLES:
        return frozenset((u'aiming_time', u'reload'))
    if rk in _CLIP_SUPPORT_ROLES:
        return frozenset((u'aiming_time', u'speed_forward', u'intra_clip_reload', u'reload'))
    return frozenset()


def relative_worsening_fraction(param, current_value, delta=None, projected_value=None):
    """Fraction of worsening vs current (0 if improvement)."""
    cur = _f(current_value)
    if cur is None or abs(cur) < 1e-9:
        return None
    d = _f(delta)
    if d is None:
        proj = _f(projected_value)
        if proj is None:
            return None
        d = proj - cur
    if param in _LOWER_BETTER_PARAMS:
        if d <= 0:
            return 0.0
        return abs(d) / abs(cur)
    if d >= 0:
        return 0.0
    return abs(d) / abs(cur)


def find_protected_loss(role_key, losses, threshold=PROTECTED_LOSS_THRESHOLD):
    """First protected-metric loss at or above threshold."""
    protected = role_protected_metrics(role_key)
    if not protected:
        return None
    for loss in losses or ():
        if not isinstance(loss, dict):
            continue
        param = loss.get(u'param')
        if param not in protected:
            continue
        frac = relative_worsening_fraction(
            param, loss.get(u'current_value'),
            delta=loss.get(u'delta'), projected_value=loss.get(u'projected_value'),
        )
        if frac is not None and frac >= threshold:
            return {
                u'param': param,
                u'current_value': loss.get(u'current_value'),
                u'projected_value': loss.get(u'projected_value'),
                u'delta': loss.get(u'delta'),
                u'worsening_fraction': frac,
            }
    return None


def _t(v):
    if v is None:
        return u''
    try:
        if isinstance(v, unicode):
            return v
        return unicode(v)
    except Exception:
        return u'%s' % v


def _f(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        return float(v)
    except Exception:
        return None


def _lower_better():
    if ewi is not None:
        return getattr(ewi, '_LOWER_BETTER', frozenset())
    return frozenset((u'reload', u'aiming_time', u'dispersion', u'stabilization'))


def effect_side(param, current, projected):
    if ewi is not None:
        return ewi.classify_param_delta(param, current, projected)
    cur = _f(current)
    proj = _f(projected)
    if cur is None or proj is None:
        return None
    d = proj - cur
    if abs(d) < 1e-9:
        return None
    if param in _lower_better():
        return u'gain' if d < 0 else u'loss'
    return u'gain' if d > 0 else u'loss'


def is_significant_change(param, current, delta):
    """Significance gate — tiny deltas never drive recommended."""
    d = _f(delta)
    if d is None or abs(d) < 1e-12:
        return False
    floor = _ABS_FLOOR.get(param, 0.05)
    if abs(d) < floor:
        return False
    cur = _f(current)
    if cur is not None and abs(cur) > 1e-9:
        if abs(d / cur) < _REL_MIN:
            return False
    return True


def priority_params_for_role(role_key, weak_metric=None):
    """
    Ordered priority params for role. weak_metric may boost already-role
    params to the front — never injects off-role params that alone force
    a replacement.
    """
    base = list(_ROLE_PRIORITY.get(role_key) or _DEFAULT_PRIORITY)
    hint = list(_WEAK_HINT.get(weak_metric) or ())
    ordered = []
    for p in hint:
        if p in base and p not in ordered:
            ordered.append(p)
    for p in base:
        if p not in ordered:
            ordered.append(p)
    return tuple(ordered)


def extract_weak_metric(report):
    """Best negative fit metric — hint only."""
    fit = (report or {}).get(u'vehicle_fit') if isinstance(report, dict) else None
    if not isinstance(fit, dict):
        return None
    best = None
    best_pct = 0
    for e in fit.get(u'evidence_negative') or []:
        if not isinstance(e, dict) or not e.get(u'relevant'):
            continue
        m = e.get(u'metric')
        if not m:
            continue
        try:
            pct = abs(float(e.get(u'delta_pct') or 0))
        except Exception:
            pct = 0
        if pct >= best_pct:
            best_pct = pct
            best = m
    return best


def resolve_role_key(report):
    if not isinstance(report, dict):
        return None
    if report.get(u'_role_key'):
        return report.get(u'_role_key')
    try:
        from core import advisor_mvp as mvp
    except Exception:
        try:
            import advisor_mvp as mvp
        except Exception:
            mvp = None
    if mvp is None:
        return None
    try:
        setup = report.get(u'setup_advice') or {}
        fields = report.get(u'fields') or {}
        key, _line = mvp._resolve_role(setup, fields, report)
        return key
    except Exception:
        return None


def _effects_from_candidate(cand):
    """Normalize gains/losses from candidate effects or delta dict."""
    gains = []
    losses = []
    effects = cand.get(u'effects') if isinstance(cand, dict) else None
    if isinstance(effects, list) and effects:
        for e in effects:
            if not isinstance(e, dict):
                continue
            param = e.get(u'param')
            side = e.get(u'side') or effect_side(
                param, e.get(u'current_value'), e.get(u'projected_value'))
            d = _f(e.get(u'delta'))
            cur = _f(e.get(u'current_value'))
            if side is None or d is None:
                continue
            if not is_significant_change(param, cur, d):
                continue
            row = {
                u'param': param,
                u'current_value': cur,
                u'projected_value': _f(e.get(u'projected_value')),
                u'delta': d,
                u'side': side,
            }
            if side == u'gain':
                gains.append(row)
            elif side == u'loss':
                losses.append(row)
        return gains, losses

    delta = cand.get(u'delta') if isinstance(cand, dict) else None
    current = cand.get(u'current') if isinstance(cand, dict) else None
    projected = cand.get(u'projected') if isinstance(cand, dict) else None
    if not isinstance(delta, dict):
        return gains, losses
    current = current if isinstance(current, dict) else {}
    projected = projected if isinstance(projected, dict) else {}
    for param, d0 in delta.items():
        d = _f(d0)
        cur = _f(current.get(param))
        proj = _f(projected.get(param))
        if proj is None and cur is not None and d is not None:
            proj = cur + d
        side = effect_side(param, cur, proj)
        if side is None or d is None:
            continue
        if not is_significant_change(param, cur, d):
            continue
        row = {
            u'param': param,
            u'current_value': cur,
            u'projected_value': proj,
            u'delta': d,
            u'side': side,
        }
        if side == u'gain':
            gains.append(row)
        elif side == u'loss':
            losses.append(row)
    return gains, losses


def _gain_params(gains):
    return set(g.get(u'param') for g in gains if g.get(u'param'))


def _loss_params(losses):
    return set(l.get(u'param') for l in losses if l.get(u'param'))


def critical_loss_for(priority_metric, priorities, losses):
    """
    Critical = significant loss on the primary priority_metric, or on any
    of the top-2 role priorities.
    """
    if not losses:
        return None
    crit_set = set()
    if priority_metric:
        crit_set.add(priority_metric)
    for p in list(priorities or [])[:2]:
        crit_set.add(p)
    for loss in losses:
        if loss.get(u'param') in crit_set:
            return {
                u'param': loss.get(u'param'),
                u'current_value': loss.get(u'current_value'),
                u'projected_value': loss.get(u'projected_value'),
                u'delta': loss.get(u'delta'),
            }
    return None


def classify_replacement(cand, role_key, priorities, priority_metric,
                         weak_metric=None):
    """
    Returns decision dict with explicit fields (no hidden score).
    Only call for complete+recommendable candidates.
    """
    gains, losses = _effects_from_candidate(cand)
    gp = _gain_params(gains)
    lp = _loss_params(losses)
    pri_set = set(priorities or ())
    priority_gains = [g for g in gains if g.get(u'param') in pri_set]
    crit = critical_loss_for(priority_metric, priorities, losses)

    # Stats hint alone cannot force replace.
    stats_only = bool(weak_metric) and not priority_gains and not gains

    if crit is not None:
        return {
            u'decision': DECISION_REJECTED,
            u'priority_metric': priority_metric,
            u'gains': gains,
            u'losses': losses,
            u'critical_loss': crit,
            u'protected_loss': None,
            u'reason': u'critical_loss_on_%s' % crit.get(u'param'),
            u'stats_hint': weak_metric,
        }

    prot = find_protected_loss(role_key, losses)
    if prot is not None:
        return {
            u'decision': DECISION_REJECTED,
            u'priority_metric': priority_metric,
            u'gains': gains,
            u'losses': losses,
            u'critical_loss': None,
            u'protected_loss': prot,
            u'reason': u'protected_loss_on_%s' % prot.get(u'param'),
            u'stats_hint': weak_metric,
        }

    if not gains:
        if stats_only:
            return {
                u'decision': DECISION_KEEP,
                u'priority_metric': priority_metric,
                u'gains': [],
                u'losses': losses,
                u'critical_loss': None,
                u'reason': u'stats_hint_alone_not_enough',
                u'stats_hint': weak_metric,
            }
        if losses:
            # worsens something, no gain
            main_hit = priority_metric in lp if priority_metric else False
            return {
                u'decision': DECISION_REJECTED if main_hit else DECISION_KEEP,
                u'priority_metric': priority_metric,
                u'gains': [],
                u'losses': losses,
                u'critical_loss': None,
                u'reason': (
                    u'worsens_priority_no_gain' if main_hit
                    else u'no_significant_improvement'
                ),
                u'stats_hint': weak_metric,
            }
        return {
            u'decision': DECISION_KEEP,
            u'priority_metric': priority_metric,
            u'gains': [],
            u'losses': [],
            u'critical_loss': None,
            u'reason': u'no_significant_improvement',
            u'stats_hint': weak_metric,
        }

    if not priority_gains:
        # Gains exist but off-role → rejected (does not match role)
        return {
            u'decision': DECISION_REJECTED,
            u'priority_metric': priority_metric,
            u'gains': gains,
            u'losses': losses,
            u'critical_loss': None,
            u'reason': u'gains_not_aligned_with_role',
            u'stats_hint': weak_metric,
        }

    if losses:
        return {
            u'decision': DECISION_TRADEOFF,
            u'priority_metric': priority_metric,
            u'gains': gains,
            u'losses': losses,
            u'critical_loss': None,
            u'reason': u'proven_gain_and_loss',
            u'stats_hint': weak_metric,
        }

    return {
        u'decision': DECISION_RECOMMENDED,
        u'priority_metric': priority_metric,
        u'gains': gains,
        u'losses': [],
        u'critical_loss': None,
        u'reason': u'priority_gain_no_critical_loss',
        u'stats_hint': weak_metric,
    }


def _eligible_candidate(cand):
    if not isinstance(cand, dict):
        return False
    if cand.get(u'calculation_status') != u'complete':
        return False
    if not cand.get(u'recommendable'):
        return False
    if cand.get(u'veto'):
        return False
    if cand.get(u'compatible') is False:
        return False
    return True


def evaluate_slot(slot_row, role_key, priorities, priority_metric, weak_metric=None):
    """Rank eligible single replacements for one installed slot."""
    installed_fam = (slot_row or {}).get(u'installed_family')
    installed_id = (slot_row or {}).get(u'installed_id')
    evaluations = []
    skipped = []

    for cand in (slot_row or {}).get(u'candidates') or []:
        if not isinstance(cand, dict):
            continue
        cid = cand.get(u'candidate_id')
        cfam = cand.get(u'candidate_family')
        # same module — keep
        if cid and installed_id and _t(cid) == _t(installed_id):
            skipped.append({
                u'candidate_id': cid,
                u'candidate_family': cfam,
                u'decision': DECISION_KEEP,
                u'reason': u'same_module',
                u'priority_metric': priority_metric,
                u'gains': [],
                u'losses': [],
                u'critical_loss': None,
            })
            continue
        if not _eligible_candidate(cand):
            skipped.append({
                u'candidate_id': cid,
                u'candidate_family': cfam,
                u'decision': DECISION_REJECTED,
                u'reason': u'not_complete_or_not_recommendable',
                u'priority_metric': priority_metric,
                u'gains': [],
                u'losses': [],
                u'critical_loss': None,
                u'calculation_status': cand.get(u'calculation_status'),
                u'veto': cand.get(u'veto'),
                u'recommendable': cand.get(u'recommendable'),
            })
            continue
        # same family retier still allowed if different id
        decision = classify_replacement(
            cand, role_key, priorities, priority_metric, weak_metric=weak_metric)
        evaluations.append({
            u'candidate_id': cid,
            u'candidate_family': cfam,
            u'remove_family': installed_fam,
            u'remove_id': installed_id,
            u'calculation_status': cand.get(u'calculation_status'),
            u'recommendable_gate': True,
            u'priority_metric': decision.get(u'priority_metric'),
            u'gains': decision.get(u'gains') or [],
            u'losses': decision.get(u'losses') or [],
            u'critical_loss': decision.get(u'critical_loss'),
            u'decision': decision.get(u'decision'),
            u'reason': decision.get(u'reason'),
            u'stats_hint': decision.get(u'stats_hint'),
        })

    # Stable order: recommended → tradeoff → keep → rejected; no numeric score.
    _order = {
        DECISION_RECOMMENDED: 0,
        DECISION_TRADEOFF: 1,
        DECISION_KEEP: 2,
        DECISION_REJECTED: 3,
    }

    def _sort_key(row):
        dec = row.get(u'decision')
        # secondary: more priority gains listed first (count only — visible field)
        pg = sum(
            1 for g in (row.get(u'gains') or [])
            if g.get(u'param') in set(priorities or ())
        )
        return (_order.get(dec, 9), -pg, _t(row.get(u'candidate_family')))

    evaluations.sort(key=_sort_key)

    best = None
    for row in evaluations:
        if row.get(u'decision') in (DECISION_RECOMMENDED, DECISION_TRADEOFF):
            best = row
            break
    if best is None:
        for row in evaluations:
            if row.get(u'decision') == DECISION_KEEP:
                best = row
                break

    return {
        u'slot_index': (slot_row or {}).get(u'slot_index'),
        u'installed_id': installed_id,
        u'installed_family': installed_fam,
        u'installed_special': (slot_row or {}).get(u'installed_special'),
        u'priority_metric': priority_metric,
        u'priority_params': list(priorities or ()),
        u'evaluations': evaluations,
        u'skipped': skipped,
        u'best': best,
    }


def build_equipment_optimizer(report, what_if=None, role_key=None, weak_metric=None):
    """
    Debug model equipment_optimizer.
    Consumes equipment_what_if; does not mutate descriptors or UI paths.
    """
    report = report if isinstance(report, dict) else {}
    what_if = what_if if isinstance(what_if, dict) else report.get(u'equipment_what_if')
    if not isinstance(what_if, dict):
        return {
            u'version': u'0.2.17',
            u'status': u'unavailable',
            u'reason': u'missing_equipment_what_if',
            u'role_key': role_key,
            u'slots': [],
            u'totals': {},
        }

    role_key = role_key or resolve_role_key(report)
    if weak_metric is None:
        weak_metric = extract_weak_metric(report)
    priorities = priority_params_for_role(role_key, weak_metric=weak_metric)
    priority_metric = priorities[0] if priorities else None

    slot_rows = []
    totals = {
        u'slots': 0,
        u'evaluated': 0,
        u'recommended': 0,
        u'tradeoff': 0,
        u'rejected': 0,
        u'keep_current': 0,
        u'skipped': 0,
    }

    for sl in what_if.get(u'slots') or []:
        if not isinstance(sl, dict):
            continue
        # special installed → all ordinary already vetoed in what_if; still record
        row = evaluate_slot(
            sl, role_key, priorities, priority_metric, weak_metric=weak_metric)
        slot_rows.append(row)
        totals[u'slots'] += 1
        totals[u'evaluated'] += len(row.get(u'evaluations') or [])
        totals[u'skipped'] += len(row.get(u'skipped') or [])
        for ev in row.get(u'evaluations') or []:
            dec = ev.get(u'decision')
            if dec == DECISION_RECOMMENDED:
                totals[u'recommended'] += 1
            elif dec == DECISION_TRADEOFF:
                totals[u'tradeoff'] += 1
            elif dec == DECISION_REJECTED:
                totals[u'rejected'] += 1
            elif dec == DECISION_KEEP:
                totals[u'keep_current'] += 1

    return {
        u'version': u'0.2.17',
        u'status': u'ok' if slot_rows else u'empty',
        u'role_key': role_key,
        u'priority_metric': priority_metric,
        u'priority_params': list(priorities),
        u'stats_hint': weak_metric,
        u'significance': {
            u'rel_min': _REL_MIN,
            u'abs_floor': dict(_ABS_FLOOR),
        },
        u'slots': slot_rows,
        u'totals': totals,
    }
