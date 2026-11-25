# -*- coding: utf-8 -*-
"""Ne zadirat pushku na blizkie doma/steny (WG / Lesta, py2.7) - wormuZZ.

Vanilla: luch pricela bet v stenu v 10-40 m -> pushka podnimaetsya v dom.
Mod: korotkiy udar v STATICHESKUYU MODEL (dom/stena/kamen) s podyomom vyshe
dula zamenyaem tochkoj vdol kursa kamery na rabochej distancii pod TEKUSHCHIM
uglom stvola - ne zadiraetsya i ne opuskaetsya.

0.1.12: SAU/SPG — vanilla vsegda. V arkade arty no_elevate glushil tochku (aim_d=50,
  pitch latch) i lomал pricel — v game.log spsf_arcade na SPG.
0.1.11: komfort arkady — suppress tol'ko pri yavnom podyome (ARCADE_ELEVATE_Y≈1 m)
  i ne pri sil'nom naklone stvola vniz; mikro-elev 0.25–0.6 m bol'she ne uvozit tochku
  na 50 m (po logu ~polovina spsf_arcade byla «lozhnaya»).
0.1.10: arkada + suppress — tochka ne na last_far/180–400 m (stvol zadiralsya, snaryad
  uletal vyshe/nizhe pricela), a na ARCADE_AIM_M (~50 m), kak ploskaya zona klienta.
0.1.9: arkada snova glushit zadiranie, no tolko < ARCADE_NEAR_M (25 m) — nizhe zony
  ploskoy tochki klienta (~40-50 m). Spor na granice NEAR_M bolshe ne dergaet pricel.
0.1.8: arkada - vanilla. U klienta tam svoya zashchita: ArcadeCamera.__adjustMinDistForShotPointCalc
  -> aimingSystem.setMinDistanceForShotPointCalc(kamera->tank + 50 m), blizhe - "ploskaya"
  tochka vmesto steny. Eta tochka lezhit v ~40-50 m ot pushki, rovno na granice NEAR_M:
  mod to derzhal stvol, to otdaval vanille - pricel prygal (v snayperskom - net, tam
  zashchity klienta net i mod nuzhen). Ctrl mode 'arcade' -> tochku ne trogaem.
0.1.7: ugol beryom ODIN raz v nachale epizoda u steny (zashchelka) ot OSNOVANIYA
  stvola: getCurShotPosition()[0] = bashnya * (turret.gunPosition + gun.shotOffset),
  ot naklona pushki ne zavisit - eto ne konchik dula. V 0.1.6 ugol chitali kazhdyy
  kadr: kachka korpusa i popravka na padenie snaryada (getShotAngles ballistichen)
  dvigali pricel vverh-vniz. Tochka - na traektorii snaryada pod etim uglom, chtoby
  pushka ne podnimalas' na popravku. Daleko / vanilla - zashchelka snimaetsya.
  Lesta: BigWorld.collideSegment (bez wg_) - ran'she zond rel'efa padal, mod spal.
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

_VERSION = '0.1.13'
_log = logging.getLogger('wormuzz.no_elevate')

# Blizhe etogo - kandidat na stenu/dom, ne cel na distancii (snayper).
NEAR_M = 40.0
# Arkada: klient sam stavit ploskuyu tochku ~40-50 m. My lezem tol'ko blizhe,
# inache spor s vanillyu = dergan'e pricela na kamni/steny.
ARCADE_NEAR_M = 25.0
# Arkada: kuda stavit' tochku vmesto steny (ne last_far — inache ugol na 300–400 m).
ARCADE_AIM_M = 50.0
# Minimalnyy podyom tochki navodki nad dulom, m (zadiranie) — snayper.
ELEVATE_Y = 0.25
# Arkada: vyshe — inache mikro-kasanie steny (0.3 m) ryvkom uvodit tochku na 50 m.
ARCADE_ELEVATE_Y = 1.0
# Arkada: sil'nee naklon vniz — vanilla (tochka na 50 m «pod zemlyu» lomaet oshchushchenie).
ARCADE_PITCH_MIN = -0.08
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
# Ugol, zafiksirovannyy na tekushchiy epizod u steny (None - epizoda net).
_hold_pitch = None
_hold_src = 'flat'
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
    """Mirovaya tochka OSNOVANIYA stvola (tsapfa, otkuda vyhodit dulo) ili None.

    getCurShotPosition()[0] = matrica bashni * (turret.gunPosition + gun.shotOffset):
    naklon pushki krutit tol'ko vektor, tochka na meste - ne konchik dula. Ot neyo
    zhe klient i server schitayut ugly (getShotAngles). node('gun') - tot zhe sharnir.
    __gunPosition / typeDescriptor.activeGunShotPosition - LOKALNYY ofset
    bashni, ne mirovaya tochka. Koordinaty korpusa / kamery tozhe ne podhodyat.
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


