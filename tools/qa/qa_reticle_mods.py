# -*- coding: utf-8 -*-
"""QA прицельных модов wormuZZ (Python 2.7, без клиента).

Ловит регрессы, которые уже были в бою:
  • no_elevate 0.1.3 — ref от корпуса + рельеф → прицел липнет к земле;
  • ballistic_reticle ≤0.12 — хук setShotPosition (в clientMode no-op), авто-фиксация
    на любой дистанции → «липкость»;
  • clear_shot 1.3.5 — локальный офсет пушки как мировая точка → случайный «прострел»;
  • no_elevate 0.1.4 / ballistic 0.13.0 — хук updateRotationAndGunMarker идёт ПОСЛЕ
    отправки точки на сервер: менялся только прицел, снаряд летел в старую точку.
    Теперь оба — в shotPointSourceFunctor; цепочка не растёт, сервер = прицел.
  • no_elevate 0.1.6 — угол ствола у стены перечитывался каждый кадр: качка корпуса
    и поправка на падение снаряда двигали прицел вверх-вниз; на Lesta нет
    wg_collideSegment → зонд рельефа падал, мод спал. 0.1.7: угол от основания
    ствола фиксируется на эпизод, точка на траектории, Lesta collideSegment.
  • no_elevate 0.1.7 — в аркаде прицел прыгал: у клиента там своя «плоская» точка
    (ArcadeCamera: setMinDistanceForShotPointCalc(камера→танк + 50 м)) в ~40–50 м от
    пушки, ровно на границе NEAR_M — мод то держал ствол, то отдавал ванилле.
    0.1.8: в аркаде точку не трогает. 0.1.9: в аркаде глушит только < ARCADE_NEAR_M
    (~25 м), зону ~40–50 м не трогает — без дёрганья и без задирания в упор.
"""
from __future__ import print_function

import imp
import math
import os
import sys

from qa_utils import QAResult, REPO_ROOT

_MODS = os.path.join('src', 'res', 'scripts', 'client', 'gui', 'mods')
_STUB_NAMES = ('BigWorld', 'Math', 'VehicleGunRotator', 'ProjectileMover', 'Vehicle',
               'AvatarInputHandler', 'AvatarInputHandler.gun_marker_ctrl')


class _V(object):
    def __init__(self, x=0.0, y=0.0, z=0.0):
        if hasattr(x, 'x'):
            x, y, z = x.x, x.y, x.z
        self.x, self.y, self.z = float(x), float(y), float(z)

    def __sub__(self, o):
        return _V(self.x - o.x, self.y - o.y, self.z - o.z)

    def __add__(self, o):
        return _V(self.x + o.x, self.y + o.y, self.z + o.z)

    def __mul__(self, k):
        return _V(self.x * k, self.y * k, self.z * k)

    @property
    def length(self):
        return (self.x * self.x + self.y * self.y + self.z * self.z) ** 0.5

    def __repr__(self):
        return 'V(%.2f,%.2f,%.2f)' % (self.x, self.y, self.z)


class _M(object):
    def __init__(self, m=None):
        self.translation = getattr(m, 'translation', _V())

    @staticmethod
    def at(t):
        m = _M()
        m.translation = t
        return m

    def applyPoint(self, p):
        return self.translation + p


def _make_stubs():
    math_mod = imp.new_module('Math')
    math_mod.Vector3 = _V
    math_mod.Matrix = _M

    bw = imp.new_module('BigWorld')
    bw.TERRAIN = {'fn': lambda x, z: 0.0}
    bw.T = [100.0]

    class _Cam(object):
        direction = _V(0.0, 0.0, 1.0)
        position = _V(0.0, 3.0, -5.0)

    class _IH(object):
        ctrlModeName = 'sniper'

    class _Player(object):
        spaceID = 1
        target = None
        team = 1
        vehicle = None
        gunRotator = None
        inputHandler = _IH()

        def getOwnVehicleMatrix(self):
            return _M.at(_V(0.0, 0.0, 0.0))

    class _Res(object):
        def __init__(self, p):
            self.closestPoint = p

    player = _Player()

    def wg_collideSegment(space, a, b, *flags):
        if flags != (128, 8):
            raise TypeError('terrain probe must use flags (128, 8), got %r' % (flags,))
        y = bw.TERRAIN['fn'](a.x, a.z)
        if min(a.y, b.y) <= y <= max(a.y, b.y):
            return _Res(_V(a.x, y, a.z))
        return None

    def _time():
        bw.T[0] += 5.0
        return bw.T[0]

    bw._Cam, bw._IH = _Cam, _IH
    bw.player = lambda: player
    bw.camera = lambda: _Cam()
    bw.time = _time
    bw.callback = lambda t, fn: 1
    bw.wg_collideSegment = wg_collideSegment

    vgr = imp.new_module('VehicleGunRotator')

    class VehicleGunRotator(object):
        """Как в клиенте 2.4.1: __onTick → functor() → сервер → updateRotationAndGunMarker."""

        def __init__(self):
            self.received = []
            self.server = []
            self.desired = None
            self.__functor = self._default

        def _default(self):
            return self.desired

        def _get_functor(self):
            return self.__functor

        def _set_functor(self, value):
            self.__functor = value if value is not None else self._default

        shotPointSourceFunctor = property(_get_functor, _set_functor)

        def tick(self):
            p = self.__functor()
            self.server.append(p)
            self.updateRotationAndGunMarker(p, 0.05)

        def getCurShotPosition(self):
            return (_V(0.0, 2.2, 3.0), _V(0.0, 0.0, 1.0))

        def setShotPosition(self, vehicleID, shotPos, shotVec, dispersionAngle, forceValueRefresh=False):
            pass

        def updateRotationAndGunMarker(self, shotPoint, timeDiff):
            self.received.append(shotPoint)

    vgr.VehicleGunRotator = VehicleGunRotator
    vgr.PRISTINE = dict((k, VehicleGunRotator.__dict__[k]) for k in (
        'setShotPosition', 'updateRotationAndGunMarker'))

    pm = imp.new_module('ProjectileMover')
    pm.collideDynamicAndStatic = lambda *a: None
    veh = imp.new_module('Vehicle')
    veh.Vehicle = type('Vehicle', (object,), {})

    # Как в gun_marker_ctrl 2.4.1: DualAcc переопределяет _getMarkerSize, SPG — нет.
    gmc = imp.new_module('AvatarInputHandler.gun_marker_ctrl')

    class _DefaultGunMarkerController(object):
        def _getMarkerSize(self, info):
            return info.size

    class _DualAccMarkerController(_DefaultGunMarkerController):
        def _getMarkerSize(self, info):
            return info.dualAccSize

    class _SPGGunMarkerController(object):
        def _getMarkerSize(self, info):
            return info.size

    gmc._DefaultGunMarkerController = _DefaultGunMarkerController
    gmc._DualAccMarkerController = _DualAccMarkerController
    gmc._SPGGunMarkerController = _SPGGunMarkerController
    aih = imp.new_module('AvatarInputHandler')
    aih.gun_marker_ctrl = gmc
    return {'BigWorld': bw, 'Math': math_mod, 'VehicleGunRotator': vgr,
            'ProjectileMover': pm, 'Vehicle': veh,
            'AvatarInputHandler': aih, 'AvatarInputHandler.gun_marker_ctrl': gmc}


