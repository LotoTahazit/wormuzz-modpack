# -*- coding: utf-8 -*-
"""Подсветка на миникарте прострела (wormuZZ).

v1.5.6: Lesta collideSegment — физическая сетка, не heightmap WG. Зазор 1 м гасил
  обычный выстрел (в бою 0.2–0.9 м воздуха). На Lesta зазор 0.15 м и 0.25 м «кожи» сетки.
  WG (wg_collideSegment) без изменений.
v1.5.5: независимый QA: 1.5.4 не был в WG-бою; шаг 0.05 на 500 м ≈25 м — узкий гребень
  между пробами и хвост луча (последние ~10%) без зазора. Теперь: пробы каждые ~4 м до t=0.97;
  у цели зазор мягче (center/hull ~1 м над землёй); bury_fail/no_seg = блок части (fail-closed).
v1.5.4: crest_clip (зазор ≥ _CREST_CLEAR_M над heightmap) + сегмент рельефа (128,8).
v1.5.3: hill_bury + разнос точек по высоте ≥ _PART_SPAN_M.
Drawing: VehicleEntry.highlight() + spotted flash; no ATTENTION. No 3D silhouette.
"""
from __future__ import print_function

import logging

import BigWorld
import Math

_VERSION = '1.5.6'
_log = logging.getLogger('wormuzz.clear_shot')

PERIOD = 0.2
_LOG_EVERY = 3.0
_DEBUG_EVERY = 1.0  # per-enemy LOS debug throttle
# Hit must land within this of aim-point distance to count as "on enemy"
_HIT_DIST_SLACK = 3.5
# Вспышка иконки врага «враг обнаружен», с (как в 1.3.7); пинги союзников — другие анимации
_PULSE_EVERY = 0.7
_ANIM_DEFAULT = 'firstEnemy'
_ANIM_SPG = 'enemySPG'
# Muzzle farther than this from own tank = bogus origin (local offset etc.)
_MUZZLE_MAX_M = 15.0
# Вспыхнуть, только если прострел есть столько проверок подряд (PERIOD каждая): мгновенный «просвет»
# через гребень или дыру в коллизии горы не зажигает
_CONFIRM_SCANS = 2
# Сколько точек танка (корпус / центр / башня) должны быть в линии огня: одна — это щель в скале
_MIN_CLEAR_PARTS = 2
# Корпус и center почти одна линия — щель в скале даёт обе. Нужен разнос по Y (башня vs корпус).
_PART_SPAN_M = 0.85
# Как AimingSystems / no_elevate: только heightmap (не дома).
_TERRAIN_FLAGS = (128, 8)
# Шаг проб по лучу, м (не доля): гребень 4 м не должен прятаться между пробами.
_RELIEF_STEP_M = 4.0
_RELIEF_T_MIN = 0.03
_RELIEF_T_MAX = 0.97
# Минимальный зазор воздух↔рельеф; у цели (t→1) мягче — иначе center/hull всегда crest_clip.
# WG: heightmap (wg_collideSegment). Lesta: сетка collideSegment выше, 1 м режет выстрел.
_CREST_CLEAR_M = 1.0
_CREST_CLEAR_NEAR_M = 0.35
_CREST_CLEAR_LESTA_M = 0.15
_CREST_CLEAR_LESTA_NEAR_M = 0.05
_RELIEF_SKIN_LESTA_M = 0.25
_CREST_NEAR_T = 0.85

try:
    from ProjectileMover import collideDynamicAndStatic
    _LOF_OK = True
except ImportError:
    collideDynamicAndStatic = None
    _LOF_OK = False

_running = False
# vid -> [id иконки на миникарте, когда вспыхнула] (иконка пересоздаётся — зажигаем заново)
_lit = {}
# vid -> последний залогированный статус прострела (лог только при смене)
_los_state = {}
# vid -> сколько проверок подряд прострел есть (для _CONFIRM_SCANS)
_clear_streak = {}
_plugin = None
_orig_start = None
_orig_stop = None
_patched = False
_last_log = 0.0
_last_debug = 0.0


