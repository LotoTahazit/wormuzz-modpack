# -*- coding: utf-8 -*-
# F10 — кнопка + рулетка; позицию можно перетаскивать мышью (сохраняется).

import logging
from xfw import *
from xvm_actionscript import as_callback, as_event
import xvm_main.userprefs as userprefs

_LOG = logging.getLogger('wormuzz.random_hangar')

ON_WORMUZZ_ROULETTE = 'ON_WORMUZZ_ROULETTE'
_PREF_KEY = 'wormuzz/random_btn'
_FINAL_MARK = u'@@FINAL@@'
_DRAG_THRESH = 6

_spinning = False
_pressed = False
_spin_cur = u''
_spin_prev = u''
_spin_final = False
_off_x = 0
_off_y = 0
_drag = None
_dragged = False

_FOOTER_H = 248
_BTN_W = 136
_BTN_H = 132
_MARGIN_R = 20
_SHIFT_L = 48
_LIFT_UP = 210
_TEXT_PAD = 14
_LINE_GAP = 24
_LABEL_W = 200
_LABEL_H = 32
_LABEL_GAP = 6

_core = None


def _core_present():
    """Кнопка — часть компонента F10: без wormuzz.random_vehicle её нет (галку F10 сняли — кнопки тоже нет)."""
    global _core
    if _core is None:
        try:
            import gui.mods.mod_wormuzz_random_vehicle
            _core = True
        except Exception:
            _core = False
        _LOG.info('F10 core present=%s', _core)
    return _core


def _refresh():
    global _spin_cur, _spin_prev
    if not _spinning and not _spin_final and (_spin_cur or _spin_prev):
        _spin_cur = u''
        _spin_prev = u''
    as_event(ON_WORMUZZ_ROULETTE)


def _screen_w():
    try:
        import BigWorld as BW
        return int(BW.screenWidth())
    except Exception:
        return 1920


def _screen_h():
    try:
        import BigWorld as BW
        return int(BW.screenHeight())
    except Exception:
        return 1080


def _btn_base_x():
    return max(8, _screen_w() - _BTN_W - _MARGIN_R - _SHIFT_L)


def _btn_base_y():
    return max(72, _screen_h() - _FOOTER_H - _BTN_H - 8 - _LIFT_UP)


def _pos_x():
    return _btn_base_x() + _off_x


def _pos_y():
    return _btn_base_y() + _off_y


def _press_dx():
    return 1 if (_pressed and _drag is None) else 0


def _press_dy():
    return 2 if (_pressed and _drag is None) else 0


def _has_stage(data):
    return 'stageX' in data and 'stageY' in data


def _clamp_offs():
    global _off_x, _off_y
    bx, by = _pos_x(), _pos_y()
    sw, sh = _screen_w(), _screen_h()
    if bx < 0:
        _off_x -= bx
    elif bx > sw - _BTN_W:
        _off_x -= bx - (sw - _BTN_W)
    if by < 0:
        _off_y -= by
    elif by > sh - _BTN_H:
        _off_y -= by - (sh - _BTN_H)


def _load_prefs():
    global _off_x, _off_y
    saved = userprefs.get(_PREF_KEY, {'x': 0, 'y': 0})
    try:
        _off_x = int(saved.get('x', 0))
        _off_y = int(saved.get('y', 0))
    except (TypeError, ValueError):
        _off_x, _off_y = 0, 0
    _clamp_offs()


def _save_prefs():
    userprefs.set(_PREF_KEY, {'x': _off_x, 'y': _off_y})


@xvm.export('wormuzz_random.btn_x', deterministic=False)
def btn_x():
    if not _core_present():
        return -10000
    return _pos_x() + _press_dx()


@xvm.export('wormuzz_random.btn_y', deterministic=False)
def btn_y():
    return _pos_y() + _press_dy()


@xvm.export('wormuzz_random.btn_line3_y', deterministic=False)
def btn_line3_y():
    return _pos_y() + _TEXT_PAD + 28 + _LINE_GAP + 14 + _LINE_GAP + _press_dy()


@xvm.export('wormuzz_random.label_w', deterministic=False)
def label_w():
    return _LABEL_W


