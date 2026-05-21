# -*- coding: utf-8 -*-
"""Тащометр: HP-нормированная шкала (своя живучесть = 1.0×HP); слово + плавный цвет + индикатор «×N.NHP»."""

from xfw import registerEvent
from xvm_actionscript import as_callback, as_event
import xvm_main.userprefs as userprefs
import xvm.total_Efficiency as te
from Avatar import PlayerAvatar
from Vehicle import Vehicle
from constants import VEHICLE_CLASSES

_LABELS = (
    'слабо', 'так себе', 'средне', 'неплохо', 'хорошо', 'отлично', 'великолепно',
)
# Нижние границы HP-эквивалентов для каждого слова (len == len(_LABELS)).
_EDGES = (0.0, 0.30, 0.70, 1.10, 1.50, 2.00, 2.70)
# Верх для нормировки цвета (eq, при котором цвет «упёрся» в максимум).
_EQ_MAX = 3.0

# Плавный путь по оттенкам: бордо → янтарь → лайм → морская волна
_STOPS = (
    (118, 48, 52),
    (168, 92, 58),
    (198, 148, 62),
    (152, 172, 82),
    (86, 178, 118),
    (52, 188, 168),
    (42, 202, 210),
)

# Позиция тащометра (смещение от правого/верхнего края — screenHAlign: right, screenVAlign: top)
_PREF_KEY = 'wormuzz/tach'
_DEFAULT_X = -118
_DEFAULT_Y = 24
_ON_TACH_MOVE = 'ON_TACH_MOVE'

_x = _DEFAULT_X
_y = _DEFAULT_Y
_drag = None  # режим stage: якорь сцены + стартовая позиция; иначе delta-как раньше
_max_hp = 1500  # fallback на случай отсутствия данных о живучести
_is_spg = False  # САУ: другая сумма в battleLabels + шкала «3 своих HP ≈ неплохо»
# Нижняя граница слова «неплохо» в _EDGES — 1.10; 3.0 HP-эквивалента по сумме САУ → туда же.
_SPG_EQ_FOR_TIER = 1.10 / 3.0


def _has_stage(data):
    return 'stageX' in data and 'stageY' in data


def _mouse_down(data):
    global _drag
    if data.get('buttonIdx', -1) != 0:
        return
    if _has_stage(data):
        _drag = {
            'mode': 'stage',
            'sx': int(data['stageX']),
            'sy': int(data['stageY']),
            'px': _x,
            'py': _y,
        }
    else:
        _drag = {'mode': 'delta', 'ref': data}


def _mouse_up(data):
    global _drag
    if data.get('buttonIdx', -1) == 0:
        _drag = None


def _mouse_move(data):
    global _x, _y, _drag
    if _drag is None:
        return
    if _drag.get('mode') == 'stage' and _has_stage(data):
        sx = int(data['stageX'])
        sy = int(data['stageY'])
        _x = _drag['px'] + (sx - _drag['sx'])
        _y = _drag['py'] + (sy - _drag['sy'])
    else:
        ref = _drag.get('ref')
        if ref is None:
            return
        _x += int(data['x']) - int(ref['x'])
        _y += int(data['y']) - int(ref['y'])
        _drag['ref'] = data
    as_event(_ON_TACH_MOVE)


# Регистрация на уровне модуля (на случай, если событие приходит ещё до боя)
as_callback('tach_mouseDown', _mouse_down)
as_callback('tach_mouseUp', _mouse_up)
as_callback('tach_mouseMove', _mouse_move)


# ── Сохранение / загрузка позиции + захват maxHealth своего танка ─────────

def _vehicle_is_spg(vehicle):
    try:
        tags = vehicle.typeDescriptor.type.tags
        cls = list(tags.intersection(VEHICLE_CLASSES))
        return bool(cls and cls[0] == 'SPG')
    except (AttributeError, TypeError):
        return False


