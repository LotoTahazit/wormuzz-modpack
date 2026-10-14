# -*- coding: utf-8 -*-
"""AMMO-ADVICE-1 — exact-shell ammo loadout model (0.2.45)."""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

_BUCKET_PRIMARY = u'primary'
_BUCKET_SPECIAL = u'special'
_BUCKET_HE = u'he'

_KIND_AP = u'armor_piercing'
_KIND_APCR = u'armor_piercing_cr'
_KIND_HEAT = u'hollow_charge'
_KIND_HE = u'high_explosive'

_FORBIDDEN_TOKENS = (
    u'buy', u'install', u'setshells', u'set_shells', u'купить', u'поставить',
)

_KIND_UI_SHORT = {
    _KIND_AP: u'ББ',
    _KIND_APCR: u'БП',
    _KIND_HEAT: u'КС',
    _KIND_HE: u'ОФ',
}

_AMMO_VERSION = u'0.2.45'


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


def _i(v, default=0):
    try:
        if v is None:
            return default
        return int(v)
    except Exception:
        return default


def _f(v, default=0.0):
    try:
        if v is None:
            return default
        return float(v)
    except Exception:
        return default


def _norm_kind(kind):
    return _as_text(kind).lower()


def _kind_ui_short(kind):
    """UI abbreviation from internal kind only; unknown → None."""
    return _KIND_UI_SHORT.get(_norm_kind(kind))


def _kind_label(kind):
    k = _norm_kind(kind)
    return _KIND_UI_SHORT.get(k, k.upper() if k else u'?')


def _shell_stats_line(kind, damage, pen):
    lbl = _kind_label(kind)
    if damage is not None and pen is not None:
        return u'%s (%d/%d)' % (lbl, damage, pen)
    if damage is not None:
        return u'%s (%d)' % (lbl, damage)
    return lbl


def _assign_bucket(item, vehicle_class, is_spg):
    kind = _as_text(item.get(u'kind')).lower()
    stun = _f(item.get(u'stun_duration'))
    splash = _f(item.get(u'splash_radius'))
    spg = is_spg or vehicle_class == u'SPG'

    if kind == _KIND_HE or stun > 0 or (spg and splash > 0):
        return _BUCKET_HE
    if kind == _KIND_AP:
        return _BUCKET_PRIMARY
    if kind in (_KIND_APCR, _KIND_HEAT):
        return _BUCKET_SPECIAL
    return None


def _pick_primary_ap(items):
    aps = [it for it in items if _as_text(it.get(u'kind')).lower() == _KIND_AP]
    if not aps:
        return None
    return max(aps, key=lambda it: (_i(it.get(u'penetration')), _i(it.get(u'damage'))))


def _pick_special(items, primary):
    apcrs = [it for it in items if _as_text(it.get(u'kind')).lower() == _KIND_APCR]
    if apcrs:
        return max(apcrs, key=lambda it: (_i(it.get(u'penetration')), _i(it.get(u'damage'))))
    heats = [it for it in items if _as_text(it.get(u'kind')).lower() == _KIND_HEAT]
    if not heats or primary is None:
        return None
    best_heat = max(heats, key=lambda it: _i(it.get(u'penetration')))
    ap_pen = _i(primary.get(u'penetration'))
    heat_pen = _i(best_heat.get(u'penetration'))
    ap_dmg = _i(primary.get(u'damage'))
    heat_dmg = _i(best_heat.get(u'damage'))
    if heat_pen <= ap_pen:
        return None
    if ap_dmg > 0 and heat_dmg < int(ap_dmg * 0.85):
        return None
    if ap_pen > 0 and (heat_pen - ap_pen) < max(15, int(ap_pen * 0.08)):
        return None
    return best_heat


def _pick_he(items, is_spg):
    hes = [it for it in items if _as_text(it.get(u'kind')).lower() == _KIND_HE
           or _f(it.get(u'stun_duration')) > 0]
    if not hes:
        return None
    if is_spg:
        return max(hes, key=lambda it: (
            _f(it.get(u'stun_duration')),
            _f(it.get(u'splash_radius')),
            _i(it.get(u'damage')),
        ))
    return max(hes, key=lambda it: (_i(it.get(u'damage')), _i(it.get(u'penetration'))))


