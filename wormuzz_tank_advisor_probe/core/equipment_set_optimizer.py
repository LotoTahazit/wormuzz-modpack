# -*- coding: utf-8 -*-
"""
Full 3-slot equipment set optimizer (debug substrate).

Builds valid full-set combinations, evaluates each with a whole-descriptor
what-if (clone preferred; sequential full-set formula for pure tests).
Never sums single-slot deltas from equipment_optimizer.

Only calculation_status=complete sets are ranked.
UI reads equipment_set_optimizer via build_equipment_set_advice (0.2.25).
"""
from __future__ import print_function

import itertools
import time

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

try:
    from core import equipment_optimizer as eopt
except Exception:
    try:
        import equipment_optimizer as eopt
    except Exception:
        eopt = None

DECISION_BEST_ROLE = u'best_role_set'
DECISION_SAFE = u'safe_balanced_set'
DECISION_KEEP = u'keep_current'

# Hard cap — log when truncated.
MAX_COMBOS = 48
MAX_OPTIONS_PER_SLOT = 4

# Role → preferred standard families for combo generation (not a score).
_ROLE_FAMILIES = {
    u'active_scout': (u'optics', u'exhaust', u'commander_vision', u'turbo'),
    u'passive_scout': (u'exhaust', u'optics', u'commander_vision'),
    u'passive_scout_clip': (u'exhaust', u'optics', u'commander_vision'),
    u'scout_clip': (u'optics', u'exhaust', u'commander_vision', u'stabilizer'),
    u'combat_scout': (u'stabilizer', u'optics', u'rammer', u'aiming_drives'),
    u'wheeled_scout': (u'turbo', u'optics', u'stabilizer', u'exhaust'),
    u'lt_universal': (u'optics', u'exhaust', u'stabilizer', u'commander_vision'),
    u'mt_scout_support': (u'optics', u'exhaust', u'commander_vision', u'stabilizer'),
    u'sniper_td': (u'aiming_drives', u'improved_aiming', u'stabilizer', u'rammer'),
    u'ambush_td': (u'exhaust', u'aiming_drives', u'improved_aiming', u'stabilizer'),
    u'ht_turret': (u'aiming_drives', u'improved_aiming', u'rammer', u'stabilizer'),
    u'ht_fire_support': (u'rammer', u'aiming_drives', u'stabilizer', u'ventilation'),
    u'mt_fire_support': (u'aiming_drives', u'improved_aiming', u'stabilizer', u'rammer'),
    u'td_universal': (u'rammer', u'aiming_drives', u'stabilizer', u'ventilation'),
    u'ht_assault': (u'hardening', u'rammer', u'ventilation', u'stabilizer'),
    u'ht_front': (u'hardening', u'rammer', u'ventilation', u'stabilizer'),
    u'ht_superheavy': (u'hardening', u'rammer', u'ventilation', u'stabilizer'),
    u'mt_assault': (u'hardening', u'rammer', u'stabilizer', u'ventilation'),
    u'assault_td': (u'rammer', u'hardening', u'stabilizer', u'ventilation'),
    u'mt_flank': (u'turbo', u'stabilizer', u'rammer', u'aiming_drives'),
    u'mobile_fire': (u'rammer', u'turbo', u'stabilizer', u'aiming_drives'),
    u'mobile_artillery': (u'turbo', u'aiming_drives', u'rammer'),
    u'spg': (u'rammer', u'aiming_drives', u'ventilation'),
    u'spg_stun': (u'aiming_drives', u'rammer', u'ventilation'),
    u'spg_alpha': (u'aiming_drives', u'improved_aiming', u'rammer'),
    u'spg_rapid': (u'rammer', u'aiming_drives', u'ventilation'),
    u'spg_clip': (u'aiming_drives', u'ventilation', u'turbo'),
    u'universal_spg': (u'rammer', u'aiming_drives', u'ventilation'),
    u'clip_support': (u'aiming_drives', u'stabilizer', u'optics', u'turbo'),
    u'td_clip_support': (u'aiming_drives', u'stabilizer', u'optics', u'turbo'),
    u'ht_clip_support': (u'aiming_drives', u'stabilizer', u'ventilation', u'optics'),
    u'ht_support': (u'rammer', u'stabilizer', u'ventilation', u'aiming_drives'),
    u'ht_universal': (u'rammer', u'stabilizer', u'ventilation', u'aiming_drives'),
    u'universal_mt': (u'rammer', u'stabilizer', u'aiming_drives', u'ventilation'),
}

