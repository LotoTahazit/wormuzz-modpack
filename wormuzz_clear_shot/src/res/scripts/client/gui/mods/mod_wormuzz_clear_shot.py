# -*- coding: utf-8 -*-
"""Подсветка на миникарте прострела (wormuZZ).

v1.3.7: per-enemy `los` log only when an enemy's clear status changes.
v1.3.6: LOS origin = real world muzzle of OWN tank.
  1.3.5 used typeDescriptor.activeGunShotPosition raw — that is a LOCAL
  turret-space offset (VehicleGunRotator.__getShotPosition applies the turret
  matrix), so rays started near map (0,0,0): «прострел» was random enemies.
  Now: gunRotator.getShotParams(enemy) / getCurShotPosition -> gun node ->
  turret joint via vehicle matrix; origin farther than _MUZZLE_MAX_M from own
  tank is rejected. Only own living tank (after death camera is attached to
  an ally — no marks). Vehicle.isAlive is a METHOD (was read as attribute).
v1.3.5: Turret/gun peek counts as clear shot again.
  1.3.4 hull/center-only was too strict: a tank that only peeks turret (and
  can be penned there) must mark clear. Expand aim points to hull + center +
  turret node (+ modest fallback) + gun node. KEEP rock FP guards from 1.3.4:
    - wg_collideSegment static block BEFORE the enemy
    - first dynamic hit entity == enemy AND hit near aim distance
    - air_miss rejects rays that clear over rocks into empty air (no volume)
  Do NOT restore blind high dy=1.7 tip points from 1.3.3.
v1.3.4: hull/center only + static/dynamic rock guards (missed turret peeks).
v1.3.3: require first hit == enemy (still FP over rocks via high points).
Drawing: ONLY minimap ATTENTION_MARKER + VehicleEntry.setAnimation.
Does NOT draw 3D tank silhouette (that is vanilla/XVM spotted outline).
"""
from __future__ import print_function

import logging

import BigWorld
import Math

_VERSION = '1.3.7'
_log = logging.getLogger('wormuzz.clear_shot')

PERIOD = 0.2
_LOG_EVERY = 3.0
_DEBUG_EVERY = 1.0  # per-enemy LOS debug throttle
_PULSE_EVERY = 0.7
_ANIM_DEFAULT = 'firstEnemy'
_ANIM_SPG = 'enemySPG'
_ANIM_ENTRY_CLIP = 'attack'
# Hit must land within this of aim-point distance to count as "on enemy"
_HIT_DIST_SLACK = 3.5
# Muzzle farther than this from own tank = bogus origin (local offset etc.)
_MUZZLE_MAX_M = 15.0

try:
    from ProjectileMover import collideDynamicAndStatic
    _LOF_OK = True
except ImportError:
    collideDynamicAndStatic = None
    _LOF_OK = False

_running = False
_marks = {}
_flash_ids = {}
# vid -> последний залогированный статус прострела (лог только при смене)
_los_state = {}
_plugin = None
_orig_start = None
_orig_stop = None
_patched = False
_last_log = 0.0
_last_debug = 0.0
_logged_flash_ok = False
_flash_symbol = None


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
    """Shootable mass: hull, ~1.0 m center, turret, gun.

    Turret/gun nodes cover peeks where only the upper silhouette is visible.
    Rock false-positives are handled in is_in_line_of_fire (static segment
    block + first dynamic hit must be the enemy + no air miss), not by
    stripping these points. Avoid blind high dy=1.7 tip offsets from 1.3.3.
    """
    points = []
    seen = set()

    def _add(v):
        if v is None:
            return
        key = (round(v.x, 2), round(v.y, 2), round(v.z, 2))
        if key in seen:
            return
        seen.add(key)
        points.append(v)

    hull = _node_world(enemy_vehicle, ('hull',))
    _add(hull)
    try:
        base = _vec3(Math.Matrix(enemy_vehicle.matrix).translation)
    except Exception:
        base = _vec3(enemy_vehicle.position)
    # Geometric center of a typical hull
    _add(Math.Vector3(base.x, base.y + 1.0, base.z))
    if hull is None:
        _add(Math.Vector3(base.x, base.y + 0.6, base.z))

    # Real turret node (preferred); modest cupola fallback if missing
    turret = _node_world(enemy_vehicle, ('turret', 'HP_turretJoint'))
    _add(turret)
    if turret is None:
        _add(Math.Vector3(base.x, base.y + 1.35, base.z))

    # Gun / mantlet (gun-only peeks)
    _add(_node_world(enemy_vehicle, ('gun', 'HP_gunJoint', 'HP_gun_fire')))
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


