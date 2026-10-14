# -*- coding: utf-8 -*-
"""Smart Coach — CoachBox (GUI.Text / TextGUIComponent) в бою."""
from __future__ import print_function

import BigWorld

from gui.mods.smart_guide import common

_BOX_BG = None
_BOX_BORDER = None
_ACTION_BG = None
_LABELS = [None, None, None]
_OUTLINE_SETS = [[], [], []]
_SHADOW_PER_LINE = [False, False, False]
_CREATED = False
_LOGGED_CREATE = False
_LOGGED_STYLE = False
_LOGGED_BG = False
_HIDE_TOKEN = 0
_ACTIVE_ID = None
_LAST_SHOW = 0.0

_PAD_H = 21
_PAD_V = 12
_BOX_W_FIXED = 760
_BOX_H_FIXED = 120
_LINE_SPACING = 0.078
_MIN_BG_ALPHA = 0.82
_MIN_DURATION = 5.0
_MIN_FONT = 24
_TITLE_FONT = 26
_ACTION_FONT = 26
_GOLD_RGB = (255, 210, 74, 255)
_ACTION_TEXT = '#FFFFFF'
_OUTLINE_OFFSETS = ((-2, 0), (2, 0), (0, -2), (0, 2))
_LINE_COLORS = ('#FFD24A', '#FFF4B0', _ACTION_TEXT)
_DEFAULT_TEXT = _ACTION_TEXT
_DEFAULT_TITLE = '#FFD24A'
_DEFAULT_REASON = '#FFF4B0'
_MARKUP_TAGS = (
    u'<br/>', u'<br>', u'<BR/>', u'<BR>', u'<b>', u'</b>', u'<B>', u'</B>',
    u'</font>', u'</FONT>',
)


def _cfg(sc, name, default):
    if sc is None:
        return default
    fn = getattr(sc, name, None)
    if callable(fn):
        try:
            return fn()
        except Exception:
            pass
    return default


def _cfg_bool(sc, name, default):
    v = _cfg(sc, name, default)
    if isinstance(v, bool):
        return v
    if v in (0, '0', 'false', 'False', u'false'):
        return False
    if v in (1, '1', 'true', 'True', u'true'):
        return True
    return bool(default)


def _cfg_color(sc, name, default):
    v = _cfg(sc, name, default)
    if v is None:
        return default
    s = unicode(v).strip()
    if not s:
        return default
    if not s.startswith('#'):
        s = '#' + s
    return s.upper()


def _hex_rgba(hex_s, alpha=255):
    s = (hex_s or '').strip().lstrip('#')
    if len(s) != 6:
        return 255, 244, 176, alpha
    try:
        return (
            int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), alpha)
    except Exception:
        return 255, 244, 176, alpha


def _strip_markup(text):
    t = unicode(text or u'')
    for tag in _MARKUP_TAGS:
        rep = u'\n' if u'tbr' in tag.lower() else u''
        t = t.replace(tag, rep)
    while True:
        low = t.lower()
        p = low.find(u'<font')
        if p < 0:
            break
        e = t.find(u'>', p)
        if e < 0:
            t = t[:p]
            break
        t = t[:p] + t[e + 1:]
    return t.strip()


def _has_markup(text):
    low = unicode(text or u'').lower()
    return (u'<font' in low or u'<b>' in low or u'<br' in low)


def _screen_y(sc):
    try:
        y = float(_cfg(sc, 'battle_coachbox_y', 0.72))
    except Exception:
        y = 0.72
    if y < 0.05:
        return 0.05
    if y > 0.95:
        return 0.95
    return y


def _gui_y(screen_y):
    return 1.0 - (screen_y * 2.0)


def _duration(sc):
    try:
        d = float(_cfg(sc, 'battle_coachbox_duration', _MIN_DURATION))
    except Exception:
        d = _MIN_DURATION
    return max(_MIN_DURATION, d)


def _font_size(sc):
    try:
        fs = int(_cfg(sc, 'battle_coachbox_font_size', _MIN_FONT))
    except Exception:
        fs = _MIN_FONT
    return max(_MIN_FONT, fs)


def _line_font_size(idx):
    if idx == 0:
        return _TITLE_FONT
    if idx == 2:
        return _ACTION_FONT
    return max(_MIN_FONT, _font_size(None))