def _info(msg):
    try:
        _log.info('[clear_shot] ' + msg)
    except Exception:
        pass


def _vec3(v):
    return Math.Vector3(float(v.x), float(v.y), float(v.z))


def _normalize(vec):
    """Return unit Vector3; safe across Math.Vector3.normalise variants."""
    try:
        length = float(vec.length)
    except Exception:
        return None
    if length < 1e-4:
        return None
    try:
        out = Math.Vector3(vec)
        res = out.normalise()
        if res is not None and hasattr(res, 'x'):
            return _vec3(res)
        if hasattr(out, 'length') and abs(float(out.length) - 1.0) < 0.05:
            return _vec3(out)
    except Exception:
        pass
    try:
        return Math.Vector3(vec.x / length, vec.y / length, vec.z / length)
    except Exception:
        return None


def _alive(vehicle):
    """Vehicle.isAlive is a method in WG 2.x; tolerate a plain attribute."""
    try:
        alive = vehicle.isAlive
        return bool(alive() if callable(alive) else alive)
    except Exception:
        return False


def _vehicle_model(vehicle):
    try:
        model = vehicle.appearance.compoundModel
        if model:
            return model
    except Exception:
        pass
    try:
        return getattr(vehicle, 'model', None)
    except Exception:
        return None


def _node_world(vehicle, names):
    model = _vehicle_model(vehicle)
    if not model:
        return None
    for name in names:
        try:
            node = model.node(name)
        except Exception:
            node = None
        if node is None:
            continue
        try:
            return _vec3(Math.Matrix(node).translation)
        except Exception:
            pass
        try:
            pos = getattr(node, 'position', None)
            if pos is not None:
                return _vec3(pos)
        except Exception:
            pass
    return None


def _vehicle_base(vehicle):
    try:
        return _vec3(Math.Matrix(vehicle.matrix).translation)
    except Exception:
        return _vec3(vehicle.position)


def _shot_start(player_vehicle, aim_point=None):
    """World muzzle of own tank (None if no sane origin).

    typeDescriptor.activeGunShotPosition is a LOCAL turret-space offset —
    never use it as a world point (1.3.5 bug: LOS from near map origin).
    """
    base = _vehicle_base(player_vehicle)
    candidates = []
    try:
        player = BigWorld.player()
        rotator = getattr(player, 'gunRotator', None) if player else None
    except Exception:
        rotator = None
    if rotator is not None:
        # Muzzle as if the gun were laid on this enemy (turret turns anyway)
        if aim_point is not None:
            try:
                candidates.append(rotator.getShotParams(aim_point, True)[0])
            except Exception:
                pass
        try:
            candidates.append(rotator.getCurShotPosition()[0])
        except Exception:
            pass
    candidates.append(_node_world(
        player_vehicle, ('HP_gunFire', 'HP_gun_fire', 'gun', 'HP_gunJoint')))
    try:
        td = player_vehicle.typeDescriptor
        joint = td.chassis.hullPosition + td.hull.turretPositions[0]
        candidates.append(Math.Matrix(player_vehicle.matrix).applyPoint(joint))
    except Exception:
        pass
    for p in candidates:
        if p is None or not hasattr(p, 'x'):
            continue
        p = _vec3(p)
        if (p - base).length <= _MUZZLE_MAX_M:
            return p
    return None


