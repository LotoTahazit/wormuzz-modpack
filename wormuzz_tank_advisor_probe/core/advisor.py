# -*- coding: utf-8 -*-
"""Stage 0B — deterministic hangar advisor (pure, no client imports)."""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

# --- thresholds (single source of truth) ---
THRESHOLDS = {
    u'very_high_alpha': 600,
    u'high_alpha_min': 450,
    u'long_reload': 18.0,
    u'slow_aim': 2.8,
}

CLASS_TO_ROLE = {
    u'HT': u'heavy',
    u'MT': u'medium',
    u'LT': u'light',
    u'TD': u'tank_destroyer',
    u'SPG': u'artillery',
}

# Stable RU name fragments → category (match before truncated "(Класс")
# Kept for Stage 0B API; Stage 0C prefers core.equipment id→name cascade.
_EQ_CATEGORIES = (
    (u'ventilation', (u'вентиляц',)),
    (u'rammer', (u'досылател',)),
    (u'stabilizer', (u'стабилизатор',)),
    (u'aiming_drives', (u'приводы наводки', u'привод наводки')),
    (u'improved_aiming', (u'улучшенный прицел', u'прицел')),
    (u'optics', (u'просветл', u'оптика')),
    (u'hardening', (u'закалк',)),
    (u'turbo', (u'турбонагнетател', u'турбо')),
)

try:
    from core.equipment import classify_equipment_list as _eq_classify_list
except Exception:
    try:
        from equipment import classify_equipment_list as _eq_classify_list
    except Exception:
        try:
            from .equipment import classify_equipment_list as _eq_classify_list
        except Exception:
            _eq_classify_list = None

_PRIORITY_ORDER = (
    u'reload_management',
    u'aiming_comfort',
    u'gun_handling',
    u'survivability',
)
_MAX_PRIORITIES = 3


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


def _field_value(cell):
    if not isinstance(cell, dict):
        return None, False
    st = cell.get(u'status')
    if st == u'ok':
        return cell.get(u'value'), True
    if st in (u'not_available', u'unknown'):
        return None, False
    return cell.get(u'value'), False


def _unwrap(snapshot):
    """Accept probe report {fields:...} or flat dict."""
    if not isinstance(snapshot, dict):
        return {}
    fields = snapshot.get(u'fields')
    if isinstance(fields, dict):
        out = {}
        for key in (
            u'vehicle_class', u'gun', u'equipment', u'post_progression',
            u'compactDescr', u'level',
        ):
            val, ok = _field_value(fields.get(key))
            if ok:
                out[key] = val
            elif key in fields:
                out[key] = None
        out[u'has_vehicle'] = snapshot.get(u'event') == u'vehicle_selected'
        if fields.get(u'compactDescr', {}).get(u'status') == u'ok':
            out[u'has_vehicle'] = True
        # Stage 0D passthrough (not field-wrapped)
        out[u'parameter_sources'] = snapshot.get(u'parameter_sources')
        out[u'equipment_slots'] = snapshot.get(u'equipment_slots')
        out[u'compatible_equipment'] = snapshot.get(u'compatible_equipment')
        return out
    return dict(snapshot)


def role_from_class(vehicle_class):
    if vehicle_class is None:
        return {
            u'primary': u'unknown',
            u'confidence': u'unknown',
            u'reasons': [u'vehicle_class=None'],
        }
    mapped = CLASS_TO_ROLE.get(vehicle_class)
    if mapped is None:
        return {
            u'primary': u'unknown',
            u'confidence': u'unknown',
            u'reasons': [u'vehicle_class=%s' % vehicle_class],
        }
    return {
        u'primary': mapped,
        u'confidence': u'confirmed',
        u'reasons': [u'vehicle_class=%s' % vehicle_class],
    }


def normalize_equipment_name(name):
    """Legacy Stage 0B helper — delegates to Stage 0C classifier."""
    if _eq_classify_list is not None:
        return _eq_classify_list([name])[0]
    raw = _as_text(name)
    return {
        u'id': None,
        u'name': raw,
        u'category': u'unknown',
        u'match_source': u'unknown',
        u'confidence': u'unknown',
    }


def classify_equipment(items):
    if items is None:
        return []
    if _eq_classify_list is not None:
        return _eq_classify_list(items)
    out = []
    try:
        seq = list(items)
    except Exception:
        return []
    for it in seq:
        if it is None:
            continue
        if isinstance(it, dict) and u'category' in it:
            out.append(it)
        else:
            out.append(normalize_equipment_name(it))
    return out