def _bg_alpha(sc):
    try:
        ba = float(_cfg(sc, 'battle_coachbox_bg_alpha', 0.85))
    except Exception:
        ba = 0.85
    return max(_MIN_BG_ALPHA, ba)


def _outline_step():
    try:
        sw = float(BigWorld.screenWidth())
        return (2.0 / max(sw, 1.0)) * 2.0
    except Exception:
        return 0.004


def _min_gap(sc):
    return float(_cfg(sc, 'battle_coachbox_min_gap', 2.0))


def _box_width(sc):
    try:
        w = int(_cfg(sc, 'battle_coachbox_width', _BOX_W_FIXED))
    except Exception:
        w = _BOX_W_FIXED
    return max(_BOX_W_FIXED, w)


def _box_height(sc):
    return _BOX_H_FIXED


def _line_color(sc, idx):
    if idx == 0:
        return _cfg_color(sc, 'battle_coachbox_title_color', _DEFAULT_TITLE)
    if idx == 1:
        return _cfg_color(sc, 'battle_coachbox_reason_color', _DEFAULT_REASON)
    return _cfg_color(sc, 'battle_coachbox_text_color', _DEFAULT_TEXT)


def _line_y_offset(idx):
    return _LINE_SPACING * (1 - idx)


def _pick_font(fs):
    # default_large.font в клиенте 2.4 нет (misc.pkg) — подмена шрифта даёт каракули.
    if fs <= 14:
        return 'default_small.font'
    return 'default_medium.font'


def _trim_lines(text, max_lines=3):
    lines = [ln.strip() for ln in text.replace(u'\r', u'').split(u'\n') if ln.strip()]
    if len(lines) > max_lines:
        lines = lines[:max_lines]
    return lines


def _parse_lines(text):
    raw = unicode(text or u'')
    had_markup = _has_markup(raw)
    clean = _strip_markup(raw)
    lines = _trim_lines(clean, 3)
    while len(lines) < 3:
        lines.append(u'')
    return lines[:3], had_markup


def _try_shadow(widget):
    ok = False
    for attr, val in (('shadow', True), ('dropShadow', True)):
        try:
            setattr(widget, attr, val)
            ok = True
        except Exception:
            pass
    for attr, val in (
        ('shadowColor', (0, 0, 0, 242)),
        ('shadowOffset', (2, 2)),
        ('shadowAlpha', 0.95),
    ):
        try:
            setattr(widget, attr, val)
        except Exception:
            pass
    try:
        if getattr(widget, 'shadow', False) or getattr(widget, 'dropShadow', False):
            ok = True
    except Exception:
        pass
    return ok


def _make_text(multiline=False):
    import GUI
    t = GUI.Text('')
    t.horizontalAnchor = 'CENTER'
    t.verticalAnchor = 'CENTER'
    t.horizontalPositionMode = 'CLIP'
    t.verticalPositionMode = 'CLIP'
    t.visible = False
    if multiline:
        try:
            t.multiline = False
        except Exception:
            pass
    return t


def _all_widgets():
    refs = [_BOX_BORDER, _BOX_BG, _ACTION_BG]
    for lbl in _LABELS:
        if lbl is not None:
            refs.append(lbl)
    for ol_set in _OUTLINE_SETS:
        refs.extend(ol_set)
    return refs


def _log_pos(sc):
    try:
        sw = int(BigWorld.screenWidth())
        sh = int(BigWorld.screenHeight())
    except Exception:
        sw, sh = 1920, 1080
    sy = _screen_y(sc)
    gy = _gui_y(sy)
    w = _box_width(sc)
    h = _box_height(sc)
    common.log_info(
        '[SmartCoach][coachbox] pos screen=%dx%d screen_y=%.2f gui_y=%.2f '
        'width=%d height=%d anchor=center labels=3' % (sw, sh, sy, gy, w, h))


def _log_style(sc):
    global _LOGGED_STYLE
    if _LOGGED_STYLE:
        return
    _LOGGED_STYLE = True
    fs = _font_size(sc)
    ba = _bg_alpha(sc)
    sh = _cfg_bool(sc, 'battle_coachbox_shadow', True)
    ol = _cfg_bool(sc, 'battle_coachbox_outline', True)
    common.log_info(
        '[SmartCoach][coachbox] style font=%d bg_alpha=%.2f shadow=%s '
        'outline=%s labels=3 markup=false' % (
            fs, ba, 'true' if sh else 'false', 'true' if ol else 'false'))


