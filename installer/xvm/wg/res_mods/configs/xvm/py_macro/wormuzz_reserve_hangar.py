# -*- coding: utf-8 -*-
# Кнопка «Резерв» над каруселью ангара: показать только танки в резерве / вернуться к основным.
# Сам фильтр и пометки — в моде wormuzz.reserve_filter (mod_wormuzz_reserve_filter); без него кнопки нет.

import logging
from xfw import *
from xvm_actionscript import as_callback, as_event

_LOG = logging.getLogger('wormuzz.reserve_hangar')

ON_WORMUZZ_RESERVE = 'ON_WORMUZZ_RESERVE'
_BTN_H = 26
_FOOTER_H = 248
_MARGIN_X = 12
_GAP = 10

_core = None
_wired = False


def _mod():
    """Модуль фильтра (None, если мод резерва не установлен)."""
    global _core, _wired
    if _core is None:
        try:
            import gui.mods.mod_wormuzz_reserve_filter as m
            _core = m
        except Exception:
            _core = False
    if not _core:
        return None
    if not _wired:
        _wired = True
        try:
            _core.add_listener(lambda: as_event(ON_WORMUZZ_RESERVE))
        except Exception as e:
            _LOG.warning('listener: %s', e)
    return _core


def _screen_h():
    try:
        import BigWorld as BW
        return int(BW.screenHeight())
    except Exception:
        return 1080


def _state():
    """(видна ли кнопка, режим «только резерв», число танков в резерве)."""
    m = _mod()
    if m is None:
        return (False, False, 0)
    try:
        n = int(m.reserve_count())
        view = bool(m.view_reserve())
    except Exception:
        return (False, False, 0)
    return (n > 0 or view, view, n)


@xvm.export('wormuzz_reserve.x', deterministic=False)
def reserve_x():
    return _MARGIN_X


@xvm.export('wormuzz_reserve.y', deterministic=False)
def reserve_y():
    return max(60, _screen_h() - _FOOTER_H - _BTN_H - _GAP)


@xvm.export('wormuzz_reserve.w', deterministic=False)
def reserve_w():
    shown, view, n = _state()
    if not shown:
        return 0
    return 190 if view else 130


@xvm.export('wormuzz_reserve.alpha', deterministic=False)
def reserve_alpha():
    return 100 if _state()[0] else 0


@xvm.export('wormuzz_reserve.text', deterministic=False)
def reserve_text():
    shown, view, n = _state()
    if not shown:
        return u''
    if view:
        body = u"<font face='Tahoma' size='14' color='#FFD966'><b>Резерв: " + unicode(n) + u" \u00b7 назад</b></font>"
    else:
        body = u"<font face='Tahoma' size='14' color='#FFFFFF'><b>Резерв: " + unicode(n) + u"</b></font>"
    return u"<textformat align='center'>" + body + u"</textformat>"


def _click(*args):
    m = _mod()
    if m is None:
        return
    try:
        m.toggle_view()
    except Exception as e:
        _LOG.warning('click: %s', e)
    as_event(ON_WORMUZZ_RESERVE)


as_callback('wormuzz_reserve_click', _click)
_LOG.info('py_macro reserve button loaded')