def _enemy_aim_points(enemy_vehicle):
    """Shootable mass: [(part, point)] — hull, ~1.0 m center, turret.

    Turret node covers peeks where only the upper silhouette is visible. The gun is NOT a target
    since 1.5.1: a barrel sticking over a ridge flashed «прострел» for an enemy behind the hill,
    and hits on the barrel do no damage. Rock false-positives: static segment block + first
    dynamic hit must be the enemy + no air miss. Avoid blind high dy=1.7 tip points from 1.3.3.
    """
    points = []
    seen = set()

    def _add(part, v):
        if v is None:
            return
        key = (round(v.x, 2), round(v.y, 2), round(v.z, 2))
        if key in seen:
            return
        seen.add(key)
        points.append((part, v))

    hull = _node_world(enemy_vehicle, ('hull',))
    _add('hull', hull)
    try:
        base = _vec3(Math.Matrix(enemy_vehicle.matrix).translation)
    except Exception:
        base = _vec3(enemy_vehicle.position)
    # Geometric center of a typical hull
    _add('center', Math.Vector3(base.x, base.y + 1.0, base.z))
    if hull is None:
        _add('hull_low', Math.Vector3(base.x, base.y + 0.6, base.z))

    # Real turret node (preferred); modest cupola fallback if missing
    turret = _node_world(enemy_vehicle, ('turret', 'HP_turretJoint'))
    _add('turret', turret)
    if turret is None:
        _add('turret_est', Math.Vector3(base.x, base.y + 1.35, base.z))
    return points


def _first_hit_entity_id(collision):
    if collision is None:
        return None
    try:
        info = collision[1]
    except Exception:
        return None
    if info is None:
        return None
    ent = getattr(info, 'entity', None)
    if ent is None:
        return None
    return getattr(ent, 'id', None)


def _hit_distance(collision, start):
    if collision is None:
        return None
    try:
        pt = collision[0]
        return float((_vec3(pt) - start).length)
    except Exception:
        return None


def _collide_segment():
    """WG: wg_collideSegment; «Мир танков»: collideSegment (та же сигнатура и флаги)."""
    return getattr(BigWorld, 'wg_collideSegment', None) or getattr(BigWorld, 'collideSegment', None)


def _seg_hit_dist(hit, start):
    try:
        return float((_vec3(hit.closestPoint) - start).length)
    except Exception:
        try:
            return float((_vec3(hit) - start).length)
        except Exception:
            return None


def _static_blocks(start, end, enemy_dist):
    """True if model/terrain segment hits clearly BEFORE the enemy."""
    try:
        space_id = BigWorld.player().spaceID
        fn = _collide_segment()
        if fn is None:
            return True, 'static_api_fail'
        # Сначала heightmap (рельеф без домов), потом общий сегмент (модели).
        for flags, tag in ((_TERRAIN_FLAGS, 'terrain'), (128, 'static')):
            try:
                hit = fn(space_id, start, end, *flags) if isinstance(flags, tuple) else fn(
                    space_id, start, end, flags)
            except Exception:
                continue
            if hit is None:
                continue
            dist = _seg_hit_dist(hit, start)
            if dist is None:
                continue
            if dist + 0.4 < enemy_dist:
                return True, '%s_block d=%.1f<%.1f' % (tag, dist, enemy_dist)
        return False, 'static_clear'
    except Exception:
        return True, 'static_api_fail'


def _relief_sample_ts(dist):
    """Fractions along the ray every ~_RELIEF_STEP_M, covering almost to the target."""
    if dist < 1.0:
        return (_RELIEF_T_MIN, 0.5, _RELIEF_T_MAX)
    step_t = _RELIEF_STEP_M / dist
    # Короткие дистанции: не чаще ~12 точек; длинные — не реже шага в метрах.
    if step_t > 0.12:
        step_t = 0.12
    out = []
    t = _RELIEF_T_MIN
    while t <= _RELIEF_T_MAX + 1e-6:
        out.append(t)
        t += step_t
    if out[-1] < _RELIEF_T_MAX - 1e-3:
        out.append(_RELIEF_T_MAX)
    return out


def _relief_profile():
    """(full_m, near_m, skin_m). WG heightmap stays 1 m. Lesta mesh gets a skin offset."""
    if getattr(BigWorld, 'wg_collideSegment', None) is not None:
        return _CREST_CLEAR_M, _CREST_CLEAR_NEAR_M, 0.0
    return _CREST_CLEAR_LESTA_M, _CREST_CLEAR_LESTA_NEAR_M, _RELIEF_SKIN_LESTA_M


