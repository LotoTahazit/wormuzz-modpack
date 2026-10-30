# -*- coding: utf-8 -*-
"""Smart Coach — Situation Snapshot + evidence quality."""
from __future__ import print_function

from gui.mods.smart_guide import common

_TD_STALE_THRESHOLD = 22
_EVIDENCE_KEYS = (
    'lit', 'ever_lit', 'hp_percent', 'damage_done', 'damage_received',
    'recent_damage_done', 'recent_damage_taken', 'fired_recently',
    'shots_from_same_position', 'moved_recently', 'stale_seconds',
    'has_fireline', 'team_spot', 'allies_near', 'enemies_near',
    'allies_near_radius', 'allies_same_sector', 'allies_supporting_line', 'nearest_ally_m', 'enemy_flank_seen_s', 'enemies_flank',
    'enemy_alive_total', 'allies_alive_total', 'enemies_same_lane',
    'enemies_visible_near', 'enemy_spg_alive', 'ally_base_capturing',
    'ally_capture_points', 'enemy_base_capturing', 'base_capture_active',
    'enemies_near_base', 'allies_near_base', 'my_base_m', 'unseen_s', 'seen_dist_m',
)
_track = {
    'last_lit_at': None,
    'last_shot_at': None,
    'last_dmg_done': None,
    'ever_lit': False,
}


def _audit():
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        return sc_cfg.battle_advice_audit()
    except Exception:
        return False


def _live_get(live, key):
    if key not in live:
        return None
    return live[key]


def _unknown():
    return {'value': None, 'source': 'not_available', 'quality': 'unknown'}


def _reliable(value, source):
    return {'value': value, 'source': source, 'quality': 'reliable'}


def _inferred(value, source):
    return {'value': value, 'source': source, 'quality': 'inferred'}


def _fmt_log(v):
    if v is None:
        return 'unknown'
    if v is True:
        return 'true'
    if v is False:
        return 'false'
    return str(v)


def ev_value(snap, field, default=None):
    ev = (snap.get('evidence') or {}).get(field)
    if ev is not None:
        v = ev.get('value')
        return default if v is None and default is not None else v
    return snap.get(field, default)


def ev_quality(snap, field):
    ev = (snap.get('evidence') or {}).get(field)
    if ev is None:
        return 'unknown'
    return ev.get('quality', 'unknown')


def ev_source(snap, field):
    ev = (snap.get('evidence') or {}).get(field)
    if ev is None:
        return 'not_available'
    return ev.get('source', 'not_available')


def is_unknown(snap, field):
    return ev_quality(snap, field) == 'unknown'


def is_usable(snap, field):
    q = ev_quality(snap, field)
    return q in ('reliable', 'inferred')


def is_reliable(snap, field):
    return ev_quality(snap, field) == 'reliable'


def log_evidence_field(trace_id, field, ev):
    if not _audit():
        return
    try:
        from gui.mods.smart_guide.smart_coach import advice_trace
        tag = advice_trace.trace_tag() or (
            ('trace=%s ' % trace_id) if trace_id else '')
    except Exception:
        tag = ('trace=%s ' % trace_id) if trace_id else ''
    common.log_info(
        '[SmartCoach][evidence] %sfield=%s value=%s quality=%s source=%s' % (
            tag, field, _fmt_log(ev.get('value')),
            ev.get('quality', 'unknown'), ev.get('source', 'not_available')))


def reset_battle():
    _track['last_lit_at'] = None
    _track['last_shot_at'] = None
    _track['last_dmg_done'] = None
    _track['ever_lit'] = False


def _put_ev(ev, live, key, source='live_scan'):
    if key in live and live[key] is not None:
        ev[key] = _reliable(live[key], source)
    else:
        ev[key] = _unknown()


def support_available(snap):
    sa = snap.get('support_available')
    if sa is not None:
        return sa
    ev = snap.get('evidence') or {}
    return _support_available(ev)


