# -*- coding: utf-8 -*-
"""Stage 0A-S — read-only installed shells / ammo layout (no advice)."""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

try:
    from core import snapshot as snap
except Exception:
    try:
        import snapshot as snap
    except Exception:
        snap = None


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


def _i(v, default=None):
    try:
        if v is None:
            return default
        return int(v)
    except Exception:
        return default


def _f(v, default=None):
    try:
        if v is None:
            return default
        return float(v)
    except Exception:
        return default


_MAX_TANK_SHELL_COUNT = 256


def _int_cd(v):
    try:
        if v is None:
            return None
        return int(v)
    except Exception:
        return None


def _iter_pairs(mapping):
    if mapping is None:
        return
    try:
        if hasattr(mapping, 'iteritems'):
            for k, v in mapping.iteritems():
                yield k, v
            return
    except Exception:
        pass
    try:
        if hasattr(mapping, 'items'):
            for k, v in mapping.items():
                yield k, v
    except Exception:
        pass


def parse_intcd_count_map(mapping):
    """Parse WG layoutDict / installedDict → {intCD: count in tank}."""
    out = {}
    if mapping is None:
        return out
    for k, v in _iter_pairs(mapping):
        cd = _int_cd(k)
        cnt = _i(v, None)
        if cd is None or cnt is None or cnt < 0:
            continue
        if cnt > _MAX_TANK_SHELL_COUNT:
            continue
        out[cd] = cnt
    return out


def shell_int_cd_from_shot(shot):
    """Read shell intCD / compactDescr from gun shot (read-only)."""
    if shot is None:
        return None
    shell = None
    if snap is not None:
        try:
            shell, _src = snap.resolve_shell_from_shot(shot)
        except Exception:
            shell = None
    if shell is None:
        try:
            shell = getattr(shot, 'shell', None)
        except Exception:
            shell = None
    if shell is None:
        return None
    for attr in (u'compactDescr', u'compactDesc', u'intCD', u'intCd'):
        try:
            if hasattr(shell, attr):
                cd = _int_cd(getattr(shell, attr))
                if cd is not None:
                    return cd
        except Exception:
            pass
    return None


def _looks_like_count_list(values, capacity=None):
    if not values:
        return False
    cap = _i(capacity, None)
    total = 0
    for v in values:
        n = _i(v, None)
        if n is None or n < 0:
            return False
        if n > _MAX_TANK_SHELL_COUNT:
            return False
        total += n
    if cap and cap > 0 and total > cap:
        return False
    return True


def resolve_shot_counts(shot_int_cds, layout_map=None, layout_list=None, capacity=None):
    """
    Match in-tank shell counts to gun.shots by intCD (WG 2.3.1), not slot index.
    shot_int_cds: [(index, int_cd|None), ...]
    layout_map: {intCD: count} — layoutDict / installedDict (not warehouse).
    layout_list: legacy [count, ...] aligned by index when values are small counts.
    """
    n = len(shot_int_cds or [])
    empty = {
        u'counts': [0] * n,
        u'status': u'unknown',
        u'source': u'none',
        u'total': 0,
        u'matched': 0,
    }
    if n <= 0:
        empty[u'counts'] = []
        return empty

    layout_map = layout_map or {}
    if layout_map:
        counts = []
        matched = 0
        for _idx, cd in shot_int_cds:
            if cd is None:
                counts.append(None)
                continue
            if cd in layout_map:
                counts.append(_i(layout_map.get(cd), 0))
                matched += 1
            else:
                counts.append(None)
        if matched == n and all(c is not None for c in counts):
            out_counts = [max(0, _i(c, 0)) for c in counts]
            return {
                u'counts': out_counts,
                u'status': u'ok',
                u'source': u'intcd_map',
                u'total': sum(out_counts),
                u'matched': matched,
            }
        return empty

    if layout_list is not None:
        try:
            vals = list(layout_list)
        except Exception:
            vals = []
        if _looks_like_count_list(vals, capacity) and len(vals) >= n:
            out_counts = [_i(vals[i], 0) for i in range(n)]
            return {
                u'counts': out_counts,
                u'status': u'ok',
                u'source': u'layout_list',
                u'total': sum(out_counts),
                u'matched': n,
            }
    return empty