def _static_blocks(start, end, enemy_dist):
    """True if terrain/static segment hits clearly BEFORE the enemy."""
    try:
        space_id = BigWorld.player().spaceID
        hit = BigWorld.wg_collideSegment(space_id, start, end, 128)
    except Exception:
        return False, 'static_api_fail'
    if hit is None:
        return False, 'static_clear'
    try:
        closest = hit.closestPoint
        dist = float((_vec3(closest) - start).length)
    except Exception:
        try:
            dist = float((_vec3(hit) - start).length)
        except Exception:
            return False, 'static_parse_fail'
    if dist + 0.4 < enemy_dist:
        return True, 'static_block d=%.1f<%.1f' % (dist, enemy_dist)
    return False, 'static_near_enemy d=%.1f' % dist


def is_in_line_of_fire(player_vehicle, enemy_vehicle):
    """(clear:bool, reason:str). Clear if hull/center/turret/gun LOS + rock guards."""
    if not _LOF_OK:
        return False, 'no_lof_api'
    try:
        eb = _vehicle_base(enemy_vehicle)
        start = _shot_start(
            player_vehicle, Math.Vector3(eb.x, eb.y + 1.0, eb.z))
        if start is None:
            return False, 'no_muzzle'
        exclude = (player_vehicle.id,)
        enemy_id = enemy_vehicle.id
        last_reason = 'no_points'
        for end in _enemy_aim_points(enemy_vehicle):
            direction = end - start
            dist = float(direction.length)
            if dist < 0.5:
                last_reason = 'too_close'
                continue
            unit = _normalize(direction)
            if unit is None:
                last_reason = 'bad_dir'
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

            return True, 'hit_enemy d=%.1f aim=%.1f' % (
                hit_d if hit_d is not None else dist, dist)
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


def _anim_name_for(entry):
    try:
        if entry is not None and hasattr(entry, 'getClassTag'):
            if entry.getClassTag() == 'SPG':
                return _ANIM_SPG
    except Exception:
        pass
    return _ANIM_DEFAULT


def _mm_settings():
    from gui.Scaleform.daapi.view.battle.shared.minimap import settings
    return settings


def _drop_flash(plugin, vid):
    fid = _flash_ids.pop(vid, None)
    if not fid:
        return
    if plugin is None:
        return
    try:
        plugin._delEntry(fid)
    except Exception:
        pass


def _symbol_candidates():
    mm = _mm_settings()
    names = []
    att = getattr(mm.ENTRY_SYMBOL_NAME, 'ATTENTION_MARKER', None)
    if att:
        names.append(att)
    flash = getattr(mm.ENTRY_SYMBOL_NAME, 'MARK_POSITION', None)
    if flash:
        names.append(flash)
    anim = getattr(mm.ENTRY_SYMBOL_NAME, 'ANIMATION', None)
    if anim:
        names.append(anim)
    return names


def _ensure_flash(plugin, vid, matrix):
    global _logged_flash_ok, _flash_symbol
    fid = _flash_ids.get(vid)
    if fid:
        try:
            plugin._setMatrix(fid, matrix)
            plugin._setActive(fid, True)
            return fid
        except Exception:
            _flash_ids.pop(vid, None)
            fid = None
    try:
        mm = _mm_settings()
        transform = mm.TRANSFORM_FLAG.FULL
        container = mm.CONTAINER_NAME.PERSONAL
    except Exception as ex:
        _info('flash settings fail: %s' % ex)
        return None

    symbols = _symbol_candidates()
    if _flash_symbol and _flash_symbol in symbols:
        symbols = [_flash_symbol] + [s for s in symbols if s != _flash_symbol]

    last_ex = None
    for symbol in symbols:
        try:
            fid = plugin._addEntry(
                symbol,
                container,
                matrix=matrix,
                active=True,
                transformProps=transform)
        except Exception as ex:
            last_ex = ex
            fid = None
            continue
        if fid:
            _flash_ids[vid] = fid
            _flash_symbol = symbol
            if not _logged_flash_ok:
                _logged_flash_ok = True
                _info('flash entry ok symbol=%s id=%s' % (symbol, fid))
            return fid
    if last_ex is not None:
        _info('flash add fail vid=%s: %s' % (vid, last_ex))
    else:
        _info('flash add empty vid=%s' % vid)
    return None