def _crest_need(t, full=None, near=None):
    """Full clearance mid-ray; softer near the aim point (hull/center ~1 m AGL)."""
    if full is None:
        full = _CREST_CLEAR_M
    if near is None:
        near = _CREST_CLEAR_NEAR_M
    if t < _CREST_NEAR_T:
        return full
    # t=0.85 → full; t=0.97 → near floor
    u = (_RELIEF_T_MAX - t) / (_RELIEF_T_MAX - _CREST_NEAR_T)
    if u < 0.0:
        u = 0.0
    if u > 1.0:
        u = 1.0
    return near + (full - near) * u


def _ray_clips_relief(start, end):
    """True if the ground leaves too little air under the shot line (hill/ridge)."""
    try:
        fn = _collide_segment()
        if fn is None:
            return True, 'no_seg'
        full, near, skin = _relief_profile()
        space_id = BigWorld.player().spaceID
        dx = end.x - start.x
        dy = end.y - start.y
        dz = end.z - start.z
        dist = (dx * dx + dy * dy + dz * dz) ** 0.5
        for t in _relief_sample_ts(dist):
            px = start.x + dx * t
            py = start.y + dy * t
            pz = start.z + dz * t
            hit = fn(
                space_id,
                Math.Vector3(px, py + 80.0, pz),
                Math.Vector3(px, py - 80.0, pz),
                *_TERRAIN_FLAGS)
            if hit is None:
                continue
            try:
                gy = float(hit.closestPoint.y)
            except Exception:
                continue
            # skin: Lesta mesh sits above the WG heightmap; 0 on WG.
            air = (py - gy) + skin
            need = _crest_need(t, full, near)
            if air < need:
                tag = 'hill_bury' if air < 0.0 else 'crest_clip'
                return True, '%s t=%.2f g=%.1f ray=%.1f need=%.2f' % (
                    tag, t, gy, py, need)
        return False, 'relief_clear'
    except Exception:
        return True, 'bury_fail'


def _enough_clear_parts(clear):
    """Need ≥2 parts with vertical span (hull+center in a rock gap share almost the same Y)."""
    if len(clear) < _MIN_CLEAR_PARTS:
        return False
    ys = [c[3] for c in clear]
    return (max(ys) - min(ys)) >= _PART_SPAN_M


def is_in_line_of_fire(player_vehicle, enemy_vehicle):
    """(clear:bool, reason:str). Clear if hull/center/turret LOS + rock/hill guards."""
    if not _LOF_OK:
        return False, 'no_lof_api'
    try:
        eb = _vehicle_base(enemy_vehicle)
        aim0 = Math.Vector3(eb.x, eb.y + 1.0, eb.z)
        start = _shot_start(player_vehicle, aim0)
        if start is None:
            return False, 'no_muzzle'
        exclude = (player_vehicle.id,)
        enemy_id = enemy_vehicle.id
        last_reason = 'no_points'
        clear = []
        for part, end in _enemy_aim_points(enemy_vehicle):
            direction = end - start
            dist = float(direction.length)
            if dist < 0.5:
                last_reason = 'too_close'
                continue
            unit = _normalize(direction)
            if unit is None:
                last_reason = 'bad_dir'
                continue

            clipped, creason = _ray_clips_relief(start, end)
            if clipped:
                last_reason = creason
                continue

            blocked, sreason = _static_blocks(start, end, dist)
            if blocked:
                last_reason = sreason
                continue

            # Slight past aim so we intersect enemy collision volume
            far = start + unit * (dist + 1.5)
            collision = collideDynamicAndStatic(start, far, exclude)
            hit_id = _first_hit_entity_id(collision)
            hit_d = _hit_distance(collision, start)

            if hit_id is None:
                if collision is None:
                    last_reason = 'air_miss (no entity volume)'
                else:
                    last_reason = 'blocked_static/dyn hit_d=%s' % (
                        ('%.1f' % hit_d) if hit_d is not None else '?')
                continue

            if hit_id != enemy_id:
                last_reason = 'first_hit_other id=%s d=%s' % (
                    hit_id, ('%.1f' % hit_d) if hit_d is not None else '?')
                continue

            if hit_d is not None and abs(hit_d - dist) > _HIT_DIST_SLACK:
                last_reason = 'hit_far_from_aim hit=%.1f aim=%.1f' % (
                    hit_d, dist)
                continue

            clear.append((
                part, hit_d if hit_d is not None else dist, dist, float(end.y)))
            if _enough_clear_parts(clear):
                return True, 'hit_enemy@%s d=%.1f aim=%.1f' % (
                    '+'.join(c[0] for c in clear), clear[0][1], clear[0][2])
        if clear:
            return False, 'flat_parts@%s (gap?) %s' % (
                '+'.join(c[0] for c in clear), last_reason)
        return False, last_reason
    except Exception as ex:
        return False, 'err:%s' % ex