@registerEvent(Vehicle, '_Vehicle__onAppearanceReady')
def _tach_on_appearance_ready(self, appearance):
    global _x, _y, _max_hp, _is_spg
    if self.isPlayerVehicle:
        _is_spg = _vehicle_is_spg(self)
        saved = userprefs.get(_PREF_KEY, {'x': _DEFAULT_X, 'y': _DEFAULT_Y})
        try:
            _x = int(saved.get('x', _DEFAULT_X))
            _y = int(saved.get('y', _DEFAULT_Y))
        except (TypeError, ValueError):
            _x, _y = _DEFAULT_X, _DEFAULT_Y
        # Запоминаем максимальное HP своего танка для нормировки шкалы.
        # Сначала пробуем актуальное (учитывает «Усиленные элементы корпуса» и пр. перки),
        # затем — базовое из typeDescriptor.
        mhp = getattr(self, 'maxHealth', None)
        if not mhp:
            try:
                mhp = self.typeDescriptor.maxHealth
            except (AttributeError, TypeError):
                mhp = 0
        if mhp and mhp > 0:
            _max_hp = int(mhp)
        # Перерегистрация коллбэков на каждый бой (как делают hitLog и damageLog)
        as_callback('tach_mouseDown', _mouse_down)
        as_callback('tach_mouseUp', _mouse_up)
        as_callback('tach_mouseMove', _mouse_move)


@registerEvent(PlayerAvatar, '_PlayerAvatar__destroyGUI')
def _tach_on_destroy_gui(self):
    userprefs.set(_PREF_KEY, {'x': _x, 'y': _y})


# ── Цвет / текст ────────────────────────────────────────────────────────────

def _lerp(a, b, f):
    return int(round(a + (b - a) * f))


def _vivid(r, g, b):
    """Яркий, насыщенный цвет без пастельного вымывания к белому."""
    a, w = 1.35, 35
    return (
        min(255, int(r * a + w)),
        min(255, int(g * a + w)),
        min(255, int(b * a + w)),
    )


def _color_hex(t):
    t = max(0.0, min(1.0, float(t)))
    last = len(_STOPS) - 1
    x = t * last
    i = int(x)
    if i >= last:
        r, g, b = _STOPS[-1]
    else:
        f = x - i
        r0, g0, b0 = _STOPS[i]
        r1, g1, b1 = _STOPS[i + 1]
        r = _lerp(r0, r1, f)
        g = _lerp(g0, g1, f)
        b = _lerp(b0, b1, f)
    r, g, b = _vivid(r, g, b)
    return '#%02x%02x%02x' % (r, g, b)


def _word_idx(eq):
    # Возвращает индекс слова в _LABELS по HP-эквиваленту.
    for i in range(len(_EDGES) - 1, -1, -1):
        if eq >= _EDGES[i]:
            return i
    return 0


# ── Макросы XVM ─────────────────────────────────────────────────────────────

def _tach_raw_score():
    """Та же формула, что в battleLabels (без вложенных {{py:}} — иначе на Lesta пустой аргумент)."""
    dmg = float(te.totalDamage or 0)
    frags = float(te.ribbonTypes.get('kill', 0) or 0)
    stun = float(te.totalStun or 0)
    assist = float(te.totalAssist or 0)
    blocked = float(te.totalBlocked or 0)
    cap_pts = float(te.ribbonTypes.get('capture', 0) or 0)
    if _is_spg:
        return dmg + 0.35 * stun + 280.0 * frags
    return dmg + 260.0 * frags + 14.0 * cap_pts + 0.35 * assist + 0.12 * blocked


@xvm.export('wormuzz.fmtTach', deterministic=False)
def wormuzz_fmt_tach(*_a, **_k):
    v = _tach_raw_score()
    hp = _max_hp if _max_hp > 0 else 1500
    raw_eq = max(0.0, v / float(hp))
    # САУ: слова/цвет по «сжатой» шкале (3×HP суммы ≈ «неплохо»); цифра ×HP — честная raw_eq.
    eq = raw_eq * (_SPG_EQ_FOR_TIER if _is_spg else 1.0)
    word = _LABELS[_word_idx(eq)]
    color = _color_hex(min(1.0, eq / _EQ_MAX))
    # Слово + HP-эквивалент крупнее: читается поверх светлых карт и эффектов.
    return ("<font color='%s' size='19'><b>%s</b></font>"
            "<font color='%s' size='14'><b> &#215;%.1fHP</b></font>") % (color, word, color, raw_eq)


@xvm.export('wormuzz.tach_x', deterministic=False)
def wormuzz_tach_x():
    return _x


@xvm.export('wormuzz.tach_y', deterministic=False)
def wormuzz_tach_y():
    return _y