def _load(name, rel):
    path = os.path.join(REPO_ROOT, rel, _MODS, name + '.py')
    return imp.load_source('wormuzz_qa_reticle_' + name, path)


def _dist(a, b):
    return (a - b).length


def _check_no_elevate(ne, stubs, res):
    bw, V = stubs['BigWorld'], _V
    C = stubs['VehicleGunRotator'].VehicleGunRotator
    rot = C()
    ref = ne._gun_ref(rot)
    if ref is None or abs(ref.y - 2.2) > 1e-6:
        res.fail('no_elevate: ref must be the barrel base (getCurShotPosition()[0]), got %r' % (ref,))
        return
    bw.TERRAIN['fn'] = lambda x, z: max(0.0, (z - 10.0) * 0.2)
    sp = V(0.0, 4.0, 30.0)
    if ne._fix_shot_point(ref, sp) is not sp:
        res.fail('no_elevate: slope/dune point flattened (reticle sticks to terrain)')
    bw.TERRAIN['fn'] = lambda x, z: 0.0
    ne._last_far_pitch = None
    out = ne._fix_shot_point(ref, V(0.0, 6.0, 15.0))
    if not hasattr(out, 'y') or abs(out.y - 2.2) > 1e-6:
        res.fail('no_elevate: close wall not flattened to muzzle height: %r' % (out,))
    # 0.1.6: ствол держит текущий угол — не задирается в стену, но и не опускается к горизонту
    import math

    def _pitch(p):
        return math.atan2(p.y - ref.y, ((p.x - ref.x) ** 2 + (p.z - ref.z) ** 2) ** 0.5)
    for want in (0.12, -0.05):
        ne._hold_pitch = None
        out = ne._fix_shot_point(ref, V(0.0, 6.0, 15.0), pitch=want)
        if not hasattr(out, 'y') or abs(_pitch(out) - want) > 1e-3:
            res.fail('no_elevate: barrel pitch %.2f not held at a close wall (got %r)' % (want, out))
    far = V(0.0, 2.2 + math.tan(0.08) * 100.0, 103.0)
    ne._fix_shot_point(ref, far)
    out = ne._fix_shot_point(ref, V(0.0, 6.0, 15.0))
    if not hasattr(out, 'y') or abs(_pitch(out) - 0.08) > 1e-3:
        res.fail('no_elevate: no barrel vector -> must hold the last angle before the wall: %r' % (out,))
    # 0.1.7: угол берётся один раз на эпизод у стены — качка корпуса / поправка на падение
    # снаряда сдвигают вектор ствола, но точка остаётся (иначе прицел «плавает» вверх-вниз)
    wall = V(0.0, 6.0, 15.0)
    ne._fix_shot_point(ref, far)
    ne._fix_shot_point(ref, wall, pitch=0.05)
    out = ne._fix_shot_point(ref, wall, pitch=0.09)
    if not hasattr(out, 'y') or abs(_pitch(out) - 0.05) > 1e-3:
        res.fail('no_elevate: held angle drifted with the barrel inside one wall episode: %r' % (out,))
    ne._fix_shot_point(ref, far)
    out = ne._fix_shot_point(ref, wall, pitch=0.09)
    if not hasattr(out, 'y') or abs(_pitch(out) - 0.09) > 1e-3:
        res.fail('no_elevate: angle latch not released after a far point: %r' % (out,))
    # точка на траектории снаряда: getShotAngles баллистичен, иначе ствол встанет выше угла
    ne._fix_shot_point(ref, far)
    out = ne._fix_shot_point(ref, wall, pitch=0.05, ballistics=(300.0, 9.81))
    hd = ((out.x - ref.x) ** 2 + (out.z - ref.z) ** 2) ** 0.5
    t = hd / (300.0 * math.cos(0.05))
    want_y = ref.y + math.tan(0.05) * hd - 0.5 * 9.81 * t * t
    if abs(out.y - want_y) > 1e-6:
        res.fail('no_elevate: held point not on the shell trajectory (y=%.3f want %.3f)' % (out.y, want_y))

    class _Descr(object):
        class shot(object):
            gravity = 9.81

    class _Pl(object):
        def getVehicleDescriptor(self):
            return _Descr()

    class _Fast(object):
        def getCurShotPosition(self):
            return (V(0.0, 2.2, 3.0), V(0.0, 0.0, 250.0))
    bal = ne._shot_ballistics(_Fast(), _Pl())
    if not bal or abs(bal[0] - 250.0) > 1e-6 or abs(bal[1] - 9.81) > 1e-6:
        res.fail('no_elevate: shell speed/gravity not read: %r' % (bal,))
    if ne._shot_ballistics(_Fast(), object()) is not None:
        res.fail('no_elevate: no descriptor must give no ballistics (straight line)')
    ne._fix_shot_point(ref, far)
    ne._last_far_pitch = None

    class _Raised(object):
        def getCurShotPosition(self):
            return (V(0.0, 2.2, 3.0), V(0.0, 0.2, 1.0))
    bp = ne._barrel_pitch(_Raised())
    if bp is None or abs(bp - math.atan2(0.2, 1.0)) > 1e-6:
        res.fail('no_elevate: barrel pitch from shot vector wrong: %r' % (bp,))
    sp = V(0.0, 6.0, 60.0)
    if ne._fix_shot_point(ref, sp) is not sp:
        res.fail('no_elevate: house beyond NEAR_M touched')
    if ne.NEAR_M > 45.0:
        res.fail('no_elevate: NEAR_M=%.0f > 45 (80 m made hills sticky)' % ne.NEAR_M)
    if ne._gun_ref(None, bw.player()) is not None:
        res.fail('no_elevate: no muzzle must give None (not hull/camera)')
    ne._terrain_api = None
    orig = bw.wg_collideSegment

    def _boom(*a):
        raise TypeError('sig')
    bw.wg_collideSegment = _boom
    sp = V(0.0, 6.0, 15.0)
    if ne._fix_shot_point(ref, sp) is not sp:
        res.fail('no_elevate: broken terrain probe must fall back to vanilla')
    bw.wg_collideSegment = orig
    ne._terrain_api = None
    # Lesta 1.46: BigWorld.collideSegment (без wg_) с теми же флагами (128, 8)
    del bw.wg_collideSegment
    bw.collideSegment = orig
    try:
        ne._hold_pitch = None
        sp = V(0.0, 6.0, 15.0)
        if ne._fix_shot_point(ref, sp, pitch=0.0) is sp:
            res.fail('no_elevate: Lesta collideSegment not used -> mod is off on Lesta')
    finally:
        bw.wg_collideSegment = orig
        del bw.collideSegment
        ne._terrain_api = None
        ne._fix_shot_point(ref, V(0.0, 6.0, 60.0))
    # 0.1.9–0.1.11: аркада < ARCADE_NEAR_M; mid vanilla; явная стена → ARCADE_AIM_M;
    # микро-elev и сильный pitch вниз — vanilla (комфорт).
    ih = bw.player().inputHandler
    try:
        ne._terrain_api = None
        ne._hold_pitch = None
        if not hasattr(ne, 'ARCADE_NEAR_M') or ne.ARCADE_NEAR_M > 30.0:
            res.fail('no_elevate: ARCADE_NEAR_M must be <= 30 (got %r)' % (
                getattr(ne, 'ARCADE_NEAR_M', None),))
        aim_cap = getattr(ne, 'ARCADE_AIM_M', None)
        if aim_cap is None or aim_cap < 40.0 or aim_cap > 70.0:
            res.fail('no_elevate: ARCADE_AIM_M must be ~50 m (got %r)' % (aim_cap,))
        ae = getattr(ne, 'ARCADE_ELEVATE_Y', None)
        if ae is None or ae < 0.6 or ae > 2.0:
            res.fail('no_elevate: ARCADE_ELEVATE_Y must be ~1 m (got %r)' % (ae,))
        ih.ctrlModeName = 'arcade'
        ne._last_far = 400.0  # как после взгляда на холм — раньше уезжало на 400 м
        # Микро-подъём как в live-логе (elev≈0.4) — не трогать
        sp_micro = V(0.0, ref.y + 0.4, 15.0)
        if ne._fix_shot_point(ref, sp_micro, pitch=0.05) is not sp_micro:
            res.fail('no_elevate: arcade micro-elev must stay vanilla (comfort)')
        # Сильный наклон вниз у стены — vanilla
        sp_close = V(0.0, 6.0, 15.0)
        if ne._fix_shot_point(ref, sp_close, pitch=-0.20) is not sp_close:
            res.fail('no_elevate: arcade steep down pitch must stay vanilla')
        ne._hold_pitch = None
        out_a = ne._fix_shot_point(ref, sp_close, pitch=0.05)
        if out_a is sp_close or not hasattr(out_a, 'y'):
            res.fail('no_elevate: arcade close wall (<25 m) must still be suppressed')
        ad = _dist(ref, out_a)
        if ad < aim_cap - 15.0 or ad > aim_cap + 15.0:
            res.fail('no_elevate: arcade suppress must aim ~ARCADE_AIM_M not last_far (got %.1f)' % ad)
        ne._hold_pitch = None
        sp_mid = V(0.0, 6.0, 42.0)
        if ne._fix_shot_point(ref, sp_mid, pitch=0.05) is not sp_mid:
            res.fail('no_elevate: arcade mid (~40 m) must stay vanilla (client planar zone)')
        ih.ctrlModeName = 'sniper'
        ne._fix_shot_point(ref, sp_close, pitch=0.05)
        ih.ctrlModeName = 'arcade'
        if ne._fix_shot_point(ref, sp_mid, pitch=0.05) is not sp_mid or ne._hold_pitch is not None:
            res.fail('no_elevate: sniper latch must drop in arcade mid (client planar zone)')
        ih.ctrlModeName = 'sniper'
        out = ne._fix_shot_point(ref, sp_close, pitch=0.05)
        if out is sp_close or not hasattr(out, 'y'):
            res.fail('no_elevate: sniper close wall must still be held after arcade')
        # САУ — всегда vanilla (0.1.12)
        if not hasattr(ne, '_is_spg'):
            res.fail('no_elevate: _is_spg missing')
        else:
            class _SpgType(object):
                tags = ('SPG',)

            class _SpgDescr(object):
                type = _SpgType()

            pl = bw.player()
            pl.getVehicleDescriptor = lambda: _SpgDescr()
            ne._hold_pitch = None
            ih.ctrlModeName = 'arcade'
            if ne._fix_shot_point(ref, sp_close, pitch=0.4) is not sp_close:
                res.fail('no_elevate: SPG must stay vanilla (arty reticle)')
            try:
                del pl.getVehicleDescriptor
            except Exception:
                pass
    finally:
        try:
            del ih.ctrlModeName
        except AttributeError:
            pass
        ne._terrain_api = None
        ne._fix_shot_point(ref, V(0.0, 6.0, 103.0))


