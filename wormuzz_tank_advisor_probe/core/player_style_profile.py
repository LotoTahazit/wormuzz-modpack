# -*- coding: utf-8 -*-
"""Personal play-style profile from session-cache owned-tank stats (pure)."""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

MIN_BATTLES = 20
MIN_TANKS = 2
STRONG_MARGIN = 0.08
WEAK_MARGIN = 0.08
MAX_STRONG = 2

# Profile roles (user-facing keys → RU label + role-relevant metrics).
# win_rate is intentionally absent everywhere.
PROFILE_ROLES = {
    u'scout': {
        u'label': u'разведка',
        u'metrics': (u'assist_avg', u'spotted_avg', u'survival_rate'),
    },
    u'sniper': {
        u'label': u'снайпер',
        u'metrics': (u'damage_avg', u'hit_rate', u'frags_avg'),
    },
    u'mobile_support': {
        u'label': u'мобильная поддержка',
        u'metrics': (u'damage_avg', u'assist_avg', u'frags_avg'),
    },
    u'clip_support': {
        u'label': u'магазинная поддержка',
        u'metrics': (u'assist_avg', u'frags_avg', u'damage_avg'),
    },
    u'universal_mt': {
        u'label': u'универсальный СТ',
        u'metrics': (u'damage_avg', u'assist_avg', u'survival_rate', u'frags_avg'),
    },
    u'ht_front': {
        u'label': u'тяжёлые танки первой линии',
        u'metrics': (u'blocked_avg', u'damage_avg', u'survival_rate'),
    },
    u'assault_td': {
        u'label': u'штурмовая ПТ',
        u'metrics': (u'damage_avg', u'frags_avg', u'blocked_avg', u'survival_rate'),
    },
    u'spg': {
        u'label': u'артиллерия',
        u'metrics': (u'damage_avg', u'assist_avg', u'survival_rate'),
    },
}

_RATE_METRICS = frozenset((u'survival_rate', u'hit_rate'))
_ABS_METRICS = frozenset((
    u'damage_avg', u'assist_avg', u'frags_avg', u'spotted_avg', u'blocked_avg',
))
_METRIC_RU = {
    u'damage_avg': u'урон',
    u'frags_avg': u'количество уничтоженных противников',
    u'assist_avg': u'помощь союзникам',
    u'spotted_avg': u'засвет',
    u'blocked_avg': u'блокирование',
    u'hit_rate': u'точность',
    u'survival_rate': u'выживаемость',
}

INSUFFICIENT_TEXT = (
    u'Профиль стиля появится, когда на нескольких танках будет не менее 20 боёв.'
)


def _t(v):
    if v is None:
        return u''
    try:
        if isinstance(v, unicode):
            return v
        return unicode(v)
    except Exception:
        return u''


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


def _median(vals):
    xs = [_f(v) for v in vals]
    xs = [x for x in xs if x is not None]
    n = len(xs)
    if n == 0:
        return None
    xs.sort()
    mid = n // 2
    if n % 2:
        return xs[mid]
    return (xs[mid - 1] + xs[mid]) / 2.0


def _mean(vals):
    xs = [_f(v) for v in vals]
    xs = [x for x in xs if x is not None]
    if not xs:
        return None
    return float(sum(xs)) / float(len(xs))


