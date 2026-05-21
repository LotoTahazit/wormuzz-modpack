# -*- coding: utf-8 -*-
"""HP над своей/наблюдаемой машиной: world→экран (аркада/снайпер) + HTML, стилистически ближе к маркерам XVM."""

import BigWorld
import Math
from helpers import dependency
from skeletons.account_helpers.settings_core import ISettingsCore

# Точка над корпусом (центр по X/Z — без смещения «на корму», из‑за него полоска уезжала вбок).
_LOCAL_MARK = Math.Vector3(0.0, 2.75, 0.0)
# Сдвиг якоря вверх (под блок «имя — полоска — цифра» как у маркеров).
_SCR_SHIFT_UP = 52
# Длина полоски в символах ━ (≈ ally healthBar по ширине).
_BAR_LEN = 22

_last_scr = None


def _scaled_wh():
    try:
        sc = dependency.instance(ISettingsCore).interfaceScale.get()
        return (
            max(1, int(BigWorld.screenWidth() / float(sc))),
            max(1, int(BigWorld.screenHeight() / float(sc))),
        )
    except Exception:
        return 1920, 1080


def _fallback_scr():
    sw, sh = _scaled_wh()
    return int(sw / 2), max(140, int(sh * 0.54) - _SCR_SHIFT_UP)


def _attached():
    p = getattr(BigWorld, 'player', lambda: None)()
    if p is None or not callable(getattr(p, 'getVehicleAttached', None)):
        return None
    return p.getVehicleAttached()


def _mh(v):
    m = getattr(v, 'maxHealth', None)
    if m:
        return int(m)
    try:
        m = v.typeDescriptor.maxHealth
        return int(m or 0)
    except (AttributeError, TypeError):
        return 0


def _vehicle_display_name(v):
    try:
        td = getattr(v, 'typeDescriptor', None)
        tp = getattr(td, 'type', None) if td else None
        nm = getattr(tp, 'shortUserString', '') or getattr(tp, 'userString', '')
        if not isinstance(nm, basestring):  # noqa: F821
            nm = str(nm)
        if len(nm) > 26:
            return nm[:24] + unichr(0x2026)
        return nm
    except Exception:
        return ''


def _camera_is_strategic(cam):
    if cam is None:
        return False
    nm = getattr(type(cam), '__name__', '') or ''
    for key in ('Strategic', 'Arty', 'SPG', 'Satellite', 'TopDown'):
        if key in nm:
            return True
    return False


def _world_marker(v):
    try:
        m = getattr(v, 'matrix', None)
        if m is not None:
            return Math.Matrix(m).applyPoint(_LOCAL_MARK)
    except Exception:
        pass
    try:
        mod = getattr(v, 'model', None)
        mm = getattr(mod, 'matrix', None)
        if mm is not None:
            return Math.Matrix(mm).applyPoint(_LOCAL_MARK)
    except Exception:
        pass
    return getattr(v, 'position', None)


def _read_clip(res):
    x = float(getattr(res, 'x', res[0]))
    y = float(getattr(res, 'y', res[1]))
    w = getattr(res, 'w', None)
    if w is None:
        return x, y, 1.0
    return x, y, float(w)


def _world_to_screen(world_pt):
    """Аркада/снайпер: P*V. Страт. вид: не доверяем — фиксированный fallback."""
    cam = getattr(BigWorld, 'camera', lambda: None)()
    if cam is None or world_pt is None:
        return None
    sw, sh = _scaled_wh()
    if _camera_is_strategic(cam):
        return int(sw * 0.5), max(120, int(sh * 0.56) - _SCR_SHIFT_UP)

    vw = getattr(cam, 'viewMatrix', None)
    pj = getattr(cam, 'projectionMatrix', None)
    if vw is None or pj is None:
        return None

    wx = float(getattr(world_pt, 'x', world_pt[0]))
    wy = float(getattr(world_pt, 'y', world_pt[1]))
    wz = float(getattr(world_pt, 'z', world_pt[2]))
    p3 = Math.Vector3(wx, wy, wz)

    chains = (
        # Нормальный порядок clip = P * V * v
        _chain_p_v(pj, vw),
        _chain_p_v(vw, pj),
    )

    v4 = Math.Vector4(wx, wy, wz, 1.0)
    for m in chains:
        for arg in (p3, v4):
            try:
                clip = m.applyPoint(arg)
                cx, cy, cw = _read_clip(clip)
                if abs(cw) < 1e-9:
                    continue
                ndcx, ndcy = cx / cw, cy / cw
                if ndcx != ndcx or ndcy != ndcy:
                    continue
                if abs(ndcx) > 3.5 or abs(ndcy) > 3.5:
                    continue
                for ysgn in (-1.0, 1.0):
                    sx = int(round((ndcx * 0.5 + 0.5) * sw))
                    sy = int(round((ysgn * ndcy * 0.5 + 0.5) * sh))
                    if not (0 <= sx < sw and 0 <= sy < sh):
                        continue
                    # Отсекаем «улет» вниз/угол (типичный мусор при неверной цепочке).
                    if sy > int(sh * 0.72) or sx < int(sw * 0.04) or sx > int(sw * 0.96):
                        continue
                    return sx, max(0, sy - _SCR_SHIFT_UP)
            except Exception:
                continue
    return None


