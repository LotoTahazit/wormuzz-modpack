# -*- coding: utf-8 -*-
"""Быстрый отклик прицела (WG 2.4.1, py2.7) — wormuZZ.

Ваниль крутит VehicleGunRotator.__onTick раз в SERVER_TICK_LENGTH (0.1 с):
маркер и ствол догоняют мышь рывками/со сглаживанием 100 мс. Мод ускоряет
ТОЛЬКО клиентскую часть: тик ~1 мс (по факту — каждый кадр), время
сглаживания маркера и анимации ствола берётся ванилью из того же
__ROTATION_TICK_LENGTH. Позиция маркера — ванильная (с коллизиями: на
поверхности, куда реально смотрит пушка), не «висит в воздухе».

На ванильных 10 Гц остаётся всё, что видит сервер или что зависит от частоты:
  • отправка точки на сервер (__updateShotPointOnServer) — трафик как в ванили;
  • синхронизация башни с сервером (__syncWithServerTurretYaw);
  • расчёт разброса в тике прицела (по средней скорости башни за интервал);
    вызовы «после выстрела» (withShot) — без задержки, сбрасывают кэш;
  • полный ванильный апдейт маркера (+ запись в реплей); между ними —
    тот же расчёт позиции/размера без записи в реплей.
Блокировку прицела на выстреле (AIMING_MODE.SHOOTING) НЕ трогаем — как в ванили.
В реплее, серверном режиме прицела и без gun marker — ваниль.

0.2.0: переписан. 0.1.x рисовал маркер без коллизий по «последней дистанции»
(маркер висел перед целью) и снимал блокировку на выстреле.

Совместим с no_elevate / ballistic_reticle (те оборачивают shotPointSourceFunctor,
мы — private-методы VehicleGunRotator; точку берём ту же).
Своя реализация wormuZZ; Pruszko responsive при установке удаляется.
"""
from __future__ import print_function

import logging
from math import pi

import BigWorld
import constants

_VERSION = '0.2.0'
_log = logging.getLogger('wormuzz.responsive_reticle')

_TICK_FAST = 0.001
_INSUFFICIENT_FAST = 0.0005
_SLOW = constants.SERVER_TICK_LENGTH
_INSUFFICIENT_VANILLA = 0.02
_MARK = 'wormuzz_responsive'

_P = '_VehicleGunRotator__'
_orig = {}
_state = {'boost': False, 'in_tick': False, 'disp_t': 0.0, 'disp_yaw': 0.0, 'disp_angles': None}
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


def _want_boost(rotator):
    """Ускоряем только клиентский прицел своего танка с gun marker."""
    if _replay_playing():
        return False
    if not getattr(rotator, _P + 'clientMode', True):
        return False
    try:
        ctrl = rotator._avatar.inputHandler.ctrl
        return getattr(ctrl, '_gunMarker', None) is not None
    except Exception:
        return False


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


# --- обёртки VehicleGunRotator -------------------------------------------------

def _on_tick(self):
    boost = False
    try:
        boost = _want_boost(self)
        _set_tick(type(self), boost)
    except Exception:
        pass
    _state['boost'] = boost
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
    if not _state['boost'] or forceRelaxTime is not None or not _throttled(self, '_wz_rr_full_t'):
        # Ваниль: раз в 0.1 с (и по forceRelaxTime) — с записью в реплей;
        # relaxTime = __ROTATION_TICK_LENGTH (в boost это 1 мс).
        return _orig['marker'](self, forceRelaxTime)
    try:
        _fast_marker(self)
    except Exception:
        return _orig['marker'](self, forceRelaxTime)


def _fast_marker(self):
    """Тот же расчёт, что ваниль (__getGunMarkerInfo: коллизии, размер), без реплея."""
    avatar = self._avatar
    vehicle = avatar.getVehicleAttached()
    if vehicle is None:
        return
    shot_pos, shot_vec = self.getCurShotPosition()
    info = getattr(self, _P + 'getGunMarkerInfo')(
        shot_pos, shot_vec, getattr(self, _P + 'dispersionAngles'), getattr(self, _P + 'gunIndex'))
    support = getattr(self, _P + 'getSupportMarkersInfo')()
    ih = avatar.inputHandler
    ih.updateClientGunMarker(info, support, _TICK_FAST)
    try:
        if vehicle.typeDescriptor and vehicle.typeDescriptor.hasDualAccuracy:
            ih.updateDualAccGunMarker(info, support, _TICK_FAST)
    except Exception:
        pass
    if not getattr(self, _P + 'targetLastShotPoint', False):
        setattr(self, _P + 'lastShotPoint', info.position)
    setattr(self, _P + 'markerInfo', (info.position, info.direction, info.size))


# --- разброс: в тике прицела — раз в 0.1 с по средней скорости башни -----------

def _dispersion(self, turretRotationSpeed, withShot=0, *args, **kw):
    if withShot or not (_state['boost'] and _state['in_tick']):
        if withShot:
            _state['disp_angles'] = None  # выстрел: следующий тик пересчитает сразу
        return _orig['disp'](self, turretRotationSpeed, withShot, *args, **kw)
    now = _now()
    # Копия: setShotPosition (серверный маркер) правит __dispersionAngles[0] на месте.
    if _state['disp_angles'] is not None and (now - _state['disp_t']) < _SLOW:
        return list(_state['disp_angles'])
    yaw = _state['disp_yaw']
    try:
        yaw = float(self.gunRotator.turretYaw)
    except Exception:
        pass
    dt = (now - _state['disp_t']) if _state['disp_t'] else _SLOW
    if dt < 1e-3:
        dt = _SLOW
    d = abs(yaw - _state['disp_yaw'])
    if d > pi:
        d = 2.0 * pi - d
    angles = _orig['disp'](self, d / dt, withShot, *args, **kw)
    _state.update(disp_t=now, disp_yaw=yaw, disp_angles=list(angles))
    return angles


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
    _info('patched v%s: tick %.3f s, server/sync/dispersion %.1f s' % (_VERSION, _TICK_FAST, _SLOW))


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
    _state.update(boost=False, in_tick=False, disp_t=0.0, disp_angles=None)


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