def _check_ballistic(br, stubs, res):
    bw, V = stubs['BigWorld'], _V
    C = stubs['VehicleGunRotator'].VehicleGunRotator
    rot = C()
    mz = rot.getCurShotPosition()[0]
    br._LOCK.update(on=True, dist=200.0)
    far = V(0.0, 30.0, 603.0)
    out = br._apply_lock(rot, far)
    if abs(_dist(mz, out) - 200.0) > 1e-6:
        res.fail('ballistic: locked far point not clamped to 200 m (%.1f)' % _dist(mz, out))
    near = V(0.0, 5.0, 80.0)
    if br._apply_lock(rot, near) is not near:
        res.fail('ballistic: point nearer than lock pulled outward')
    if br._apply_lock(object(), far) is not far:
        res.fail('ballistic: no muzzle must leave point unchanged')
    br._LOCK.update(on=False, dist=0.0)
    if br._apply_lock(rot, far) is not far:
        res.fail('ballistic: unlocked point changed')

    p = bw.player()
    bw._IH.ctrlModeName = 'sniper'
    bw._Cam.direction = V(0.0, 0.0, 1.0)
    # 0.14.1: авто выкл — мигание player.target давало сотни lock без E
    if getattr(br, 'AUTO_TIMEOUT_S', 1.0) > 0:
        res.fail('ballistic: AUTO_TIMEOUT_S must be 0 (auto-lock off), got %r' % (
            br.AUTO_TIMEOUT_S,))
    t = 1000.0
    br._auto_lock_step(p, t, 300.0)
    if br._auto_lock_step(p, t + 0.1, 0.0):
        res.fail('ballistic auto: must stay off after losing enemy (AUTO_TIMEOUT_S=0)')
    bw._IH.ctrlModeName = 'arcade'
    br._auto_lock_step(p, t + 20, 300.0)
    if br._auto_lock_step(p, t + 20.1, 0.0):
        res.fail('ballistic auto: must not auto-lock outside sniper mode')
    bw._IH.ctrlModeName = 'sniper'


def _chain(fn):
    out = []
    while fn is not None and len(out) < 64:
        out.append(fn)
        fn = getattr(fn, '_wormuzz_inner', None)
    return out