def _shot_ballistics(rotator, player):
    """(skorost', gravitaciya) snaryada ili None - dlya tochki na traektorii."""
    try:
        v = rotator.getCurShotPosition()[1]
        speed = (v.x * v.x + v.y * v.y + v.z * v.z) ** 0.5
        descr = None
        fn = getattr(player, 'getVehicleDescriptor', None)
        if callable(fn):
            descr = fn()
        if descr is None:
            descr = getattr(player, 'vehicleTypeDescriptor', None)
        g = float(descr.shot.gravity)
    except Exception:
        return None
    if speed < 1.0 or g <= 0.0:
        return None
    return speed, g


def _drop_m(aim_d, pitch, ballistics):
    """Na skol'ko snaryad pod uglom pitch opustitsya na gorizontali aim_d, m."""
    if not ballistics:
        return 0.0
    speed, g = ballistics
    vh = speed * math.cos(pitch)
    if vh < 1.0:
        return 0.0
    t = aim_d / vh
    return 0.5 * g * t * t


def _pitch_of(ref, sp):
    h = ((sp.x - ref.x) ** 2 + (sp.z - ref.z) ** 2) ** 0.5
    return math.atan2(sp.y - ref.y, h) if h > 0.01 else None


def _ctrl_mode(player):
    ih = getattr(player, 'inputHandler', None)
    return getattr(ih, 'ctrlModeName', None) if ih is not None else None


def _is_arcade(player):
    """True для аркады (строка / enum / *arcade*)."""
    m = _ctrl_mode(player)
    if m is None:
        return False
    try:
        s = unicode(m).lower()
    except Exception:
        try:
            s = str(m).lower()
        except Exception:
            return False
    if s == 'arcade' or s.endswith('arcade'):
        return True
    try:
        from constants import CTRL_MODE_NAMES
        return m == getattr(CTRL_MODE_NAMES, 'ARCADE', None)
    except Exception:
        return False


def _vehicle_tags(player):
    if player is None:
        return ()
    descrs = []
    try:
        fn = getattr(player, 'getVehicleDescriptor', None)
        if callable(fn):
            descrs.append(fn())
    except Exception:
        pass
    try:
        descrs.append(getattr(player, 'vehicleTypeDescriptor', None))
    except Exception:
        pass
    try:
        vid = getattr(player, 'playerVehicleID', None)
        if vid:
            ent = BigWorld.entity(vid)
            descrs.append(getattr(ent, 'typeDescriptor', None))
    except Exception:
        pass
    for descr in descrs:
        tags = getattr(getattr(descr, 'type', None), 'tags', None) or ()
        if tags:
            return tags
    return ()


def _is_spg(player):
    """САУ: тег SPG или strategic — прицел арты не трогаем вообще."""
    tags = _vehicle_tags(player)
    if 'SPG' in tags or 'spg' in tags:
        return True
    m = _ctrl_mode(player)
    if m is None:
        return False
    try:
        s = unicode(m).lower()
    except Exception:
        try:
            s = str(m).lower()
        except Exception:
            return False
    return 'strategic' in s or s.endswith('spg') or s == 'spg'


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


def _collide_fn():
    """WG: wg_collideSegment; Lesta: collideSegment (ta zhe signatura i flagi)."""
    return getattr(BigWorld, 'wg_collideSegment', None) or getattr(BigWorld, 'collideSegment', None)


