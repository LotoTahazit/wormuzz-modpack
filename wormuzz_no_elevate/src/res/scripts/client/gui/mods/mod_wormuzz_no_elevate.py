# -*- coding: utf-8 -*-
"""Ne zadirat pushku na blizkie doma/steny (WG / Lesta, py2.7) - wormuZZ.

Vanilla: luch pricela bet v stenu v 10-40 m -> pushka podnimaetsya v dom.
Mod: korotkiy udar v STATICHESKUYU MODEL (dom/stena/kamen) s podyomom vyshe
dula zamenyaem tochkoj vdol kursa kamery na rabochej distancii pod TEKUSHCHIM
uglom stvola - ne zadiraetsya i ne opuskaetsya.

0.1.6: derzhim tekushchiy ugol stvola (vektor vystrela getCurShotPosition()[1]),
  a ne gorizont na vysote dula: ran'she pushku, smotrevshuyu vverh (cel' na holme,
  pod'em dorogi), prinuditel'no opuskalo do gorizonta. Net vektora -> poslednij
  ugol do prepyatstviya, sovsem nichego -> gorizont (kak 0.1.5).
0.1.5: obyortka gunRotator.shotPointSourceFunctor (instans, kazhdyy boy).
  VehicleGunRotator.__onTick: shotPoint = functor() -> __updateShotPointOnServer
  -> updateRotationAndGunMarker. V 0.1.3/0.1.4 patchili updateRotationAndGunMarker
  POSLE otpravki na server: menyalsya tolko klientskiy pricel/model', a server
  (i snaryad) shli v staruyu tochku. Functor - edinstvennoe mesto, kotoroe vidyat oba.
  setShotPosition ne patchim (tam shotPos = DULO, server marker).
0.1.4: ref dula = mirovaya tochka (getCurShotPosition / node gun); rel'ef
  (heightmap: holmy, dyuny, sklony) NE trogaem - tolko modeli; NEAR 40 m.
  Net dula / proverki rel'efa -> vanilla.

Cepochka functor: kazhdaya obyortka wormuZZ hranit vnutrenniy v _wormuzz_inner i
metku; stavim, tolko esli nashey metki v cepochke net (poryadok s ballistikoy
ne vazhen, cepochka ne rastyot).

Vrazheskuyu tehniku vblizi ne trogaem. Ne fiksacija E / ne ballistika.
"""
from __future__ import print_function

import logging
import math
import BigWorld

_VERSION = '0.1.6'
_log = logging.getLogger('wormuzz.no_elevate')

# Blizhe etogo - kandidat na stenu/dom, ne cel na distancii.
NEAR_M = 40.0
# Minimalnyy podyom tochki navodki nad dulom, m (zadiranie).
ELEVATE_Y = 0.25
# Esli eshchyo ne bylo dalney tochki - kuda smotret po gorizontu.
DEFAULT_AIM_M = 180.0
# Vertikalnyy zond rel'efa vokrug tochki pricela, m.
TERRAIN_PROBE_M = 3.0
# Tochka v predelah etogo ot heightmap = zemlya, ne model.
TERRAIN_EPS_M = 1.0
# wg_collideSegment(..., 128, 8) = tolko rel'ef (kak AimingSystems.__collideTerrainOnly).
_TERRAIN_FLAGS = (128, 8)
_TERRAIN_RECHECK_S = 1.0
PERIOD = 0.5
_LOG_SUPPRESS_EVERY = 2.0
# Metka nashey obyortki i ssylka na vnutrenniy functor (obshchaya s ballistikoy).
_MARK = 'wormuzz_no_elevate_spsf'
_INNER = '_wormuzz_inner'
_CHAIN_MAX = 32

# Ugol stvola, kotoryy derzhim, rad (mir): ne zadirat' vyshe/nizhe razumnogo.
PITCH_MIN = -0.35
PITCH_MAX = 0.6

_initialized = False
_running = False
_last_far = 0.0
_last_far_pitch = None
_last_suppress_log = 0.0
_last_keep_log = 0.0
# None = ne provereno, True = zond rel'efa rabotaet, False = API slomano.
_terrain_api = None
_terrain_check_t = 0.0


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


def _now():
    try:
        return BigWorld.time()
    except Exception:
        return 0.0