def _chain_p_v(a, b):
    m = Math.Matrix(a)
    m.postMultiply(b)
    return m


def _hp_ratio_bar_fill_hex(h, mx):
    """Совпадает с colors.hp_ratio (формула процентов как у XVM)."""
    if mx <= 0:
        return '#44BB55'
    p = int(round(100.0 * float(h) / float(mx)))
    if p <= 25:
        return '#DD3333'
    if p <= 50:
        return '#FF8800'
    if p <= 75:
        return '#FFD520'
    return '#44BB55'


def _solid_hp_bar(h, mx):
    """Полоска ━: цвет заливки по % HP (как маркеры с {{c:hp-ratio}})."""
    ch = unichr(0x2501)
    n = max(12, _BAR_LEN)
    nf = max(0, min(n, int(round(n * float(h) / float(mx)))))
    nb = n - nf
    fg = _hp_ratio_bar_fill_hex(h, mx)
    bg = '#121712'
    return (
        u"<font face='Tahoma' size='10'>"
        u"<font color='%s'>%s</font>"
        u"<font color='%s'>%s</font>"
        u"</font>"
    ) % (fg, ch * nf, bg, ch * nb)


def _marker_diamond():
    """Ромб под полоской (Py2: не \\u в str — иначе в бою видно (u25BC))."""
    return u"<font face='Tahoma' size='12' color='#6FA86F'><b>%s</b></font>" % unichr(0x25C6)


def _screen_marker():
    global _last_scr
    v = _attached()
    if v is None:
        return None
    pt = _world_marker(v)
    scr = _world_to_screen(pt)
    if scr is not None:
        _last_scr = scr
        return scr
    if _last_scr is None:
        _last_scr = _fallback_scr()
    return _last_scr


@xvm.export('wormuzz.activeHpBar', deterministic=False)
def wormuzz_active_hp_bar(*_a, **_k):
    v = _attached()
    if v is None:
        return ''
    h = int(getattr(v, 'health', -1) or -1)
    if h <= 0:
        return ''
    m = _mh(v)
    if m <= 0:
        return ''
    h = max(0, min(h, m))
    bar = _solid_hp_bar(h, m)
    icon = _marker_diamond()
    fg_hp = _hp_ratio_bar_fill_hex(h, m)
    name = _vehicle_display_name(v)
    if isinstance(name, str):
        try:
            name = name.decode('utf-8')
        except Exception:
            pass
    if not name:
        return (
            u"<textformat leading='2' align='center'>"
            u"<font face='Tahoma' size='17' color='%s'><b><i>%d</i></b></font><br/>"
            u"%s<br/>"
            u"%s"
            u"</textformat>"
        ) % (fg_hp, h, bar, icon)
    return (
        u"<textformat leading='2' align='center'>"
        u"<font face='Tahoma' size='17' color='#52B870'><b>%s</b></font><br/>"
        u"<font face='Tahoma' size='17' color='%s'><b><i>%d</i></b></font><br/>"
        u"%s<br/>"
        u"%s"
        u"</textformat>"
    ) % (name, fg_hp, h, bar, icon)

@xvm.export('wormuzz.attach_hp_x', deterministic=False)
def wormuzz_attach_hp_x(*_a, **_k):
    s = _screen_marker()
    if s is None:
        return _fallback_scr()[0]
    return int(s[0])


@xvm.export('wormuzz.attach_hp_y', deterministic=False)
def wormuzz_attach_hp_y(*_a, **_k):
    s = _screen_marker()
    if s is None:
        return _fallback_scr()[1]
    return int(s[1])