# Advisor MVP role keys → profile bucket (8 user-facing styles).
ADVISOR_TO_PROFILE = {
    u'active_scout': u'scout',
    u'passive_scout': u'scout',
    u'scout_clip': u'scout',
    u'passive_scout_clip': u'scout',
    u'combat_scout': u'scout',
    u'wheeled_scout': u'scout',
    u'lt_universal': u'scout',
    u'sniper_td': u'sniper',
    u'ambush_td': u'sniper',
    u'mobile_fire': u'mobile_support',
    u'clip_support': u'clip_support',
    u'td_clip_support': u'clip_support',
    u'td_universal': u'sniper',
    u'universal_mt': u'universal_mt',
    u'mt_assault': u'universal_mt',
    u'mt_flank': u'mobile_support',
    u'mt_fire_support': u'mobile_support',
    u'mt_scout_support': u'scout',
    u'ht_front': u'ht_front',
    u'ht_support': u'ht_front',
    u'ht_assault': u'ht_front',
    u'ht_turret': u'ht_front',
    u'ht_fire_support': u'ht_front',
    u'ht_clip_support': u'ht_front',
    u'ht_superheavy': u'ht_front',
    u'ht_universal': u'ht_front',
    u'assault_td': u'assault_td',
    u'spg': u'spg',
    u'spg_stun': u'spg',
    u'spg_alpha': u'spg',
    u'spg_rapid': u'spg',
    u'mobile_artillery': u'spg',
    u'spg_clip': u'spg',
    u'universal_spg': u'spg',
}

ROLE_STATUS_KNOWN = u'known'
ROLE_STATUS_UNKNOWN = u'unknown'

# Canonical sample ids so Stage0J/equipment classify preserves family from category list.
_CATEGORY_SAMPLE_ID = {
    u'optics': u'coatedOptics',
    u'exhaust': u'additionalInvisibilityDevice_tier1',
    u'commander_vision': u'commandersView',
    u'stabilizer': u'aimingStabilizer_tier1',
    u'turbo': u'turbocharger',
    u'ventilation': u'improvedVentilation_tier2',
    u'rammer': u'tankRammer_tier2',
    u'aiming_drives': u'enhancedAimDrives_tier1',
    u'improved_aiming': u'improvedSights_tier1',
    u'hardening': u'extraHealthReserve_tier1',
    u'rotation_mechanism': u'improvedRotationMechanism',
    u'improved_configuration': u'improvedConfiguration',
}


def _load_stage0j():
    try:
        from core import stage0j as s0j
        return s0j
    except Exception:
        try:
            import stage0j as s0j
            return s0j
        except Exception:
            return None


def _load_advisor_mvp():
    try:
        from core import advisor_mvp as mvp
        return mvp
    except Exception:
        try:
            import advisor_mvp as mvp
            return mvp
        except Exception:
            return None


