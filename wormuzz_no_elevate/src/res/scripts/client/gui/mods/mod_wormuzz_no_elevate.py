# -*- coding: utf-8 -*-
"""Не задирать пушку на близкие дома/стены (WG / Lesta, py2.7) — wormuZZ.

Ваниль: луч прицела бьёт в стену в 10–40 м → пушка поднимается «в дом».
Мод: короткий удар в статику с подъёмом выше дула заменяем точкой
вдоль ГОРИЗОНТАЛИ камеры на рабочей дистанции, Y = высота дула.

Важно: нельзя уводить точку вдоль direction.y камеры — смотришь в стену
вверх → «фикс» улетает в небо → дуло задирается бесконечно.

Вражескую технику вблизи не трогаем. Не фиксация E / не баллистика.
Всегда внешний слой над баллистикой: при чужом wrapper — перепатч поверх.
"""
from __future__ import print_function

import logging
import BigWorld

_VERSION = '0.1.2'
_log = logging.getLogger('wormuzz.no_elevate')

# Ближе этого — кандидат на «стена/дом», не цель на дистанции.
NEAR_M = 80.0
# Минимальный подъём точки наводки над дулом, м (задирание).
ELEVATE_Y = 0.25
# Если ещё не было дальней точки — куда смотреть по горизонту.
DEFAULT_AIM_M = 180.0
PERIOD = 0.5
_LOG_SUPPRESS_EVERY = 2.0

_initialized = False
_running = False
_patched_cls = None
_orig_ssp = None
_last_far = 0.0
_last_suppress_log = 0.0


def _info(msg):
    try:
        _log.info('[no_elevate] ' + msg)
    except Exception:
        pass


def _is_vec3(v):
    return v is not None and hasattr(v, 'x') and hasattr(v, 'y') and hasattr(v, 'z')


def _dist(a, b):
    dx = a.x - b.x
    dy = a.y - b.y
    dz = a.z - b.z
    return (dx * dx + dy * dy + dz * dz) ** 0.5


def _shot_pos_index(args):
    if not args:
        return None
    if _is_vec3(args[0]):
        return 0
    if len(args) > 1 and _is_vec3(args[1]):
        return 1
    return None


def _gun_ref(rotator, player=None):
    if rotator is not None:
        for name in ('_VehicleGunRotator__startPoint', 'startPoint', '_startPoint'):
            p = getattr(rotator, name, None)
            if _is_vec3(p):
                return p
    if player is None:
        try:
            player = BigWorld.player()
        except Exception:
            player = None
    if player is not None:
        try:
            m = player.getOwnVehicleMatrix()
            if m is not None:
                return m.translation
        except Exception:
            pass
    try:
        return BigWorld.camera().position
    except Exception:
        return None


def _enemy_target_near(player, near_m):
    t = getattr(player, 'target', None)
    if t is None:
        return False
    try:
        from Vehicle import Vehicle
        if not isinstance(t, Vehicle):
            return False
        alive = getattr(t, 'isAlive', None)
        if callable(alive) and not alive():
            return False
        my = None
        try:
            my = player.team
        except Exception:
            try:
                my = player.publicInfo.team
            except Exception:
                my = None
        pub = getattr(t, 'publicInfo', None)
        if my is not None and pub is not None and pub.team == my:
            return False
        ref = _gun_ref(getattr(player, 'gunRotator', None), player)
        if ref is None:
            return False
        return _dist(ref, t.position) <= near_m + 15.0
    except Exception:
        return False


def _cam_dir():
    try:
        cam = BigWorld.camera()
        d = getattr(cam, 'direction', None)
        if _is_vec3(d):
            n = (d.x * d.x + d.y * d.y + d.z * d.z) ** 0.5
            if n > 0.01:
                return d, n
    except Exception:
        pass
    return None, 0.0


