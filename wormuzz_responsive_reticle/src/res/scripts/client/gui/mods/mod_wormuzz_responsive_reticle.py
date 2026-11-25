# -*- coding: utf-8 -*-
"""Быстрый отклик прицела (WG 2.4.1 и Lesta 1.46, py2.7) — wormuZZ.

Ваниль крутит VehicleGunRotator.__onTick раз в SERVER_TICK_LENGTH (0.1 с):
маркер и ствол догоняют мышь рывками/со сглаживанием 100 мс. Мод ускоряет
ТОЛЬКО клиентскую часть: тик ~1 мс (по факту — каждый кадр), время
сглаживания маркера и анимации ствола берётся ванилью из того же
__ROTATION_TICK_LENGTH. Позиция маркера — ванильная (с коллизиями: на
поверхности, куда реально смотрит пушка), не «висит в воздухе».

Размер круга (разброс) тоже считается каждый кадр: расчёт в клиенте идёт по
времени (BigWorld.time + exp), чаще звать можно. Скорость башни — средняя за
последние 0.1 с, как у ванили за её тик: покадровая Δyaw/Δt шумит и раздувала бы круг.

На ванильных 10 Гц остаётся то, что видит сервер:
  • отправка точки на сервер (__updateShotPointOnServer) — трафик как в ванили;
  • синхронизация башни с сервером (__syncWithServerTurretYaw);
  • полный ванильный апдейт маркера (+ запись в реплей); между ними —
    тот же расчёт позиции/размера без записи в реплей.
Блокировку прицела на выстреле (AIMING_MODE.SHOOTING) НЕ трогаем — как в ванили.
В реплее, серверном режиме прицела и без gun marker — ваниль.

В game.log раз за бой: «battle: fast reticle ON — marker N/s» (или OFF и причина).

0.3.1: «Мир танков» 1.46 — у Lesta маркер строит __getGunMarkerPosition (кортеж) и
updateClientGunMarker(pos, dir, (size, ideal), relax, coll); угол башни — __turretYaw.
0.3.0: размер круга каждый кадр (0.2.0 считал его 10 раз в секунду — круг
раскрывался/сводился ступеньками, как в ванили, отклик «не чувствовался»);
строка проверки в game.log.
0.2.0: переписан. 0.1.x рисовал маркер без коллизий по «последней дистанции»
(маркер висел перед целью) и снимал блокировку на выстреле.

Совместим с no_elevate / ballistic_reticle (те оборачивают shotPointSourceFunctor,
мы — private-методы VehicleGunRotator; точку берём ту же).
Своя реализация wormuZZ; Pruszko responsive при установке удаляется.
"""
from __future__ import print_function

import collections
import logging
from math import pi

import BigWorld
import constants

_VERSION = '0.3.3'
_log = logging.getLogger('wormuzz.responsive_reticle')

_TICK_FAST = 0.001
_INSUFFICIENT_FAST = 0.0005
_SLOW = constants.SERVER_TICK_LENGTH
_INSUFFICIENT_VANILLA = 0.02
_MARK = 'wormuzz_responsive'
_REPORT_AFTER = 15.0  # с прицела в бою до строки в game.log

_P = '_VehicleGunRotator__'
_orig = {}
_state = {'boost': False, 'in_tick': False, 'yaw_hist': collections.deque()}
_stats = {'rot': None, 't0': 0.0, 'ticks': 0, 'marker': 0, 'disp': 0, 'done': False, 'off': None, 'off_n': 0}
_initialized = False


def _info(msg):
    try:
        _log.info('[responsive_reticle] ' + msg)
    except Exception:
        pass


def _replay_playing():
    try:
        import BattleReplay
        r = BattleReplay.g_replayCtrl
        return bool(r is not None and r.isPlaying)
    except Exception:
        return False


def _off_reason(rotator):
    """None — ускоряем (клиентский прицел своего танка с gun marker), иначе причина."""
    if _replay_playing():
        return 'replay'
    if not getattr(rotator, _P + 'clientMode', True):
        return 'server reticle'
    # САУ — ванильный прицел (не ускоряем вообще).
    try:
        player = getattr(rotator, '_avatar', None) or BigWorld.player()
        descrs = []
        fn = getattr(player, 'getVehicleDescriptor', None)
        if callable(fn):
            try:
                descrs.append(fn())
            except Exception:
                pass
        descrs.append(getattr(player, 'vehicleTypeDescriptor', None))
        try:
            vid = getattr(player, 'playerVehicleID', None)
            if vid:
                descrs.append(getattr(BigWorld.entity(vid), 'typeDescriptor', None))
        except Exception:
            pass
        for descr in descrs:
            tags = getattr(getattr(descr, 'type', None), 'tags', None) or ()
            if 'SPG' in tags or 'spg' in tags:
                return 'spg vanilla'
        ih = getattr(player, 'inputHandler', None)
        mode = unicode(getattr(ih, 'ctrlModeName', '') or '').lower()
        if 'strategic' in mode or mode.endswith('spg'):
            return 'spg vanilla'
    except Exception:
        pass
    try:
        ctrl = rotator._avatar.inputHandler.ctrl
    except Exception:
        return 'no input handler'
    if getattr(ctrl, '_gunMarker', None) is None:
        return 'no gun marker in %s' % type(ctrl).__name__
    return None