def _gun_ref(rotator, player=None):
    """Mirovaya tochka dula ili None.

    __gunPosition / typeDescriptor.activeGunShotPosition - LOKALNYY ofset
    bashni, ne mirovaya tochka. Koordinaty korpusa / kamery tozhe ne dulo.
    """
    if rotator is not None:
        fn = getattr(rotator, 'getCurShotPosition', None)
        if callable(fn):
            try:
                p = fn()[0]
                if _is_vec3(p):
                    return p
            except Exception:
                pass
        for name in ('_VehicleGunRotator__startPoint', 'startPoint', '_startPoint'):
            p = getattr(rotator, name, None)
            if _is_vec3(p):
                return p
    if player is None:
        try:
            player = BigWorld.player()
        except Exception:
            player = None
    vehicle = getattr(player, 'vehicle', None) if player is not None else None
    if vehicle is not None:
        try:
            import Math
            node = vehicle.appearance.compoundModel.node('gun')
            p = Math.Matrix(node).translation
            if _is_vec3(p):
                return p
        except Exception:
            pass
    return None


def _barrel_pitch(rotator):
    """Tekushchiy ugol stvola (rad, mir) po vektoru vystrela ili None."""
    fn = getattr(rotator, 'getCurShotPosition', None) if rotator is not None else None
    if not callable(fn):
        return None
    try:
        v = fn()[1]
        if not _is_vec3(v):
            return None
        h = (v.x * v.x + v.z * v.z) ** 0.5
        if h < 0.01:
            return None
        return math.atan2(v.y, h)
    except Exception:
        return None


def _pitch_of(ref, sp):
    h = ((sp.x - ref.x) ** 2 + (sp.z - ref.z) ** 2) ** 0.5
    return math.atan2(sp.y - ref.y, h) if h > 0.01 else None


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


def _terrain_y(x, y, z):
    """Vysota heightmap v [y-PROBE, y+PROBE] (bez domov/kamney) ili None."""
    import Math
    res = BigWorld.wg_collideSegment(
        BigWorld.player().spaceID,
        Math.Vector3(x, y + TERRAIN_PROBE_M, z),
        Math.Vector3(x, y - TERRAIN_PROBE_M, z),
        *_TERRAIN_FLAGS)
    if res is None:
        return None
    return float(res.closestPoint.y)


def _terrain_api_ok(player):
    """Zond rel'efa dolzhen nayti zemlyu pod svoim tankom, inache ne doveryaem."""
    global _terrain_api, _terrain_check_t
    if _terrain_api is not None:
        return _terrain_api
    now = _now()
    if now and (now - _terrain_check_t) < _TERRAIN_RECHECK_S:
        return False
    _terrain_check_t = now
    try:
        import Math
        base = Math.Matrix(player.getOwnVehicleMatrix()).translation
        y = _terrain_y(base.x, base.y, base.z)
    except Exception as ex:
        _terrain_api = False
        _info('terrain probe API fail (%s) -> flatten OFF' % ex)
        return False
    # Na mostu / v dome zemli pod tankom net - prosto proverim pozzhe.
    if y is not None and abs(y - base.y) <= 2.0:
        _terrain_api = True
        _info('terrain probe ok dy=%.2f' % (y - base.y))
        return True
    return False


def _on_terrain(sp):
    try:
        y = _terrain_y(sp.x, sp.y, sp.z)
    except Exception:
        return True
    return y is not None and abs(y - sp.y) <= TERRAIN_EPS_M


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


def _log_suppress(d, elev, aim_d, via, pitch=None, src='flat'):
    global _last_suppress_log
    now = _now()
    if now and (now - _last_suppress_log) < _LOG_SUPPRESS_EVERY:
        return
    _last_suppress_log = now
    _info('suppress via=%s d=%.1f elev=%.2f -> hold pitch=%.1f deg (%s) aim_d=%.0f' % (
        via, d, elev, math.degrees(pitch or 0.0), src, aim_d))


def _log_keep_terrain(d, elev):
    global _last_keep_log
    now = _now()
    if now and (now - _last_keep_log) < _LOG_SUPPRESS_EVERY:
        return
    _last_keep_log = now
    _info('keep terrain d=%.1f elev=%.2f (vanilla)' % (d, elev))