def _check_stack(ne, br, stubs, res):
    """Оба мода — в shotPointSourceFunctor: точку видят и сервер, и прицел;
    методы класса не трогаем; цепочка не растёт при любом порядке."""
    vgr = stubs['VehicleGunRotator']
    C = vgr.VehicleGunRotator
    V = _V
    player = stubs['BigWorld'].player()
    for order in ('ne_first', 'br_first'):
        r = C()
        player.gunRotator = r
        br._LOCK.update(on=False, dist=0.0)
        if order == 'ne_first':
            ne._try_patch()
            br._ensure_patch()
        else:
            br._ensure_patch()
            ne._try_patch()
        for _ in range(20):
            ne._try_patch()
            br._ensure_patch()
        f1 = r.shotPointSourceFunctor
        ne._try_patch()
        br._ensure_patch()
        if r.shotPointSourceFunctor is not f1 or len(_chain(f1)) != 3:
            res.fail('stack %s: functor chain grows/unstable (len=%d)' % (order, len(_chain(f1))))
        marks = [getattr(f, 'wormuzz_no_elevate_spsf', False) or getattr(f, 'wormuzz_br_spsf', False)
                 for f in _chain(f1)[:2]]
        if not all(marks):
            res.fail('stack %s: both wormuZZ functors must be in chain' % order)
        for k, fn in vgr.PRISTINE.items():
            if C.__dict__[k] is not fn:
                res.fail('stack %s: %s must stay vanilla (aim lives in functor)' % (order, k))
        mz = r.getCurShotPosition()[0]
        far = V(0.0, 30.0, 603.0)
        br._LOCK.update(on=True, dist=200.0)
        br._key_hold = False
        r.desired = far
        r.tick()
        if r.server[-1] is not far:
            res.fail('stack %s: lock flag without E changed the shot point' % order)
        br._key_hold = True
        r.tick()
        if abs(_dist(mz, r.server[-1]) - 200.0) > 1e-6:
            res.fail('stack %s: server did not get E-locked point' % order)
        br._key_hold = False
        if r.received[-1] is not r.server[-1]:
            res.fail('stack %s: client reticle and server got different points' % order)
        br._LOCK.update(on=False, dist=0.0)
        ne._terrain_api = None
        r.desired = V(0.0, 6.0, 15.0)
        r.tick()
        if abs(r.server[-1].y - mz.y) > 0.05:
            res.fail('stack %s: server did not get flattened wall point: %r' % (order, r.server[-1]))
        sp = V(0.0, 30.0, 603.0)
        r.desired = sp
        r.tick()
        if r.server[-1] is not sp:
            res.fail('stack %s: unlocked far point changed' % order)
        br._on_battle_destroy()
        if not ne._chain_has(r.shotPointSourceFunctor, ne._MARK):
            res.fail('stack %s: ballistic battle end stripped no_elevate' % order)
    player.gunRotator = None
    br._LOCK.update(on=False, dist=0.0)


def _check_clear_shot(cs, stubs, res):
    V = _V

    class _TD(object):
        activeGunShotPosition = V(0.0, 0.3, 5.0)

    _TD.chassis = type('C', (object,), {'hullPosition': V(0.0, 1.0, 0.0)})()
    _TD.hull = type('H', (object,), {'turretPositions': [V(0.0, 0.8, 0.5)]})()

    class _Veh(object):
        id = 7
        typeDescriptor = _TD()

        def __init__(self, pos, alive=True):
            self.matrix = _M.at(pos)
            self.position = pos
            self._alive = alive

        def isAlive(self):
            return self._alive

    my = _Veh(V(500.0, 40.0, -300.0))

    class _BadRot(object):
        def getShotParams(self, p, ign):
            return (V(0.0, 0.3, 5.0), None, None)

        def getCurShotPosition(self):
            return (V(0.0, 0.3, 5.0), None)

    stubs['BigWorld'].player().gunRotator = _BadRot()
    st = cs._shot_start(my, V(600.0, 41.0, -300.0))
    if st is None or _dist(st, my.position) > 15.0:
        res.fail('clear_shot: LOS origin far from own tank (local offset used as world): %r' % (st,))
    stubs['BigWorld'].player().gunRotator = None
    if cs._alive(_Veh(V(), alive=False)) or not cs._alive(my):
        res.fail('clear_shot: Vehicle.isAlive() is a method — dead/alive check broken')
    _check_clear_shot_lesta(cs, stubs, res)
    _check_clear_shot_light(cs, stubs, res, _Veh)
    _check_clear_shot_relief_geometry(cs, stubs, res)
    _check_clear_shot_no_flicker(cs, res, _Veh)


def _check_clear_shot_relief_geometry(cs, stubs, res):
    """1.5.5: реальный _ray_clips_relief + шаг по метрам, хвост луча, fail-closed."""
    bw, V = stubs['BigWorld'], _V
    clear_m = float(getattr(cs, '_CREST_CLEAR_M', 1.0))
    step_m = float(getattr(cs, '_RELIEF_STEP_M', 4.0))

    class _Hit(object):
        def __init__(self, y):
            self.closestPoint = V(0.0, y, 0.0)

    def _install_ground(fn_ground):
        def _seg(space, a, b, *flags):
            if abs(a.x - b.x) < 1e-3 and abs(a.z - b.z) < 1e-3 and a.y > b.y:
                return _Hit(fn_ground(a.x, a.z))
            return None
        bw.wg_collideSegment = _seg

    start = V(0.0, 2.0, 0.0)
    end = V(0.0, 2.0, 100.0)
    _install_ground(lambda x, z: 0.0)
    clipped, why = cs._ray_clips_relief(start, end)
    if clipped:
        res.fail('clear_shot relief: flat ground must be clear, got %r' % ((clipped, why),))
    # Узкий гребень 4 м между старыми пробами 0.05 (z=32/42) — шаг ≤4 м обязан поймать
    _install_ground(lambda x, z: 1.5 if 34.0 <= z <= 38.0 else 0.0)
    clipped, why = cs._ray_clips_relief(start, end)
    if not clipped or 'crest_clip' not in str(why):
        res.fail('clear_shot relief: narrow mid ridge must crest_clip, got %r' % ((clipped, why),))
    _install_ground(lambda x, z: 5.0 if 40.0 <= z <= 60.0 else 0.0)
    clipped, why = cs._ray_clips_relief(start, end)
    if not clipped or 'hill_bury' not in str(why):
        res.fail('clear_shot relief: hill above ray must hill_bury, got %r' % ((clipped, why),))
    # Гребень в хвосте (z≈92 из 100) — раньше t>0.90 не пробовали
    _install_ground(lambda x, z: 1.6 if 90.0 <= z <= 95.0 else 0.0)
    clipped, why = cs._ray_clips_relief(start, end)
    if not clipped:
        res.fail('clear_shot relief: tail ridge must clip, got %r' % ((clipped, why),))
    # Неровность 0.2 м у цели при луче y=2 → зазор 1.8, мягкий need у t≈0.97 → clear
    _install_ground(lambda x, z: 0.2 if z >= 95.0 else 0.0)
    clipped, why = cs._ray_clips_relief(start, end)
    if clipped:
        res.fail('clear_shot relief: 0.2 m bump at target must stay clear, got %r' % (
            (clipped, why),))
    start_s = V(0.0, 10.0, 0.0)
    end_s = V(0.0, 2.0, 100.0)

    def _slope_g(x, z):
        t = z / 100.0
        ray_y = 10.0 + (2.0 - 10.0) * t
        return ray_y - 2.0

    _install_ground(_slope_g)
    clipped, why = cs._ray_clips_relief(start_s, end_s)
    if clipped:
        res.fail('clear_shot relief: matching downhill slope must stay clear, got %r' % (
            (clipped, why),))
    # fail-closed: нет API сегмента
    saved_seg = getattr(bw, 'wg_collideSegment', None)
    bw.wg_collideSegment = None
    if hasattr(bw, 'collideSegment'):
        try:
            del bw.collideSegment
        except Exception:
            pass
    clipped, why = cs._ray_clips_relief(start, end)
    if not clipped or why not in ('no_seg', 'bury_fail'):
        res.fail('clear_shot relief: missing API must block (fail-closed), got %r' % (
            (clipped, why),))
    if saved_seg is not None:
        bw.wg_collideSegment = saved_seg
    if clear_m < 0.5 or clear_m > 2.5 or step_m > 6.0:
        res.fail('clear_shot relief: CLEAR/STEP out of sane range: %r %r' % (clear_m, step_m))


