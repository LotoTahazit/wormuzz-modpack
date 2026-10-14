# -*- coding: utf-8 -*-
"""Owned-tank recommendations from session cache (pure, no inventory scan)."""
from __future__ import print_function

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

MAX_BETTER = 3
MAX_SIMILAR = 2
EVIDENCE_MARGIN = 0.08
MIN_EVIDENCE_METRICS = 2

# Locative role phrase for «на …»
_ROLE_LOCATIVE = {
    u'scout': u'на разведчиках',
    u'sniper': u'на снайперских ПТ',
    u'mobile_support': u'на мобильной поддержке',
    u'clip_support': u'на магазинной поддержке',
    u'universal_mt': u'на универсальных СТ',
    u'ht_front': u'на тяжёлых первой линии',
    u'assault_td': u'на штурмовых ПТ',
    u'spg': u'на артиллерии',
}

# Close profile subroles for «лучше вам подходят» vs selected tank.
_CLOSE_SUBROLE = {
    u'sniper': frozenset((u'sniper',)),
    u'assault_td': frozenset((u'assault_td',)),
    u'ht_front': frozenset((u'ht_front', u'assault_td')),
    u'scout': frozenset((u'scout',)),
    u'clip_support': frozenset((u'clip_support', u'mobile_support')),
    u'mobile_support': frozenset((u'mobile_support', u'clip_support')),
    u'universal_mt': frozenset((u'universal_mt', u'mobile_support', u'clip_support')),
    u'spg': frozenset((u'spg',)),
}

_STYLE_TRAIT_KEYS = frozenset((
    u'sniper', u'scout', u'assault', u'clip', u'mobile', u'support',
))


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
        return float(v)
    except Exception:
        return None


def _tank_name(snap):
    name = _t(snap.get(u'user_name') or snap.get(u'name') or u'')
    if name:
        return name
    cd = _i(snap.get(u'int_cd'))
    return u'танк %s' % cd if cd is not None else u'танк'


def _gun_key(snap):
    g = _t(snap.get(u'gun_loading') or u'')
    if g in (u'magazine', u'autoreloader', u'single_shot'):
        return g
    if snap.get(u'is_clip') is True:
        return u'magazine'
    return u'single_shot'


def _style_traits(snap, role):
    """Combat style tags: sniper/scout/assault/clip/mobile/support."""
    traits = set()
    if role == u'sniper':
        traits.add(u'sniper')
    elif role == u'scout':
        traits.add(u'scout')
    elif role == u'assault_td':
        traits.add(u'assault')
    elif role == u'ht_front':
        traits.update((u'assault', u'support'))
    elif role == u'clip_support':
        traits.update((u'clip', u'support'))
    elif role == u'mobile_support':
        traits.update((u'mobile', u'support'))
    elif role == u'universal_mt':
        traits.add(u'mobile')
    elif role == u'spg':
        traits.add(u'support')

    gun = _gun_key(snap)
    if gun in (u'magazine', u'autoreloader'):
        traits.add(u'clip')
    cats = snap.get(u'installed_categories') or []
    if set(cats) & set((u'optics', u'exhaust', u'commander_vision')):
        traits.add(u'scout')
    return frozenset(t for t in traits if t in _STYLE_TRAIT_KEYS)


def _eligible_owned(peers, selected_int_cd=None):
    out = []
    sel = _i(selected_int_cd)
    for snap in peers or []:
        if not isinstance(snap, dict):
            continue
        if psp is None or not psp.snap_eligible(snap):
            continue
        role = psp.classify_profile_role(snap)
        if not role:
            continue
        cd = _i(snap.get(u'int_cd'))
        if sel is not None and cd == sel:
            continue
        row = dict(snap)
        row[u'_profile_role'] = role
        out.append(row)
    return out


def _evidence_metrics(snap, role, tier_meds, global_meds):
    """Role metrics where this tank is clearly above same-tier / global usual."""
    if psp is None:
        return []
    metrics = (psp.PROFILE_ROLES.get(role) or {}).get(u'metrics') or ()
    found = []
    for m in metrics:
        if m == u'win_rate':
            continue
        r = psp._metric_rel(snap, m, tier_meds, global_meds)
        if r is not None and r >= EVIDENCE_MARGIN:
            found.append((m, r))
    found.sort(key=lambda x: -x[1])
    return found