def attach_role_traits(snap, vehicle_class=None, gun=None, installed_categories=None,
                       combat_traits=None):
    """
    Enrich cache snap with role traits using Stage0J detect_archetype + MVP _resolve_role.
    Does not touch dossiers or inventory — caller supplies gun/equipment already on hand.
    """
    if not isinstance(snap, dict):
        return snap
    vclass = vehicle_class if vehicle_class is not None else snap.get(u'vehicle_class')
    gun = dict(gun or {})
    if not gun and snap.get(u'is_clip') is not None:
        gun[u'is_clip'] = snap.get(u'is_clip')
        gun[u'loading_system'] = snap.get(u'gun_loading') or (
            u'magazine' if snap.get(u'is_clip') else u'single_shot'
        )
    cats = list(installed_categories if installed_categories is not None else (
        snap.get(u'installed_categories') or []
    ))
    traits = dict(combat_traits or {})
    for k in (u'hp', u'speed', u'armor_front', u'has_turret', u'level'):
        if traits.get(k) is None and snap.get(k) is not None:
            traits[k] = snap.get(k)
    if traits.get(u'level') is None and snap.get(u'level') is not None:
        traits[u'level'] = snap.get(u'level')
    loading = gun.get(u'loading_system')
    if not loading:
        if gun.get(u'is_clip') or (_i(gun.get(u'clip_size')) or 0) > 1:
            loading = u'magazine'
        elif _t(gun.get(u'loading_system')) == u'autoreloader':
            loading = u'autoreloader'
        else:
            loading = u'single_shot'
    gun[u'loading_system'] = loading
    if loading == u'magazine':
        gun[u'is_clip'] = True

    snap[u'vehicle_class'] = vclass
    snap[u'gun_loading'] = loading
    snap[u'is_clip'] = bool(gun.get(u'is_clip'))
    snap[u'installed_categories'] = cats
    for k, v in traits.items():
        if v is not None:
            snap[k] = v

    s0j = _load_stage0j()
    mvp = _load_advisor_mvp()
    arch = {u'archetype': u'unknown', u'confidence': u'unknown', u'evidence': []}
    eq_items = []
    for c in cats:
        sample = _CATEGORY_SAMPLE_ID.get(c, c)
        eq_items.append({u'id': sample, u'name': sample, u'category': c})
    if s0j is not None:
        ctx = {
            u'vehicle_class': vclass,
            u'gun': gun,
            u'equipment': eq_items,
            u'equipment_items': eq_items,
        }
        try:
            arch = s0j.detect_archetype(ctx) or arch
        except Exception:
            pass

    snap[u'archetype'] = arch.get(u'archetype') or u'unknown'
    snap[u'archetype_confidence'] = arch.get(u'confidence') or u'unknown'
    snap[u'archetype_evidence'] = list(arch.get(u'evidence') or [])

    advisor_key = None
    if mvp is not None:
        setup = {
            u'archetype': snap[u'archetype'],
            u'archetype_confidence': snap[u'archetype_confidence'],
            u'archetype_evidence': snap[u'archetype_evidence'],
        }
        fields = {u'vehicle_class': {u'status': u'ok', u'value': vclass}}
        if snap.get(u'level') is not None:
            fields[u'level'] = {u'status': u'ok', u'value': snap.get(u'level')}
        eff = {}
        if snap.get(u'hp') is not None:
            eff[u'hp'] = snap.get(u'hp')
        if snap.get(u'speed') is not None:
            eff[u'speed'] = snap.get(u'speed')
        report = {
            u'vehicle_class': vclass,
            u'level': snap.get(u'level'),
            u'gun': gun,
            u'equipment_items': eq_items,
            u'equipment_slots': [
                {u'index': i, u'installed': it[u'id']} for i, it in enumerate(eq_items)
            ],
            u'effective_params': eff,
            u'combat_traits': {
                u'hp': snap.get(u'hp'),
                u'speed': snap.get(u'speed'),
                u'armor_front': snap.get(u'armor_front'),
                u'has_turret': snap.get(u'has_turret'),
                u'level': snap.get(u'level'),
                u'installed_categories': cats,
            },
        }
        try:
            advisor_key, _line = mvp._resolve_role(setup, fields, report)
        except Exception:
            advisor_key = None

    profile = ADVISOR_TO_PROFILE.get(advisor_key) if advisor_key else None
    snap[u'advisor_role'] = advisor_key
    snap[u'profile_role'] = profile
    snap[u'role_status'] = ROLE_STATUS_KNOWN if profile else ROLE_STATUS_UNKNOWN
    return snap


def cache_role_summary(peers, min_battles=MIN_BATTLES):
    """Counts for debug log / insufficient diagnosis."""
    peers = list(peers or [])
    total = len(peers)
    b20 = 0
    with_class = 0
    roles_known = 0
    roles_unknown = 0
    roles_missing = 0
    distinct = set()
    for snap in peers:
        if not isinstance(snap, dict):
            continue
        if snap.get(u'vehicle_class'):
            with_class += 1
        b = _i(snap.get(u'battles'))
        if b is not None and b >= int(min_battles) and snap.get(u'mode') in (None, u'random'):
            if snap.get(u'dossier_ok') is not False:
                b20 += 1
        st = snap.get(u'role_status')
        pr = snap.get(u'profile_role')
        if st == ROLE_STATUS_KNOWN and pr in PROFILE_ROLES:
            roles_known += 1
            distinct.add(pr)
        elif st == ROLE_STATUS_UNKNOWN:
            roles_unknown += 1
        elif pr in PROFILE_ROLES and st is None:
            # test fixtures may set profile_role only
            roles_known += 1
            distinct.add(pr)
        else:
            roles_missing += 1
    return {
        u'vehicles_total': total,
        u'battles_20_plus': b20,
        u'with_vehicle_class': with_class,
        u'roles_known': roles_known,
        u'roles_unknown': roles_unknown,
        u'roles_missing': roles_missing,
        u'distinct_roles': sorted(distinct),
        u'distinct_role_count': len(distinct),
    }