@xvm.export('wormuzz_random.label_x', deterministic=False)
def label_x():
    if not _core_present():
        return -10000
    return _pos_x() + (_BTN_W // 2) - (_LABEL_W // 2) + _press_dx()


@xvm.export('wormuzz_random.label_y', deterministic=False)
def label_y():
    return max(0, _pos_y() - _LABEL_H - _LABEL_GAP + _press_dy())


@xvm.export('wormuzz_random.btn_alpha', deterministic=False)
def btn_alpha():
    if not _core_present():
        return 0
    if _drag is not None:
        return 70
    if _pressed:
        return 82
    return 88 if _spinning else 100


@xvm.export('wormuzz_random.text_color', deterministic=False)
def text_color():
    if _drag is not None:
        return '#FFAA33'
    if _pressed:
        return '#FF8800'
    if _spinning:
        return '#FFAA33'
    return '#FFD966'


@xvm.export('wormuzz_random.f10_color', deterministic=False)
def f10_color():
    return text_color()


@xvm.export('wormuzz_random.roulette_label', deterministic=False)
def roulette_label():
    if not _core_present() or (not _spinning and not _spin_final):
        return u''
    t = _spin_cur or _spin_prev or u'\u2026'
    w = unicode(_LABEL_W)
    if _spin_final:
        return (u"<textformat align='center' leading='2' indent='0' leftmargin='0' rightmargin='0' width='" + w +
                u"'><font face='Tahoma' size='14' color='#FFFFFF'><b>" + t + u"</b></font></textformat>")
    return (u"<textformat align='center' leading='2' indent='0' leftmargin='0' rightmargin='0' width='" + w +
            u"'><font face='Tahoma' size='11' color='#FFD966'>" + t + u"</font></textformat>")


def _pulse_final():
    if not _spin_final:
        return
    _refresh()
    try:
        import BigWorld as BW
        BW.callback(0.25, _pulse_final)
    except Exception:
        pass


def _on_step(name, is_final=False):
    global _spin_cur, _spin_prev, _spin_final
    final = bool(is_final)
    n = name or u''
    if n.startswith(_FINAL_MARK):
        n = n[len(_FINAL_MARK):]
        final = True
    _spin_prev = _spin_cur
    _spin_cur = n
    was_final = _spin_final
    _spin_final = final
    _refresh()
    if final and not was_final:
        try:
            import BigWorld as BW
            for t in (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.25):
                BW.callback(t, _refresh)
        except Exception:
            pass


def _clear_final_display():
    global _spin_cur, _spin_prev, _spin_final
    _spin_final = False
    _spin_cur = u''
    _spin_prev = u''
    _refresh()


def _on_done(name):
    global _spinning
    _spinning = False
    _refresh()
    try:
        import BigWorld as BW
        BW.callback(2.5, _clear_final_display)
    except Exception:
        _clear_final_display()


def _start_roulette(*args):
    global _spinning, _spin_cur, _spin_prev, _spin_final, _dragged
    if not _core_present():
        return
    if _dragged:
        _dragged = False
        return
    if _spinning:
        return
    _spinning = True
    _spin_final = False
    _spin_cur = u'\u2026'
    _spin_prev = u''
    _refresh()
    try:
        import gui.mods.mod_wormuzz_random_vehicle as rv
        fn = getattr(rv, 'wormuzz_random_pick_animated', None)
        if callable(fn):
            fn(_on_step, _on_done)
            return
    except Exception as e:
        _LOG.warning('animated pick: %s', e)
    _spinning = False
    _spin_final = False
    _spin_cur = u''
    _spin_prev = u''
    _refresh()
    try:
        import gui.mods.mod_wormuzz_random_vehicle as rv
        pick = getattr(rv, 'wormuzz_random_pick', rv._switch_random)
        pick()
    except Exception as e:
        _LOG.warning('pick fallback: %s', e)


def _btn_down(data):
    global _pressed, _drag, _dragged
    if data.get('buttonIdx', -1) != 0:
        return
    _pressed = True
    _dragged = False
    if _has_stage(data):
        _drag = {
            'mode': 'stage',
            'sx': int(data['stageX']),
            'sy': int(data['stageY']),
            'ox': _off_x,
            'oy': _off_y,
        }
    else:
        _drag = {'mode': 'delta', 'ref': data, 'ox': _off_x, 'oy': _off_y}
    _refresh()


def _btn_move(data):
    global _off_x, _off_y, _drag, _dragged
    if _drag is None:
        return
    ox, oy = _drag['ox'], _drag['oy']
    if _drag.get('mode') == 'stage' and _has_stage(data):
        nx = ox + (int(data['stageX']) - _drag['sx'])
        ny = oy + (int(data['stageY']) - _drag['sy'])
    else:
        ref = _drag.get('ref')
        if ref is None:
            return
        nx = ox + (int(data['x']) - int(ref['x']))
        ny = oy + (int(data['y']) - int(ref['y']))
    if abs(nx - _off_x) + abs(ny - _off_y) >= _DRAG_THRESH:
        _dragged = True
    _off_x, _off_y = nx, ny
    _clamp_offs()
    _refresh()


def _btn_up(data):
    global _pressed, _drag
    if data.get('buttonIdx', -1) != 0:
        return
    _pressed = False
    if _drag is not None:
        _save_prefs()
    _drag = None
    _refresh()


def _reset_hangar_ui():
    global _pressed, _drag, _dragged, _spinning, _spin_cur, _spin_prev, _spin_final
    _pressed = False
    _drag = None
    _dragged = False
    if _spinning or _spin_cur or _spin_final:
        _spinning = False
        _spin_final = False
        _spin_cur = u''
        _spin_prev = u''
    _refresh()


try:
    from xvm_main import Xvm
    @registerEvent(Xvm, 'hangarInit')
    def _wormuzz_random_hangar_init(*_a, **_k):
        _reset_hangar_ui()
except Exception:
    pass

def _hook_lobby_loaded():
    try:
        from gui.shared.events import GUICommonEvent
        from gui.shared import g_eventBus
        if getattr(_hook_lobby_loaded, '_done', False):
            return
        g_eventBus.addListener(GUICommonEvent.LOBBY_VIEW_LOADED,
                               lambda _e=None: _reset_hangar_ui())
        _hook_lobby_loaded._done = True
    except Exception as ex:
        _LOG.debug('lobby hook: %s', ex)


_load_prefs()
_hook_lobby_loaded()
as_callback('wormuzz_random_down', _btn_down)
as_callback('wormuzz_random_up', _btn_up)
as_callback('wormuzz_random_move', _btn_move)
as_callback('wormuzz_random_click', _start_roulette)

_LOG.info('py_macro v2.1.36 drag lesta x=%s off=%s,%s', _pos_x(), _off_x, _off_y)