def _fmt_metric_proof(snap, metric, rel):
    if psp is None:
        return None
    label = psp._METRIC_RU.get(metric) or metric
    val = _f(snap.get(metric))
    if val is None:
        return None
    pct = int(round(rel * 100.0))
    if metric in psp._RATE_METRICS:
        base = u'%.0f%%' % val
    elif metric == u'frags_avg':
        base = u'%.1f' % val
    else:
        base = u'%d' % int(round(val))
    if pct > 0:
        return u'%s %s (+%d%% к уровню)' % (label, base, pct)
    return u'%s %s' % (label, base)


def _tank_score(snap, role, tier_meds, global_meds):
    if psp is None:
        return None
    return psp._tank_score(snap, role, tier_meds, global_meds)


def _resolve_selected_role(selected_snap, selected_role_key=None, selected_role=None):
    if selected_role in (psp.PROFILE_ROLES or {}):
        return selected_role
    if psp is not None and selected_role_key:
        mapped = psp.ADVISOR_TO_PROFILE.get(selected_role_key)
        if mapped in (psp.PROFILE_ROLES or {}):
            return mapped
    if isinstance(selected_snap, dict):
        pr = psp.classify_profile_role(selected_snap) if psp else selected_snap.get(u'profile_role')
        if pr in (psp.PROFILE_ROLES or {}):
            return pr
    return None


def _score_better_candidates(peers, style_profile, selected_int_cd=None,
                             selected_role=None):
    if psp is None:
        return []
    if not isinstance(style_profile, dict) or style_profile.get(u'status') != u'ok':
        return []
    if selected_role not in (psp.PROFILE_ROLES or {}):
        return []
    strong = list(style_profile.get(u'strong') or [])
    if not strong:
        return []

    close = _CLOSE_SUBROLE.get(selected_role) or frozenset((selected_role,))
    eligible = _eligible_owned(peers, selected_int_cd=selected_int_cd)
    all_known = []
    for snap in peers or []:
        if isinstance(snap, dict) and psp.snap_eligible(snap) and psp.classify_profile_role(snap):
            all_known.append(snap)
    if len(all_known) < 2:
        return []
    tier_meds = psp._tier_medians(all_known)
    global_meds = psp._global_medians(all_known)

    scored = []
    for snap in eligible:
        role = snap[u'_profile_role']
        if role not in close or role not in strong:
            continue
        ev = _evidence_metrics(snap, role, tier_meds, global_meds)
        if len(ev) < MIN_EVIDENCE_METRICS:
            continue
        sc = _tank_score(snap, role, tier_meds, global_meds)
        if sc is None or sc < EVIDENCE_MARGIN:
            continue
        scored.append((sc, snap, role, ev[:MIN_EVIDENCE_METRICS]))
    scored.sort(key=lambda x: -x[0])
    return scored


def build_better_fits(peers, style_profile, selected_int_cd=None,
                      selected_role=None, selected_role_key=None,
                      selected_snap=None):
    """
    Max 3 owned tanks in a close subrole to selected (evidence required).
    Equal weight; abs metrics only within tier; win_rate ignored.
    """
    sel_role = _resolve_selected_role(
        selected_snap, selected_role_key=selected_role_key, selected_role=selected_role)
    scored = _score_better_candidates(
        peers, style_profile, selected_int_cd=selected_int_cd, selected_role=sel_role)
    lines = []
    for _sc, snap, role, ev in scored[:MAX_BETTER]:
        name = _tank_name(snap)
        loc = _ROLE_LOCATIVE.get(role) or u'на этой роли'
        bits = []
        for m, r in ev:
            proof = _fmt_metric_proof(snap, m, r)
            if proof:
                bits.append(proof)
        if len(bits) < MIN_EVIDENCE_METRICS:
            continue
        proof = u'; '.join(bits[:MIN_EVIDENCE_METRICS])
        lines.append(u'• %s — %s %s.' % (name, loc, proof))
    return lines