def _weights_for_role(role_key, is_spg, capacity, has_special, has_he):
    if is_spg:
        return { _BUCKET_HE: 0.72, _BUCKET_SPECIAL: 0.18, _BUCKET_PRIMARY: 0.10 }
    rk = _as_text(role_key).lower()
    if rk.startswith(u'spg') or u'artillery' in rk:
        return { _BUCKET_HE: 0.72, _BUCKET_SPECIAL: 0.18, _BUCKET_PRIMARY: 0.10 }
    if u'scout' in rk or rk in (u'active_scout', u'passive_scout', u'wheeled_scout'):
        w = { _BUCKET_PRIMARY: 0.55, _BUCKET_SPECIAL: 0.30, _BUCKET_HE: 0.15 }
    elif u'sniper' in rk or rk in (u'sniper_td',):
        w = { _BUCKET_PRIMARY: 0.72, _BUCKET_SPECIAL: 0.22, _BUCKET_HE: 0.06 }
    elif rk.startswith(u'ht') or u'assault' in rk:
        w = { _BUCKET_PRIMARY: 0.62, _BUCKET_SPECIAL: 0.23, _BUCKET_HE: 0.15 }
    else:
        w = { _BUCKET_PRIMARY: 0.65, _BUCKET_SPECIAL: 0.22, _BUCKET_HE: 0.13 }
    if not has_special:
        w[_BUCKET_PRIMARY] += w.pop(_BUCKET_SPECIAL, 0.0)
    if not has_he:
        w[_BUCKET_PRIMARY] += w.pop(_BUCKET_HE, 0.0)
    if capacity and capacity <= 18:
        w[_BUCKET_HE] = min(w.get(_BUCKET_HE, 0.0), 0.12)
        w[_BUCKET_PRIMARY] = 1.0 - w.get(_BUCKET_SPECIAL, 0.0) - w.get(_BUCKET_HE, 0.0)
    if capacity and capacity >= 50:
        w[_BUCKET_HE] = max(w.get(_BUCKET_HE, 0.0), 0.10)
    s = sum(w.values()) or 1.0
    return {k: v / s for k, v in w.items()}


def _round_clip(n, clip):
    c = max(1, _i(clip, 1))
    if c <= 1:
        return n
    if n <= 0:
        return 0
    return int(round(float(n) / c)) * c


def _allocate_counts(capacity, weights, clip_size):
    cap = _i(capacity)
    keys = (_BUCKET_PRIMARY, _BUCKET_SPECIAL, _BUCKET_HE)
    raw = {}
    rema = cap
    fracs = []
    for k in keys:
        w = weights.get(k, 0.0)
        if w <= 0:
            raw[k] = 0
            continue
        exact = cap * w
        base = int(exact)
        raw[k] = base
        rema -= base
        fracs.append((exact - base, k))
    fracs.sort(reverse=True)
    idx = 0
    while rema > 0 and fracs:
        _, k = fracs[idx % len(fracs)]
        raw[k] = raw.get(k, 0) + 1
        rema -= 1
        idx += 1

    if clip_size and clip_size > 1:
        for k in (_BUCKET_SPECIAL, _BUCKET_HE, _BUCKET_PRIMARY):
            if raw.get(k, 0) <= 0:
                continue
            rounded = _round_clip(raw[k], clip_size)
            if rounded != raw[k]:
                delta = raw[k] - rounded
                raw[k] = rounded
                raw[_BUCKET_PRIMARY] = raw.get(_BUCKET_PRIMARY, 0) + delta
        total = sum(raw.get(k, 0) for k in keys)
        if total != cap:
            raw[_BUCKET_PRIMARY] = raw.get(_BUCKET_PRIMARY, 0) + (cap - total)

    total = sum(raw.get(k, 0) for k in keys)
    if total != cap and cap > 0:
        raw[_BUCKET_PRIMARY] = raw.get(_BUCKET_PRIMARY, 0) + (cap - total)
    return raw


def _current_by_bucket(items, vehicle_class, is_spg):
    out = {_BUCKET_PRIMARY: 0, _BUCKET_SPECIAL: 0, _BUCKET_HE: 0}
    for it in items:
        b = _assign_bucket(it, vehicle_class, is_spg)
        if b:
            out[b] = out.get(b, 0) + _i(it.get(u'count'))
    return out


def _shell_key(item):
    cd = _i(item.get(u'int_cd'), None)
    if cd is not None:
        return cd
    return u'idx:%d' % _i(item.get(u'index'))


def _needs_exact_ui(items):
    """Always keep exact shell positions when any catalogued shot exists."""
    return bool(items)


def _he_stun_split(items):
    hes = []
    for it in items or []:
        kind = _norm_kind(it.get(u'kind'))
        stun = _f(it.get(u'stun_duration'))
        if kind == _KIND_HE or stun > 0:
            hes.append(it)
    if len(hes) < 2:
        return False
    flags = [_f(it.get(u'stun_duration')) > 0 for it in hes]
    return any(flags) and (not all(flags))


def _functional_base_label(item, items):
    kind = _norm_kind(item.get(u'kind'))
    stun = _f(item.get(u'stun_duration'))
    if kind == _KIND_HE or stun > 0:
        if _he_stun_split(items):
            return u'ОФ с оглушением' if stun > 0 else u'ОФ без оглушения'
        return u'ОФ'
    return _KIND_UI_SHORT.get(kind)


def _shell_display_label(item, items):
    base = _functional_base_label(item, items) or u'?'
    same = 0
    for it in items or []:
        if _functional_base_label(it, items) == base:
            same += 1
    if same <= 1:
        return base
    pen = _i(item.get(u'penetration'))
    if pen > 0:
        return u'%s, пробитие %d мм' % (base, pen)
    dmg = _i(item.get(u'damage'))
    if dmg > 0:
        return u'%s, урон %d' % (base, dmg)
    splash = _f(item.get(u'splash_radius'))
    if splash > 0:
        return u'%s, сплэш %.0f' % (base, splash)
    return base