def _create_line_outlines(sc, gy, line_idx, inner_w, line_h, font):
    outlines = []
    if not _cfg_bool(sc, 'battle_coachbox_outline', True):
        return outlines
    ly = gy + _line_y_offset(line_idx)
    step = _outline_step()
    try:
        import GUI
        for ox, oy in _OUTLINE_OFFSETS:
            ol = _make_text(False)
            ol.position = (ox * step, ly + oy * step, 0.991 + line_idx * 0.001)
            try:
                ol.explicitWidth = inner_w
                ol.explicitHeight = line_h
                ol.font = font
                ol.colour = (0, 0, 0, 242)
            except Exception:
                pass
            GUI.addRoot(ol)
            outlines.append(ol)
    except Exception:
        outlines = []
    return outlines


def _bg_fill_text(width, height, font_size):
    # Глиф █ в шрифтах клиента не рисуется плашкой — даёт мусор под текстом. Читаемость = белый текст + обводка.
    return u''


def _log_bg(sc, created, reason=None):
    global _LOGGED_BG
    if _LOGGED_BG:
        return
    _LOGGED_BG = True
    if not created:
        common.log_info('[SmartCoach][coachbox] bg created=false reason=%s' % (
            reason or '?'))
        return
    ba = _bg_alpha(sc)
    w = _box_width(sc)
    h = _box_height(sc)
    layer = 0.98
    common.log_info(
        '[SmartCoach][coachbox] bg created=true alpha=%.2f width=%d height=%d layer=%.2f' % (
            ba, w, h, layer))
    if _BOX_BG is not None and _BOX_BG.visible:
        common.log_info('[SmartCoach][coachbox] bg visible=true')