def format_cache_debug_line(summary, status):
    s = summary or {}
    return (
        u'player_style_profile_cache vehicles_total=%s battles_20_plus=%s '
        u'roles_known=%s roles_unknown=%s distinct_roles=%s status=%s'
        % (
            s.get(u'vehicles_total', 0),
            s.get(u'battles_20_plus', 0),
            s.get(u'roles_known', 0),
            s.get(u'roles_unknown', 0),
            s.get(u'distinct_role_count', 0),
            status or u'insufficient',
        )
    )


def snap_eligible(snap, min_battles=MIN_BATTLES):
    if not isinstance(snap, dict):
        return False
    mode = snap.get(u'mode')
    if mode not in (None, u'random'):
        return False
    if snap.get(u'dossier_ok') is False:
        return False
    b = _i(snap.get(u'battles'))
    if b is None or b < int(min_battles):
        return False
    if not snap.get(u'vehicle_class') or _i(snap.get(u'level')) is None:
        return False
    return True


def classify_profile_role(snap):
    """
    Profile role from cache role traits only.
    role_status=unknown → excluded. Missing traits → None.
    """
    if not isinstance(snap, dict):
        return None
    if snap.get(u'role_status') == ROLE_STATUS_UNKNOWN:
        return None
    forced = snap.get(u'profile_role')
    if forced in PROFILE_ROLES:
        return forced
    return None


def _tier_medians(eligible):
    """Per-tier medians for absolute metrics only (never mix tiers)."""
    by_tier = {}
    for snap in eligible:
        lvl = _i(snap.get(u'level'))
        if lvl is None:
            continue
        bucket = by_tier.setdefault(lvl, {})
        for m in _ABS_METRICS:
            v = _f(snap.get(m))
            if v is None:
                continue
            bucket.setdefault(m, []).append(v)
    out = {}
    for lvl, metrics in by_tier.items():
        out[lvl] = {}
        for m, vals in metrics.items():
            med = _median(vals)
            if med is not None:
                out[lvl][m] = med
    return out


def _global_medians(eligible):
    out = {}
    for m in _RATE_METRICS:
        med = _median([snap.get(m) for snap in eligible])
        if med is not None:
            out[m] = med
    return out


def _metric_rel(snap, metric, tier_meds, global_meds):
    """Relative delta vs same-tier (absolute) or global (rates). Never uses win_rate."""
    if metric == u'win_rate':
        return None
    v = _f(snap.get(metric))
    if v is None:
        return None
    if metric in _RATE_METRICS:
        base = global_meds.get(metric)
    else:
        lvl = _i(snap.get(u'level'))
        base = (tier_meds.get(lvl) or {}).get(metric)
    if base is None or abs(base) < 1e-9:
        return None
    return (v - base) / abs(base)


def _tank_score(snap, role_key, tier_meds, global_meds):
    metrics = (PROFILE_ROLES.get(role_key) or {}).get(u'metrics') or ()
    rels = []
    for m in metrics:
        r = _metric_rel(snap, m, tier_meds, global_meds)
        if r is not None:
            rels.append(r)
    return _mean(rels)