def normalize_shot_row(shot_data, index=0, count=0):
    """
    Pure normalizer for one gun shot + installed count.
    shot_data: dict with optional kind, damage, penetration, speed, stun, splash, evidence.
    """
    rec = {
        u'index': int(index),
        u'count': max(0, _i(count, 0) or 0),
        u'kind': None,
        u'kind_status': u'missing',
        u'kind_raw': None,
        u'damage': None,
        u'penetration': None,
        u'speed': None,
        u'stun_duration': None,
        u'splash_radius': None,
        u'confidence': u'unknown',
        u'evidence': [],
    }
    if not isinstance(shot_data, dict):
        rec[u'evidence'].append(u'shot_not_dict')
        return rec

    ev = list(shot_data.get(u'evidence') or [])
    kind = shot_data.get(u'kind')
    kind_status = shot_data.get(u'kind_status')
    if kind is None and snap is not None and shot_data.get(u'shell') is not None:
        kr = snap.read_shell_kind(shot_data.get(u'shell'))
        kind = kr.get(u'value') or kr.get(u'raw')
        kind_status = kr.get(u'status')
        rec[u'kind_raw'] = kr.get(u'raw')
        ev.append(u'snapshot.read_shell_kind')
    elif kind is not None:
        rec[u'kind_raw'] = shot_data.get(u'kind_raw') or _as_text(kind)
        if snap is not None and not kind_status:
            kr = snap.normalize_shell_kind(kind)
            if kr.get(u'value'):
                kind = kr.get(u'value')
            kind_status = kr.get(u'status')
        ev.append(u'kind_field')

    int_cd = _i(shot_data.get(u'int_cd'), None)
    if int_cd is not None:
        rec[u'int_cd'] = int_cd
    local_name = _as_text(shot_data.get(u'local_name')).strip()
    if local_name:
        rec[u'local_name'] = local_name

    rec[u'kind'] = _as_text(kind) or None
    rec[u'kind_status'] = _as_text(kind_status or shot_data.get(u'kind_status') or u'unknown')

    dmg = shot_data.get(u'damage')
    if dmg is None and snap is not None and shot_data.get(u'shell') is not None:
        d = snap.parse_shell_damage(shot_data.get(u'shell'))
        dmg = d.get(u'value')
        if d.get(u'status') == u'ok':
            ev.append(u'snapshot.parse_shell_damage')
    rec[u'damage'] = _i(dmg)

    pen = shot_data.get(u'penetration')
    if pen is None:
        pen = shot_data.get(u'pen')
    rec[u'penetration'] = _i(pen)

    rec[u'speed'] = _i(shot_data.get(u'speed'))
    rec[u'stun_duration'] = _f(shot_data.get(u'stun_duration'))
    rec[u'splash_radius'] = _f(shot_data.get(u'splash_radius'))

    if rec[u'kind_status'] == u'ok' and rec[u'damage'] is not None:
        rec[u'confidence'] = u'confirmed'
    elif rec[u'kind'] and rec[u'damage'] is not None:
        rec[u'confidence'] = u'partial'
    else:
        rec[u'confidence'] = u'unknown'

    for e in ev:
        if e and e not in rec[u'evidence']:
            rec[u'evidence'].append(e)
    return rec