def _redistribute_bucket_rec(rec, present_buckets):
    present = set(present_buckets or [])
    orphan = 0
    out = {_BUCKET_PRIMARY: 0, _BUCKET_SPECIAL: 0, _BUCKET_HE: 0}
    for k in (_BUCKET_PRIMARY, _BUCKET_SPECIAL, _BUCKET_HE):
        v = _i((rec or {}).get(k))
        if k in present:
            out[k] = v
        else:
            orphan += v
    if orphan > 0:
        for k in (_BUCKET_PRIMARY, _BUCKET_SPECIAL, _BUCKET_HE):
            if k in present:
                out[k] = out.get(k, 0) + orphan
                break
    return out


def _finalize_exact_model(model, items, vehicle_class, is_spg, proven):
    catalog = _catalog_shells(items, vehicle_class, is_spg)
    model[u'exact_mode'] = bool(catalog)
    present = set(row[u'bucket'] for row in catalog)
    bucket_rec = _redistribute_bucket_rec(model.get(u'recommended') or {}, present)
    model[u'recommended'] = bucket_rec
    rec_exact = _recommended_by_intcd(catalog, bucket_rec, is_spg)
    for row in catalog:
        rec_exact.setdefault(row[u'key'], 0)
    cap = _i(model.get(u'capacity'))
    total_exact = sum(_i(v) for v in rec_exact.values())
    if cap > 0 and total_exact != cap and catalog:
        rec_exact[catalog[0][u'key']] = rec_exact.get(catalog[0][u'key'], 0) + (cap - total_exact)
    model[u'recommended_exact'] = rec_exact
    cur_exact = _current_by_intcd(items) if proven else {}
    for row in catalog:
        cur_exact.setdefault(row[u'key'], 0)
    model[u'current_exact'] = cur_exact
    model[u'shell_lines'] = _build_shell_lines(catalog, items, cur_exact, rec_exact)
    if proven:
        model[u'compare_status'] = _compare_exact(model[u'shell_lines'])
        if _i(model.get(u'current_total')) <= 0:
            model[u'current_total'] = sum(_i(v) for v in cur_exact.values())


def _catalog_shells(items, vehicle_class, is_spg):
    catalog = []
    for it in items or []:
        bucket = _assign_bucket(it, vehicle_class, is_spg)
        if not bucket:
            continue
        catalog.append({
            u'key': _shell_key(it),
            u'int_cd': _i(it.get(u'int_cd'), None),
            u'index': _i(it.get(u'index')),
            u'kind': it.get(u'kind'),
            u'bucket': bucket,
            u'local_name': it.get(u'local_name'),
            u'penetration': it.get(u'penetration'),
            u'damage': it.get(u'damage'),
            u'stun_duration': it.get(u'stun_duration'),
            u'splash_radius': it.get(u'splash_radius'),
            u'count': _i(it.get(u'count')),
        })
    catalog.sort(key=lambda x: x.get(u'index', 0))
    return catalog


def _current_by_intcd(items):
    out = {}
    for it in items or []:
        out[_shell_key(it)] = _i(it.get(u'count'))
    return out


def _split_bucket_count(total, members, is_spg):
    total = _i(total)
    if total <= 0 or not members:
        return {}
    if len(members) == 1:
        return {members[0][u'key']: total}
    scores = []
    for m in members:
        kind = _norm_kind(m.get(u'kind'))
        if kind == _KIND_HE or _f(m.get(u'stun_duration')) > 0:
            score = (
                _f(m.get(u'stun_duration')) * 10.0
                + _f(m.get(u'splash_radius'))
                + _i(m.get(u'penetration'))
                + _i(m.get(u'damage')) * 0.05
            )
        else:
            score = float(_i(m.get(u'penetration'))) + _i(m.get(u'damage')) * 0.01
        scores.append(max(1.0, score))
    score_sum = sum(scores) or 1.0
    out = {}
    rem = total
    fracs = []
    for m, sc in zip(members, scores):
        exact = total * sc / score_sum
        base = int(exact)
        out[m[u'key']] = base
        rem -= base
        fracs.append((exact - base, m[u'key']))
    fracs.sort(reverse=True)
    idx = 0
    while rem > 0 and fracs:
        _, key = fracs[idx % len(fracs)]
        out[key] = out.get(key, 0) + 1
        rem -= 1
        idx += 1
    if total >= len(members):
        for m in members:
            if out.get(m[u'key'], 0) <= 0:
                donor = max(out.keys(), key=lambda k: out.get(k, 0))
                if out.get(donor, 0) > 1:
                    out[donor] -= 1
                    out[m[u'key']] = 1
                    break
    return out


def _recommended_by_intcd(catalog, bucket_rec, is_spg):
    by_bucket = {}
    for row in catalog:
        by_bucket.setdefault(row[u'bucket'], []).append(row)
    out = {}
    for bucket, members in by_bucket.items():
        part = _split_bucket_count(_i(bucket_rec.get(bucket)), members, is_spg)
        for k, n in part.items():
            out[k] = n
    return out