def _log_suppress(d, elev, aim_d):
    global _last_suppress_log
    try:
        now = BigWorld.time()
    except Exception:
        now = 0.0
    if now and (now - _last_suppress_log) < _LOG_SUPPRESS_EVERY:
        return
    _last_suppress_log = now
    _info('suppress d=%.1f elev=%.2f -> flat aim_d=%.0f' % (d, elev, aim_d))


def _fix_shot_point(ref, sp):
    """Короткий подъём в статику → горизонтальная точка на высоте дула."""
    global _last_far
    if ref is None or not _is_vec3(sp):
        return sp
    d = _dist(ref, sp)
    if d >= NEAR_M:
        _last_far = d
        return sp
    if d < 0.5:
        return sp
    elev = sp.y - ref.y
    # Не задирает — земля / низкая точка.
    if elev < ELEVATE_Y:
        return sp
    try:
        player = BigWorld.player()
    except Exception:
        player = None
    if player is not None and _enemy_target_near(player, NEAR_M):
        return sp
    direction, _n = _cam_dir()
    if direction is None:
        return sp
    # Только XZ: Y камеры в небо = бесконечное задирание.
    hx = float(direction.x)
    hz = float(direction.z)
    hn = (hx * hx + hz * hz) ** 0.5
    if hn < 0.01:
        return sp
    aim_d = _last_far if _last_far >= NEAR_M else DEFAULT_AIM_M
    s = aim_d / hn
    import Math
    out = Math.Vector3(ref.x + hx * s, ref.y, ref.z + hz * s)
    _log_suppress(d, elev, aim_d)
    return out


def _is_our_wrapper(fn):
    return fn is not None and getattr(fn, 'wormuzz_no_elevate', False)


def _patch_class(cls):
    """Внешний слой: если наш wrapper уже сверху — ок; иначе патч поверх текущего."""
    global _patched_cls, _orig_ssp
    if cls is None:
        return False
    cur = getattr(cls, 'setShotPosition', None)
    if cur is None:
        return False
    if _is_our_wrapper(cur):
        _patched_cls = cls
        return True

    orig = cur

    def wrapper(self, *args, **kw):
        try:
            idx = _shot_pos_index(args)
            if idx is not None:
                ref = _gun_ref(self)
                new_sp = _fix_shot_point(ref, args[idx])
                if new_sp is not args[idx]:
                    args = args[:idx] + (new_sp,) + args[idx + 1:]
        except Exception:
            pass
        return orig(self, *args, **kw)

    wrapper.wormuzz_no_elevate = True
    cls.setShotPosition = wrapper
    _patched_cls = cls
    _orig_ssp = orig
    _info('gunRotator patched: %s' % cls.__name__)
    return True


def _try_patch():
    try:
        from VehicleGunRotator import VehicleGunRotator
        if _patch_class(VehicleGunRotator):
            return True
    except Exception:
        pass
    try:
        player = BigWorld.player()
    except Exception:
        player = None
    if player is None:
        return False
    gr = getattr(player, 'gunRotator', None)
    if gr is None:
        return False
    return _patch_class(gr.__class__)


def _tick():
    global _running
    if not _running:
        return
    try:
        _try_patch()
    except Exception:
        pass
    try:
        BigWorld.callback(PERIOD, _tick)
    except Exception:
        _running = False


def init():
    global _initialized, _running
    if _initialized:
        return
    _initialized = True
    _running = True
    _info('init v%s NEAR=%.0f ELEV_Y=%.2f flat_horiz=1' % (
        _VERSION, NEAR_M, ELEVATE_Y))
    try:
        BigWorld.callback(1.0, _tick)
    except Exception:
        _tick()


def fini():
    global _running, _patched_cls, _orig_ssp, _initialized, _last_far
    _running = False
    _initialized = False
    _last_far = 0.0
    if _patched_cls is not None and _orig_ssp is not None:
        try:
            cur = getattr(_patched_cls, 'setShotPosition', None)
            if _is_our_wrapper(cur):
                _patched_cls.setShotPosition = _orig_ssp
        except Exception:
            pass
    _patched_cls = None
    _orig_ssp = None
    _info('fini')