def _check_clear_shot_no_flicker(cs, res, Veh):
    """1.5.3/1.5.4: ствол/щель/гора — не прострел; вспышка только после двух проверок подряд."""
    class _Node(object):
        def __init__(self, p):
            self.translation = p

    class _Model(object):
        def node(self, name):
            return {'hull': _Node(_V(0.0, 1.0, 0.0)), 'turret': _Node(_V(0.0, 2.0, 0.0)),
                    'gun': _Node(_V(0.0, 2.3, 2.5))}.get(name)

    enemy = Veh(_V(0.0, 0.0, 0.0))
    enemy.model = _Model()
    parts = [p for p, _ in cs._enemy_aim_points(enemy)]
    if 'gun' in parts or 'turret' not in parts or 'hull' not in parts:
        res.fail('clear_shot: aim points must be hull/center/turret, never the gun: %r' % (parts,))
    # 1.5.2/1.5.3: одна точка или корпус+центр (плоский разнос) — не прострел; корпус+башня — да
    class _Hit(object):
        def __init__(self, ent):
            self.entity = ent

    old = (cs._LOF_OK, cs.collideDynamicAndStatic, cs._static_blocks, cs._shot_start,
           getattr(cs, '_ray_clips_relief', None))
    open_parts = set()

    def _collide(start, far, exclude):
        # center/hull ~y<=1.5; turret higher
        if far.y > 1.5:
            part = 'turret'
        else:
            part = 'hull'
        if part in open_parts or ('center' in open_parts and part == 'hull'):
            return (_V(far.x, far.y, far.z - 1.5), _Hit(enemy))
        return (_V(0.0, 0.0, -5.0), None)

    cs._LOF_OK, cs.collideDynamicAndStatic = True, _collide
    cs._static_blocks = lambda s, e, d: (False, 'static_clear')
    cs._shot_start = lambda pv, ap=None: _V(0.0, 1.0, -20.0)
    cs._ray_clips_relief = lambda s, e: (False, 'relief_clear')
    try:
        enemy.id = 99
        me = Veh(_V(0.0, 0.0, -20.0))
        open_parts.update(['turret'])
        one = cs.is_in_line_of_fire(me, enemy)
        open_parts.update(['hull'])
        two = cs.is_in_line_of_fire(me, enemy)
        # корпус+центр без башни: обе точки с близким Y — щель в скале, не прострел
        open_parts.clear()
        open_parts.update(['hull', 'center'])
        flat = cs.is_in_line_of_fire(me, enemy)
        # гора / гребень: рельеф режет луч
        open_parts.update(['hull', 'turret'])
        cs._ray_clips_relief = lambda s, e: (True, 'crest_clip t=0.50 g=1.2 ray=1.5')
        crest = cs.is_in_line_of_fire(me, enemy)
        cs._ray_clips_relief = lambda s, e: (True, 'hill_bury t=0.50 g=12.0 ray=1.0')
        buried = cs.is_in_line_of_fire(me, enemy)
    finally:
        cs._LOF_OK, cs.collideDynamicAndStatic, cs._static_blocks, cs._shot_start = old[:4]
        if old[4] is not None:
            cs._ray_clips_relief = old[4]
    if one[0] or not two[0]:
        res.fail('clear_shot: one clear part (rock gap) must not count, two must: %r %r' % (one, two))
    if flat[0]:
        res.fail('clear_shot: hull+center (flat Y, rock gap) must not count: %r' % (flat,))
    if crest[0] or 'crest_clip' not in str(crest[1]):
        res.fail('clear_shot: ray skim over ridge must be crest_clip: %r' % (crest,))
    if buried[0] or 'hill_bury' not in str(buried[1]):
        res.fail('clear_shot: ray through hill must be hill_bury, not clear: %r' % (buried,))
    if not hasattr(cs, '_CREST_CLEAR_M') or cs._CREST_CLEAR_M < 0.5:
        res.fail('clear_shot: _CREST_CLEAR_M must be >= 0.5 m')
    cs._clear_streak.clear()
    cs._lit.clear()
    first = cs._confirmed(set([11]))
    second = cs._confirmed(set([11]))
    gone = cs._confirmed(set())
    again = cs._confirmed(set([11]))
    if first or second != set([11]) or gone or again:
        res.fail('clear_shot: light only after 2 clear scans in a row: %r %r %r %r' % (first, second, gone, again))
    cs._clear_streak.clear()


def _check_clear_shot_lesta(cs, stubs, res):
    """1.5.0: «Мир танков» — рельеф BigWorld.collideSegment (без wg_): камень перед врагом режет прострел.
    1.5.6: сетка Lesta выше heightmap — 0.5 м воздуха не crest_clip; гора в 2 м над лучом всё ещё hill_bury."""
    bw = stubs['BigWorld']
    orig = bw.wg_collideSegment
    calls = []
    ground = [0.0]

    class _Hit(object):
        def __init__(self):
            self.closestPoint = _V(4.0, 0.0, 0.0)

    def _lesta(space, a, b, *flags):
        calls.append(flags)
        return _Hit()

    def _ground(space, a, b, *flags):
        calls.append(flags)
        hit = _Hit()
        hit.closestPoint = _V(a.x, ground[0], a.z)
        return hit

    del bw.wg_collideSegment
    bw.collideSegment = _lesta
    try:
        blocked, why = cs._static_blocks(_V(0.0, 0.0, 0.0), _V(10.0, 0.0, 0.0), 10.0)
        if not calls or not blocked:
            res.fail('clear_shot: Lesta collideSegment not used -> rock before enemy counts as clear: %r' % (why,))
        bw.collideSegment = _ground
        ground[0] = 0.0
        clipped, why = cs._ray_clips_relief(_V(0.0, 0.5, 0.0), _V(0.0, 0.5, 200.0))
        if clipped:
            res.fail('clear_shot: Lesta 0.5 m air must stay clear (mesh skin), got %r' % ((clipped, why),))
        ground[0] = 2.5
        clipped, why = cs._ray_clips_relief(_V(0.0, 0.5, 0.0), _V(0.0, 0.5, 200.0))
        if not clipped or 'hill_bury' not in str(why):
            res.fail('clear_shot: Lesta hill 2 m above the ray must hill_bury, got %r' % ((clipped, why),))
    finally:
        bw.wg_collideSegment = orig
        del bw.collideSegment