def _build_shell_lines(catalog, items, current_exact, recommended_exact):
    lines = []
    for row in catalog:
        key = row[u'key']
        lines.append({
            u'key': key,
            u'int_cd': row.get(u'int_cd'),
            u'index': row.get(u'index'),
            u'kind': row.get(u'kind'),
            u'bucket': row.get(u'bucket'),
            u'local_name': row.get(u'local_name'),
            u'penetration': row.get(u'penetration'),
            u'damage': row.get(u'damage'),
            u'ui_label': _shell_display_label(row, items),
            u'current_count': _i(current_exact.get(key)),
            u'recommended_count': _i(recommended_exact.get(key)),
        })
    return lines


def _compare_exact(shell_lines):
    for sl in shell_lines or []:
        if _i(sl.get(u'current_count')) != _i(sl.get(u'recommended_count')):
            return u'different'
    return u'same'


def _format_exact_count_line(shell_lines, count_field):
    parts = []
    for sl in shell_lines or []:
        n = _i(sl.get(count_field))
        lbl = _as_text(sl.get(u'ui_label')) or u'?'
        parts.append(u'%d %s' % (n, lbl))
    return u' / '.join(parts)


def _format_exact_delta_line(shell_lines):
    parts = []
    for sl in shell_lines or []:
        delta = _i(sl.get(u'recommended_count')) - _i(sl.get(u'current_count'))
        if delta == 0:
            continue
        lbl = _as_text(sl.get(u'ui_label')) or u'?'
        if delta > 0:
            parts.append(u'%s +%d' % (lbl, delta))
        else:
            parts.append(u'%s %d' % (lbl, delta))
    return u', '.join(parts)


def _report_tank_name(report):
    if not isinstance(report, dict):
        return u''
    fields = report.get(u'fields') if isinstance(report.get(u'fields'), dict) else {}
    un = fields.get(u'user_name')
    if isinstance(un, dict):
        name = _as_text(un.get(u'value')).strip()
        if name:
            return name
    name = _as_text(report.get(u'user_name')).strip()
    if name:
        return name
    return _as_text(un).strip()


def _report_int_cd(report, *keys):
    if not isinstance(report, dict):
        return None
    fields = report.get(u'fields') if isinstance(report.get(u'fields'), dict) else {}
    for key in keys:
        v = fields.get(key)
        if isinstance(v, dict):
            v = v.get(u'value')
        n = _i(v, None)
        if n is not None:
            return n
        n = _i(report.get(key), None)
        if n is not None:
            return n
    return None


def _target_match_status(report):
    shells = report.get(u'shells') if isinstance(report, dict) else None
    target = _report_int_cd(report, u'compactDescr', u'generated_for_int_cd', u'int_cd')
    source = None
    gun_cd = None
    if isinstance(shells, dict):
        source = _i(shells.get(u'vehicle_int_cd'), None)
        gun_cd = _i(shells.get(u'gun_int_cd'), None)
    gun = report.get(u'gun') if isinstance(report, dict) else None
    if gun_cd is None and isinstance(gun, dict):
        gun_cd = _i(gun.get(u'compactDescr'), None)
        if gun_cd is None:
            gun_cd = _i(gun.get(u'int_cd'), None)
    if source is None:
        source = target
    match = u'yes'
    if target is not None and source is not None and int(target) != int(source):
        match = u'no'
    return {
        u'vehicle': _report_tank_name(report) or u'-',
        u'target_int_cd': target,
        u'source_int_cd': source,
        u'gun_int_cd': gun_cd,
        u'match': match,
    }


def _current_proven(shells):
    if not isinstance(shells, dict):
        return False
    return _as_text(shells.get(u'current_status')) == u'ok'


def _compare_status(current, recommended):
    keys = (_BUCKET_PRIMARY, _BUCKET_SPECIAL, _BUCKET_HE)
    for k in keys:
        if _i(current.get(k)) != _i(recommended.get(k)):
            return u'different'
    return u'same'


def _format_kind_count_line(slots, counts):
    parts = []
    slot_by = {}
    for sl in slots or []:
        if isinstance(sl, dict):
            slot_by[sl.get(u'bucket')] = sl
    for bucket in (_BUCKET_PRIMARY, _BUCKET_SPECIAL, _BUCKET_HE):
        n = _i(counts.get(bucket))
        if n <= 0:
            continue
        kind = (slot_by.get(bucket) or {}).get(u'kind')
        short = _kind_ui_short(kind)
        if short:
            parts.append(u'%d %s' % (n, short))
    return u' / '.join(parts)