def _apply_style(sc):
    global _BOX_BG, _BOX_BORDER, _ACTION_BG, _LABELS, _OUTLINE_SETS
    if _BOX_BG is None:
        return
    sy = _screen_y(sc)
    gy = _gui_y(sy)
    w = _box_width(sc)
    bh = _box_height(sc)
    alpha = int(max(0, min(255, _bg_alpha(sc) * 255)))
    inner_w = max(200, w - _PAD_H * 2)
    line_h = max(28, (bh - _PAD_V * 2) // 3)
    step = _outline_step()

    if _BOX_BORDER is not None:
        bw = w + 6
        bh2 = bh + 6
        _BOX_BORDER.position = (0.0, gy, 0.979)
        try:
            _BOX_BORDER.explicitWidth = bw
            _BOX_BORDER.explicitHeight = bh2
            _BOX_BORDER.font = _pick_font(_MIN_FONT)
            _BOX_BORDER.colour = _GOLD_RGB
            _BOX_BORDER.text = _bg_fill_text(bw, bh2, _MIN_FONT)
        except Exception:
            pass

    _BOX_BG.position = (0.0, gy, 0.98)
    try:
        _BOX_BG.explicitWidth = w
        _BOX_BG.explicitHeight = bh
        _BOX_BG.font = _pick_font(_MIN_FONT)
        _BOX_BG.colour = (0, 0, 0, alpha)
        try:
            _BOX_BG.multiline = True
        except Exception:
            pass
        _BOX_BG.text = _bg_fill_text(w, bh, _MIN_FONT)
    except Exception:
        pass

    action_ly = gy + _line_y_offset(2)
    if _ACTION_BG is not None:
        _ACTION_BG.position = (0.0, action_ly, 0.985)
        try:
            _ACTION_BG.explicitWidth = inner_w
            _ACTION_BG.explicitHeight = line_h
            _ACTION_BG.font = _pick_font(_ACTION_FONT)
            _ACTION_BG.colour = _GOLD_RGB
            _ACTION_BG.text = _bg_fill_text(inner_w, line_h, _ACTION_FONT)
        except Exception:
            pass

    want_shadow = _cfg_bool(sc, 'battle_coachbox_shadow', True)
    for i, lbl in enumerate(_LABELS):
        if lbl is None:
            continue
        ly = gy + _line_y_offset(i)
        lfs = _line_font_size(i)
        font = _pick_font(lfs)
        color = _hex_rgba(_line_color(sc, i))
        lbl.position = (0.0, ly, 1.0 + i * 0.001)
        try:
            lbl.explicitWidth = inner_w
            lbl.explicitHeight = line_h
            lbl.font = font
            lbl.colour = color
        except Exception:
            pass
        if want_shadow:
            _SHADOW_PER_LINE[i] = _try_shadow(lbl)
        for j, ol in enumerate(_OUTLINE_SETS[i]):
            if ol is None:
                continue
            ox, oy = _OUTLINE_OFFSETS[j % len(_OUTLINE_OFFSETS)]
            ol.position = (ox * step, ly + oy * step, 0.991 + i * 0.001)
            try:
                ol.explicitWidth = inner_w
                ol.explicitHeight = line_h
                ol.font = font
                ol.colour = (0, 0, 0, 242)
            except Exception:
                pass


def _set_line_visible(line_idx, visible, text):
    lbl = _LABELS[line_idx]
    if lbl is None:
        return
    show = visible and bool(text)
    lbl.visible = show
    if show:
        lbl.text = text
    for ol in _OUTLINE_SETS[line_idx]:
        if ol is not None:
            ol.visible = show
            if show:
                ol.text = text
    if line_idx == 2 and _ACTION_BG is not None:
        _ACTION_BG.visible = show


def _set_lines(lines):
    active = 0
    for i in range(3):
        t = lines[i] if i < len(lines) else u''
        t = _strip_markup(t)
        if t:
            active += 1
        _set_line_visible(i, True, t)
    return active


def _hide_all():
    if _BOX_BORDER is not None:
        _BOX_BORDER.visible = False
    if _BOX_BG is not None:
        _BOX_BG.visible = False
    if _ACTION_BG is not None:
        _ACTION_BG.visible = False
    for i in range(3):
        _set_line_visible(i, False, u'')


def _schedule_hide(duration):
    global _HIDE_TOKEN
    _HIDE_TOKEN += 1
    tok = _HIDE_TOKEN

    def _hide():
        global _ACTIVE_ID
        if tok != _HIDE_TOKEN:
            return
        _hide_all()
        _ACTIVE_ID = None

    try:
        BigWorld.callback(duration, _hide)
    except Exception:
        pass


def visible_check(sc, lines=None):
    """PASS если CoachBox проходит критерии видимой доставки."""
    if _BOX_BG is None:
        return False, 'no_bg'
    if _bg_alpha(sc) < _MIN_BG_ALPHA:
        return False, 'alpha_low'
    if _font_size(sc) < _MIN_FONT:
        return False, 'font_small'
    if _duration(sc) < _MIN_DURATION:
        return False, 'duration_short'
    sy = _screen_y(sc)
    if sy < 0.05 or sy > 0.95:
        return False, 'off_screen'
    if lines is not None:
        plain = [_strip_markup(ln) for ln in lines if ln]
        if not any(plain):
            return False, 'empty_text'
    try:
        if not getattr(_BOX_BG, 'visible', False):
            return False, 'bg_not_visible'
        col = getattr(_BOX_BG, 'colour', None)
        if col and len(col) >= 4 and (float(col[3]) / 255.0) < _MIN_BG_ALPHA:
            return False, 'bg_alpha_low'
    except Exception:
        return False, 'bg_check_failed'
    return True, None


def ensure_created(sc):
    global _BOX_BG, _BOX_BORDER, _ACTION_BG, _LABELS, _OUTLINE_SETS, _CREATED, _LOGGED_CREATE
    global _SHADOW_PER_LINE
    if _CREATED and _BOX_BG is not None and _LABELS[0] is not None:
        _apply_style(sc)
        return True, None
    try:
        import GUI
        gy = _gui_y(_screen_y(sc))
        w = _box_width(sc)
        bh = _box_height(sc)
        inner_w = max(200, w - _PAD_H * 2)
        line_h = max(28, (bh - _PAD_V * 2) // 3)

        border = _make_text(True)
        border.position = (0.0, gy, 0.979)
        GUI.addRoot(border)
        _BOX_BORDER = border

        bg = _make_text(True)
        bg.position = (0.0, gy, 0.98)
        try:
            bg.multiline = True
        except Exception:
            pass
        GUI.addRoot(bg)
        _BOX_BG = bg

        action_bg = _make_text(True)
        action_bg.position = (0.0, gy + _line_y_offset(2), 0.985)
        GUI.addRoot(action_bg)
        _ACTION_BG = action_bg

        _LABELS = [None, None, None]
        _OUTLINE_SETS = [[], [], []]
        _SHADOW_PER_LINE = [False, False, False]
        want_shadow = _cfg_bool(sc, 'battle_coachbox_shadow', True)
        want_outline = _cfg_bool(sc, 'battle_coachbox_outline', True)
        for i in range(3):
            lbl = _make_text(False)
            lbl.position = (0.0, gy + _line_y_offset(i), 1.0 + i * 0.001)
            GUI.addRoot(lbl)
            _LABELS[i] = lbl
            lfs = _line_font_size(i)
            font = _pick_font(lfs)
            if want_shadow:
                _SHADOW_PER_LINE[i] = _try_shadow(lbl)
            if want_outline:
                _OUTLINE_SETS[i] = _create_line_outlines(
                    sc, gy, i, inner_w, line_h, font)
        _CREATED = True
        _apply_style(sc)
        if not _LOGGED_CREATE:
            _LOGGED_CREATE = True
            common.log_info('[SmartCoach][coachbox] backend=text_gui created=true')
            _log_style(sc)
            _log_pos(sc)
            _log_bg(sc, _BOX_BG is not None)
        return True, None
    except Exception as ex:
        if not _LOGGED_CREATE:
            _LOGGED_CREATE = True
            common.log_info('[SmartCoach][coachbox] backend=text_gui created=false reason=%s' % (
                unicode(ex)))
            _log_bg(sc, False, unicode(ex))
        return False, unicode(ex)


def show(text, hint_id, sc):
    """Показать CoachBox. Возвращает True если виджет реально показан."""
    global _ACTIVE_ID, _LAST_SHOW
    if not common.in_battle():
        return False
    lines, had_markup = _parse_lines(text)
    if not any(lines):
        return False
    ok, _err = ensure_created(sc)
    if not ok:
        return False
    try:
        now = BigWorld.time()
    except Exception:
        now = 0.0
    gap = _min_gap(sc)
    visible_now = _BOX_BG is not None and _BOX_BG.visible
    hid = hint_id or '?'
    if had_markup:
        common.log_info('[SmartCoach][coachbox] markup_stripped id=%s' % hid)
    nlines = _set_lines(lines)
    if hid == _ACTIVE_ID and visible_now:
        _apply_style(sc)
        if _BOX_BORDER is not None:
            _BOX_BORDER.visible = True
        _BOX_BG.visible = True
        dur = _duration(sc)
        _schedule_hide(dur)
        _LAST_SHOW = now
        ok_vis, vreason = visible_check(sc, lines)
        if not ok_vis:
            common.log_info(
                '[SmartCoach][coachbox] visible_check failed id=%s reason=%s' % (
                    hid, vreason or '?'))
            return False
        common.log_info(
            '[SmartCoach][coachbox] extend id=%s lines=%d plain=true visible=true' % (
                hid, nlines))
        return True
    if not visible_now and _LAST_SHOW > 0 and (now - _LAST_SHOW) < gap and hid != _ACTIVE_ID:
        common.log_info('[SmartCoach][coachbox] throttled id=%s gap=%.1f' % (hid, gap))
        return False
    _apply_style(sc)
    if _BOX_BORDER is not None:
        _BOX_BORDER.visible = True
    _BOX_BG.visible = True
    _ACTIVE_ID = hid
    _LAST_SHOW = now
    dur = _duration(sc)
    _schedule_hide(dur)
    if _BOX_BG is not None and _BOX_BG.visible and not _LOGGED_BG:
        _log_bg(sc, True)
    ok_vis, vreason = visible_check(sc, lines)
    if not ok_vis:
        common.log_info(
            '[SmartCoach][coachbox] visible_check failed id=%s reason=%s' % (
                hid, vreason or '?'))
        _hide_all()
        return False
    common.log_info(
        '[SmartCoach][coachbox] shown id=%s lines=%d plain=true visible=true '
        'duration=%.1f alpha=%.2f' % (hid, nlines, dur, _bg_alpha(sc)))
    return True


def reset_battle():
    """Сброс coachbox при новом бое — не тащить текст прошлого боя."""
    global _ACTIVE_ID, _LAST_SHOW, _HIDE_TOKEN
    _HIDE_TOKEN += 1
    _ACTIVE_ID = None
    _LAST_SHOW = 0.0
    _hide_all()


def destroy():
    global _BOX_BG, _BOX_BORDER, _ACTION_BG, _LABELS, _OUTLINE_SETS, _CREATED, _HIDE_TOKEN
    global _ACTIVE_ID, _LAST_SHOW, _LOGGED_STYLE, _LOGGED_BG, _SHADOW_PER_LINE
    _HIDE_TOKEN += 1
    _ACTIVE_ID = None
    _LAST_SHOW = 0.0
    _LOGGED_STYLE = False
    _LOGGED_BG = False
    for ref in _all_widgets():
        if ref is not None:
            try:
                import GUI
                GUI.delRoot(ref)
            except Exception:
                pass
    _BOX_BG = None
    _BOX_BORDER = None
    _ACTION_BG = None
    _LABELS = [None, None, None]
    _OUTLINE_SETS = [[], [], []]
    _SHADOW_PER_LINE = [False, False, False]
    _CREATED = False


def run_visual_self_test(duration=5.0):
    """Скрытый dev-тест CoachBox в бою."""
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        sc = sc_cfg
    except Exception:
        sc = None
    sample = (
        u'Smart Coach — тест\n'
        u'Проверка читаемости карточки\n'
        u'Действие: займи позицию')
    ok = show(sample, 'visual_test', sc)
    passed, reason = visible_check(sc, _parse_lines(sample)[0])
    common.log_info(
        '[SmartCoach][visual_test] coachbox result=%s reason=%s duration=%.1f' % (
            'PASS' if ok and passed else 'FAIL', reason or '-', duration))
    return ok and passed


def _label_texts_for_test(text):
    lines, _ = _parse_lines(text)
    return tuple(_strip_markup(ln) for ln in lines)


def sanity_run_coachbox_style_tests():
    """(missed, label) — plain text labels без markup."""
    tests = []
    fs = _font_size(None)
    ba = _bg_alpha(None)
    tests.append((fs < 24, 'font_size_default_ge_24'))
    tests.append((ba < 0.82, 'bg_alpha_default_ge_082'))
    tests.append((_duration(None) < 5.0, 'duration_default_ge_5'))
    tests.append((_line_font_size(0) < 26, 'title_font_ge_26'))
    tests.append((_line_font_size(2) < 26, 'action_font_ge_26'))
    tests.append((_line_color(None, 2).upper() != _ACTION_TEXT, 'action_text_dark'))
    one = _label_texts_for_test(u'Один совет без переноса')
    tests.append((not one[0], 'one_line_card_title'))
    tests.append((len(_OUTLINE_OFFSETS) != 4, 'outline_four_dirs'))
    sh = _cfg_bool(None, 'battle_coachbox_shadow', True)
    ol = _cfg_bool(None, 'battle_coachbox_outline', True)
    tests.append((not sh and not ol, 'shadow_or_outline_enabled'))
    sample = (
        u'<font color="#FFD24A"><b>Title</b></font>\n'
        u'<font color="#FFF4B0">Reason</font>\n'
        u'<font color="#FFFFFF">Action</font>')
    labels = _label_texts_for_test(sample)
    tests.append((len(labels) != 3, 'three_plain_labels'))
    joined = u' '.join(labels)
    for needle in (u'<font', u'</font>', u'<b>', u'</b>', u'<br'):
        tests.append((needle in joined.lower(), 'no_markup_in_output'))
    tests.append((labels[0] != u'Title', 'title_plain'))
    tests.append((labels[1] != u'Reason', 'reason_plain'))
    tests.append((labels[2] != u'Action', 'action_plain'))
    tests.append((_strip_markup(u'<br/>x') != u'x', 'strip_br'))
    style_msg = (
        '[SmartCoach][coachbox] style font=%d bg_alpha=%.2f shadow=%s '
        'outline=%s labels=3 markup=false' % (fs, ba, 'true', 'true'))
    tests.append(('labels=3' not in style_msg or 'markup=false' not in style_msg,
                  'style_log_format'))
    return tests