def _support_available(evidence):
    total = 0
    unknown = 0
    for key in ('allies_near_radius', 'allies_same_sector', 'allies_supporting_line'):
        cell = evidence.get(key, _unknown())
        if cell.get('quality') == 'unknown':
            unknown += 1
            continue
        v = cell.get('value')
        if v is not None and int(v) > 0:
            return True
        total += 1
    if unknown == 3:
        an = evidence.get('allies_near', _unknown())
        if an.get('quality') == 'unknown':
            return None
        if an.get('value') is not None and int(an.get('value')) > 0:
            return True
        return False
    return False


def _log_support(snap):
    if not _audit():
        return
    try:
        from gui.mods.smart_guide.smart_coach import advice_trace
        tag = advice_trace.trace_tag() or ''
    except Exception:
        tag = ''
    ev = snap.get('evidence') or {}
    sa = snap.get('support_available')
    sa_s = 'unknown' if sa is None else ('true' if sa else 'false')
    common.log_info(
        '[SmartCoach][support] %sallies_radius=%s allies_sector=%s allies_line=%s '
        'support_available=%s enemies_near=%s/%s enemy_total=%s' % (
            tag,
            _fmt_log(ev_value(snap, 'allies_near_radius')),
            _fmt_log(ev_value(snap, 'allies_same_sector')),
            _fmt_log(ev_value(snap, 'allies_supporting_line')),
            sa_s,
            _fmt_log(ev_value(snap, 'enemies_near')),
            ev_quality(snap, 'enemies_near'),
            _fmt_log(ev_value(snap, 'enemy_alive_total'))))