def _format_delta_line(slots, current, recommended):
    parts = []
    slot_by = {}
    for sl in slots or []:
        if isinstance(sl, dict):
            slot_by[sl.get(u'bucket')] = sl
    for bucket in (_BUCKET_PRIMARY, _BUCKET_SPECIAL, _BUCKET_HE):
        delta = _i(recommended.get(bucket)) - _i(current.get(bucket))
        if delta == 0:
            continue
        kind = (slot_by.get(bucket) or {}).get(u'kind')
        short = _kind_ui_short(kind)
        if not short:
            continue
        if delta > 0:
            parts.append(u'%s +%d' % (short, delta))
        else:
            parts.append(u'%s %d' % (short, delta))
    return u', '.join(parts)


def _counts_log_suffix(slots, counts):
    slot_by = {}
    for sl in slots or []:
        if isinstance(sl, dict):
            slot_by[sl.get(u'bucket')] = sl
    key_by_bucket = {
        _BUCKET_PRIMARY: u'bb',
        _BUCKET_SPECIAL: None,
        _BUCKET_HE: u'of',
    }
    bits = []
    for bucket in (_BUCKET_PRIMARY, _BUCKET_SPECIAL, _BUCKET_HE):
        n = _i(counts.get(bucket))
        if n <= 0:
            continue
        kind = (slot_by.get(bucket) or {}).get(u'kind')
        short = _kind_ui_short(kind)
        if bucket == _BUCKET_SPECIAL:
            key = u'bp' if short == u'БП' else u'ks' if short == u'КС' else u'sp'
        else:
            key = key_by_bucket.get(bucket) or u'?'
        bits.append(u'%s:%d' % (key, n))
    return u','.join(bits)


def build_ammo_advice(ctx):
    """
    Build ammo_advice model.
    ctx: shells, vehicle_class, role_key, gun (optional)
    """
    shells = ctx.get(u'shells') if isinstance(ctx, dict) else None
    model = {
        u'status': u'insufficient_data',
        u'confidence': u'low',
        u'capacity': None,
        u'clip_size': 1,
        u'loading_system': u'single_shot',
        u'evidence': [],
        u'current': {_BUCKET_PRIMARY: 0, _BUCKET_SPECIAL: 0, _BUCKET_HE: 0},
        u'recommended': {_BUCKET_PRIMARY: 0, _BUCKET_SPECIAL: 0, _BUCKET_HE: 0},
        u'slots': [],
        u'no_confident_ratio': False,
        u'version': _AMMO_VERSION,
        u'exact_mode': False,
        u'current_exact': {},
        u'recommended_exact': {},
        u'shell_lines': [],
        u'compare_status': u'unknown',
        u'current_status': u'unknown',
        u'current_total': 0,
        u'current_source': u'',
    }
    if not isinstance(shells, dict):
        model[u'reason'] = u'no_shells_model'
        return model

    if shells.get(u'status') not in (u'ok', u'partial'):
        model[u'reason'] = shells.get(u'reason') or shells.get(u'status')
        return model

    items = list(shells.get(u'items') or [])
    cap = _i(shells.get(u'capacity'))
    if cap <= 0:
        model[u'reason'] = u'capacity_unknown'
        return model

    vehicle_class = _as_text(ctx.get(u'vehicle_class'))
    is_spg = vehicle_class == u'SPG'
    role_key = _as_text(ctx.get(u'role_key'))
    clip = _i(shells.get(u'clip_size'), 1) or 1
    loading = _as_text(shells.get(u'loading_system')) or u'single_shot'
    if loading in (u'magazine', u'autoreloader', u'burst') and clip <= 1:
        clip = max(clip, 2)

    model[u'capacity'] = cap
    model[u'clip_size'] = clip
    model[u'loading_system'] = loading
    proven = _current_proven(shells)
    model[u'current_source'] = _as_text(shells.get(u'current_source'))
    if proven:
        model[u'current'] = _current_by_bucket(items, vehicle_class, is_spg)
        model[u'current_status'] = u'ok'
        model[u'current_total'] = _i(shells.get(u'current_total'))
        if model[u'current_total'] <= 0:
            model[u'current_total'] = sum(model[u'current'].values())
    else:
        model[u'current_status'] = u'unknown'
        model[u'compare_status'] = u'unknown'

    known = [it for it in items if it.get(u'kind_status') in (u'ok', u'unknown') and it.get(u'kind')]
    if not known:
        model[u'no_confident_ratio'] = True
        model[u'reason'] = u'no_known_shells'
        return model

    primary_shell = _pick_primary_ap(known)
    special_shell = _pick_special(known, primary_shell)
    he_shell = _pick_he(known, is_spg)

    if len(known) == 1:
        only = known[0]
        if only.get(u'kind_status') == u'unknown':
            model[u'no_confident_ratio'] = True
            model[u'reason'] = u'unknown_shell_kind'
            model[u'confidence'] = u'low'
            return model
        if _assign_bucket(only, vehicle_class, is_spg) is None:
            model[u'no_confident_ratio'] = True
            model[u'reason'] = u'unknown_shell_kind'
            model[u'confidence'] = u'low'
            return model
        rec = {_BUCKET_PRIMARY: cap, _BUCKET_SPECIAL: 0, _BUCKET_HE: 0}
        b = _assign_bucket(only, vehicle_class, is_spg) or _BUCKET_PRIMARY
        if b == _BUCKET_HE:
            rec = {_BUCKET_PRIMARY: 0, _BUCKET_SPECIAL: 0, _BUCKET_HE: cap}
        elif b == _BUCKET_SPECIAL:
            rec = {_BUCKET_PRIMARY: 0, _BUCKET_SPECIAL: cap, _BUCKET_HE: 0}
        model[u'recommended'] = rec
        model[u'status'] = u'ok'
        model[u'confidence'] = u'confirmed'
        model[u'slots'] = _build_slots(rec, primary_shell, special_shell, he_shell, items)
        model[u'evidence'].append(u'single_shell_type')
        _finalize_exact_model(model, items, vehicle_class, is_spg, proven)
        return model

    unknown_kinds = sum(1 for it in known if it.get(u'kind_status') == u'unknown')
    if unknown_kinds > 0 and unknown_kinds >= len(known):
        model[u'no_confident_ratio'] = True
        model[u'reason'] = u'unknown_shell_kind'
        model[u'confidence'] = u'low'
        return model

    has_special = special_shell is not None
    has_he = he_shell is not None
    weights = _weights_for_role(role_key, is_spg, cap, has_special, has_he)
    if not has_special:
        weights[_BUCKET_SPECIAL] = 0.0
    if not has_he:
        weights[_BUCKET_HE] = 0.0
    s = sum(weights.values()) or 1.0
    weights = {k: v / s for k, v in weights.items() if v > 0}
    if not weights:
        model[u'no_confident_ratio'] = True
        model[u'reason'] = u'no_allocatable_buckets'
        return model

    rec = _allocate_counts(cap, weights, clip if loading in (u'magazine', u'autoreloader') else 1)
    if not has_special:
        rec[_BUCKET_SPECIAL] = 0
    if not has_he:
        rec[_BUCKET_HE] = 0
        rec[_BUCKET_PRIMARY] = cap - rec.get(_BUCKET_SPECIAL, 0)
    if not has_special and not has_he:
        rec = {_BUCKET_PRIMARY: cap, _BUCKET_SPECIAL: 0, _BUCKET_HE: 0}

    total = sum(rec.values())
    if total != cap:
        rec[_BUCKET_PRIMARY] = rec.get(_BUCKET_PRIMARY, 0) + (cap - total)

    model[u'recommended'] = rec
    model[u'status'] = u'ok'
    model[u'confidence'] = u'partial' if unknown_kinds else u'confirmed'
    model[u'slots'] = _build_slots(rec, primary_shell, special_shell, he_shell, items)
    _finalize_exact_model(model, items, vehicle_class, is_spg, proven)
    # slots follow redistributed exact totals for logging consistency
    if model.get(u'shell_lines'):
        by_bucket = {_BUCKET_PRIMARY: 0, _BUCKET_SPECIAL: 0, _BUCKET_HE: 0}
        for sl in model[u'shell_lines']:
            b = sl.get(u'bucket')
            if b in by_bucket:
                by_bucket[b] = by_bucket.get(b, 0) + _i(sl.get(u'recommended_count'))
        model[u'recommended'] = by_bucket
        model[u'slots'] = _build_slots(
            by_bucket, primary_shell, special_shell, he_shell, items)
    model[u'evidence'].append(u'weights=%s' % u','.join(
        u'%s:%.2f' % (k, weights.get(k, 0.0)) for k in (_BUCKET_PRIMARY, _BUCKET_SPECIAL, _BUCKET_HE)))
    return model