def _pulse_vehicle_icon(plugin, entry, anim):
    if entry is None:
        return False
    try:
        eid = entry.getID()
    except Exception:
        return False
    if not eid:
        return False
    try:
        plugin._invoke(eid, 'setAnimation', '')
    except Exception:
        pass
    try:
        plugin._invoke(eid, 'setAnimation', anim)
        return True
    except Exception:
        return False


def _pulse_flash_clip(plugin, fid):
    if not fid or _flash_symbol is None:
        return
    try:
        mm = _mm_settings()
        if _flash_symbol != getattr(mm.ENTRY_SYMBOL_NAME, 'ANIMATION', None):
            return
    except Exception:
        return
    try:
        plugin._invoke(fid, 'setAnimation', '')
    except Exception:
        pass
    try:
        plugin._invoke(fid, 'setAnimation', _ANIM_ENTRY_CLIP)
    except Exception:
        pass


def _try_icon_alpha(plugin, entry, alpha):
    if entry is None:
        return
    try:
        eid = entry.getID()
    except Exception:
        return
    if not eid:
        return
    for method, args in (
        ('setAlpha', (alpha,)),
        ('as_setAlpha', (alpha,)),
    ):
        try:
            plugin._invoke(eid, method, *args)
            return
        except Exception:
            continue


def _pulse_entry(plugin, vid, entry, now, force=False):
    last = _marks.get(vid)
    if not force and last is not None and (now - last) < _PULSE_EVERY:
        try:
            matrix = entry.getMatrix() if entry is not None else None
            if matrix is not None:
                _ensure_flash(plugin, vid, matrix)
        except Exception:
            pass
        return True
    try:
        matrix = entry.getMatrix() if entry is not None else None
        if matrix is None:
            return False
        anim = _anim_name_for(entry)
        icon_ok = _pulse_vehicle_icon(plugin, entry, anim)
        _try_icon_alpha(plugin, entry, 1.0)
        fid = _ensure_flash(plugin, vid, matrix)
        if fid:
            _pulse_flash_clip(plugin, fid)
        if not fid and not icon_ok:
            return False
        _marks[vid] = now
        return True
    except Exception as ex:
        _info('pulse fail vid=%s: %s' % (vid, ex))
        _drop_flash(plugin, vid)
        return False


def _clear_marks():
    plugin = _plugin
    for vid in list(_flash_ids.keys()):
        _drop_flash(plugin, vid)
    _marks.clear()
    _flash_ids.clear()


def _sync_marks(wanted):
    plugin = _plugin
    if plugin is None:
        return 0
    entries = getattr(plugin, '_entries', None)
    if not entries:
        return 0

    now = 0.0
    try:
        now = BigWorld.time()
    except Exception:
        pass

    for vid in list(_marks.keys()) + list(_flash_ids.keys()):
        if vid not in wanted:
            _marks.pop(vid, None)
            _drop_flash(plugin, vid)

    n = 0
    for vid in wanted:
        if _live_entity(vid) is None:
            _marks.pop(vid, None)
            _drop_flash(plugin, vid)
            continue
        entry = entries.get(vid)
        if entry is None:
            _marks.pop(vid, None)
            _drop_flash(plugin, vid)
            continue
        try:
            if hasattr(entry, 'isActive') and not entry.isActive():
                _marks.pop(vid, None)
                _drop_flash(plugin, vid)
                continue
            if hasattr(entry, 'isAlive') and not entry.isAlive():
                _marks.pop(vid, None)
                _drop_flash(plugin, vid)
                continue
        except Exception:
            pass
        if _pulse_entry(plugin, vid, entry, now):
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
        painted = _sync_marks(found)
        now = BigWorld.time()
        if now - _last_log >= _LOG_EVERY:
            _last_log = now
            _info(
                'tick clear=%s marks=%s flash=%s sym=%s lof=%s mode=attention' % (
                    len(found), painted, len(_flash_ids),
                    _flash_symbol or '-', _LOF_OK))
    except Exception as ex:
        _info('tick err: %s' % ex)
    try:
        BigWorld.callback(PERIOD, _tick)
    except Exception:
        pass


def _on_battle(*_a, **_k):
    global _running, _last_log, _last_debug, _logged_flash_ok, _flash_symbol
    _clear_marks()
    _los_state.clear()
    _patch()
    _running = True
    _last_log = 0.0
    _last_debug = 0.0
    _logged_flash_ok = False
    _flash_symbol = None
    BigWorld.callback(0.3, _tick)
    _info('v%s armed attention+icon (hull/turret/gun LOS + static check)' % _VERSION)


def _on_leave(*_a, **_k):
    global _running
    _running = False
    _clear_marks()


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