def _terrain_y(x, y, z):
    """Vysota heightmap v [y-PROBE, y+PROBE] (bez domov/kamney) ili None."""
    import Math
    fn = _collide_fn()
    if fn is None:
        raise AttributeError('no collideSegment')
    res = fn(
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


def _log_suppress(d, elev, aim_d, via, pitch=None, src='flat', drop=0.0):
    global _last_suppress_log
    now = _now()
    if now and (now - _last_suppress_log) < _LOG_SUPPRESS_EVERY:
        return
    _last_suppress_log = now
    _info('suppress via=%s d=%.1f elev=%.2f -> hold pitch=%.1f deg (%s) aim_d=%.0f drop=%.2f' % (
        via, d, elev, math.degrees(pitch or 0.0), src, aim_d, drop))


def _log_keep_terrain(d, elev):
    global _last_keep_log
    now = _now()
    if now and (now - _last_keep_log) < _LOG_SUPPRESS_EVERY:
        return
    _last_keep_log = now
    _info('keep terrain d=%.1f elev=%.2f (vanilla)' % (d, elev))


def _release(sp):
    """Tochka ne nasha (vanilla / daleko) - zashchelku ugla snimaem."""
    global _hold_pitch
    _hold_pitch = None
    return sp


def _fix_shot_point(ref, sp, via='spsf', pitch=None, ballistics=None):
    """Korotkiy podyom v model' -> tochka vdol' kursa kamery pod uglom stvola.

    ref - osnovanie stvola. pitch - tekushchiy ugol stvola (rad); beryom ego odin raz
    na epizod u steny i derzhim (kachka i popravka na padenie ego ne sdvigayut).
    None -> poslednij ugol do prepyatstviya, net i ego -> gorizont.
    ballistics=(skorost', gravitaciya) -> tochka na traektorii: pushka ostayotsya pod
    etim uglom, a ne podnimaetsya na popravku. Ne zadiraem i ne opuskaem."""
    global _last_far, _last_far_pitch, _hold_pitch, _hold_src
    if ref is None or not _is_vec3(sp):
        return _release(sp)
    d = _dist(ref, sp)
    try:
        player = BigWorld.player()
    except Exception:
        player = None
    # САУ — только ваниль (иначе aim_d=50 в аркаде ломает навесной прицел).
    if _is_spg(player):
        return _release(sp)
    arcade = _is_arcade(player) if player is not None else False
    # Arkada: ne lezem v zonu ploskoy tochki klienta (~40-50 m) — spor = dergan'e.
    near_lim = ARCADE_NEAR_M if arcade else NEAR_M
    if d >= near_lim:
        _last_far = d
        _last_far_pitch = _pitch_of(ref, sp)
        return _release(sp)
    if d < 0.5:
        return _release(sp)
    elev = sp.y - ref.y
    elev_need = ARCADE_ELEVATE_Y if arcade else ELEVATE_Y
    # Ne zadiraet - zemlya / nizkaya tochka / mikro-kasanie v arkade.
    if elev < elev_need:
        return _release(sp)
    if player is None:
        return _release(sp)
    if _enemy_target_near(player, near_lim):
        return _release(sp)
    # Holm / dyuna / sklon - vanilla; tolko doma/steny/kamni.
    if not _terrain_api_ok(player):
        return _release(sp)
    if _on_terrain(sp):
        _log_keep_terrain(d, elev)
        return _release(sp)
    direction, _n = _cam_dir()
    if direction is None:
        return _release(sp)
    # Tolko XZ: Y kamery v nebo = beskonechnoe zadiranie.
    hx = float(direction.x)
    hz = float(direction.z)
    hn = (hx * hx + hz * hz) ** 0.5
    if hn < 0.01:
        return _release(sp)
    if arcade:
        # Kak ploskaya zona klienta: ne tyanut' na last_far (snaryad «ne tuda»).
        aim_d = ARCADE_AIM_M
        # Sil'nyy naklon vniz: 50 m vpered «v zemlyu» huzhe, chem vanilla.
        if pitch is not None and pitch < ARCADE_PITCH_MIN:
            return _release(sp)
        if pitch is None and _hold_pitch is not None and _hold_pitch < ARCADE_PITCH_MIN:
            return _release(sp)
    else:
        aim_d = _last_far if _last_far >= NEAR_M else DEFAULT_AIM_M
    s = aim_d / hn
    if _hold_pitch is None:
        if pitch is not None:
            _hold_pitch, _hold_src = pitch, 'barrel'
        elif _last_far_pitch is not None:
            _hold_pitch, _hold_src = _last_far_pitch, 'last'
        else:
            _hold_pitch, _hold_src = 0.0, 'flat'
        _hold_pitch = max(PITCH_MIN, min(PITCH_MAX, _hold_pitch))
    held = _hold_pitch
    drop = _drop_m(aim_d, held, ballistics)
    import Math
    out = Math.Vector3(ref.x + hx * s, ref.y + math.tan(held) * aim_d - drop, ref.z + hz * s)
    _log_suppress(d, elev, aim_d, via + ('_arcade' if arcade else ''), held, _hold_src, drop)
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
        return _fix_shot_point(_gun_ref(rot, player), p, via='spsf', pitch=_barrel_pitch(rot),
                               ballistics=_shot_ballistics(rot, player))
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
    # САУ — вообще без обёртки (ванильный прицел).
    if _is_spg(player):
        _uninstall(rot)
        return True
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
    fn = _collide_fn()
    _info('init v%s NEAR=%.0f ARCADE_NEAR=%.0f ARCADE_AIM=%.0f ELEV_Y=%.2f ARCADE_ELEV=%.1f hold=latch ref=gun_base spsf=1 terrain_skip=1 arcade=close_only collide=%s' % (
        _VERSION, NEAR_M, ARCADE_NEAR_M, ARCADE_AIM_M, ELEVATE_Y, ARCADE_ELEVATE_Y,
        getattr(fn, '__name__', None) if fn is not None else 'none'))
    try:
        BigWorld.callback(1.0, _tick)
    except Exception:
        _tick()


def fini():
    global _running, _initialized, _last_far, _last_far_pitch, _hold_pitch
    _running = False
    _initialized = False
    _last_far = 0.0
    _last_far_pitch = None
    _hold_pitch = None
    try:
        rot = getattr(BigWorld.player(), 'gunRotator', None)
        if rot is not None:
            _uninstall(rot)
    except Exception:
        pass
    _info('fini')