def _gun_max_dist(veh):
    try:
        return float(veh.typeDescriptor.gun.maxDistance)
    except Exception:
        return 720.0


def _is_spg(veh):
    try:
        tags = getattr(veh.typeDescriptor.type, 'tags', ()) or ()
        return 'SPG' in tags
    except Exception:
        return False


def _spg_can_hit(player, enemy):
    try:
        from AvatarInputHandler.spg_marker_helpers.spg_marker_helpers import (
            getSPGShotResult, SPGShotResultEnum)
        rotator = getattr(player, 'gunRotator', None)
        if rotator is None:
            return False, 'no_rotator'
        target = enemy.position
        try:
            if hasattr(enemy, 'model') and enemy.model:
                target = enemy.model.node('hull').position
        except Exception:
            pass
        shotPos, shotVel, shotGrav = rotator.getShotParams(target)
        result = getSPGShotResult(
            target, 0, shotPos, shotVel, shotGrav, player, enemy)
        ok = result == SPGShotResultEnum.HIT
        return ok, ('spg_HIT' if ok else 'spg_%s' % result)
    except Exception as ex:
        return False, 'spg_err:%s' % ex


def _can_clear_shot(player, my, enemy, spg):
    if spg:
        return _spg_can_hit(player, enemy)
    return is_in_line_of_fire(my, enemy)


def _live_entity(vid):
    try:
        ent = BigWorld.entity(vid)
    except Exception:
        return None
    if ent is None or not _alive(ent):
        return None
    return ent


def _entry_in_aoi(plugin, vid):
    if plugin is None:
        return True
    try:
        entry = plugin._entries.get(vid)
        if entry is None:
            return False
        if hasattr(entry, 'isInAoI'):
            return bool(entry.isInAoI())
        if hasattr(entry, 'isActive'):
            return bool(entry.isActive())
    except Exception:
        return False
    return True


def _enemy_name(enemy):
    try:
        pi = enemy.publicInfo
        if pi and pi.has_key('name'):
            return str(pi['name'])
    except Exception:
        pass
    return '?'


def _iter_enemies(player, my_veh):
    vehicles = getattr(player, 'vehicles', None) or ()
    if not vehicles:
        try:
            from Vehicle import Vehicle
            vehicles = [
                e for e in BigWorld.entities.values()
                if isinstance(e, Vehicle)]
        except Exception:
            vehicles = ()
    out = []
    for vehicle in vehicles:
        try:
            if not _alive(vehicle):
                continue
            pi = vehicle.publicInfo
            if not pi or not pi.has_key('team'):
                continue
            if pi['team'] == player.team:
                continue
            if vehicle.id == my_veh.id:
                continue
            out.append(vehicle)
        except Exception:
            continue
    return out