def _set_tick(cls, boost):
    if boost:
        setattr(cls, _P + 'ROTATION_TICK_LENGTH', _TICK_FAST)
        setattr(cls, _P + 'INSUFFICIENT_TIME_DIFF', _INSUFFICIENT_FAST)
    else:
        setattr(cls, _P + 'ROTATION_TICK_LENGTH', _SLOW)
        setattr(cls, _P + 'INSUFFICIENT_TIME_DIFF', _INSUFFICIENT_VANILLA)


def _now():
    try:
        return BigWorld.time()
    except Exception:
        return 0.0


def _throttled(obj, attr):
    """True — с прошлого раза < SERVER_TICK_LENGTH (пропустить), иначе отметить время."""
    now = _now()
    last = getattr(obj, attr, 0.0)
    if last and (now - last) < _SLOW:
        return True
    setattr(obj, attr, now)
    return False


def _count_tick(rotator, reason):
    """Раз за бой (новый VehicleGunRotator) — факт в game.log: сколько раз в секунду обновлялся маркер."""
    s = _stats
    if s['rot'] != id(rotator):
        s.update(rot=id(rotator), t0=0.0, ticks=0, marker=0, disp=0, done=False, off=None, off_n=0)
        _state['yaw_hist'].clear()
    if s['done']:
        return
    if reason is not None:
        if reason != s['off'] and reason != 'replay' and s['off_n'] < 3:
            s['off'], s['off_n'] = reason, s['off_n'] + 1
            _info('battle: fast reticle OFF - %s' % reason)
        return
    now = _now()
    if not s['t0']:
        s['t0'] = now
        return
    s['ticks'] += 1
    dt = now - s['t0']
    if dt >= _REPORT_AFTER:
        _info('battle: fast reticle ON - marker %.0f/s, circle size %.0f/s, tick %.0f/s (vanilla 10/s)'
              % (s['marker'] / dt, s['disp'] / dt, s['ticks'] / dt))
        s['done'] = True


# --- обёртки VehicleGunRotator -------------------------------------------------

def _on_tick(self):
    reason = 'error'
    try:
        reason = _off_reason(self)
        _set_tick(type(self), reason is None)
        _count_tick(self, reason)
    except Exception:
        pass
    _state['boost'] = reason is None
    _state['in_tick'] = True
    try:
        return _orig['onTick'](self)
    finally:
        _state['in_tick'] = False


def _update_shot_point_on_server(self, shotPoint):
    if _state['boost'] and shotPoint is not None and _throttled(self, '_wz_rr_srv_t'):
        return None
    return _orig['srv'](self, shotPoint)


def _sync_with_server_turret_yaw(self, turretYaw):
    if _state['boost'] and _throttled(self, '_wz_rr_sync_t'):
        return turretYaw
    return _orig['sync'](self, turretYaw)


def _update_gun_marker(self, forceRelaxTime=None):
    if _state['boost']:
        _stats['marker'] += 1
    if not _state['boost'] or forceRelaxTime is not None or not _throttled(self, '_wz_rr_full_t'):
        # Ваниль: раз в 0.1 с (и по forceRelaxTime) — с записью в реплей;
        # relaxTime = __ROTATION_TICK_LENGTH (в boost это 1 мс).
        return _orig['marker'](self, forceRelaxTime)
    try:
        _fast_marker(self)
    except Exception:
        return _orig['marker'](self, forceRelaxTime)


def _dual_acc(vehicle):
    try:
        return bool(vehicle.typeDescriptor and vehicle.typeDescriptor.hasDualAccuracy)
    except Exception:
        return False