def _build_evidence(live, now):
    ev = {}

    if 'lit' in live:
        ev['lit'] = _reliable(live['lit'], 'arena_periodic')
    else:
        ev['lit'] = _unknown()

    if 'ever_lit' in live:
        ev['ever_lit'] = _reliable(live['ever_lit'], 'session_track')
    elif _track['ever_lit']:
        ev['ever_lit'] = _inferred(True, 'session_track')
    else:
        ev['ever_lit'] = _unknown()

    hp = _live_get(live, 'hp_percent')
    if hp is None:
        hp = _live_get(live, 'hp_pct')
    if hp is not None:
        ev['hp_percent'] = _reliable(hp, 'vehicle_state')
    else:
        ev['hp_percent'] = _unknown()

    dmg_done = _live_get(live, 'damage_dealt')
    if dmg_done is None:
        dmg_done = _live_get(live, 'damage_done')
    if dmg_done is not None:
        ev['damage_done'] = _reliable(dmg_done, 'battle_stats')
    else:
        ev['damage_done'] = _unknown()

    if 'damage_received' in live:
        ev['damage_received'] = _reliable(live['damage_received'], 'battle_stats')
    else:
        ev['damage_received'] = _unknown()

    if 'recent_damage_taken' in live:
        ev['recent_damage_taken'] = _reliable(
            live['recent_damage_taken'], 'damage_event')
    elif live.get('damage_pulse') is True:
        ev['recent_damage_taken'] = _reliable(True, 'damage_pulse')
    else:
        ev['recent_damage_taken'] = _unknown()

    if 'recent_damage_done' in live:
        ev['recent_damage_done'] = _reliable(
            live['recent_damage_done'], 'damage_event')
    else:
        ev['recent_damage_done'] = _unknown()

    if 'fired_recently' in live:
        ev['fired_recently'] = _reliable(live['fired_recently'], 'gun_state')
    else:
        ev['fired_recently'] = _unknown()

    if 'shots_from_same_position' in live:
        ev['shots_from_same_position'] = _reliable(
            live['shots_from_same_position'], 'position_track')
    else:
        ev['shots_from_same_position'] = _unknown()

    if 'moved_recently' in live:
        ev['moved_recently'] = _reliable(live['moved_recently'], 'position_track')
    else:
        ev['moved_recently'] = _unknown()

    if 'stale_seconds' in live:
        ev['stale_seconds'] = _reliable(live['stale_seconds'], 'position_track')
    else:
        ev['stale_seconds'] = _unknown()

    if 'has_fireline' in live:
        ev['has_fireline'] = _reliable(live['has_fireline'], 'vision_model')
    else:
        ev['has_fireline'] = _unknown()

    team_spot = _live_get(live, 'team_spot')
    if team_spot is None:
        team_spot = _live_get(live, 'spotted_enemies')
    if team_spot is not None:
        ev['team_spot'] = _reliable(team_spot, 'minimap_scan')
    else:
        ev['team_spot'] = _unknown()

    allies = _live_get(live, 'allies_near')
    if allies is None:
        allies = _live_get(live, 'allies_nearby')
    if allies is not None:
        ev['allies_near'] = _reliable(allies, 'proximity_scan')
    else:
        ev['allies_near'] = _unknown()

    _put_ev(ev, live, 'allies_near_radius', 'proximity_scan')
    _put_ev(ev, live, 'nearest_ally_m', 'proximity_scan')
    _put_ev(ev, live, 'enemies_flank', 'proximity_scan')
    _put_ev(ev, live, 'enemy_flank_seen_s', 'proximity_scan')
    _put_ev(ev, live, 'allies_same_sector', 'sector_scan')
    _put_ev(ev, live, 'allies_supporting_line', 'line_scan')
    if ev['allies_near_radius']['quality'] == 'unknown' and allies is not None:
        ev['allies_near_radius'] = _reliable(allies, 'allies_near_fallback')

    _put_ev(ev, live, 'enemies_near', 'proximity_scan')
    _put_ev(ev, live, 'enemies_visible_near', 'vision_scan')
    _put_ev(ev, live, 'enemy_alive_total', 'arena_roster')
    _put_ev(ev, live, 'allies_alive_total', 'arena_roster')
    for k in ('enemies_near_base', 'allies_near_base', 'my_base_m'):
        _put_ev(ev, live, k, 'base_scan')
    for k in ('unseen_s', 'seen_dist_m'):
        _put_ev(ev, live, k, 'spotting_track')
    if 'enemies_same_lane' in live and live['enemies_same_lane'] is not None:
        ev['enemies_same_lane'] = _reliable(live['enemies_same_lane'], 'lane_scan')
    elif ev['enemies_near']['quality'] != 'unknown':
        ev['enemies_same_lane'] = ev['enemies_near']
    else:
        ev['enemies_same_lane'] = _unknown()

    if 'enemy_spg_alive' in live:
        ev['enemy_spg_alive'] = _reliable(live['enemy_spg_alive'], 'arena_roster')
    else:
        ev['enemy_spg_alive'] = _unknown()

    # inferred has_fireline only when explicitly unknown from live
    if ev['has_fireline']['quality'] == 'unknown':
        ts = ev['team_spot']
        dd = ev['damage_done']
        if ts['quality'] != 'unknown':
            if ts['value'] is not None and int(ts['value']) > 0:
                ev['has_fireline'] = _inferred(True, 'team_spot_infer')
            elif dd['quality'] != 'unknown' and dd['value'] is not None:
                ev['has_fireline'] = _inferred(dd['value'] >= 80, 'damage_infer')
        elif dd['quality'] != 'unknown' and dd['value'] is not None:
            ev['has_fireline'] = _inferred(dd['value'] >= 80, 'damage_infer')

    # inferred recent_damage_done from shot track
    if ev['recent_damage_done']['quality'] == 'unknown':
        dd = ev['damage_done']
        if dd['quality'] != 'unknown' and dd['value'] is not None:
            prev = _track.get('last_dmg_done')
            if prev is not None and dd['value'] > prev:
                last_shot_age = None
                if _track['last_shot_at'] is not None:
                    last_shot_age = int(max(0, now - _track['last_shot_at']))
                if last_shot_age is not None and last_shot_age <= 8:
                    ev['recent_damage_done'] = _inferred(True, 'damage_delta')

    _put_ev(ev, live, 'ally_base_capturing', 'team_bases')
    _put_ev(ev, live, 'ally_capture_points', 'team_bases')
    _put_ev(ev, live, 'enemy_base_capturing', 'team_bases')
    _put_ev(ev, live, 'base_capture_active', 'team_bases')

    return ev


