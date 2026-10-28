# -*- coding: utf-8 -*-
"""Smart Coach — live-признаки в бою + триггеры."""
from __future__ import print_function

import math

_prev = {}
_SUPPORT_RADIUS = 120.0
_SECTOR_RADIUS = 200.0
_ENEMY_NEAR_RADIUS = 150.0
_FLANK_RADIUS = 400.0
_flank_enemy_t = 0.0  # когда враг последний раз был на твоём фланге (даже если потом пропал из засвета)
_SECTOR_HALF_DEG = 45.0

def _veh_class(veh):
    try:
        from gui.mods.smart_guide.smart_coach.vehicle_identity import _veh_tags_class
        cls = _veh_tags_class(veh)
        if cls:
            return cls
    except Exception:
        pass
    return 'unknown'


def _hp(veh):
    hp = float(getattr(veh, 'health', 0) or 0)
    mhp = float(getattr(veh, 'maxHealth', 0) or 1)
    return hp, mhp


def _lit(veh):
    try:
        v = getattr(veh, 'isObservedByEnemy', None)
        if v is None:
            return False
        return bool(v() if callable(v) else v)
    except Exception:
        return False


def _norm_angle(deg):
    while deg > 180.0:
        deg -= 360.0
    while deg < -180.0:
        deg += 360.0
    return deg


def _dist2d(ax, az, bx, bz):
    return ((ax - bx) ** 2 + (az - bz) ** 2) ** 0.5


def _entity_xz(ep):
    if ep is None:
        return None, None
    if hasattr(ep, 'x'):
        return ep.x, ep.z
    if isinstance(ep, (list, tuple)) and len(ep) >= 3:
        return ep[0], ep[2]
    return None, None


def _forward_xz(veh):
    try:
        m = veh.matrix
        v = m.applyVector((0, 0, 1))
        return v.x, v.z
    except Exception:
        pass
    try:
        yaw = float(veh.yaw)
        return math.cos(yaw), math.sin(yaw)
    except Exception:
        return 1.0, 0.0


def _scan_battle_proximity(p, veh):
    """Союзники/враги рядом; None при недоступных данных arena."""
    try:
        from Avatar import PlayerAvatar
        import BigWorld
        if not isinstance(p, PlayerAvatar):
            return None
        my = getattr(p, 'playerVehicleID', None)
        pos = veh.position
        px, pz = pos.x, pos.z
        fx, fz = _forward_xz(veh)
        fwd_deg = math.degrees(math.atan2(fz, fx))
        allies_radius = allies_sector = allies_line = 0
        enemies_near = enemies_visible_near = 0
        enemy_alive_total = 0
        nearest_ally = 99999.0
        enemies_flank = 0
        for vid, info in p.arena.vehicles.iteritems():
            if not info.get('isAlive', True):
                continue
            team = info.get('team')
            is_ally = team == p.team
            if not is_ally:
                enemy_alive_total += 1
            if vid == my:
                continue
            ep = None
            ent = BigWorld.entity(vid)
            if ent is not None:
                ep = ent.position
            else:
                ep = info.get('position')
            ex, ez = _entity_xz(ep)
            if ex is None:
                continue
            dist = _dist2d(px, pz, ex, ez)
            if is_ally:
                nearest_ally = min(nearest_ally, dist)
                in_radius = dist <= _SUPPORT_RADIUS
                ang = math.degrees(math.atan2(ez - pz, ex - px))
                same_sector = abs(_norm_angle(ang - fwd_deg)) <= _SECTOR_HALF_DEG
                if in_radius:
                    allies_radius += 1
                if same_sector and dist <= _SECTOR_RADIUS:
                    allies_sector += 1
                if in_radius or (same_sector and dist <= _SECTOR_RADIUS):
                    allies_line += 1
            else:
                if dist <= _FLANK_RADIUS:
                    enemies_flank += 1
                if dist <= _ENEMY_NEAR_RADIUS:
                    enemies_near += 1
                    vis = False
                    for key in ('isVisible', 'isTeamVision', 'isDirectVision',
                                'isObservedByTeam'):
                        if info.get(key):
                            vis = True
                            break
                    if vis:
                        enemies_visible_near += 1
        return {
            'allies_near_radius': allies_radius,
            'allies_same_sector': allies_sector,
            'allies_supporting_line': allies_line,
            'enemies_near': enemies_near,
            'enemies_visible_near': enemies_visible_near,
            'enemy_alive_total': enemy_alive_total,
            'nearest_ally_m': int(nearest_ally),
            'enemies_flank': enemies_flank,
        }
    except Exception:
        return None


def _allies_near(p, veh, radius=120.0):
    prox = _scan_battle_proximity(p, veh)
    if prox is None:
        return None
    return prox['allies_near_radius']

def _spotted_enemies(p):
    try:
        arena = p.arena
        my = p.team
        cnt = 0
        for info in arena.vehicles.itervalues():
            if info.get('team') == my or not info.get('isAlive', True):
                continue
            for key in ('isVisible', 'isTeamVision', 'isDirectVision', 'isObservedByTeam'):
                if info.get(key):
                    cnt += 1
                    break
        return cnt
    except Exception:
        return 0