def _evidence_metrics(role_key, role_snaps, all_eligible, tier_meds, global_meds, stronger):
    """Metrics where role mean rel is clearly above/below player-wide mean."""
    metrics = (PROFILE_ROLES.get(role_key) or {}).get(u'metrics') or ()
    picked = []
    for m in metrics:
        role_rels = []
        all_rels = []
        for s in role_snaps:
            r = _metric_rel(s, m, tier_meds, global_meds)
            if r is not None:
                role_rels.append(r)
        for s in all_eligible:
            r = _metric_rel(s, m, tier_meds, global_meds)
            if r is not None:
                all_rels.append(r)
        rm = _mean(role_rels)
        am = _mean(all_rels)
        if rm is None or am is None:
            continue
        if stronger and rm - am >= 0.04:
            picked.append(m)
        elif (not stronger) and am - rm >= 0.04:
            picked.append(m)
    return picked[:3]


def _join_metric_ru(metrics):
    labels = [_METRIC_RU.get(m) for m in metrics if _METRIC_RU.get(m)]
    labels = [x for x in labels if x]
    if not labels:
        return u''
    if len(labels) == 1:
        return labels[0]
    if len(labels) == 2:
        return u'%s и %s' % (labels[0], labels[1])
    return u'%s и %s' % (u', '.join(labels[:-1]), labels[-1])


def format_profile_lines(model):
    """User-facing lines (0–2)."""
    if not isinstance(model, dict):
        return [INSUFFICIENT_TEXT]
    if model.get(u'status') != u'ok':
        return [INSUFFICIENT_TEXT]
    lines = []
    strong = model.get(u'strong') or []
    weak = model.get(u'weak')
    if strong:
        labels = [PROFILE_ROLES[k][u'label'] for k in strong if k in PROFILE_ROLES]
        if len(labels) == 1:
            head = u'Ваш сильный стиль: %s.' % labels[0]
        else:
            head = u'Ваш сильный стиль: %s и %s.' % (labels[0], labels[1])
        ev = model.get(u'strong_evidence') or []
        ev_t = _join_metric_ru(ev)
        if ev_t:
            head = (
                u'%s На этих машинах %s выше ваших обычных результатов.'
                % (head.rstrip(u'.'), ev_t)
            )
        lines.append(head)
    if weak and weak in PROFILE_ROLES:
        label = PROFILE_ROLES[weak][u'label']
        # «Тяжёлые танки первой линии пока даются сложнее…»
        if weak == u'ht_front':
            lead = u'Тяжёлые танки первой линии пока даются сложнее'
        else:
            lead = u'%s пока даётся сложнее' % (label[:1].upper() + label[1:])
        ev = model.get(u'weak_evidence') or []
        ev_t = _join_metric_ru(ev)
        if ev_t:
            lines.append(u'%s: %s ниже.' % (lead, ev_t))
        else:
            lines.append(u'%s.' % lead)
    if not lines:
        return [INSUFFICIENT_TEXT]
    return lines