def _flat_from_evidence(ev):
    flat = {}
    for k in _EVIDENCE_KEYS:
        flat[k] = ev.get(k, _unknown()).get('value')
    return flat


def build_snapshot(ctx, trace_id=None):
    live = (ctx.live if ctx else None) or {}
    now = float(ctx.time if ctx else 0)

    lit_v = _live_get(live, 'lit')
    if lit_v is True:
        _track['last_lit_at'] = now
        _track['ever_lit'] = True

    dmg_done_raw = _live_get(live, 'damage_dealt')
    if dmg_done_raw is None:
        dmg_done_raw = _live_get(live, 'damage_done')
    if dmg_done_raw is not None:
        prev = _track.get('last_dmg_done')
        if prev is not None and dmg_done_raw > prev:
            _track['last_shot_at'] = now
        _track['last_dmg_done'] = dmg_done_raw

    evidence = _build_evidence(live, now)
    flat = _flat_from_evidence(evidence)

    last_lit_age = None
    if _track['last_lit_at'] is not None:
        last_lit_age = int(max(0, now - _track['last_lit_at']))
    last_shot_age = None
    if _track['last_shot_at'] is not None:
        last_shot_age = int(max(0, now - _track['last_shot_at']))

    cls = _live_get(live, 'class')
    if cls is None:
        cls = _live_get(live, 'vehicle_class')
    role_raw = _live_get(live, 'role')
    role_profile = role_raw if isinstance(role_raw, dict) else {}
    if not role_profile and isinstance(_live_get(live, 'role_profile'), dict):
        role_profile = live.get('role_profile')
    if not role_profile and isinstance(role_raw, basestring) and role_raw:
        role_profile = {'role': role_raw}
    role = role_profile.get('role') if role_profile else None
    if not role:
        role = cls

    vehicle_name = _live_get(live, 'tank') or _live_get(live, 'vehicle_name')
    infer_cls = cls
    try:
        from gui.mods.smart_guide.smart_coach.vehicle_identity import (
            cls_from_tank_key, cls_from_role_string, normalize_cls)
        if vehicle_name:
            tk = cls_from_tank_key(vehicle_name)
            if tk:
                infer_cls = tk
        if (not infer_cls or infer_cls in ('mt', 'unknown')) and role:
            rc = cls_from_role_string(role)
            if rc:
                infer_cls = rc
        infer_cls = normalize_cls(infer_cls or cls)
    except Exception:
        infer_cls = cls

    vehicle_subrole = ''
    vehicle_subrole_confidence = 0
    vehicle_subrole_reason = []
    try:
        from gui.mods.smart_guide.vehicle_subrole import (
            detect_vehicle_subrole, log_subrole)
        vehicle_subrole, vehicle_subrole_confidence, vehicle_subrole_reason = (
            detect_vehicle_subrole(infer_cls, role_profile, vehicle_name, ctx))
    except Exception:
        pass

    if not vehicle_subrole and isinstance(role, basestring) and role.startswith('td_'):
        vehicle_subrole = role
        vehicle_subrole_confidence = max(vehicle_subrole_confidence, 72)
        if not vehicle_subrole_reason:
            vehicle_subrole_reason = ['role_string']

    support_available = _support_available(evidence)
    allies = flat.get('allies_near')
    enemies_near = flat.get('enemies_near')
    flank_status = _live_get(live, 'flank_status')
    if flank_status is None and support_available is not None:
        if support_available:
            flank_status = 'supported'
        elif is_usable({'evidence': evidence}, 'enemies_near') and enemies_near:
            flank_status = 'collapsing'

    is_alone_flank = _live_get(live, 'is_alone_flank')
    if is_alone_flank is None and support_available is False:
        if is_usable({'evidence': evidence}, 'enemies_near') and enemies_near:
            is_alone_flank = True
        elif flank_status == 'collapsing':
            is_alone_flank = True
    elif support_available:
        is_alone_flank = False

    hfl = flat.get('has_fireline')
    no_fireline = _live_get(live, 'no_fireline')
    if no_fireline is None and not is_unknown({'evidence': evidence}, 'has_fireline'):
        if hfl is not None:
            no_fireline = not hfl

    snap = {
        'battle_time': _live_get(live, 'battle_elapsed'),
        'battle_elapsed': _live_get(live, 'battle_elapsed'),
        'arena_name': _live_get(live, 'arena_name') or '',
        'spawn_side': _live_get(live, 'spawn_side') or '',
        'vehicle_class': cls,
        'role': role,
        'role_profile': role_profile,
        'vehicle_subrole': vehicle_subrole,
        'vehicle_subrole_confidence': vehicle_subrole_confidence,
        'vehicle_subrole_reason': vehicle_subrole_reason,
        'evidence': evidence,
        'last_lit_age': last_lit_age,
        'last_shot_age': last_shot_age,
        'no_fireline': no_fireline,
        'flank_status': flank_status,
        'is_alone_flank': is_alone_flank,
        'support_available': support_available,
        'support_near': support_available,
        '_now': now,
        '_trace_id': trace_id,
    }
    snap.update(flat)
    bt = int(snap.get('battle_time') or 0)
    allies_alive = flat.get('allies_alive_total')
    enemies_alive = flat.get('enemy_alive_total')
    snap['allies_alive_total'] = allies_alive
    snap['enemy_alive_total'] = enemies_alive
    if bt < 90:
        snap['battle_phase'] = 'opening'
    elif bt < 300:
        snap['battle_phase'] = 'mid'
    elif bt < 480:
        snap['battle_phase'] = 'late'
    elif allies_alive is not None and enemies_alive is not None and int(allies_alive or 0) <= 3 and int(enemies_alive or 0) <= 3:
        snap['battle_phase'] = 'endgame'
    else:
        snap['battle_phase'] = 'late'
    snap['hp_ratio'] = flat.get('hp_percent')
    snap['cap_pressure'] = flat.get('enemy_base_capturing') is True  # не наш захват их базы
    snap['base_threat'] = flat.get('enemy_base_capturing') is True
    hfl_v = flat.get('has_fireline')
    stale_v = int(flat.get('stale_seconds') or 0)
    dmg_v = int(flat.get('damage_done') or 0)
    if hfl_v is False and stale_v >= 18:
        snap['useful_shot_available'] = False
        snap['no_shot_reason'] = 'blocked_lane'
    elif bt > 50 and dmg_v < 80 and hfl_v is False and not is_unknown({'evidence': evidence}, 'has_fireline'):
        snap['useful_shot_available'] = False
        snap['no_shot_reason'] = 'too_passive'
    else:
        snap['useful_shot_available'] = None

    snap['tank'] = vehicle_name
    try:
        from gui.mods.smart_guide.smart_coach.vehicle_identity import apply_identity
        idn = apply_identity(snap, vehicle=getattr(ctx, 'vehicle', None))
        cls = snap['vehicle_class']
        vehicle_subrole = snap.get('vehicle_subrole') or vehicle_subrole
        if live.get('vehicle_class_blocked'):
            snap['vehicle_class_blocked'] = True
            snap['vehicle_class_conflict'] = True
    except Exception:
        idn = None

    if vehicle_subrole:
        try:
            from gui.mods.smart_guide.vehicle_subrole import log_subrole
            log_subrole(snap, vehicle_subrole, vehicle_subrole_confidence,
                        vehicle_subrole_reason)
        except Exception:
            pass

    _log_support(snap)

    if _audit():
        cls_log = (cls or 'unknown').upper()
        try:
            from gui.mods.smart_guide.smart_coach import advice_trace
            tag = advice_trace.trace_tag()
        except Exception:
            tag = ('trace=%s ' % trace_id) if trace_id else ''
        lit_ev = evidence.get('lit', _unknown())
        common.log_info(
            '[SmartCoach][snapshot] %scls=%s subrole=%s lit=%s/%s ever_lit=%s hp=%s '
            'fired=%s/%s shots_same=%s stale=%s fireline=%s/%s allies=%s/%s '
            'team_spot=%s' % (
                tag, cls_log,
                vehicle_subrole or '-',
                _fmt_log(lit_ev.get('value')), lit_ev.get('quality'),
                _fmt_log(flat.get('ever_lit')),
                _fmt_log(flat.get('hp_percent')),
                _fmt_log(flat.get('fired_recently')),
                evidence.get('fired_recently', _unknown()).get('quality'),
                _fmt_log(flat.get('shots_from_same_position')),
                _fmt_log(flat.get('stale_seconds')),
                _fmt_log(flat.get('has_fireline')),
                evidence.get('has_fireline', _unknown()).get('quality'),
                _fmt_log(flat.get('allies_near')),
                evidence.get('allies_near', _unknown()).get('quality'),
                _fmt_log(flat.get('team_spot'))))
        for field in _EVIDENCE_KEYS:
            if evidence.get(field, _unknown()).get('quality') == 'unknown':
                log_evidence_field(trace_id, field, evidence[field])
    return snap