def _team_counts(p):
    """Живые союзники (без меня) и живые враги — для детекта клатча (1vX).
    Возвращает (-1, -1) если данные недоступны."""
    try:
        arena = p.arena
        my_team = p.team
        my = getattr(p, 'playerVehicleID', None)
        allies = enemies = 0
        for vid, info in arena.vehicles.iteritems():
            if not info.get('isAlive', True):
                continue
            if info.get('team') == my_team:
                if vid != my:
                    allies += 1
            else:
                enemies += 1
        return allies, enemies
    except Exception:
        return -1, -1


def _last_enemy_hp(p):
    """1 на 1: HP (абсолют) последнего врага, если он в засвете; иначе None."""
    try:
        import BigWorld
        for vid, info in p.arena.vehicles.iteritems():
            if info.get('isAlive', True) and info.get('team') != p.team:
                ent = BigWorld.entity(vid)
                if ent is not None and getattr(ent, 'health', None) is not None:
                    return max(0, int(ent.health))
    except Exception:
        pass
    return None


def _time_left(p):
    try:
        import BigWorld
        return max(0, int(p.arena.periodEndTime - BigWorld.serverTime()))
    except Exception:
        return None


def _team_bases_ctrl(p):
    try:
        gsp = getattr(p, 'guiSessionProvider', None)
        shared = getattr(gsp, 'shared', None) if gsp is not None else None
        tb = getattr(shared, 'teamBases', None) if shared is not None else None
        if tb is not None:
            return tb
    except Exception:
        pass
    try:
        from gui.battle_control import g_sessionProvider
        sp = g_sessionProvider.getShared()
        return getattr(sp, 'teamBases', None) if sp is not None else None
    except Exception:
        pass
    return None


def _capture_state(p):
    """Состояние захвата базы: ally/enemy points из teamBases UI-контроллера."""
    out = {
        'ally_base_capturing': False,
        'enemy_base_capturing': False,
        'ally_capture_points': 0,
        'enemy_capture_points': 0,
        'base_capture_active': False,
    }
    if p is None:
        return out
    try:
        my_team = p.team
    except Exception:
        return out
    # WG и Lesta: __points = {clientID: (points, timeLeft, invadersCnt, stopped)},
    # clientID & 63 — команда-ВЛАДЕЛЕЦ базы (parseClientTeamBaseID)
    try:
        pts = getattr(_team_bases_ctrl(p), '_BattleTeamsBasesController__points', None) or {}
        for cid, st in pts.items():
            points = int(st[0] or 0)
            if points <= 0 or st[3]:
                continue
            side = 'enemy' if (int(cid) & 63) == my_team else 'ally'
            out[side + '_base_capturing'] = True
            out[side + '_capture_points'] = max(out[side + '_capture_points'], points)
    except Exception:
        pass
    out['base_capture_active'] = bool(
        out['ally_base_capturing'] or out['enemy_base_capturing'])
    return out


def _player_battle_stats(p, veh):
    try:
        vid = getattr(p, 'playerVehicleID', None) or veh.id
        return p.arena.statistics.getStats(vid) or {}
    except Exception:
        return {}


def _damage_dealt(p, veh):
    try:
        vid = getattr(p, 'playerVehicleID', None) or veh.id
        st = p.arena.statistics.getStats(vid)
        if st:
            return int(st.get('damageDealt', 0) or 0)
    except Exception:
        pass
    return 0


def _spawn_side(p, veh):
    try:
        from gui.mods.smart_guide import tactical_recorder as tr
        bbox = tr._arena_bbox(p.arena)
        if bbox is None:
            return 'north'
        min_x, min_z, max_x, max_z = bbox
        cz = (min_z + max_z) / 2.0
        return 'north' if float(veh.position[2]) > cz else 'south'
    except Exception:
        return 'north'