def _scan():
    global _last_debug
    found = set()
    debug_lines = []
    try:
        from Avatar import PlayerAvatar
        player = BigWorld.player()
        if not isinstance(player, PlayerAvatar):
            return found
        my = player.getVehicleAttached()
        if my is None or not getattr(my, 'isStarted', False):
            return found
        # Only own living tank: after death the camera observes an ally and
        # his LOS is not «мой прострел».
        if my.id != getattr(player, 'playerVehicleID', my.id):
            return found
        if not getattr(player, 'isVehicleAlive', True) or not _alive(my):
            return found
        max_d = _gun_max_dist(my)
        spg = _is_spg(my)
        my_pos = Math.Matrix(my.matrix).translation
        plugin = _plugin
        now = 0.0
        try:
            now = BigWorld.time()
        except Exception:
            pass
        do_debug = (now - _last_debug) >= _DEBUG_EVERY
        if do_debug:
            _last_debug = now

        def _dbg(vid, ok, line):
            # Только смена статуса врага: раньше ~10k строк с никами за вечер.
            if do_debug and _los_state.get(vid) != ok:
                _los_state[vid] = ok
                debug_lines.append(line)

        for enemy in _iter_enemies(player, my):
            try:
                vid = enemy.id
                name = _enemy_name(enemy)
                if _live_entity(vid) is None:
                    _dbg(vid, False, '%s#%s clear=no why=dead' % (name, vid))
                    continue
                if not _entry_in_aoi(plugin, vid):
                    _dbg(vid, False, '%s#%s clear=no why=not_aoi' % (name, vid))
                    continue
                epos = Math.Matrix(enemy.matrix).translation
                dist = (epos - my_pos).length
                if dist > max_d or dist < 0.5:
                    _dbg(vid, False, '%s#%s clear=no why=range d=%.0f' % (name, vid, dist))
                    continue
                ok, reason = _can_clear_shot(player, my, enemy, spg)
                _dbg(vid, ok, '%s#%s clear=%s why=%s d=%.0f' % (
                    name, vid, 'yes' if ok else 'no', reason, dist))
                if ok:
                    found.add(vid)
            except Exception as ex:
                if do_debug:
                    debug_lines.append('scan_one_err:%s' % ex)
                continue
        if do_debug and debug_lines:
            for line in debug_lines:
                _info('los ' + line)
    except Exception as ex:
        _info('scan err: %s' % ex)
    return found


def _entry_id(entry):
    try:
        return entry.getID() if entry is not None else None
    except Exception:
        return None


def _set_light(plugin, eid, on):
    """Подсветка иконки (как наведение на игрока в ушах): не пинг и не значок."""
    if plugin is None or not eid:
        return False
    try:
        plugin._invoke(eid, 'highlight' if on else 'unhighlight')
        return True
    except Exception as ex:
        _info('light %s fail id=%s: %s' % ('on' if on else 'off', eid, ex))
        return False


def _anim_for(entry):
    try:
        if entry.getClassTag() == 'SPG':
            return _ANIM_SPG
    except Exception:
        pass
    return _ANIM_DEFAULT


def _set_anim(plugin, eid, anim):
    try:
        plugin._invoke(eid, 'setAnimation', anim)
    except Exception:
        pass


def _unlight(plugin, vid):
    st = _lit.pop(vid, None)
    if st:
        _set_light(plugin, st[0], False)
        _set_anim(plugin, st[0], '')


def _light(plugin, vid, entry, now):
    """Зажечь иконку и раз в _PULSE_EVERY вспыхнуть «враг обнаружен»."""
    eid = _entry_id(entry)
    if not eid:
        return False
    st = _lit.get(vid)
    if st is None or st[0] != eid:
        if not _set_light(plugin, eid, True):
            return False
        st = _lit[vid] = [eid, None]
    if st[1] is None or now - st[1] >= _PULSE_EVERY:
        _set_anim(plugin, eid, '')
        _set_anim(plugin, eid, _anim_for(entry))
        st[1] = now
    return True


def _confirmed(found):
    """Кого подсвечивать: уже горящих — пока прострел есть; новых — после _CONFIRM_SCANS проверок подряд."""
    for vid in list(_clear_streak.keys()):
        if vid not in found:
            del _clear_streak[vid]
    for vid in found:
        _clear_streak[vid] = _clear_streak.get(vid, 0) + 1
    return set(v for v in found if v in _lit or _clear_streak[v] >= _CONFIRM_SCANS)