def detect_gun_traits(gun, limitations):
    traits = []
    if not isinstance(gun, dict):
        limitations.append(u'gun_unavailable')
        return traits

    avg = gun.get(u'avg_damage')
    reload = gun.get(u'reload_time')
    if reload is None:
        reload = gun.get(u'reload')
    aim = gun.get(u'aiming_time')
    clip = gun.get(u'clip_size')
    is_clip = gun.get(u'is_clip')
    disp = gun.get(u'dispersion_at_100m')
    if disp is None:
        disp = gun.get(u'dispersion')
    disp_status = gun.get(u'dispersion_status')
    # Advisor must not treat raw radians as m/100m; only normalized values count.
    # Priorities intentionally ignore dispersion until thresholds are designed for m/100m.
    intra_status = gun.get(u'intra_clip_status')
    loading = gun.get(u'loading_system')

    if avg is None:
        limitations.append(u'avg_dmg_unavailable')
    else:
        if avg >= THRESHOLDS[u'very_high_alpha']:
            traits.append({
                u'id': u'very_high_alpha',
                u'status': u'detected',
                u'reason': u'avg_dmg=%s' % avg,
            })
        elif avg >= THRESHOLDS[u'high_alpha_min']:
            traits.append({
                u'id': u'high_alpha',
                u'status': u'detected',
                u'reason': u'avg_dmg=%s' % avg,
            })

    if reload is None:
        limitations.append(u'reload_unavailable')
    elif reload >= THRESHOLDS[u'long_reload']:
        traits.append({
            u'id': u'long_reload',
            u'status': u'detected',
            u'reason': u'reload=%s' % reload,
        })

    if aim is None:
        limitations.append(u'aim_unavailable')
    elif aim >= THRESHOLDS[u'slow_aim']:
        traits.append({
            u'id': u'slow_aim',
            u'status': u'detected',
            u'reason': u'aim=%s' % aim,
        })

    # dispersion limitation only when truly absent
    if disp is None and disp_status in (None, u'missing', u'unsupported'):
        limitations.append(u'dispersion_unavailable')

    magazine = False
    if is_clip is True:
        magazine = True
        reason = u'is_clip=True'
    elif clip is not None and clip > 1:
        magazine = True
        reason = u'clip=%s' % clip
    if magazine:
        traits.append({
            u'id': u'magazine',
            u'status': u'detected',
            u'reason': reason,
        })

    if magazine or (loading == u'magazine'):
        if intra_status in (None, u'missing', u'unsupported'):
            limitations.append(u'intra_clip_reload_unavailable')
    if loading is None or loading == u'unknown':
        limitations.append(u'loading_system_unknown')

    return traits


def build_priorities(role, traits, limitations, gun=None):
    """Directions only — no equipment names, max 3, deduped. No rammer advice."""
    trait_ids = set([t.get(u'id') for t in traits if isinstance(t, dict)])
    candidates = []
    reload_kind = None
    if isinstance(gun, dict):
        reload_kind = gun.get(u'reload_kind')
        if not reload_kind:
            ls = gun.get(u'loading_system')
            if ls == u'magazine':
                reload_kind = u'magazine_reload'
            elif ls == u'single_shot':
                reload_kind = u'single_shot'

    if (u'magazine' in trait_ids) or (u'long_reload' in trait_ids):
        reasons = []
        if reload_kind in (u'single_shot', u'magazine_reload', u'autoreloader'):
            reasons.append(u'reload_kind=%s' % reload_kind)
        if u'magazine' in trait_ids:
            reasons.append(u'trait=magazine')
        if u'long_reload' in trait_ids:
            reasons.append(u'trait=long_reload')
        candidates.append({
            u'id': u'reload_management',
            u'reason': u'+'.join(reasons),
        })

    if u'slow_aim' in trait_ids:
        candidates.append({
            u'id': u'aiming_comfort',
            u'reason': u'trait=slow_aim',
        })

    if (u'very_high_alpha' in trait_ids) or (u'high_alpha' in trait_ids):
        tid = u'very_high_alpha' if u'very_high_alpha' in trait_ids else u'high_alpha'
        candidates.append({
            u'id': u'gun_handling',
            u'reason': u'trait=%s' % tid,
        })

    if role.get(u'primary') == u'heavy':
        candidates.append({
            u'id': u'survivability',
            u'reason': u'vehicle_class=HT',
        })

    seen = set()
    out = []
    for p in candidates:
        pid = p.get(u'id')
        if pid in seen:
            continue
        # never emit concrete equipment install advice
        reason = _as_text(p.get(u'reason')).lower()
        if u'досылател' in reason or u'rammer' in reason:
            continue
        seen.add(pid)
        out.append(p)
        if len(out) >= _MAX_PRIORITIES:
            break
    return out


def pp_states_passthrough(pp):
    """Pass confirmed pair states only — no advice."""
    out = []
    if not isinstance(pp, dict):
        return out
    pairs = pp.get(u'selected_pairs') or []
    for p in pairs:
        if not isinstance(p, dict):
            continue
        st = p.get(u'state')
        if st not in (u'left', u'right', u'none', u'locked', u'unknown'):
            st = u'unknown'
        out.append({
            u'idx': p.get(u'idx'),
            u'state': st,
        })
    return out