def build(p, veh, still_since=0.0, battle_start=0.0):
    global _flank_enemy_t
    hp, mhp = _hp(veh)
    ratio = hp / max(mhp, 1.0)
    lit = _lit(veh)
    prox = _scan_battle_proximity(p, veh)
    allies = None
    if prox is not None:
        allies = prox['allies_near_radius']
    else:
        allies = _allies_near(p, veh)
    try:
        reloading = bool(veh.isGunReloading())
    except Exception:
        reloading = False
    try:
        import BigWorld
        now = BigWorld.time()
    except Exception:
        now = 0.0
    if prox is not None and prox['enemies_flank'] and now:
        _flank_enemy_t = now
    stale = still_since > 0 and (now - still_since) > 22.0
    spotted = _spotted_enemies(p)
    allies_alive, enemies_alive = _team_counts(p)
    stats = _player_battle_stats(p, veh)
    spotted_targets = int(stats.get('spotted', 0) or 0)
    spot_assist = int(stats.get('damageAssistedRadio', 0) or 0)
    spot_assist += int(stats.get('damageAssistedTrack', 0) or 0)
    damage_received = int(stats.get('damageReceived', 0) or 0)
    stale_seconds = int(max(0, now - still_since)) if still_since > 0 else 0
    arena_name = u''
    arena_geometry = u''
    try:
        at = p.arena.arenaType
        arena_geometry = unicode(
            getattr(at, 'geometryName', '') or getattr(at, 'geometryID', '') or '')
        arena_name = unicode(getattr(at, 'name', '') or '')
    except Exception:
        pass
    cap = _capture_state(p)
    out = {
        'hp_pct': int(ratio * 100),
        'hp_percent': int(ratio * 100),
        'low_hp': ratio < 0.35,
        'lit': lit,
        'alone': allies is not None and allies <= 0 and lit,
        'reloading': reloading,
        'stale': stale,
        'spotted_enemies': spotted,
        'allies_alive': allies_alive,
        'allies_alive_total': allies_alive + 1 if allies_alive >= 0 else None,
        'enemies_alive': enemies_alive,
        'time_left': _time_left(p),
        'last_enemy_hp': _last_enemy_hp(p) if enemies_alive == 1 else None,
        'my_hp': max(0, int(getattr(veh, 'health', 0) or 0)),
        'damage_dealt': _damage_dealt(p, veh),
        'spotted_targets': spotted_targets,
        'spot_assist': spot_assist,
        'damage_received': damage_received,
        'stale_seconds': stale_seconds,
        'arena_geometry': arena_geometry,
        'arena_name': arena_name,
        'spawn_side': _spawn_side(p, veh),
        'class': _veh_class(veh),
        'tank': getattr(getattr(veh, 'type', None), 'name', None) or getattr(veh, 'userName', u'?'),
        'battle_elapsed': max(0, now - battle_start) if battle_start else 0,
    }
    out.update(cap)
    if prox is not None:
        out['allies_near'] = prox['allies_near_radius']
        out['allies_nearby'] = prox['allies_near_radius']
        out['allies_near_radius'] = prox['allies_near_radius']
        out['allies_same_sector'] = prox['allies_same_sector']
        out['allies_supporting_line'] = prox['allies_supporting_line']
        out['enemies_near'] = prox['enemies_near']
        out['enemies_visible_near'] = prox['enemies_visible_near']
        out['enemy_alive_total'] = prox['enemy_alive_total']
        out['nearest_ally_m'] = prox['nearest_ally_m']
        out['enemies_flank'] = prox['enemies_flank']
        out['enemy_flank_seen_s'] = int(now - _flank_enemy_t) if _flank_enemy_t else None
    elif allies is not None:
        out['allies_near'] = allies
        out['allies_nearby'] = allies
        out['allies_near_radius'] = allies
    try:
        from gui.mods.smart_guide.smart_coach.vehicle_identity import apply_identity
        apply_identity(out, vehicle=veh)
    except Exception:
        pass
    return out

def diff_triggers(new, old):
    if not old:
        return set(['battle_tick'])
    t = set()
    if new.get('low_hp') and not old.get('low_hp'):
        t.add('hp_low')
    if new.get('lit') and not old.get('lit'):
        t.add('spotted')
    if not new.get('lit') and old.get('lit'):
        t.add('unlit')
    if new.get('alone') and not old.get('alone'):
        t.add('alone')
    if new.get('stale') and not old.get('stale'):
        t.add('stale')
    if new.get('damage_pulse'):
        t.add('damage_taken')
    if old.get('reloading') and not new.get('reloading') and new.get('lit'):
        t.add('reload_done')
    if new.get('spotted_enemies', 0) > old.get('spotted_enemies', 0):
        t.add('enemies_seen')
    return t


def describe_active(snap):
    if not snap:
        return u'none'
    flags = (
        ('low_hp', snap.get('low_hp')),
        ('solo', snap.get('alone')),
        ('stale', snap.get('stale')),
        ('lit', snap.get('lit')),
        ('dmg', snap.get('damage_pulse')),
    )
    return u','.join(['%s=%s' % (k, 'true' if v else 'false') for k, v in flags])


def active_triggers(snap):
    t = set()
    if not snap:
        return t
    if snap.get('low_hp'):
        t.add('hp_low')
    if snap.get('alone'):
        t.add('alone')
    if snap.get('stale'):
        t.add('stale')
    if snap.get('lit'):
        t.add('lit_active')
    if snap.get('spotted_enemies', 0) > 0 and not snap.get('lit'):
        t.add('team_has_spot')
    elapsed = snap.get('battle_elapsed', 0)
    if elapsed > 60 and snap.get('damage_dealt', 0) < 120:
        t.add('pulse')
    return t


def reset():
    global _prev, _flank_enemy_t
    _prev = {}
    _flank_enemy_t = 0.0


def prev():
    return _prev


def set_prev(snap):
    global _prev
    _prev = dict(snap) if snap else {}