def _check_clear_shot_light(cs, stubs, res, Veh):
    """1.4.2: иконка горит (highlight) и вспыхивает «враг обнаружен»; без прострела гаснет; без ATTENTION."""
    bw = stubs['BigWorld']

    class _Entry(object):
        def __init__(self, eid, tag='mediumTank'):
            self.eid, self.tag = eid, tag

        def getID(self):
            return self.eid

        def getClassTag(self):
            return self.tag

        def isActive(self):
            return True

    class _Plugin(object):
        def __init__(self):
            self._entries = {11: _Entry(101)}
            self.calls = []

        def _invoke(self, eid, name, *args):
            self.calls.append((eid, name) + args)

        def _addEntry(self, *a, **k):
            self.calls.append(('addEntry',) + a)
            return 1

    enemy = Veh(_V(10.0, 0.0, 10.0))
    old_entity = getattr(bw, 'entity', None)
    old_time = bw.time
    clock = [100.0]
    bw.time = lambda: clock[0]
    bw.entity = lambda vid: enemy if vid == 11 else None
    pl = _Plugin()
    old_plugin = cs._plugin
    cs._plugin = pl
    pulse = [(101, 'setAnimation', ''), (101, 'setAnimation', 'firstEnemy')]

    def tick(dt, wanted=(11,)):
        clock[0] += dt
        cs._sync_marks(set(wanted))
    try:
        cs._lit.clear()
        tick(0.0)
        tick(0.2)  # горит, до следующей вспышки рано
        if pl.calls != [(101, 'highlight')] + pulse:
            res.fail('clear_shot: clear enemy must light up and flash once, got %r' % (pl.calls,))
        tick(cs._PULSE_EVERY)
        if pl.calls[3:] != pulse:
            res.fail('clear_shot: enemy icon must pulse (spotted flash) while clear: %r' % (pl.calls,))
        if any(c[1] == 'unhighlight' for c in pl.calls):
            res.fail('clear_shot: light must stay on while the line of fire lasts: %r' % (pl.calls,))
        pl._entries[11] = _Entry(102, 'SPG')  # иконку пересоздали; арта — своя анимация
        tick(0.2)
        if pl.calls[-3:] != [(102, 'highlight'), (102, 'setAnimation', ''), (102, 'setAnimation', 'enemySPG')]:
            res.fail('clear_shot: re-created icon not lit again / SPG anim: %r' % (pl.calls,))
        tick(0.2, ())
        if pl.calls[-2:] != [(102, 'unhighlight'), (102, 'setAnimation', '')] or cs._lit:
            res.fail('clear_shot: lost line of fire must unlight the enemy: %r' % (pl.calls,))
        anims = set(c[2] for c in pl.calls if c[1] == 'setAnimation')
        if any(c[0] == 'addEntry' for c in pl.calls) or not anims <= set(['', 'firstEnemy', 'enemySPG']):
            res.fail('clear_shot: no ATTENTION entries / ally ping animations: %r' % (pl.calls,))
        tick(0.2)
        cs._clear_marks()
        if (102, 'unhighlight') not in pl.calls[-2:]:
            res.fail('clear_shot: battle end must unlight enemies: %r' % (pl.calls,))
    finally:
        cs._plugin = old_plugin
        cs._lit.clear()
        bw.time = old_time
        if old_entity is None:
            del bw.entity
        else:
            bw.entity = old_entity


def _check_dispersion(disp, stubs, res):
    gmc = stubs['AvatarInputHandler.gun_marker_ctrl']
    info = type('Info', (object,), {'size': 10.0, 'dualAccSize': 20.0})()
    aih = imp.new_module('aih_constants')
    aih.GUN_MARKER_MIN_SIZE = 32.0
    saved_aih = sys.modules.get('aih_constants')
    sys.modules['aih_constants'] = aih
    try:
        _check_dispersion_body(disp, gmc, info, aih, stubs, res)
    finally:
        if saved_aih is None:
            sys.modules.pop('aih_constants', None)
        else:
            sys.modules['aih_constants'] = saved_aih


def _check_dispersion_body(disp, gmc, info, aih, stubs, res):
    if not disp._patch():
        res.fail('dispersion: patch failed')
        return
    # 0.1.2: клиент не рисует круг меньше GUN_MARKER_MIN_SIZE — иначе сведённый круг как ванильный
    if abs(aih.GUN_MARKER_MIN_SIZE - 32.0 * disp._SIZE_MULT) > 1e-6:
        res.fail('dispersion: GUN_MARKER_MIN_SIZE %.2f not scaled (circle clamps at vanilla 32 px)'
                 % aih.GUN_MARKER_MIN_SIZE)
    disp._patch()
    k = disp._SIZE_MULT
    got = gmc._DefaultGunMarkerController()._getMarkerSize(info)
    if abs(got - 10.0 * k) > 1e-6:
        res.fail('dispersion: default reticle %.3f != %.3f' % (got, 10.0 * k))
    got = gmc._DualAccMarkerController()._getMarkerSize(info)
    if abs(got - 20.0 * k) > 1e-6:
        res.fail('dispersion: dual-accuracy reticle %.3f != %.3f (not shrunk or shrunk twice)'
                 % (got, 20.0 * k))
    if gmc._SPGGunMarkerController()._getMarkerSize(info) != 10.0:
        res.fail('dispersion: SPG reticle must stay vanilla')
    # WG 2.4: САУ часто на DefaultGunMarkerController — тоже ваниль по тегу SPG
    if hasattr(disp, '_is_spg'):
        pl = stubs['BigWorld'].player()

        class _SpgType(object):
            tags = ('SPG',)

        class _SpgDescr(object):
            type = _SpgType()

        pl.getVehicleDescriptor = lambda: _SpgDescr()
        got = gmc._DefaultGunMarkerController()._getMarkerSize(info)
        if abs(got - 10.0) > 1e-6:
            res.fail('dispersion: SPG on DefaultGunMarker must stay vanilla, got %.3f' % got)
        try:
            del pl.getVehicleDescriptor
        except Exception:
            pass
    else:
        res.fail('dispersion: _is_spg missing (0.1.4+)')
    disp._unpatch()
    if gmc._DefaultGunMarkerController()._getMarkerSize(info) != 10.0:
        res.fail('dispersion: unpatch did not restore')
    if aih.GUN_MARKER_MIN_SIZE != 32.0:
        res.fail('dispersion: unpatch did not restore GUN_MARKER_MIN_SIZE')


