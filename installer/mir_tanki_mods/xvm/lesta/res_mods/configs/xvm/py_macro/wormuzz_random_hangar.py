# -*- coding: utf-8 -*-

# NOTE: рабочая точка — кнопка F10 + рулетка с остановкой на финале (2026-05).



import logging

from xfw import *

from xvm_actionscript import as_callback, as_event



_LOG = logging.getLogger('wormuzz.random_hangar')

ON_WORMUZZ_ROULETTE = 'ON_WORMUZZ_ROULETTE'

_FINAL_MARK = u'@@FINAL@@'

_spinning = False

_pressed = False

_spin_cur = u''

_spin_prev = u''

_spin_final = False

_FOOTER_H = 248

_BTN_W = 120

_BTN_H = 132

_MARGIN_R = 20

_SHIFT_L = 48

_LIFT_UP = 210

_TEXT_PAD = 14

_LINE_GAP = 24

_LABEL_W = 400

_LABEL_H = 32

_LABEL_GAP = 6





def _refresh():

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





@xvm.export('wormuzz_random.btn_x', deterministic=False)

def btn_x():

    return _btn_base_x() + (1 if _pressed else 0)





@xvm.export('wormuzz_random.btn_y', deterministic=False)

def btn_y():

    return _btn_base_y() + (2 if _pressed else 0)





@xvm.export('wormuzz_random.btn_text1_y', deterministic=False)

def btn_text1_y():

    return _btn_base_y() + _TEXT_PAD + (2 if _pressed else 0)





@xvm.export('wormuzz_random.btn_line2_y', deterministic=False)

def btn_line2_y():

    return _btn_base_y() + _TEXT_PAD + 28 + _LINE_GAP + (2 if _pressed else 0)





@xvm.export('wormuzz_random.btn_line3_y', deterministic=False)

def btn_line3_y():

    return _btn_base_y() + _TEXT_PAD + 28 + _LINE_GAP + 14 + _LINE_GAP + (2 if _pressed else 0)





@xvm.export('wormuzz_random.label_x', deterministic=False)

def label_x():

    return _btn_base_x() + (_BTN_W - _LABEL_W) // 2 + (1 if _pressed else 0)





@xvm.export('wormuzz_random.label_y', deterministic=False)

def label_y():

    return max(0, _btn_base_y() - _LABEL_H - _LABEL_GAP + (2 if _pressed else 0))





@xvm.export('wormuzz_random.btn_alpha', deterministic=False)

def btn_alpha():

    if _pressed:

        return 82

    return 88 if _spinning else 100





@xvm.export('wormuzz_random.text_color', deterministic=False)

def text_color():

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

    if not _spinning and not _spin_final:

        return u''

    t = _spin_cur or _spin_prev or u'\u2026'

    if _spin_final:

        return (u"<textformat align='center' leading='0'><font face='Tahoma' size='18' color='#FFFFFF'><b>" + t +

                u"</b></font></textformat>")

    return (u"<textformat align='center' leading='0'><font face='Tahoma' size='13' color='#FFD966'>" + t + u"</font></textformat>")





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

    global _spinning, _spin_cur, _spin_prev, _spin_final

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





def _btn_down(*args):

    global _pressed

    _pressed = True

    _refresh()





def _btn_up(*args):

    global _pressed

    _pressed = False

    _refresh()





as_callback('wormuzz_random_down', _btn_down)

as_callback('wormuzz_random_up', _btn_up)

as_callback('wormuzz_random_click', _start_roulette)



_LOG.info('py_macro v2.1.34 lesta cx=%s y=%s', _btn_base_x() + _BTN_W // 2, _btn_base_y())