def _build_slots(rec, primary_shell, special_shell, he_shell, items):
    slots = []
    mapping = (
        (_BUCKET_PRIMARY, primary_shell),
        (_BUCKET_SPECIAL, special_shell),
        (_BUCKET_HE, he_shell),
    )
    for bucket, shell in mapping:
        cnt = _i(rec.get(bucket))
        cur = 0
        if shell is not None:
            sk = _shell_key(shell)
            for it in items:
                if _shell_key(it) == sk:
                    cur += _i(it.get(u'count'))
        slots.append({
            u'bucket': bucket,
            u'recommended_count': cnt,
            u'current_count': cur,
            u'kind': shell.get(u'kind') if shell else None,
            u'int_cd': shell.get(u'int_cd') if shell else None,
            u'damage': shell.get(u'damage') if shell else None,
            u'penetration': shell.get(u'penetration') if shell else None,
            u'confidence': shell.get(u'confidence') if shell else u'unknown',
            u'evidence': list(shell.get(u'evidence') or []) if shell else [],
        })
    return slots


def _build_legacy_ammo_ui_lines(adv, report, cap, rec, slots, slot_by, load_note, is_spg):
    lines = [u'Боекомплект: %d снарядов%s.' % (cap, load_note)]

    def _title_with_kind(title, kind):
        short = _kind_ui_short(kind)
        if short:
            return u'%s (%s)' % (title, short)
        return title

    def _line(bucket, title, hint):
        n = _i(rec.get(bucket))
        sl = slot_by.get(bucket) or {}
        titled = _title_with_kind(title, sl.get(u'kind'))
        if n <= 0:
            return u'%s: 0 — не нужны.' % titled
        return u'%s: %d —%s' % (titled, n, hint)

    lines.append(_line(
        _BUCKET_PRIMARY,
        u'Основные',
        u' для прямых попаданий.' if is_spg else u' для большинства целей.',
    ))
    lines.append(_line(
        _BUCKET_SPECIAL,
        u'Специальные',
        u' для хорошо бронированных целей.',
    ))
    he_hint = u' — оглушение и сплэш по площади.' if is_spg else u' для слабобронированных целей.'
    lines.append(_line(_BUCKET_HE, u'Фугасные', he_hint))

    total = sum(_i(rec.get(k)) for k in (_BUCKET_PRIMARY, _BUCKET_SPECIAL, _BUCKET_HE))
    if total != cap and lines:
        lines[0] = u'Боекомплект: %d снарядов (сумма советa %d).' % (cap, total)
    return lines