def analyze(snapshot):
    """
    Pure advisor: snapshot dict → structured Stage 0B result.
    No client runtime / GUI / XVM / networking imports.
    """
    data = _unwrap(snapshot)
    limitations = []
    has_vehicle = bool(data.get(u'has_vehicle'))
    if not has_vehicle and data.get(u'vehicle_class') is None and data.get(u'gun') is None:
        if not data:
            return {
                u'status': u'insufficient_data',
                u'role': {
                    u'primary': u'unknown',
                    u'confidence': u'unknown',
                    u'reasons': [u'empty_snapshot'],
                },
                u'traits': [],
                u'installed_equipment': [],
                u'priorities': [],
                u'post_progression': [],
                u'limitations': [u'insufficient_data'],
            }

    vclass = data.get(u'vehicle_class')
    role = role_from_class(vclass)
    if role[u'primary'] == u'unknown':
        limitations.append(u'vehicle_class_unknown')

    gun = data.get(u'gun')
    traits = detect_gun_traits(gun if isinstance(gun, dict) else None, limitations)

    eq_raw = data.get(u'equipment')
    equipment = classify_equipment(eq_raw if isinstance(eq_raw, list) else [])
    if eq_raw is None:
        limitations.append(u'equipment_unavailable')
    elif isinstance(eq_raw, list) and len(eq_raw) == 0:
        limitations.append(u'equipment_empty')

    pp = pp_states_passthrough(data.get(u'post_progression'))

    priorities = build_priorities(role, traits, limitations, gun if isinstance(gun, dict) else None)
    status = u'ok'
    if role[u'primary'] == u'unknown' and not traits and not equipment:
        status = u'insufficient_data'
        if u'insufficient_data' not in limitations:
            limitations.append(u'insufficient_data')

    # Stage 0D limitations only — no new advice
    ps = data.get(u'parameter_sources')
    if isinstance(ps, dict):
        gun_ps = ps.get(u'gun') or {}
        if not gun_ps.get(u'effective_available'):
            limitations.append(u'effective_params_unavailable')
    else:
        limitations.append(u'parameter_sources_unknown')
    slots = data.get(u'equipment_slots')
    if slots is None:
        limitations.append(u'equipment_slots_unavailable')
    compat = data.get(u'compatible_equipment')
    if compat is None:
        limitations.append(u'compatibility_unknown')
    elif isinstance(compat, list):
        for c in compat:
            if isinstance(c, dict) and c.get(u'compatible') == u'unknown':
                limitations.append(u'compatibility_partial_unknown')
                break

    # stable unique limitations order
    lim_out = []
    seen_l = set()
    for lim in limitations:
        if lim in seen_l:
            continue
        seen_l.add(lim)
        lim_out.append(lim)

    return {
        u'status': status,
        u'role': role,
        u'traits': traits,
        u'installed_equipment': equipment,
        u'priorities': priorities,
        u'post_progression': pp,
        u'parameter_sources': ps,
        u'equipment_slots': slots,
        u'compatible_equipment': compat,
        u'limitations': lim_out,
    }


def format_advisor_log_lines(result):
    """Compact diagnostic lines (no logger prefix in body)."""
    if not isinstance(result, dict):
        return [u'advisor status=bad_result']
    lines = []
    role = result.get(u'role') or {}
    lines.append(
        u'advisor role=%s confidence=%s' % (
            role.get(u'primary') or u'unknown',
            role.get(u'confidence') or u'unknown',
        )
    )
    traits = result.get(u'traits') or []
    t_ids = [t.get(u'id') for t in traits if isinstance(t, dict) and t.get(u'id')]
    lines.append(u'advisor traits=%s' % (u','.join(t_ids) if t_ids else u'none'))

    eqs = result.get(u'installed_equipment') or []
    e_cats = [e.get(u'category') for e in eqs if isinstance(e, dict)]
    lines.append(u'advisor equipment=%s' % (u','.join(e_cats) if e_cats else u'none'))

    pris = result.get(u'priorities') or []
    p_ids = [p.get(u'id') for p in pris if isinstance(p, dict) and p.get(u'id')]
    if result.get(u'status') == u'insufficient_data' and not p_ids:
        lines.append(u'advisor priorities=insufficient_data')
    else:
        lines.append(u'advisor priorities=%s' % (u','.join(p_ids) if p_ids else u'none'))

    lims = result.get(u'limitations') or []
    lines.append(u'advisor limitations=%s' % (u','.join(lims) if lims else u'none'))

    pp = result.get(u'post_progression') or []
    if pp:
        pp_txt = u';'.join([
            u'%s:%s' % (p.get(u'idx'), p.get(u'state'))
            for p in pp[:8] if isinstance(p, dict)
        ])
        lines.append(u'advisor pp=[%s]' % pp_txt)
    return lines