_DEFAULT_FAMILIES = (
    u'rammer', u'aiming_drives', u'stabilizer', u'ventilation',
    u'optics', u'hardening', u'turbo',
)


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


def _i(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        return int(v)
    except Exception:
        return None


def _now_ms():
    return int(time.time() * 1000)


def _is_special_id(eq_id):
    try:
        from core import equipment as eq
    except Exception:
        try:
            import equipment as eq
        except Exception:
            eq = None
    if eq is None:
        return False
    try:
        return bool(eq.is_special_equipment_id(eq_id))
    except Exception:
        return False


def _installed_slots(report):
    if ewi is not None:
        try:
            return list(ewi._installed_slots(report) or [])
        except Exception:
            pass
    out = []
    for i, s in enumerate((report or {}).get(u'equipment_slots') or []):
        if not isinstance(s, dict):
            continue
        out.append({
            u'slot_index': _i(s.get(u'index', s.get(u'slot_index', i))),
            u'installed_id': _t(s.get(u'installed') or s.get(u'installed_item_id')),
            u'installed_family': s.get(u'family') or s.get(u'category'),
            u'installed_special': bool(s.get(u'special')),
        })
    return out


def _family_compatible(report, family):
    if ewi is not None:
        row = ewi._compat_row(report, family)
        if isinstance(row, dict) and row.get(u'compatible') is False:
            return False
    return True


def _candidate_id_for_family(report, family):
    if ewi is not None:
        ids = ewi._candidate_ids_for_family(report, family) or []
        for cid in ids:
            if _is_special_id(cid):
                continue
            if ewi._id_compatible(report, family, cid):
                return cid
        return ids[0] if ids else (u'%s_standard' % family)
    return u'%s_standard' % family


def _rammer_blocked(report):
    if eopt is not None:
        try:
            from core import advisor_actionable as aa
        except Exception:
            try:
                import advisor_actionable as aa
            except Exception:
                aa = None
        if aa is not None:
            try:
                veto, _r, _c = aa.rammer_hard_veto(report)
                return bool(veto)
            except Exception:
                pass
    gun = (report or {}).get(u'gun') if isinstance(report, dict) else {}
    gun = gun if isinstance(gun, dict) else {}
    ls = _t(gun.get(u'loading_system')).lower()
    return bool(
        gun.get(u'is_clip')
        or ls in (u'magazine', u'clip', u'autoreload', u'autoreloader')
        or (_i(gun.get(u'clip_size')) or 0) > 1
    )


def role_families(role_key):
    return list(_ROLE_FAMILIES.get(role_key) or _DEFAULT_FAMILIES)


def _slot_options(report, slot, role_key, rammer_blocked):
    """Options for one slot: keep current; plus standard candidates (no new special)."""
    keep = {
        u'slot_index': slot.get(u'slot_index'),
        u'family': slot.get(u'installed_family'),
        u'id': slot.get(u'installed_id'),
        u'special': bool(slot.get(u'installed_special')),
        u'keep': True,
    }
    if slot.get(u'installed_special') or _is_special_id(slot.get(u'installed_id')):
        keep[u'special'] = True
        return [keep]

    options = [keep]
    seen_fam = set()
    if keep.get(u'family'):
        seen_fam.add(keep[u'family'])

    preferred = role_families(role_key) + list(_DEFAULT_FAMILIES)
    for fam in preferred:
        if fam in seen_fam:
            continue
        if rammer_blocked and fam == u'rammer':
            continue
        if not _family_compatible(report, fam):
            continue
        cid = _candidate_id_for_family(report, fam)
        if _is_special_id(cid):
            # new special without inventory proof — skip
            continue
        options.append({
            u'slot_index': slot.get(u'slot_index'),
            u'family': fam,
            u'id': cid,
            u'special': False,
            u'keep': False,
        })
        seen_fam.add(fam)
        if len(options) >= MAX_OPTIONS_PER_SLOT:
            break
    return options


def build_valid_combinations(report, role_key=None, max_combos=MAX_COMBOS):
    """
    Cartesian options with: unique categories, compatible, rammer veto,
    special preserved, no new special. Caps at max_combos.
    """
    slots = _installed_slots(report)
    if not slots:
        return [], {u'combos_built': 0, u'truncated': False, u'slot_count': 0}

    role_key = role_key or (
        eopt.resolve_role_key(report) if eopt is not None else None
    )
    blocked = _rammer_blocked(report)
    per_slot = [_slot_options(report, s, role_key, blocked) for s in slots]

    combos = []
    truncated = False
    for prod in itertools.product(*per_slot):
        cats = [p.get(u'family') for p in prod if p.get(u'family')]
        if len(cats) != len(set(cats)):
            continue  # no repeated category
        # special slots must keep original id
        ok_special = True
        for opt, base in zip(prod, slots):
            if base.get(u'installed_special') or _is_special_id(base.get(u'installed_id')):
                if _t(opt.get(u'id')) != _t(base.get(u'installed_id')):
                    ok_special = False
                    break
            if opt.get(u'special') and not opt.get(u'keep'):
                ok_special = False
                break
        if not ok_special:
            continue
        assignment = []
        for opt in prod:
            assignment.append({
                u'slot_index': opt.get(u'slot_index'),
                u'family': opt.get(u'family'),
                u'id': opt.get(u'id'),
                u'special': bool(opt.get(u'special')),
                u'keep': bool(opt.get(u'keep')),
            })
        is_current = all(a.get(u'keep') for a in assignment)
        # Magazine: never propose a set that still carries rammer unless it is pure keep_current.
        if blocked and u'rammer' in cats and not is_current:
            continue
        combos.append({
            u'categories': [a.get(u'family') for a in assignment],
            u'slot_assignment': assignment,
            u'is_current': is_current,
        })
        if len(combos) >= max_combos:
            truncated = True
            break

    # Ensure current set is present
    if combos and not any(c.get(u'is_current') for c in combos):
        cur = []
        for s in slots:
            cur.append({
                u'slot_index': s.get(u'slot_index'),
                u'family': s.get(u'installed_family'),
                u'id': s.get(u'installed_id'),
                u'special': bool(s.get(u'installed_special')),
                u'keep': True,
            })
        combos.insert(0, {
            u'categories': [a.get(u'family') for a in cur],
            u'slot_assignment': cur,
            u'is_current': True,
        })
        if len(combos) > max_combos:
            combos = combos[:max_combos]
            truncated = True

    return combos, {
        u'combos_built': len(combos),
        u'truncated': truncated,
        u'slot_count': len(slots),
        u'max_combos': max_combos,
        u'rammer_blocked': blocked,
    }


def project_full_set_formula(current_params, current_cats, new_cats):
    """
    Whole-set formula projection: undo current categories, apply new ones
    on one param vector. Not a sum of single-slot optimizer deltas.
    """
    if ewi is None:
        return {}, {}, {}, [], u'unavailable'
    seed = dict(current_params or {})
    # alias
    if seed.get(u'speed_forward') is None and seed.get(u'speed') is not None:
        seed[u'speed_forward'] = seed.get(u'speed')
    before = dict(seed)
    mid = dict(seed)
    for cat in current_cats or ():
        if not cat:
            continue
        for key in ewi.WHAT_IF_VECTOR:
            base = _f(mid.get(key))
            if base is None:
                continue
            undone = ewi._apply_formula(key, base, cat, installing=False)
            if undone is not None:
                mid[key] = undone
    for cat in new_cats or ():
        if not cat:
            continue
        for key in ewi.WHAT_IF_VECTOR:
            base = _f(mid.get(key))
            if base is None:
                continue
            applied = ewi._apply_formula(key, base, cat, installing=True)
            if applied is not None:
                mid[key] = applied
    after = mid
    delta = {}
    for key in ewi.WHAT_IF_VECTOR:
        b = _f(before.get(key))
        a = _f(after.get(key))
        if b is not None and a is not None:
            delta[key] = a - b
    effects = ewi.signed_effects_from_vectors(before, after, source=u'full_set_formula')
    # status: complete only if every family is formula-covered
    families = [c for c in list(current_cats or ()) + list(new_cats or ()) if c]
    for fam in families:
        if not ewi.formula_covers_family(fam):
            return before, after, delta, effects, u'partial'
    return before, after, delta, effects, u'complete'


def clone_apply_full_set(veh, slot_assignment, resolve_compact_descr=None):
    """
    Clone live descriptor; remove all then install full assignment on clone only.
    Returns (before, after, reason).
    """
    if veh is None:
        return None, None, u'no_vehicle'
    if ewi is None:
        return None, None, u'no_ewi'
    try:
        live = getattr(veh, 'descriptor', None)
        if live is None:
            return None, None, u'no_descriptor'
        cd = live.makeCompactDescr()
        from items.vehicles import VehicleDescr
        clone = VehicleDescr(compactDescr=cd)
        before = ewi.read_what_if_params_from_descr(clone)
        # remove existing devices (high index first)
        indexes = sorted(
            set(_i(a.get(u'slot_index')) for a in (slot_assignment or [])
                if _i(a.get(u'slot_index')) is not None),
            reverse=True,
        )
        # also clear common 0..2 if assignment shorter
        for idx in indexes:
            try:
                clone.removeOptionalDevice(int(idx), True)
            except Exception:
                pass
        for a in sorted(slot_assignment or [], key=lambda x: _i(x.get(u'slot_index')) or 0):
            idx = _i(a.get(u'slot_index'))
            if idx is None:
                continue
            install_cd = a.get(u'compact_descr')
            if install_cd is None and resolve_compact_descr is not None and a.get(u'id'):
                try:
                    install_cd = resolve_compact_descr(a.get(u'id'))
                except Exception:
                    install_cd = None
            if install_cd is None:
                return None, None, u'missing_compactDescr:%s' % a.get(u'id')
            try:
                clone.installOptionalDevice(install_cd, int(idx), True)
            except Exception as ex:
                return None, None, u'install_fail:%s:%s' % (a.get(u'id'), ex)
        after = ewi.read_what_if_params_from_descr(clone)
        return before, after, u'ok'
    except Exception as ex:
        return None, None, u'clone_fail:%s' % ex


def _gains_losses(before, after, effects=None):
    gains = []
    losses = []
    if effects and eopt is not None:
        # reuse significance via synthetic candidate
        cand = {u'effects': effects, u'current': before, u'projected': after}
        return eopt._effects_from_candidate(cand)
    if ewi is None:
        return gains, losses
    for key in ewi.WHAT_IF_VECTOR:
        b = _f((before or {}).get(key))
        a = _f((after or {}).get(key))
        side = ewi.classify_param_delta(key, b, a)
        if side is None:
            continue
        d = a - b
        if eopt is not None and not eopt.is_significant_change(key, b, d):
            continue
        row = {
            u'param': key,
            u'current_value': b,
            u'projected_value': a,
            u'delta': d,
            u'side': side,
        }
        if side == u'gain':
            gains.append(row)
        else:
            losses.append(row)
    return gains, losses


def _gain_magnitude(gains, priorities):
    """Transparent magnitude: sum of |delta/current| on priority gains."""
    pri = set(priorities or ())
    total = 0.0
    for g in gains or ():
        if g.get(u'param') not in pri:
            continue
        cur = _f(g.get(u'current_value'))
        d = _f(g.get(u'delta'))
        if cur is None or abs(cur) < 1e-9 or d is None:
            total += abs(d or 0)
        else:
            total += abs(d / cur)
    return total


def _rank_tuple(eval_row, priorities):
    """
    Transparent lexicographic order (not a hidden score):
    1) no critical loss
    2) no protected-metric loss (>=5%)
    3) priority-metric gains count
    4) significant gains count
    5) magnitude of priority gains
    """
    crit = 1 if eval_row.get(u'critical_loss') else 0
    prot = 1 if eval_row.get(u'protected_loss') else 0
    pri = set(priorities or ())
    pg = sum(1 for g in (eval_row.get(u'gains') or []) if g.get(u'param') in pri)
    ng = len(eval_row.get(u'gains') or [])
    mag = _f(eval_row.get(u'gain_magnitude')) or 0.0
    return (crit, prot, -pg, -ng, -mag)


def evaluate_combination(combo, report, priorities, priority_metric,
                         current_params=None, clone_fn=None, role_key=None):
    """
    Evaluate one full set. clone_fn(assignment)->(before,after,reason) optional.
    """
    cats = list(combo.get(u'categories') or [])
    assignment = list(combo.get(u'slot_assignment') or [])
    current_slots = _installed_slots(report)
    current_cats = [s.get(u'installed_family') for s in current_slots]

    before = after = None
    effects = []
    status = u'unavailable'
    mode = u'unavailable'
    reason = None

    # Current set: no change — complete baseline without requiring formula cover.
    if combo.get(u'is_current'):
        seed = current_params
        if seed is None and ewi is not None:
            seed = ewi._params_from_report(report)
        seed = dict(seed or {})
        if seed.get(u'speed_forward') is None and seed.get(u'speed') is not None:
            seed[u'speed_forward'] = seed.get(u'speed')
        before = dict(seed)
        after = dict(seed)
        effects = []
        status = u'complete'
        mode = u'baseline'
        reason = u'current_baseline'
    elif clone_fn is not None:
        try:
            before, after, reason = clone_fn(assignment)
        except Exception as ex:
            before = after = None
            reason = u'clone_fn_fail:%s' % ex
        if reason == u'ok' and before is not None and after is not None:
            mode = u'clone'
            if ewi is not None:
                effects = ewi.signed_effects_from_vectors(
                    before, after, source=u'full_set_clone')
            measured = set(k for k in (before or {}) if _f(before.get(k)) is not None)
            measured |= set(k for k in (after or {}) if _f(after.get(k)) is not None)
            # complete if priority-related families expected effects measured
            status = u'complete'
            if ewi is not None:
                expected = set()
                for fam in cats:
                    expected.update(ewi.family_expected_effects(fam) or ())
                if expected - measured:
                    status = u'partial'

    if status != u'complete':
        seed = current_params
        if seed is None and ewi is not None:
            seed = ewi._params_from_report(report)
        before, after, _delta, effects, status = project_full_set_formula(
            seed, current_cats, cats)
        mode = u'formula'
        reason = reason or u'formula_fallback'

    if status != u'complete':
        return {
            u'categories': cats,
            u'slot_assignment': assignment,
            u'is_current': bool(combo.get(u'is_current')),
            u'calculation_status': status,
            u'calculation_mode': mode,
            u'current': before or {},
            u'projected': after or {},
            u'gains': [],
            u'losses': [],
            u'critical_loss': None,
            u'protected_loss': None,
            u'decision': None,
            u'reasons': [u'status_%s' % status, _t(reason)],
            u'gain_magnitude': 0.0,
            u'priority_gain_count': 0,
            u'significant_gain_count': 0,
        }

    gains, losses = _gains_losses(before, after, effects=effects)
    crit = None
    prot = None
    if eopt is not None:
        crit = eopt.critical_loss_for(priority_metric, priorities, losses)
        prot = eopt.find_protected_loss(role_key, losses)
    pri = set(priorities or ())
    pg = sum(1 for g in gains if g.get(u'param') in pri)
    mag = _gain_magnitude(gains, priorities)
    reasons = []
    if combo.get(u'is_current'):
        reasons.append(u'current_set')
    if crit:
        reasons.append(u'critical_loss_on_%s' % crit.get(u'param'))
    if prot:
        reasons.append(u'protected_loss_on_%s' % prot.get(u'param'))
    if pg:
        reasons.append(u'priority_gains_%s' % pg)
    if not gains:
        reasons.append(u'no_significant_gains')

    return {
        u'categories': cats,
        u'slot_assignment': assignment,
        u'is_current': bool(combo.get(u'is_current')),
        u'calculation_status': u'complete',
        u'calculation_mode': mode,
        u'current': before or {},
        u'projected': after or {},
        u'gains': gains,
        u'losses': losses,
        u'critical_loss': crit,
        u'protected_loss': prot,
        u'decision': None,  # filled when selected
        u'reasons': reasons,
        u'gain_magnitude': mag,
        u'priority_gain_count': pg,
        u'significant_gain_count': len(gains),
        u'clone_reason': reason,
    }


def select_sets(evaluated, priorities):
    """
    Pick best_role_set, safe_balanced_set, keep_current from complete evals.
    """
    complete = [
        e for e in (evaluated or [])
        if e.get(u'calculation_status') == u'complete'
    ]
    current = None
    for e in complete:
        if e.get(u'is_current'):
            current = e
            break

    keep = current
    if keep is not None:
        keep = dict(keep)
        keep[u'decision'] = DECISION_KEEP
        if u'current_set' not in (keep.get(u'reasons') or []):
            keep[u'reasons'] = list(keep.get(u'reasons') or []) + [u'keep_baseline']

    # safe: no critical/protected loss, prefer non-current with gains
    safe_pool = [
        e for e in complete
        if not e.get(u'critical_loss') and not e.get(u'protected_loss')
    ]
    safe_pool_sorted = sorted(safe_pool, key=lambda e: _rank_tuple(e, priorities))
    safe = None
    for e in safe_pool_sorted:
        if e.get(u'is_current'):
            continue
        if (e.get(u'priority_gain_count') or 0) > 0 or (e.get(u'significant_gain_count') or 0) > 0:
            safe = dict(e)
            safe[u'decision'] = DECISION_SAFE
            safe[u'reasons'] = list(safe.get(u'reasons') or []) + [u'safe_no_critical_loss']
            break

    # best role: no critical loss + priority gains, best rank
    best = None
    role_pool = [
        e for e in complete
        if not e.get(u'critical_loss') and not e.get(u'protected_loss')
        and (e.get(u'priority_gain_count') or 0) > 0
        and not e.get(u'is_current')
    ]
    if role_pool:
        role_pool_sorted = sorted(role_pool, key=lambda e: _rank_tuple(e, priorities))
        best = dict(role_pool_sorted[0])
        best[u'decision'] = DECISION_BEST_ROLE
        best[u'reasons'] = list(best.get(u'reasons') or []) + [u'best_role_rank']

    # If nothing beats current on priority gains → keep wins as primary
    improved = best is not None or (
        safe is not None and (safe.get(u'priority_gain_count') or 0) > 0
    )
    if not improved:
        best = None
        # safe without priority gains still optional; drop if only noise
        if safe is not None and (safe.get(u'significant_gain_count') or 0) == 0:
            safe = None

    return {
        u'best_role_set': best,
        u'safe_balanced_set': safe,
        u'keep_current': keep,
        u'primary': best or safe or keep,
    }


def build_equipment_set_optimizer(report, role_key=None, weak_metric=None,
                                  clone_apply_fn=None, max_combos=MAX_COMBOS,
                                  current_params=None):
    """
    Debug model equipment_set_optimizer.
    clone_apply_fn(assignment) -> (before, after, reason) for full-set clone.
    """
    t0 = _now_ms()
    report = report if isinstance(report, dict) else {}
    if eopt is not None:
        role_key = role_key or eopt.resolve_role_key(report)
        if weak_metric is None:
            weak_metric = eopt.extract_weak_metric(report)
        priorities = eopt.priority_params_for_role(role_key, weak_metric=weak_metric)
    else:
        priorities = (u'reload', u'aiming_time', u'dispersion')
    priority_metric = priorities[0] if priorities else None

    combos, build_meta = build_valid_combinations(
        report, role_key=role_key, max_combos=max_combos)

    evaluated = []
    skipped_partial = 0
    for combo in combos:
        row = evaluate_combination(
            combo, report, priorities, priority_metric,
            current_params=current_params, clone_fn=clone_apply_fn,
            role_key=role_key,
        )
        if row.get(u'calculation_status') != u'complete':
            skipped_partial += 1
            continue
        evaluated.append(row)

    selected = select_sets(evaluated, priorities)
    elapsed = _now_ms() - t0
    perf = {
        u'elapsed_ms': elapsed,
        u'combos_built': build_meta.get(u'combos_built'),
        u'combos_evaluated_complete': len(evaluated),
        u'combos_skipped_incomplete': skipped_partial,
        u'truncated': build_meta.get(u'truncated'),
        u'max_combos': max_combos,
        u'slot_count': build_meta.get(u'slot_count'),
        u'rammer_blocked': build_meta.get(u'rammer_blocked'),
    }

    return {
        u'version': u'0.2.25',
        u'status': u'ok' if evaluated else u'empty',
        u'role_key': role_key,
        u'role_protected_metrics': list(eopt.role_protected_metrics(role_key) if eopt else ()),
        u'priority_metric': priority_metric,
        u'priority_params': list(priorities),
        u'stats_hint': weak_metric,
        u'best_role_set': selected.get(u'best_role_set'),
        u'safe_balanced_set': selected.get(u'safe_balanced_set'),
        u'keep_current': selected.get(u'keep_current'),
        u'primary': selected.get(u'primary'),
        u'candidates': evaluated,
        u'perf': perf,
        u'ranking_order': [
            u'no_critical_loss',
            u'no_protected_loss',
            u'priority_gain_count',
            u'significant_gain_count',
            u'gain_magnitude',
        ],
    }