def _similar_blurb(snap, role):
    label = (psp.PROFILE_ROLES.get(role) or {}).get(u'label') or role
    gun = _gun_key(snap)
    cats = snap.get(u'installed_categories') or []
    scoutish = bool(set(cats) & set((u'optics', u'exhaust', u'commander_vision')))
    if role == u'clip_support' and scoutish:
        return u'магазинная поддержка с упором на разведку'
    if role == u'clip_support' and gun == u'magazine':
        return u'магазинная поддержка'
    if role == u'scout' and gun == u'magazine':
        return u'разведка с магазинным орудием'
    if gun == u'autoreloader':
        return u'%s с дозарядкой' % label
    if gun == u'magazine' and role not in (u'clip_support',):
        return u'%s с магазинным орудием' % label
    return label


def build_similar_style(peers, selected_snap, selected_int_cd=None,
                        selected_role=None, exclude_int_cds=None):
    """
    Max 2 similar owned tanks. Similar ≠ better.
    Cross-class only with ≥2 shared style traits.
    """
    if psp is None:
        return []
    sel = selected_snap if isinstance(selected_snap, dict) else None
    sel_cd = _i(selected_int_cd)
    if sel is None:
        for snap in peers or []:
            if isinstance(snap, dict) and _i(snap.get(u'int_cd')) == sel_cd:
                sel = snap
                break
    if sel is None:
        return []

    sel_role = selected_role or psp.classify_profile_role(sel) or sel.get(u'profile_role')
    if sel_role not in (psp.PROFILE_ROLES or {}):
        return []
    sel_lvl = _i(sel.get(u'level'))
    sel_gun = _gun_key(sel)
    sel_class = _t(sel.get(u'vehicle_class'))
    sel_traits = _style_traits(sel, sel_role)
    close = _CLOSE_SUBROLE.get(sel_role) or frozenset((sel_role,))

    skip = set(_i(x) for x in (exclude_int_cds or ()) if _i(x) is not None)
    if sel_cd is not None:
        skip.add(sel_cd)

    candidates = []
    for snap in _eligible_owned(peers, selected_int_cd=sel_cd):
        cd = _i(snap.get(u'int_cd'))
        if cd in skip:
            continue
        role = snap[u'_profile_role']
        lvl = _i(snap.get(u'level'))
        if sel_lvl is None or lvl is None or abs(lvl - sel_lvl) > 1:
            continue
        vclass = _t(snap.get(u'vehicle_class'))
        cand_traits = _style_traits(snap, role)
        overlap = sel_traits & cand_traits
        if vclass != sel_class:
            if len(overlap) < 2:
                continue
        elif role not in close and role != sel_role and not overlap:
            continue
        gun = _gun_key(snap)
        gun_rank = 0 if gun == sel_gun else (1 if gun != u'single_shot' else 2)
        role_rank = 0 if role == sel_role else 1
        trait_rank = -len(overlap)
        candidates.append((role_rank, gun_rank, trait_rank, abs(lvl - sel_lvl), snap, role))

    if not candidates:
        return []
    candidates.sort(key=lambda x: (x[0], x[1], x[2], x[3]))
    lines = []
    for _rr, _gr, _tr, _ld, snap, role in candidates[:MAX_SIMILAR]:
        name = _tank_name(snap)
        blurb = _similar_blurb(snap, role)
        lines.append(u'• %s — %s.' % (name, blurb.rstrip(u'.')))
    return lines


def build_tank_recommendation_lines(
        peers, style_profile, selected_int_cd=None, selected_snap=None,
        selected_role_key=None):
    """
    User-facing blocks. Empty list if evidence insufficient.
    Profile affinity is session-stable; only selected exclusion changes.
    """
    if not isinstance(style_profile, dict) or style_profile.get(u'status') != u'ok':
        return []

    selected_role = _resolve_selected_role(
        selected_snap, selected_role_key=selected_role_key)

    scored = _score_better_candidates(
        peers, style_profile, selected_int_cd=selected_int_cd,
        selected_role=selected_role)
    better = build_better_fits(
        peers, style_profile, selected_int_cd=selected_int_cd,
        selected_role=selected_role, selected_snap=selected_snap,
        selected_role_key=selected_role_key)
    exclude = [_i(s[1].get(u'int_cd')) for s in scored[:MAX_BETTER]]
    similar = build_similar_style(
        peers, selected_snap, selected_int_cd=selected_int_cd,
        selected_role=selected_role, exclude_int_cds=exclude)

    lines = []
    if better:
        lines.append(u'Лучше вам подходят:')
        lines.extend(better)
    if similar:
        lines.append(u'Похожие по стилю:')
        lines.extend(similar)
    return lines