def build_style_profile(peers, selected_int_cd=None, min_battles=MIN_BATTLES):
    """
    Build profile from session-cache peer snaps only.
    Equal weight per eligible tank (selected cannot dominate by battles).
    Absolute metrics compared only within the same tier.
    win_rate never decides strong/weak.
    role_status=unknown excluded (counted in summary).
    """
    peers = list(peers or [])
    summary = cache_role_summary(peers, min_battles=min_battles)
    battles_ok = []
    unknown_roles = 0
    missing_roles = 0
    for snap in peers:
        if not snap_eligible(snap, min_battles=min_battles):
            continue
        battles_ok.append(snap)
        st = snap.get(u'role_status')
        if st == ROLE_STATUS_UNKNOWN:
            unknown_roles += 1
        elif st is None and snap.get(u'profile_role') not in PROFILE_ROLES:
            missing_roles += 1

    eligible = []
    for snap in battles_ok:
        role = classify_profile_role(snap)
        if not role:
            continue
        row = dict(snap)
        row[u'_profile_role'] = role
        eligible.append(row)

    def _insuf(reason):
        model = {
            u'status': u'insufficient',
            u'reason': reason,
            u'strong': [],
            u'weak': None,
            u'lines': [INSUFFICIENT_TEXT],
            u'eligible_count': len(eligible),
            u'roles_seen': [],
            u'roles_unknown': unknown_roles,
            u'cache_summary': summary,
            u'selected_int_cd': _i(selected_int_cd),
        }
        model[u'debug_line'] = format_cache_debug_line(summary, u'insufficient')
        return model

    if missing_roles and not eligible and battles_ok:
        return _insuf(u'roles_missing')
    if len(eligible) < MIN_TANKS:
        if unknown_roles and not eligible:
            return _insuf(u'roles_unknown')
        return _insuf(u'too_few_tanks')

    by_role = {}
    for snap in eligible:
        by_role.setdefault(snap[u'_profile_role'], []).append(snap)

    roles_seen = sorted(by_role.keys())
    if len(roles_seen) < 2:
        return _insuf(u'too_few_roles')

    tier_meds = _tier_medians(eligible)
    global_meds = _global_medians(eligible)

    role_scores = {}
    for role, snaps in by_role.items():
        # Equal weight per tank — ignore battle counts / selected overweight.
        scores = []
        for s in snaps:
            sc = _tank_score(s, role, tier_meds, global_meds)
            if sc is not None:
                scores.append(sc)
        ms = _mean(scores)
        if ms is not None:
            role_scores[role] = ms

    if len(role_scores) < 2:
        return _insuf(u'no_scores')

    overall = _mean(list(role_scores.values()))
    if overall is None:
        overall = 0.0

    ranked = sorted(role_scores.items(), key=lambda kv: kv[1], reverse=True)
    strong = []
    for role, sc in ranked:
        if len(strong) >= MAX_STRONG:
            break
        if sc - overall >= STRONG_MARGIN:
            strong.append(role)

    weak = None
    for role, sc in reversed(ranked):
        if role in strong:
            continue
        if overall - sc >= WEAK_MARGIN:
            weak = role
            break

    strong_ev = []
    if strong:
        top = strong[0]
        strong_ev = _evidence_metrics(
            top, by_role.get(top) or [], eligible, tier_meds, global_meds, True,
        )
        if len(strong) > 1:
            for m in _evidence_metrics(
                strong[1], by_role.get(strong[1]) or [], eligible,
                tier_meds, global_meds, True,
            ):
                if m not in strong_ev:
                    strong_ev.append(m)
            strong_ev = strong_ev[:3]

    weak_ev = []
    if weak:
        weak_ev = _evidence_metrics(
            weak, by_role.get(weak) or [], eligible, tier_meds, global_meds, False,
        )

    model = {
        u'status': u'ok',
        u'strong': strong,
        u'weak': weak,
        u'strong_evidence': strong_ev,
        u'weak_evidence': weak_ev,
        u'role_scores': role_scores,
        u'overall_score': overall,
        u'eligible_count': len(eligible),
        u'roles_seen': roles_seen,
        u'roles_unknown': unknown_roles,
        u'cache_summary': summary,
        u'selected_int_cd': _i(selected_int_cd),
    }
    model[u'lines'] = format_profile_lines(model)
    model[u'debug_line'] = format_cache_debug_line(summary, u'ok')
    return model


def get_or_build_style_profile(cache, selected_int_cd=None, force_rebuild=False):
    """Build once per session cache; reuse on tank switch."""
    if cache is None:
        return build_style_profile([], selected_int_cd=selected_int_cd)
    if force_rebuild:
        try:
            cache.style_profile = None
        except Exception:
            pass
    existing = getattr(cache, u'style_profile', None)
    if isinstance(existing, dict):
        # selected_int_cd recorded but does not change lines/strong/weak
        out = dict(existing)
        out[u'selected_int_cd'] = _i(selected_int_cd)
        return out
    peers = []
    if isinstance(getattr(cache, u'entries', None), dict):
        peers = list(cache.entries.values())
    model = build_style_profile(peers, selected_int_cd=selected_int_cd)
    try:
        cache.style_profile = model
    except Exception:
        pass
    return model