def _check_responsive(stubs, res, lesta=False):
    """Быстрый отклик: маркер и размер круга — каждый кадр, сервер/синхронизация — 10 Гц.

    lesta=True — клиент «Мира танков» 1.46: __getGunMarkerPosition (кортеж), updateClientGunMarker на 5
    аргументов, угол башни только в __turretYaw."""
    tag = 'responsive(lesta)' if lesta else 'responsive'
    import collections
    bw = stubs['BigWorld']
    clock = [100.0]
    old_time = bw.time
    bw.time = lambda: clock[0]
    consts = imp.new_module('constants')
    consts.SERVER_TICK_LENGTH = 0.1
    replay_mod = imp.new_module('BattleReplay')
    replay_mod.g_replayCtrl = type('R', (object,), {'isPlaying': False})()
    av_mod = imp.new_module('Avatar')
    vgr_mod = imp.new_module('VehicleGunRotator')
    Info = collections.namedtuple('Info', 'position direction size')

    class PlayerAvatar(object):
        def __init__(self):
            self.disp_calls = []

        def getOwnVehicleShotDispersionAngle(self, turretRotationSpeed, withShot=0):
            self.disp_calls.append((turretRotationSpeed, withShot))
            return [0.001 * (1.0 + turretRotationSpeed), 0.0, 0.0, 0.0]

    class VehicleGunRotator(object):
        __ROTATION_TICK_LENGTH = 0.1
        __INSUFFICIENT_TIME_DIFF = 0.02

        def __init__(self, avatar):
            self._avatar = avatar
            self.__clientMode = True
            self.__dispersionAngles = [0.0] * 4
            self.__gunIndex = 0
            self.__targetLastShotPoint = False
            self.__lastShotPoint = None
            self.__markerInfo = None
            if lesta:
                self.__turretYaw = 0.0
            else:
                self.turretYaw = 0.0
            self.desired = None
            self.sent, self.scheduled, self.full, self.syncs = [], [], 0, 0

        def tick(self):
            self.__onTick()

        def __onTick(self):  # порядок как в клиенте 2.4.1
            self.scheduled.append(self.__ROTATION_TICK_LENGTH)
            self.__updateShotPointOnServer(self.desired)
            if lesta:
                self.__turretYaw = self.__syncWithServerTurretYaw(self.__turretYaw + 0.01)
            else:
                self.turretYaw = self.__syncWithServerTurretYaw(self.turretYaw + 0.01)
            self.__dispersionAngles = self._avatar.getOwnVehicleShotDispersionAngle(5.0)
            self.__updateGunMarker()

        def __updateShotPointOnServer(self, shotPoint):
            self.sent.append(shotPoint)

        def __syncWithServerTurretYaw(self, yaw):
            self.syncs += 1
            return yaw

        def __updateGunMarker(self, forceRelaxTime=None):
            self.full += 1

        if lesta:
            def __getGunMarkerPosition(self, shotPos, shotVec, disp):
                return shotPos, shotVec, disp[0], disp[0], 0.0, 0.0, None
        else:
            def __getGunMarkerInfo(self, shotPos, shotVec, disp, gunIndex):
                return Info(shotPos, shotVec, disp[0])

            def __getSupportMarkersInfo(self):
                return None

        def getCurShotPosition(self):
            return (_V(0.0, 2.0, 3.0), _V(0.0, 0.0, 1.0))

    class _IH(object):
        def __init__(self):
            self.ctrl = type('C', (object,), {'_gunMarker': object()})()
            self.updates = []

        def updateClientGunMarker(self, *a):
            # WG: (info, support, relax); Lesta: (pos, dir, (size, ideal), relax, collData)
            if len(a) != (5 if lesta else 3):
                res.fail(tag + ': updateClientGunMarker called with %d args' % len(a))
            self.updates.append(a[3] if lesta else a[2])

        def updateDualAccGunMarker(self, *a):
            pass

    av_mod.PlayerAvatar = PlayerAvatar
    vgr_mod.VehicleGunRotator = VehicleGunRotator
    saved = dict((n, sys.modules.get(n)) for n in ('constants', 'BattleReplay', 'Avatar', 'VehicleGunRotator'))
    sys.modules.update({'constants': consts, 'BattleReplay': replay_mod,
                        'Avatar': av_mod, 'VehicleGunRotator': vgr_mod})
    orig_tick = VehicleGunRotator.__dict__['_VehicleGunRotator__onTick']
    try:
        rr = _load('mod_wormuzz_responsive_reticle', 'wormuzz_responsive_reticle')
        av = PlayerAvatar()
        av.inputHandler = _IH()
        veh = type('V', (object,), {'typeDescriptor': type('T', (object,), {'hasDualAccuracy': False})()})()
        av.getVehicleAttached = lambda: veh
        rot = VehicleGunRotator(av)
        av.gunRotator = rot
        logs = []
        rr._info = logs.append
        rr._REPORT_AFTER = 0.5
        rr.init()
        for i in range(100):  # 1 c на 100 к/с, точка мыши меняется каждый кадр
            clock[0] += 0.01
            rot.desired = _V(float(i), 0.0, 100.0)
            rot.tick()
        if not all(t == 0.001 for t in rot.scheduled[1:]):
            res.fail(tag + ': tick not boosted to 1 ms in client reticle')
        if not 9 <= len(rot.sent) <= 11:
            res.fail(tag + ': server shot point sent %d/s (must stay ~10 like vanilla)' % len(rot.sent))
        if not 9 <= rot.syncs <= 11:
            res.fail(tag + ': turret server sync %d/s (must stay ~10)' % rot.syncs)
        if not 9 <= rot.full <= 11 or not 85 <= len(av.inputHandler.updates) <= 91:
            res.fail(tag + ': marker full=%d fast=%d (want ~10 vanilla + ~90 fast)' % (
                rot.full, len(av.inputHandler.updates)))
        if any(r != 0.001 for r in av.inputHandler.updates):
            res.fail(tag + ': fast marker relax time must be 1 ms')
        normal = [c for c in av.disp_calls if not c[1]]
        if len(normal) < 95:
            res.fail(tag + ': circle size recomputed %d/s (want every frame, ~100)' % len(normal))
        speeds = [c[0] for c in normal[20:]]
        # башня 0.01 рад за кадр = 1 рад/с; ванильный аргумент 5.0 — должен замениться средним за 0.1 с
        if not speeds or max(abs(s - 1.0) for s in speeds) > 0.15:
            res.fail(tag + ': dispersion turret speed must be the 0.1 s average (~1.0), got %s'
                     % (sorted(set(round(s, 2) for s in speeds))[:5],))
        report = [m for m in logs if 'fast reticle ON' in m]
        if not report:
            res.fail(tag + ': no "fast reticle ON" line for game.log')
        else:
            import re
            m = re.search(r'marker (\d+)/s', report[0])
            if not m or int(m.group(1)) < 90:
                res.fail(tag + ': report must show ~100 marker updates/s: %s' % report[0])
        n0 = len(av.disp_calls)
        av.getOwnVehicleShotDispersionAngle(0.0, 1)
        clock[0] += 0.01
        rot.tick()
        if len(av.disp_calls) != n0 + 2 or av.disp_calls[n0][1] != 1:
            res.fail(tag + ': after-shot dispersion must pass through and refresh at once')
        replay_mod.g_replayCtrl.isPlaying = True
        sent0 = len(rot.sent)
        for _ in range(3):
            clock[0] += 0.01
            rot.tick()
        if rot.scheduled[-1] != 0.1 or len(rot.sent) != sent0 + 3:
            res.fail(tag + ': replay must run vanilla tick (0.1 s, no throttling)')
        rr.fini()
        if VehicleGunRotator.__dict__['_VehicleGunRotator__onTick'] is not orig_tick:
            res.fail(tag + ': fini did not restore VehicleGunRotator')
        if 'getOwnVehicleShotDispersionAngle' in PlayerAvatar.__dict__ and \
                getattr(PlayerAvatar.__dict__['getOwnVehicleShotDispersionAngle'], 'wormuzz_responsive', False):
            res.fail(tag + ': fini did not restore PlayerAvatar dispersion')
    finally:
        bw.time = old_time
        for n, m in saved.items():
            if m is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = m