def _fix_shot_point(ref, sp, via='spsf', pitch=None):
    """Korotkiy podyom v model' -> tochka vdol' kursa kamery pod tekushchim uglom stvola.

    pitch - tekushchiy ugol stvola (rad); None -> poslednij ugol do prepyatstviya,
    net i ego -> gorizont na vysote dula. Ne zadiraem i ne opuskaem."""
    global _last_far, _last_far_pitch
    if ref is None or not _is_vec3(sp):
        return sp
    d = _dist(ref, sp)
    if d >= NEAR_M:
        _last_far = d
        _last_far_pitch = _pitch_of(ref, sp)
        return sp
    if d < 0.5:
        return sp
    elev = sp.y - ref.y
    # Ne zadiraet - zemlya / nizkaya tochka.
    if elev < ELEVATE_Y:
        return sp
    try:
        player = BigWorld.player()
    except Exception:
        player = None
    if player is None:
        return sp
    if _enemy_target_near(player, NEAR_M):
        return sp
    # Holm / dyuna / sklon - vanilla; tolko doma/steny/kamni.
    if not _terrain_api_ok(player):
        return sp
    if _on_terrain(sp):
        _log_keep_terrain(d, elev)
        return sp
    direction, _n = _cam_dir()
    if direction is None:
        return sp
    # Tolko XZ: Y kamery v nebo = beskonechnoe zadiranie.
    hx = float(direction.x)
    hz = float(direction.z)
    hn = (hx * hx + hz * hz) ** 0.5
    if hn < 0.01:
        return sp
    aim_d = _last_far if _last_far >= NEAR_M else DEFAULT_AIM_M
    s = aim_d / hn
    src = 'barrel'
    if pitch is None:
        pitch, src = (_last_far_pitch, 'last') if _last_far_pitch is not None else (0.0, 'flat')
    pitch = max(PITCH_MIN, min(PITCH_MAX, pitch))
    import Math
    out = Math.Vector3(ref.x + hx * s, ref.y + math.tan(pitch) * aim_d, ref.z + hz * s)
    _log_suppress(d, elev, aim_d, via, pitch, src)
    return out


def _chain_has(fn, mark):
    n = 0
    while fn is not None and n < _CHAIN_MAX:
        if getattr(fn, mark, False):
            return True
        fn = getattr(fn, _INNER, None)
        n += 1
    return False


def _shot_point_hook(p):
    if not _is_vec3(p):
        return p
    try:
        player = BigWorld.player()
        rot = getattr(player, 'gunRotator', None)
        return _fix_shot_point(_gun_ref(rot, player), p, via='spsf', pitch=_barrel_pitch(rot))
    except Exception:
        return p


def _install(rotator):
    """Obyortka istochnika tochki pricela: eyo poluchayut i server, i klient."""
    try:
        cur = rotator.shotPointSourceFunctor
    except Exception:
        return False
    if cur is None:
        return False
    if _chain_has(cur, _MARK):
        return True
    inner = cur

    def functor(*args, **kw):
        return _shot_point_hook(inner(*args, **kw))

    setattr(functor, _MARK, True)
    setattr(functor, _INNER, inner)
    try:
        rotator.shotPointSourceFunctor = functor
    except Exception:
        return False
    _info('shotPointSourceFunctor wrapped: %s' % type(rotator).__name__)
    return True


def _uninstall(rotator):
    """Snimaem, tolko esli nasha obyortka sverhu (chuzhuyu ne rvyom)."""
    try:
        cur = rotator.shotPointSourceFunctor
        if getattr(cur, _MARK, False):
            rotator.shotPointSourceFunctor = getattr(cur, _INNER, None)
    except Exception:
        pass


def _try_patch():
    try:
        player = BigWorld.player()
    except Exception:
        return False
    rot = getattr(player, 'gunRotator', None) if player is not None else None
    if rot is None:
        return False
    return _install(rot)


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
    _info('init v%s NEAR=%.0f ELEV_Y=%.2f hold_pitch=1 spsf=1 terrain_skip=1' % (
        _VERSION, NEAR_M, ELEVATE_Y))
    try:
        BigWorld.callback(1.0, _tick)
    except Exception:
        _tick()


def fini():
    global _running, _initialized, _last_far, _last_far_pitch
    _running = False
    _initialized = False
    _last_far = 0.0
    _last_far_pitch = None
    try:
        rot = getattr(BigWorld.player(), 'gunRotator', None)
        if rot is not None:
            _uninstall(rot)
    except Exception:
        pass
    _info('fini')