def _clear_marks():
    plugin = _plugin
    for vid in list(_lit.keys()):
        _unlight(plugin, vid)
    _lit.clear()


def _sync_marks(wanted):
    plugin = _plugin
    if plugin is None:
        return 0
    entries = getattr(plugin, '_entries', None)
    if not entries:
        return 0
    try:
        now = BigWorld.time()
    except Exception:
        now = 0.0

    for vid in list(_lit.keys()):
        if vid not in wanted:
            _unlight(plugin, vid)

    n = 0
    for vid in wanted:
        entry = entries.get(vid)
        if _live_entity(vid) is None or entry is None:
            _unlight(plugin, vid)
            continue
        try:
            if hasattr(entry, 'isActive') and not entry.isActive():
                _unlight(plugin, vid)
                continue
            if hasattr(entry, 'isAlive') and not entry.isAlive():
                _unlight(plugin, vid)
                continue
        except Exception:
            pass
        if _light(plugin, vid, entry, now):
            n += 1
    return n


def _wrapped_start(self, *a, **k):
    global _plugin
    _plugin = self
    return _orig_start(self, *a, **k)


def _wrapped_stop(self, *a, **k):
    global _plugin
    _clear_marks()
    _plugin = None
    return _orig_stop(self, *a, **k)


def _patch():
    global _orig_start, _orig_stop, _patched
    if _patched:
        return True
    try:
        from gui.Scaleform.daapi.view.battle.shared.minimap.plugins import (
            ArenaVehiclesPlugin)
        _orig_start = ArenaVehiclesPlugin.start
        _orig_stop = ArenaVehiclesPlugin.stop
        ArenaVehiclesPlugin.start = _wrapped_start
        ArenaVehiclesPlugin.stop = _wrapped_stop
        _patched = True
        _info('patched ok')
        return True
    except Exception as ex:
        _info('patch fail: %s' % ex)
        return False


def _unpatch():
    global _patched, _plugin
    if not _patched:
        return
    try:
        from gui.Scaleform.daapi.view.battle.shared.minimap.plugins import (
            ArenaVehiclesPlugin)
        if _orig_start:
            ArenaVehiclesPlugin.start = _orig_start
        if _orig_stop:
            ArenaVehiclesPlugin.stop = _orig_stop
    except Exception:
        pass
    _plugin = None
    _patched = False


def _tick():
    global _last_log
    if not _running:
        return
    try:
        found = _scan()
        painted = _sync_marks(_confirmed(found))
        now = BigWorld.time()
        if now - _last_log >= _LOG_EVERY:
            _last_log = now
            _info('tick clear=%s lit=%s lof=%s mode=highlight' % (len(found), painted, _LOF_OK))
    except Exception as ex:
        _info('tick err: %s' % ex)
    try:
        BigWorld.callback(PERIOD, _tick)
    except Exception:
        pass


def _on_battle(*_a, **_k):
    global _running, _last_log, _last_debug
    _clear_marks()
    _los_state.clear()
    _clear_streak.clear()
    _patch()
    _running = True
    _last_log = 0.0
    _last_debug = 0.0
    BigWorld.callback(0.3, _tick)
    _info('v%s armed icon highlight + spotted pulse %.1fs (hull/turret/gun LOS + static check)' % (
        _VERSION, _PULSE_EVERY))


def _on_leave(*_a, **_k):
    global _running
    _running = False
    _clear_marks()
    _clear_streak.clear()


def _subscribe():
    try:
        from PlayerEvents import g_playerEvents
        g_playerEvents.onAvatarReady += _on_battle
        g_playerEvents.onAvatarBecomeNonPlayer += _on_leave
        _info('subscribed')
        return True
    except Exception as ex:
        _info('subscribe fail: %s' % ex)
        return False


def init():
    _info('init v%s' % _VERSION)
    _patch()
    if not _subscribe():
        BigWorld.callback(1.0, _subscribe)
        BigWorld.callback(3.0, _subscribe)


def fini():
    _on_leave()
    _unpatch()
    _info('fini')