def _check_responsive_lesta(stubs, res):
    _check_responsive(stubs, res, lesta=True)


def _check_dispersion_lesta(res):
    """Lesta 1.46: размер в _DefaultGunMarkerController.update(..., sizeVector=(size, ideal), ...); DualAcc наследует."""
    gmc = imp.new_module('AvatarInputHandler.gun_marker_ctrl')

    class _DefaultGunMarkerController(object):
        def update(self, markerType, pos, direction, sizeVector, relaxTime, collData):
            self.got = sizeVector

    class _DualAccMarkerController(_DefaultGunMarkerController):
        pass

    class _SPGGunMarkerController(object):
        def update(self, markerType, pos, direction, sizeVector, relaxTime, collData):
            self.got = sizeVector

    gmc._DefaultGunMarkerController = _DefaultGunMarkerController
    gmc._DualAccMarkerController = _DualAccMarkerController
    gmc._SPGGunMarkerController = _SPGGunMarkerController
    aih_pkg = imp.new_module('AvatarInputHandler')
    aih_pkg.gun_marker_ctrl = gmc
    aih = imp.new_module('aih_constants')
    aih.GUN_MARKER_MIN_SIZE = 32.0
    names = ('AvatarInputHandler', 'AvatarInputHandler.gun_marker_ctrl', 'aih_constants')
    saved = dict((n, sys.modules.get(n)) for n in names)
    sys.modules.update({'AvatarInputHandler': aih_pkg, 'AvatarInputHandler.gun_marker_ctrl': gmc, 'aih_constants': aih})
    try:
        path = os.path.join(REPO_ROOT, 'wormuzz_dispersion', _MODS, 'mod_wormuzz_dispersion.py')
        disp = imp.load_source('wormuzz_qa_reticle_dispersion_lesta', path)
        if not disp._patch():
            res.fail('dispersion(lesta): patch failed')
            return
        k = disp._SIZE_MULT

        def size(cls):
            c = cls()
            c.update(0, None, None, (10.0, 8.0), 0.1, None)
            return c.got

        got = size(_DefaultGunMarkerController)
        if abs(got[0] - 10.0 * k) > 1e-6 or abs(got[1] - 8.0 * k) > 1e-6:
            res.fail('dispersion(lesta): default circle %s != (%.3f, %.3f)' % (got, 10.0 * k, 8.0 * k))
        got = size(_DualAccMarkerController)
        if abs(got[0] - 10.0 * k) > 1e-6:
            res.fail('dispersion(lesta): dual-accuracy circle %.3f (not shrunk or shrunk twice)' % got[0])
        if size(_SPGGunMarkerController) != (10.0, 8.0):
            res.fail('dispersion(lesta): SPG reticle must stay vanilla')
        if abs(aih.GUN_MARKER_MIN_SIZE - 32.0 * k) > 1e-6:
            res.fail('dispersion(lesta): GUN_MARKER_MIN_SIZE not scaled')
        disp._unpatch()
        if size(_DefaultGunMarkerController) != (10.0, 8.0) or aih.GUN_MARKER_MIN_SIZE != 32.0:
            res.fail('dispersion(lesta): unpatch did not restore')
    finally:
        for n, m in saved.items():
            if m is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = m
        sys.modules.pop('wormuzz_qa_reticle_dispersion_lesta', None)


def run_reticle_qa():
    res = QAResult('reticle')
    saved = dict((n, sys.modules.get(n)) for n in _STUB_NAMES)
    stubs = _make_stubs()
    sys.modules.update(stubs)
    try:
        try:
            ne = _load('mod_wormuzz_no_elevate', 'wormuzz_no_elevate')
            br = _load('mod_wormuzz_ballistic_reticle', 'wormuzz_ballistic_reticle')
            br._LOGFILE = os.devnull
            cs = _load('mod_wormuzz_clear_shot', 'wormuzz_clear_shot')
            disp = _load('mod_wormuzz_dispersion', 'wormuzz_dispersion')
        except Exception as ex:
            res.fail('reticle mods import: %s' % ex)
            return res
        for fn, args in (
                (_check_no_elevate, (ne, stubs, res)),
                (_check_ballistic, (br, stubs, res)),
                (_check_stack, (ne, br, stubs, res)),
                (_check_clear_shot, (cs, stubs, res)),
                (_check_dispersion, (disp, stubs, res)),
                (_check_responsive, (stubs, res)),
                (_check_responsive_lesta, (stubs, res)),
                (_check_dispersion_lesta, (res,))):
            try:
                fn(*args)
            except Exception as ex:
                res.fail('%s crashed: %s' % (fn.__name__, ex))
    finally:
        for n, mod in saved.items():
            if mod is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = mod
        for n in list(sys.modules):
            if n.startswith('wormuzz_qa_reticle_'):
                sys.modules.pop(n, None)
    return res


if __name__ == '__main__':
    r = run_reticle_qa()
    print('reticle QA:', r.status())
    for c in r.critical:
        print('  FAIL:', c)
    sys.exit(1 if r.critical else 0)