def _build_compare_ammo_ui_lines(adv, shell_lines, exact_mode, tank_name=None):
    cap = _i(adv.get(u'capacity'))
    name = _as_text(tank_name).strip() or u'танк'
    header = u'Боекомплект %s: вместимость %d.' % (name, cap)
    use_exact = bool(shell_lines)
    if use_exact:
        cur_line = _format_exact_count_line(shell_lines, u'current_count')
        rec_line = _format_exact_count_line(shell_lines, u'recommended_count')
    else:
        cur_line = _format_kind_count_line(adv.get(u'slots') or [], adv.get(u'current') or {})
        rec_line = _format_kind_count_line(adv.get(u'slots') or [], adv.get(u'recommended') or {})
    if not cur_line or not rec_line:
        return []
    cmp_st = _as_text(adv.get(u'compare_status'))
    if cmp_st == u'same':
        return [
            header,
            u'Сейчас: %s.' % cur_line,
            u'Рекомендация: %s — менять не нужно.' % rec_line,
        ]
    if use_exact:
        delta = _format_exact_delta_line(shell_lines)
    else:
        delta = _format_delta_line(
            adv.get(u'slots') or [], adv.get(u'current') or {}, adv.get(u'recommended') or {})
    lines = [
        header,
        u'Сейчас: %s.' % cur_line,
        u'Рекомендуется: %s — всего %d.' % (rec_line, cap),
    ]
    if delta:
        lines.append(u'Изменить: %s.' % delta)
    return lines


def build_ammo_advice_ui_lines(report):
    """Max 4 UI lines for compose()."""
    if not isinstance(report, dict):
        return []
    adv = report.get(u'ammo_advice')
    if not isinstance(adv, dict):
        adv = build_ammo_advice({
            u'shells': report.get(u'shells'),
            u'vehicle_class': report.get(u'vehicle_class'),
            u'role_key': report.get(u'role_key'),
            u'gun': report.get(u'gun'),
        })
    tank_name = _report_tank_name(report)
    target = _target_match_status(report)
    if target.get(u'match') == u'no':
        return [u'Для этого орудия недостаточно данных для точной раскладки боекомплекта.']
    if adv.get(u'status') == u'conflict':
        return [u'Для этого орудия недостаточно данных для точной раскладки боекомплекта.']
    if adv.get(u'status') != u'ok':
        if adv.get(u'no_confident_ratio') or _as_text(adv.get(u'status')) == u'partial':
            return [u'Для этого орудия недостаточно данных для точной раскладки боекомплекта.']
        return []

    cap = _i(adv.get(u'capacity'))
    rec = adv.get(u'recommended') or {}
    slots = adv.get(u'slots') or []
    slot_by = {}
    for s in slots:
        if isinstance(s, dict):
            slot_by[s.get(u'bucket')] = s

    loading = _as_text(adv.get(u'loading_system'))
    clip = _i(adv.get(u'clip_size'), 1)
    load_note = u''
    if loading == u'magazine' and clip > 1:
        load_note = u', магазин на %d' % clip
    elif loading == u'autoreloader' and clip > 1:
        load_note = u', дозарядка на %d' % clip
    elif loading == u'autoreloader':
        load_note = u', дозарядка'

    is_spg = _as_text(report.get(u'vehicle_class')) == u'SPG'
    shell_lines = adv.get(u'shell_lines') or []
    if shell_lines:
        rec_total = sum(_i(sl.get(u'recommended_count')) for sl in shell_lines)
        if cap > 0 and rec_total != cap:
            return [u'Для этого орудия недостаточно данных для точной раскладки боекомплекта.']
    if adv.get(u'current_status') == u'ok':
        lines = _build_compare_ammo_ui_lines(
            adv, shell_lines, bool(adv.get(u'exact_mode')), tank_name=tank_name)
    else:
        lines = _build_legacy_ammo_ui_lines(
            adv, report, cap, rec, slots, slot_by, load_note, is_spg)
        if tank_name and lines:
            lines[0] = u'Боекомплект %s: вместимость %d%s.' % (
                tank_name, cap, load_note)

    for tok in _FORBIDDEN_TOKENS:
        for ln in lines:
            if tok in ln.lower():
                return []
    return lines[:4]