def _fast_marker(self):
    """Тот же расчёт, что ваниль (коллизии, размер), без записи в реплей.

    WG 2.4.1: __getGunMarkerInfo → GunMarkerInfo; Lesta 1.46: __getGunMarkerPosition → кортеж
    (pos, dir, size, idealSize, dualAccSize, dualAccIdealSize, collData) и другой вызов updateClientGunMarker."""
    avatar = self._avatar
    vehicle = avatar.getVehicleAttached()
    if vehicle is None:
        return
    shot_pos, shot_vec = self.getCurShotPosition()
    ih = avatar.inputHandler
    get_info = getattr(self, _P + 'getGunMarkerInfo', None)
    if get_info is None:
        pos, direction, size, ideal, da_size, da_ideal, coll = getattr(self, _P + 'getGunMarkerPosition')(
            shot_pos, shot_vec, getattr(self, _P + 'dispersionAngles'))
        ih.updateClientGunMarker(pos, direction, (size, ideal), _TICK_FAST, coll)
        if _dual_acc(vehicle):
            ih.updateDualAccGunMarker(pos, direction, (da_size, da_ideal), _TICK_FAST, coll)
    else:
        info = get_info(shot_pos, shot_vec, getattr(self, _P + 'dispersionAngles'), getattr(self, _P + 'gunIndex'))
        support = getattr(self, _P + 'getSupportMarkersInfo')()
        ih.updateClientGunMarker(info, support, _TICK_FAST)
        if _dual_acc(vehicle):
            ih.updateDualAccGunMarker(info, support, _TICK_FAST)
        pos, direction, size = info.position, info.direction, info.size
    if not getattr(self, _P + 'targetLastShotPoint', False):
        setattr(self, _P + 'lastShotPoint', pos)
    setattr(self, _P + 'markerInfo', (pos, direction, size))


# --- разброс: каждый кадр, скорость башни — средняя за 0.1 с ----------------------

def _dispersion(self, turretRotationSpeed, withShot=0, *args, **kw):
    if withShot or not (_state['boost'] and _state['in_tick']):
        return _orig['disp'](self, turretRotationSpeed, withShot, *args, **kw)
    try:
        rot = self.gunRotator
        yaw = getattr(rot, 'turretYaw', None)
        if yaw is None:  # Lesta: только приватное поле
            yaw = getattr(rot, _P + 'turretYaw')
        yaw = float(yaw)
    except Exception:
        return _orig['disp'](self, turretRotationSpeed, withShot, *args, **kw)
    now = _now()
    hist = _state['yaw_hist']
    hist.append((now, yaw))
    # самая свежая точка, которой уже >= 0.1 с — начало окна
    while len(hist) > 2 and now - hist[1][0] >= _SLOW:
        hist.popleft()
    t0, y0 = hist[0]
    dt = now - t0
    if dt >= 1e-3:
        d = abs(yaw - y0)
        if d > pi:
            d = 2.0 * pi - d
        turretRotationSpeed = d / dt
    _stats['disp'] += 1
    return _orig['disp'](self, turretRotationSpeed, withShot, *args, **kw)


# --- патч ---------------------------------------------------------------------

_TARGETS = (
    ('onTick', 'onTick', _on_tick),
    ('srv', 'updateShotPointOnServer', _update_shot_point_on_server),
    ('sync', 'syncWithServerTurretYaw', _sync_with_server_turret_yaw),
    ('marker', 'updateGunMarker', _update_gun_marker),
)


def _patch():
    from VehicleGunRotator import VehicleGunRotator
    from Avatar import PlayerAvatar
    for key, name, fn in _TARGETS:
        attr = _P + name
        cur = VehicleGunRotator.__dict__.get(attr)
        if cur is None:
            raise AttributeError('VehicleGunRotator.%s missing' % attr)
        if getattr(cur, _MARK, False):
            continue
        _orig[key] = cur
        setattr(fn, _MARK, True)
        setattr(VehicleGunRotator, attr, fn)
    cur = PlayerAvatar.__dict__.get('getOwnVehicleShotDispersionAngle')
    if cur is not None and not getattr(cur, _MARK, False):
        _orig['disp'] = cur
        setattr(_dispersion, _MARK, True)
        PlayerAvatar.getOwnVehicleShotDispersionAngle = _dispersion
    _info('patched v%s: tick %.3f s, circle size every frame, server/sync %.1f s' % (_VERSION, _TICK_FAST, _SLOW))


def _unpatch():
    try:
        from VehicleGunRotator import VehicleGunRotator
        for key, name, fn in _TARGETS:
            attr = _P + name
            if key in _orig and VehicleGunRotator.__dict__.get(attr) is fn:
                setattr(VehicleGunRotator, attr, _orig[key])
        _set_tick(VehicleGunRotator, False)
    except Exception:
        pass
    try:
        from Avatar import PlayerAvatar
        if 'disp' in _orig and PlayerAvatar.__dict__.get('getOwnVehicleShotDispersionAngle') is _dispersion:
            PlayerAvatar.getOwnVehicleShotDispersionAngle = _orig['disp']
    except Exception:
        pass
    _orig.clear()
    _state.update(boost=False, in_tick=False)
    _state['yaw_hist'].clear()
    _stats.update(rot=None, done=False)


def init():
    global _initialized
    if _initialized:
        return
    _initialized = True
    try:
        _patch()
    except Exception as ex:
        _unpatch()
        _info('patch failed, vanilla reticle: %s' % ex)


def fini():
    global _initialized
    _unpatch()
    _initialized = False
    _info('fini')