def snapshot_for_tests(live, now=100.0, trace_id=None):
    class _Ctx(object):
        pass
    ctx = _Ctx()
    ctx.live = live
    ctx.time = now
    if live.get('ever_lit'):
        _track['ever_lit'] = True
    if live.get('lit') is True:
        _track['last_lit_at'] = now - int(live.get('last_lit_age', 0) or 0)
    return build_snapshot(ctx, trace_id=trace_id)


def to_consistency_live(snap):
    cls = snap.get('vehicle_class') or snap.get('class') or 'unknown'
    subrole = snap.get('vehicle_subrole') or ''
    if not subrole:
        r = snap.get('role') or ''
        if isinstance(r, basestring) and r.startswith('td_'):
            subrole = r
    return {
        'lit': ev_value(snap, 'lit'),
        'ever_lit': ev_value(snap, 'ever_lit'),
        'hp_percent': ev_value(snap, 'hp_percent'),
        'damage_dealt': ev_value(snap, 'damage_done') or 0,
        'damage_received': ev_value(snap, 'damage_received') or 0,
        'recent_damage_taken': ev_value(snap, 'recent_damage_taken'),
        'damage_pulse': ev_value(snap, 'recent_damage_taken') is True,
        'fired_recently': ev_value(snap, 'fired_recently'),
        'shots_from_same_position': ev_value(snap, 'shots_from_same_position') or 0,
        'moved_recently': ev_value(snap, 'moved_recently'),
        'stale_seconds': ev_value(snap, 'stale_seconds') or 0,
        'has_fireline': ev_value(snap, 'has_fireline'),
        'no_fireline': snap.get('no_fireline'),
        'spotted_enemies': ev_value(snap, 'team_spot') or 0,
        'allies_near': ev_value(snap, 'allies_near'),
        'allies_near_radius': ev_value(snap, 'allies_near_radius'),
        'allies_same_sector': ev_value(snap, 'allies_same_sector'),
        'allies_supporting_line': ev_value(snap, 'allies_supporting_line'),
        'enemies_near': ev_value(snap, 'enemies_near'),
        'enemies_alive': ev_value(snap, 'enemy_alive_total'),
        'enemy_alive_total': ev_value(snap, 'enemy_alive_total'),
        'enemies_visible_near': ev_value(snap, 'enemies_visible_near'),
        'alone': snap.get('is_alone_flank'),
        'support_available': snap.get('support_available'),
        'flank_status': snap.get('flank_status'),
        'enemy_spg_alive': ev_value(snap, 'enemy_spg_alive'),
        'battle_elapsed': snap.get('battle_time') or 0,
        'class': cls,
        'role': snap.get('role') or cls,
        'role_profile': snap.get('role_profile') or {},
        'vehicle_subrole': subrole,
        'vehicle_subrole_confidence': snap.get('vehicle_subrole_confidence') or 0,
        'vehicle_class_blocked': snap.get('vehicle_class_blocked'),
        'vehicle_identity_source': snap.get('vehicle_identity_source'),
    }