def format_ammo_advisor_log(report, body_lines=None):
    """Return log lines for python.log advisor_ammo_* markers."""
    shells = report.get(u'shells') if isinstance(report, dict) else None
    adv = report.get(u'ammo_advice') if isinstance(report, dict) else None
    if not isinstance(adv, dict):
        adv = build_ammo_advice({
            u'shells': shells,
            u'vehicle_class': (report or {}).get(u'vehicle_class'),
            u'role_key': (report or {}).get(u'role_key'),
            u'gun': (report or {}).get(u'gun'),
        })
    status = _as_text(adv.get(u'status')) or u'missing'
    cap = adv.get(u'capacity')
    if cap is None and isinstance(shells, dict):
        cap = shells.get(u'capacity')
    rec = adv.get(u'recommended') or {}
    cur = adv.get(u'current') or {}
    slots = adv.get(u'slots') or []
    rec_total = sum(_i(rec.get(k)) for k in (_BUCKET_PRIMARY, _BUCKET_SPECIAL, _BUCKET_HE))
    if adv.get(u'shell_lines'):
        rec_total = sum(_i(sl.get(u'recommended_count')) for sl in (adv.get(u'shell_lines') or []))
    elif adv.get(u'recommended_exact'):
        rec_total = sum(_i(v) for v in (adv.get(u'recommended_exact') or {}).values())
    cur_total = _i(adv.get(u'current_total'))
    if cur_total <= 0 and adv.get(u'current_status') == u'ok':
        if adv.get(u'shell_lines'):
            cur_total = sum(_i(sl.get(u'current_count')) for sl in (adv.get(u'shell_lines') or []))
        elif adv.get(u'current_exact'):
            cur_total = sum(_i(v) for v in (adv.get(u'current_exact') or {}).values())
        else:
            cur_total = sum(_i(cur.get(k)) for k in (_BUCKET_PRIMARY, _BUCKET_SPECIAL, _BUCKET_HE))
    reason = _as_text(adv.get(u'reason'))
    if not reason and isinstance(shells, dict):
        reason = _as_text(shells.get(u'reason'))
    if not reason and status not in (u'ok', u'missing'):
        reason = status
    summary = u'advisor_ammo_summary status=%s capacity=%s recommended_total=%s reason=%s' % (
        status,
        cap if cap is not None else u'-',
        rec_total,
        reason or u'-',
    )
    body = body_lines or []
    shown = any(
        _as_text(ln).find(u'Боекомплект') >= 0 or _as_text(ln).startswith(u'Сейчас')
        for ln in body)
    if shown:
        ui_reason = u'ok'
    elif status != u'ok':
        ui_reason = reason or status
    elif status == u'ok' and not build_ammo_advice_ui_lines(report or {}):
        ui_reason = u'ui_builder_empty'
    elif status == u'ok':
        ui_reason = u'body_trim'
    else:
        ui_reason = u'hidden'
    ui = u'advisor_ammo_ui shown=%s reason=%s' % (u'yes' if shown else u'no', ui_reason)
    cur_status = _as_text(adv.get(u'current_status')) or u'unknown'
    cur_source = _as_text(adv.get(u'current_source')) or _as_text(
        shells.get(u'current_source') if isinstance(shells, dict) else u'') or u'-'
    cur_counts = u'-'
    if cur_status == u'ok':
        if adv.get(u'shell_lines'):
            bits = []
            for sl in adv.get(u'shell_lines') or []:
                cd = sl.get(u'int_cd')
                tag = unicode(cd) if cd is not None else _as_text(sl.get(u'key'))
                bits.append(u'%s:%d' % (tag, _i(sl.get(u'current_count'))))
            cur_counts = u','.join(bits) if bits else u'-'
        else:
            cur_counts = _counts_log_suffix(slots, cur)
    current = u'advisor_ammo_current status=%s source=%s total=%s counts=%s' % (
        cur_status, cur_source, cur_total if cur_status == u'ok' else u'-', cur_counts,
    )
    cmp_st = _as_text(adv.get(u'compare_status')) or u'unknown'
    compare = u'advisor_ammo_compare status=%s recommended_total=%s current_total=%s' % (
        cmp_st, rec_total, cur_total if cur_status == u'ok' else u'-',
    )
    tgt = _target_match_status(report or {})
    target = (
        u'advisor_ammo_target vehicle=%s target_int_cd=%s source_int_cd=%s '
        u'gun_int_cd=%s match=%s' % (
            tgt.get(u'vehicle') or u'-',
            tgt.get(u'target_int_cd') if tgt.get(u'target_int_cd') is not None else u'-',
            tgt.get(u'source_int_cd') if tgt.get(u'source_int_cd') is not None else u'-',
            tgt.get(u'gun_int_cd') if tgt.get(u'gun_int_cd') is not None else u'-',
            tgt.get(u'match') or u'yes',
        )
    )
    return summary, ui, current, compare, target