def build_shells_model(rows, capacity=None, clip_size=None, loading_system=None,
                       intra_clip_reload=None, present=True, error=None):
    """Build shells snapshot from normalized shot rows."""
    out = {
        u'status': u'insufficient_data',
        u'capacity': None,
        u'occupied_count': 0,
        u'clip_size': _i(clip_size, 1) or 1,
        u'loading_system': _as_text(loading_system) or u'single_shot',
        u'intra_clip_reload': _f(intra_clip_reload),
        u'items': [],
        u'reason': error or u'',
        u'evidence': [],
        u'current_status': u'unknown',
        u'current_source': u'',
        u'current_total': 0,
    }
    if not present:
        out[u'reason'] = error or u'not_present'
        return out

    items = []
    total = 0
    for i, row in enumerate(rows or []):
        if not isinstance(row, dict):
            continue
        cnt = row.get(u'count')
        if cnt is None:
            cnt = row.get(u'current_count')
        shot_data = row.get(u'shot') if isinstance(row.get(u'shot'), dict) else row
        if isinstance(shot_data, dict) and row.get(u'int_cd') is not None:
            shot_data = dict(shot_data)
            shot_data[u'int_cd'] = row.get(u'int_cd')
        rec = normalize_shot_row(shot_data, index=row.get(u'index', i), count=cnt)
        items.append(rec)
        total += rec.get(u'count') or 0

    cap = _i(capacity)
    if cap is None or cap <= 0:
        cap = total if total > 0 else None
    out[u'items'] = items
    out[u'occupied_count'] = total
    out[u'capacity'] = cap
    out[u'current_total'] = total

    if error:
        out[u'status'] = u'error'
        out[u'reason'] = error
        return out
    if not items:
        out[u'status'] = u'empty'
        out[u'reason'] = u'no_shell_types'
        return out
    if cap is None or cap <= 0:
        out[u'status'] = u'insufficient_data'
        out[u'reason'] = u'capacity_unknown'
        return out

    unknown = sum(1 for it in items if it.get(u'kind_status') == u'unknown')
    if unknown == len(items):
        out[u'status'] = u'insufficient_data'
        out[u'reason'] = u'all_kinds_unknown'
        return out

    out[u'status'] = u'ok'
    out[u'evidence'] = [u'rows=%d capacity=%d occupied=%d' % (len(items), cap, total)]
    return out


def build_shells_model_from_gun_source(
        gun_present, shot_rows, capacity=None, shots_available=True,
        layout_available=True, gun_source=None, clip_size=None,
        loading_system=None, intra_clip_reload=None,
        current_status=None, current_source=None):
    """
    Stage 0A-S entry from fitted gun descriptor components (pure).
    gun_present=False -> no_gun; gun + missing shots -> shots_unavailable;
    gun + shots + missing layout -> partial layout_unavailable (shot stats kept).
    """
    if not gun_present:
        return build_shells_model(None, present=False, error=u'no_gun')

    if not shots_available:
        out = build_shells_model(
            [],
            capacity=capacity,
            clip_size=clip_size,
            loading_system=loading_system,
            intra_clip_reload=intra_clip_reload,
            present=True,
        )
        out[u'status'] = u'insufficient_data'
        out[u'reason'] = u'shots_unavailable'
        if gun_source:
            out.setdefault(u'evidence', []).append(u'gun_source=%s' % gun_source)
        return out

    out = build_shells_model(
        shot_rows,
        capacity=capacity,
        clip_size=clip_size,
        loading_system=loading_system,
        intra_clip_reload=intra_clip_reload,
        present=True,
    )
    if gun_source:
        out.setdefault(u'evidence', []).append(u'gun_source=%s' % gun_source)
    cs = _as_text(current_status) or (u'ok' if layout_available else u'unknown')
    out[u'current_status'] = cs
    out[u'current_source'] = _as_text(current_source) or (
        u'layout' if layout_available else u'')
    if cs != u'ok':
        out[u'current_total'] = 0
    if not layout_available:
        if out.get(u'status') == u'ok':
            out[u'status'] = u'partial'
            out[u'reason'] = u'layout_unavailable'
        elif out.get(u'status') == u'insufficient_data' and not out.get(u'reason'):
            out[u'reason'] = u'layout_unavailable'
    return out


def format_shells_log_lines(model, gun_ok, nshots, layout_ok, gun_source):
    """Diagnostic lines for python.log (read-only)."""
    lines = []
    src = gun_source or u'veh.descriptor.gun'
    lines.append(
        u'advisor_shell_source gun=%s shots=%s layout=%s source=%s' % (
            u'yes' if gun_ok else u'no',
            _i(nshots, 0) or 0,
            u'yes' if layout_ok else u'no',
            src,
        ))
    if isinstance(model, dict):
        for it in model.get(u'items') or []:
            if not isinstance(it, dict):
                continue
            lines.append(
                u'advisor_shell_item index=%s kind=%s count=%s intcd=%s damage=%s penetration=%s' % (
                    it.get(u'index'),
                    it.get(u'kind') or u'-',
                    it.get(u'count'),
                    it.get(u'int_cd') if it.get(u'int_cd') is not None else u'-',
                    it.get(u'damage') if it.get(u'damage') is not None else u'-',
                    it.get(u'penetration') if it.get(u'penetration') is not None else u'-',
                ))
    return lines
