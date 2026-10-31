# -*- coding: utf-8 -*-
"""Общее для wormuzz.smart_guide (WG/Lesta, py2.7)."""
from __future__ import print_function

import json
import logging
import os
import time

import BigWorld

_VERSION = '0.9.55'
_FORCE_PANEL_IDS = frozenset(())  # whitelist: panel+local только для critical/debug
DELIVERY_SKIP_REASONS = frozenset((
    'recent_any', 'cooldown', 'duplicate', 'duplicate_text',
    'not_in_battle', 'disabled',
))
VERSION = _VERSION
_log = logging.getLogger('wormuzz.smart_guide')
_TAG = '[smart_guide]'
_CFG = {
    'coach': True, 'hints': True, 'hints_intensity': 2,
    'personal': True, 'personal_auto': True,
}
_CFG_PATHS = ()
_hud = None
_hud_token = 0
_hud_q = []
_battle_shown_texts = None
_battle_hint_last = {}
_battle_hint_any_last = 0.0
_last_arena_id = None
_live_snap = None
_stashed_snap = None
_stashed_arena = None
_last_battle_veh = None
_CENTER_CID = 'wormuzz_sc_battle_hint'
_center_overlay_ready = False
_center_overlay_token = 0
_COACH_OVERLAY_CID = 'wormuzz_sc_coach_overlay'
_coach_overlay_ready = False
_coach_overlay_token = 0
_coach_overlay_verified = False
_log_every_last = {}


def info(msg):
    log_info(msg)


def log_info(msg):
    # Одна запись: logging уже попадает в game.log; print дублировал каждую
    # строку («[wormuzz.smart_guide] [smart_guide]» + «[smart_guide]») — полжурнала.
    # print — только если logging не пишет INFO (другой клиент/конфиг).
    line = _TAG + ' ' + msg
    try:
        if _log.isEnabledFor(logging.INFO):
            _log.info(line)
            return
    except Exception:
        pass
    try:
        print(line)
    except Exception:
        pass


def log_info_every(key, msg, window=60.0):
    # Строки, которые тренер пишет каждый тик (класс танка, проверка совета),
    # были пятой частью python.log: одинаковое состояние — раз в window секунд.
    now = time.time()
    last = _log_every_last.get(key)
    if last is not None and 0.0 <= now - last < window:
        return False
    _log_every_last[key] = now
    log_info(msg)
    return True


def deliver_postbattle(text):
    """Post-battle: system + local + panel (flash overlay в ангаре)."""
    line = safe_ui_text(text).strip()
    if not line:
        return False, False, False
    system_ok, _ = _system_message(line)
    local_ok, _ = _messenger_local(line)
    panel_ok = False
    try:
        from gui.mods.gambiter import g_guiFlash
        cid = 'wormuzz_sc_postbattle'
        short = line.replace(u'\n', u' ').strip()
        if len(short) > 220:
            short = short[:217] + u'...'
        g_guiFlash.createComponent(cid, 'Label', {
            'text': short,
            'x': 0,
            'y': 110,
            'width': 920,
            'height': 72,
            'visible': True,
            'alignX': 'center',
            'alignY': 'top',
            'border': True,
        }, True, False)
        panel_ok = True

        def _hide():
            try:
                g_guiFlash.updateComponent(cid, {'visible': False})
            except Exception:
                pass

        try:
            BigWorld.callback(14.0, _hide)
        except Exception:
            pass
    except Exception:
        pass
    return system_ok, local_ok, panel_ok


def _system_message(line, msg_type=None):
    try:
        from gui import SystemMessages
        from gui.SystemMessages import SM_TYPE
        t = msg_type or SM_TYPE.Information
        SystemMessages.pushMessage(line, type=t)
        return True, None
    except Exception as ex:
        return False, unicode(ex)


def _messenger_local(line):
    try:
        from messenger import MessengerEntry
        gui = MessengerEntry.g_instance.gui
        if gui is not None and hasattr(gui, 'addClientMessage'):
            gui.addClientMessage(line.replace(u'\n', u' | '))
            return True, None
    except Exception as ex:
        return False, unicode(ex)
    return False, 'messenger_failed'


def show_user_message(text, ok=True, chat_fallback=True):
    """Видимый вывод игроку. Возвращает (ok, error_text)."""
    line = (text or u'').strip()
    if not line:
        return False, 'empty'
    err = None
    try:
        from gui import SystemMessages
        from gui.SystemMessages import SM_TYPE
        SystemMessages.pushMessage(line, type=SM_TYPE.Information if ok else SM_TYPE.Error)
        return True, None
    except Exception as ex:
        err = unicode(ex)
    if chat_fallback and not in_battle():
        try:
            from messenger import MessengerEntry
            gui = MessengerEntry.g_instance.gui
            if gui is not None:
                gui.addClientMessage(line.replace(u'\n', u' | '))
                return True, None
        except Exception as ex:
            if err is None:
                err = unicode(ex)
    return False, err


def _battle_time():
    try:
        import BigWorld
        return BigWorld.time()
    except Exception:
        return 0.0


def reset_battle_hints():
    global _battle_shown_texts, _battle_hint_last, _battle_hint_any_last
    global _coach_overlay_ready, _coach_overlay_verified
    _battle_shown_texts = set()
    _battle_hint_last = {}
    _battle_hint_any_last = 0.0
    _coach_overlay_ready = False
    _coach_overlay_verified = False


def _hint_settings():
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc
        return sc
    except Exception:
        return None


def _center_overlay_y():
    """~35% высоты экрана (диапазон 32–38%)."""
    try:
        h = float(BigWorld.screenHeight())
        if h > 100.0:
            return int(h * 0.35)
    except Exception:
        pass
    return 378


def _center_overlay_cfg(line):
    y = _center_overlay_y()
    return {
        'text': line,
        'x': 0,
        'y': y,
        'width': 920,
        'height': 56,
        'visible': True,
        'alignX': 'center',
        'alignY': 'middle',
        'border': True,
    }


def _center_overlay_upsert(g_guiFlash, cfg):
    """Один persistent Label: create один раз, далее только update."""
    global _center_overlay_ready
    cid = _CENTER_CID
    if _center_overlay_ready:
        try:
            g_guiFlash.updateComponent(cid, cfg)
            return True, None
        except Exception as ex:
            msg = unicode(ex).lower()
            if 'not found' not in msg and 'does not exist' not in msg:
                return False, unicode(ex)
            _center_overlay_ready = False
    try:
        g_guiFlash.createComponent(cid, 'Label', cfg, True, False)
        _center_overlay_ready = True
        return True, None
    except Exception as ex:
        msg = unicode(ex).lower()
        if 'already exists' in msg:
            _center_overlay_ready = True
            try:
                g_guiFlash.updateComponent(cid, cfg)
                return True, None
            except Exception as ex2:
                return False, unicode(ex2)
        return False, unicode(ex)


def _top_flash_cfg(line):
    return {
        'text': line,
        'x': 0,
        'y': 78,
        'width': 920,
        'height': 44,
        'visible': True,
        'alignX': 'center',
        'alignY': 'top',
        'border': True,
    }


def _top_flash_show(line, duration=5.0):
    """GUIFlash сверху (fallback при battle_hint_center=false)."""
    global _center_overlay_token
    _center_overlay_token += 1
    tok = _center_overlay_token
    try:
        from gui.mods.gambiter import g_guiFlash
        ok, err = _center_overlay_upsert(g_guiFlash, _top_flash_cfg(line))
        if not ok:
            return False, err

        def _hide():
            if tok != _center_overlay_token:
                return
            _hide_center_overlay()

        try:
            BigWorld.callback(duration, _hide)
        except Exception:
            pass
        return True, None
    except Exception as ex:
        return False, unicode(ex)


def _center_overlay_show(line, duration=5.0):
    """Центрированный GUIFlash overlay в бою."""
    global _center_overlay_token
    _center_overlay_token += 1
    tok = _center_overlay_token
    try:
        from gui.mods.gambiter import g_guiFlash
        cfg = _center_overlay_cfg(line)
        ok, err = _center_overlay_upsert(g_guiFlash, cfg)
        if not ok:
            return False, err

        def _hide():
            if tok != _center_overlay_token:
                return
            _hide_center_overlay()

        try:
            BigWorld.callback(duration, _hide)
        except Exception:
            pass
        return True, None
    except Exception as ex:
        return False, unicode(ex)


def _hide_center_overlay():
    global _center_overlay_ready
    try:
        from gui.mods.gambiter import g_guiFlash
        g_guiFlash.updateComponent(_CENTER_CID, {'visible': False})
    except Exception:
        _center_overlay_ready = False


def _coach_overlay_y(sc):
    try:
        frac = float(sc.battle_overlay_y()) if sc else 0.64
        h = float(BigWorld.screenHeight())
        if h > 100.0:
            return int(h * frac)
    except Exception:
        pass
    return 490


def _coach_overlay_cfg(line, sc):
    y = _coach_overlay_y(sc)
    width = 620
    try:
        if sc:
            width = int(sc.battle_overlay_width())
    except Exception:
        pass
    return {'text': line, 'x': 0, 'y': y, 'width': width, 'height': 60,
            'visible': True, 'alignX': 'center', 'alignY': 'middle', 'border': True}


def _coach_overlay_upsert(g_guiFlash, cfg):
    global _coach_overlay_ready
    cid = _COACH_OVERLAY_CID
    if _coach_overlay_ready:
        try:
            g_guiFlash.updateComponent(cid, cfg)
            return True, None
        except Exception as ex:
            msg = unicode(ex).lower()
            if 'not found' not in msg and 'does not exist' not in msg:
                return False, unicode(ex)
            _coach_overlay_ready = False
    try:
        g_guiFlash.createComponent(cid, 'Label', cfg, True, False)
        _coach_overlay_ready = True
        return True, None
    except Exception as ex:
        msg = unicode(ex).lower()
        if 'already exists' in msg:
            _coach_overlay_ready = True
            try:
                g_guiFlash.updateComponent(cid, cfg)
                return True, None
            except Exception as ex2:
                return False, unicode(ex2)
        return False, unicode(ex)


def _gui_flash_view_ready(g_guiFlash):
    """GUIFlash-view готов рисовать в текущем слое (не только Python-call)."""
    global _coach_overlay_verified
    if _coach_overlay_verified:
        return True
    if g_guiFlash is None:
        return False
    try:
        for name in ('isBattleViewReady', 'isViewReady', 'isReady'):
            m = getattr(g_guiFlash, name, None)
            if callable(m):
                try:
                    if m():
                        _coach_overlay_verified = True
                        return True
                except Exception:
                    pass
        for name in ('battleViewReady', 'viewReady', 'initialized', 'isInitialized'):
            v = getattr(g_guiFlash, name, None)
            if v is None:
                continue
            if callable(v):
                try:
                    if v():
                        _coach_overlay_verified = True
                        return True
                except Exception:
                    pass
            elif v:
                _coach_overlay_verified = True
                return True
        if hasattr(g_guiFlash, 'getComponent'):
            try:
                comp = g_guiFlash.getComponent(_COACH_OVERLAY_CID)
                if comp is not None and getattr(comp, 'visible', False):
                    _coach_overlay_verified = True
                    return True
            except Exception:
                pass
    except Exception:
        pass
    return False


def _coach_overlay_attempt(line, sc, hint_id):
    """overlay_call_ok vs overlay_visible_ok — отдельно."""
    global _coach_overlay_token
    call_ok = ready = visible = False
    duration = 3.5
    try:
        if sc:
            duration = float(sc.battle_overlay_duration())
    except Exception:
        pass
    try:
        from gui.mods.gambiter import g_guiFlash
        ready = _gui_flash_view_ready(g_guiFlash)
        cfg = _coach_overlay_cfg(line, sc)
        ok, _err = _coach_overlay_upsert(g_guiFlash, cfg)
        call_ok = bool(ok)
        if call_ok:
            _coach_overlay_token += 1
            tok = _coach_overlay_token
            ready = _gui_flash_view_ready(g_guiFlash)
            visible = ready

            def _hide():
                if tok != _coach_overlay_token:
                    return
                _hide_coach_overlay()

            try:
                BigWorld.callback(duration, _hide)
            except Exception:
                pass
    except Exception:
        call_ok = False
    log_info('[SmartCoach][overlay] id=%s call_ok=%s ready=%s visible=%s' % (
        hint_id,
        'true' if call_ok else 'false',
        'true' if ready else 'false',
        'true' if visible else 'false'))
    return call_ok, ready, visible


def _coach_overlay_show(line, sc):
    call_ok, _ready, _visible = _coach_overlay_attempt(line, sc, '?')
    if call_ok:
        return True, None
    return False, 'overlay_call_failed'


def _hide_coach_overlay():
    global _coach_overlay_ready
    try:
        from gui.mods.gambiter import g_guiFlash
        g_guiFlash.updateComponent(_COACH_OVERLAY_CID, {'visible': False})
    except Exception:
        _coach_overlay_ready = False


def _flash_battle_hint(line, duration=5.0):
    """Top flash (не center overlay)."""
    return _top_flash_show(line, duration)


def guard_once(key, skip_log=None):
    """BigWorld-scoped guard: True если первый раз, False если уже было."""
    attr = '_wormuzzSc_' + key
    try:
        if getattr(BigWorld, attr, False):
            if skip_log:
                log_info(skip_log)
            return False
        setattr(BigWorld, attr, True)
    except Exception:
        pass
    return True


def _battle_system_notice(line):
    """Центр уведомлений в бою (SystemMessages)."""
    try:
        from gui import SystemMessages
        from gui.SystemMessages import SM_TYPE
        SystemMessages.pushMessage(line.replace(u'\n', u' '), type=SM_TYPE.Information)
        return True, None
    except Exception as ex:
        return False, unicode(ex)


_MSG_SEQ = [0]


def _format_flash_message(text, max_line_len=38):
    paragraphs = text.splitlines() if text else []
    result_lines = []
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        words = para.split()
        cur = []
        cur_len = 0
        for w in words:
            w_len = len(w)
            if cur and (cur_len + w_len + 1) > max_line_len:
                result_lines.append(u' '.join(cur))
                cur = [w]
                cur_len = w_len
            else:
                cur.append(w)
                cur_len += w_len + (1 if cur_len > 0 else 0)
        if cur:
            result_lines.append(u' '.join(cur))
    if not result_lines:
        return u''
    escaped = [l.replace(u'&', u'&amp;').replace(u'<', u'&lt;') for l in result_lines]
    return u'<br/>'.join(escaped)


def _battle_player_message(line):
    """Flash-панель боя справа (gold, ~12 с, кириллица); компактный перенос строк над миникартой."""
    try:
        from frameworks.wulf import WindowLayer
        from helpers import dependency
        from skeletons.gui.app_loader import IAppLoader
        from gui.Scaleform.genConsts.BATTLE_VIEW_ALIASES import BATTLE_VIEW_ALIASES as A
        app = dependency.instance(IAppLoader).getDefBattleApp()
        page = app.containerManager.getContainer(WindowLayer.VIEW).getView()
        _MSG_SEQ[0] += 1
        font_size = 14
        try:
            from gui.mods.smart_guide.smart_coach import settings as _sc
            if _sc:
                font_size = min(int(_sc.battle_overlay_font_size()), 14)
        except Exception:
            font_size = 14
        body = _format_flash_message(line, max_line_len=38)
        html = u"<font size='%d'>%s</font>" % (font_size, body)
        page.getComponent(A.PLAYER_MESSAGES).as_showGoldMessageS('wormuzz_coach_%d' % _MSG_SEQ[0], html)
        return True, None
    except Exception as ex:
        log_info('[SmartCoach][player_msg] failed reason=%s' % unicode(ex))
        return False, unicode(ex)


def _battle_panel_notice(line):
    """Локальная панель боя (не team chat, не центр уведомлений)."""
    try:
        from messenger import MessengerEntry
        gui = MessengerEntry.g_instance.gui
        if gui is not None and hasattr(gui, 'addClientMessage'):
            gui.addClientMessage(line.replace(u'\n', u' '))
            return True, None
    except Exception as ex:
        return False, unicode(ex)
    return False, 'panel_failed'


def safe_ui_text(text):
    if not text:
        return u''
    s = text.replace(u'\u2212', u'-')  # нет глифа в $FieldFont
    for ch in (u'\u26a1', u'\U0001f4ca', u'\U0001f9ec', u'\u2022', u'\u2713', u'\u2714'):
        s = s.replace(ch, u'')
    out = []
    for ch in s:
        o = ord(ch)
        if o > 0xFFFF or 0x1F300 <= o <= 0x1FAFF or 0x2600 <= o <= 0x27BF:
            continue
        out.append(ch)
    return u''.join(out).strip()


def show_battle_hint(text, hint_id=None, duration=5.0, allow_prebattle=False,
                     force_visible=False):
    """Подсказка в бою — coachbox по центру (не лента слева, не чат)."""
    global _battle_shown_texts, _battle_hint_last, _battle_hint_any_last
    if _battle_shown_texts is None:
        reset_battle_hints()
    line = safe_ui_text(text).strip()
    hid = hint_id or '?'
    if not line or not in_battle():
        return False, 'not_in_battle'
    if not allow_prebattle and not hints_combat_active():
        return False, 'not_in_battle'
    sc = _hint_settings()
    if sc is not None and not sc.battle_hints():
        return False, 'disabled'
    # Silent local test: маркер на миникарте есть, весь текст (CoachBox/center) — нет.
    try:
        if sc is not None and sc.battle_minimap_only():
            log_info('[SmartCoach][silent] id=%s minimap_only' % hid)
            return True, 'silent'
    except Exception:
        pass
    now = _battle_time()
    urgent = hid.startswith(('cheer_', 'coach_', 'battle_tactic')) or hid.endswith('_dead')
    if force_visible:
        urgent = True
    if (not allow_prebattle and not urgent and now > 0 and _battle_hint_any_last > 0
            and (now - _battle_hint_any_last) < 8.0):
        log_info('[SmartCoach][battle] skipped id=%s reason=recent_any' % hid)
        return False, 'recent_any'
    last = _battle_hint_last.get(hid, 0.0)
    if (not force_visible and now > 0 and last > 0 and (now - last) < 6.0):
        log_info('[SmartCoach][battle] skipped id=%s reason=cooldown' % hid)
        return False, 'cooldown'
    test_mode = hid in ('test_mode', 'battle_test')
    must_panel_local = hid in _FORCE_PANEL_IDS
    center_only = hid.startswith(('battle_', 'coach_'))
    use_panel = (sc is None or sc.battle_hint_panel()) and not center_only
    use_local = (sc is None or sc.battle_hint_local()) and not center_only
    use_hud = sc is not None and sc.battle_hint_hud()
    use_center = sc is not None and sc.battle_hint_center()
    use_flash = (sc is None or sc.battle_hint_flash()) and not use_center
    coachbox_ok = False
    backend = sc.battle_overlay_backend() if sc else 'text_gui'
    use_primary = sc is not None and sc.battle_overlay_enabled() and not sc.hard_stabilize()
    center_ok = flash_ok = panel_ok = local_ok = hud_ok = False
    delivery_dur = max(float(duration or 5.0), 5.0)
    if use_primary:
        if backend == 'text_gui':
            # GUI.Text (CoachBox): растровые шрифты клиента — символы 32–255, кириллица = каракули.
            coachbox_ok = _battle_player_message(line)[0] or _battle_panel_notice(line)[0]
        elif backend == 'guiflash':
            overlay_call, overlay_ready, overlay_visible = _coach_overlay_attempt(line, sc, hid)
            coachbox_ok = overlay_visible
        elif backend == 'xvm_label':
            log_info('[SmartCoach][coachbox] backend=xvm_label not_implemented id=%s' % hid)
    if use_primary and backend == 'text_gui' and not coachbox_ok:
        log_info(
            '[SmartCoach][delivery_fallback] reason=coachbox_not_visible target=center id=%s' % hid)
        center_ok, center_err = _center_overlay_show(line, delivery_dur)
        if center_ok:
            log_info('[SmartCoach][battle] center_fallback shown id=%s' % hid)
        else:
            log_info(
                '[SmartCoach][delivery_fallback] reason=center_failed target=panel id=%s' % hid)
            panel_ok, _pe = _battle_system_notice(line)
            if not panel_ok:
                local_ok, _le = _battle_panel_notice(line)
    if use_center and not center_ok:
        center_ok, center_err = _center_overlay_show(line, duration)
        if center_ok:
            log_info('[SmartCoach][battle] center_overlay shown id=%s' % hid)
        else:
            log_info('[SmartCoach][battle] center_overlay failed reason=%s' % (
                center_err or 'unknown'))
        try:
            hud_ok = _center_hud_show(line, duration)
            if hud_ok:
                log_info('[SmartCoach][battle] center_hud shown id=%s' % hid)
        except Exception as ex:
            log_info('[SmartCoach][battle] center_hud failed id=%s error=%s' % (
                hid, unicode(ex)))
    elif use_flash and backend != 'text_gui':
        flash_ok, _fe = _top_flash_show(line, duration)
    safe_fb = sc is not None and sc.battle_overlay_safe_fallback()
    duplicate = sc is not None and sc.battle_overlay_duplicate_to_panel()
    need_fallback = safe_fb and not coachbox_ok
    if use_panel and (must_panel_local or duplicate or need_fallback
                      or (not coachbox_ok and not center_only)):
        panel_ok, _pe = _battle_system_notice(line)
    if use_local and (must_panel_local or duplicate or need_fallback
                      or (not coachbox_ok and not panel_ok and not center_only)):
        local_ok, _le = _battle_panel_notice(line)
    if use_hud and not use_center:
        try:
            hud_ok = _battle_hud_show(line, duration)
        except Exception as ex:
            log_info('[SmartCoach][battle] hud failed id=%s error=%s' % (hid, unicode(ex)))
    if center_only:
        success = bool(coachbox_ok or center_ok)
    else:
        success = bool(coachbox_ok or panel_ok or local_ok or center_ok)
    log_info('[SmartCoach][delivery] id=%s coachbox=%s panel=%s local=%s center=%s hud=%s flash=%s success=%s' % (
        hid,
        'true' if coachbox_ok else 'false',
        'true' if panel_ok else 'false',
        'true' if local_ok else 'false',
        'true' if center_ok else 'false',
        'true' if hud_ok else 'false',
        'true' if flash_ok else 'false',
        'true' if success else 'false'))
    if test_mode:
        visible = coachbox_ok or (panel_ok and local_ok)
    else:
        visible = success
    if not visible:
        reason = 'no_channel'
        if not coachbox_ok and not panel_ok and not local_ok:
            reason = 'no_visible_channel'
        elif (center_ok or hud_ok) and not coachbox_ok and not panel_ok and not local_ok:
            reason = 'center_hud_only_not_reliable'
        elif flash_ok and not coachbox_ok and not panel_ok and not local_ok:
            reason = 'flash_only_not_reliable'
        elif test_mode and (panel_ok or local_ok):
            reason = 'test_panel_local_incomplete'
        log_info('[SmartCoach][battle] delivery_failed id=%s reason=%s' % (hid, reason))
        return False, reason
    _battle_shown_texts.add(line)
    if now > 0:
        _battle_hint_last[hid] = now
        if not urgent:
            _battle_hint_any_last = now
    log_info('[SmartCoach][battle] shown id=%s coachbox=%s center=%s panel=%s hud=%s local=%s' % (
        hid,
        'true' if coachbox_ok else 'false',
        'true' if center_ok else 'false',
        'true' if panel_ok else 'false',
        'true' if hud_ok else 'false',
        'true' if local_ok else 'false'))
    return True, None


def _center_hud_show(text, duration=5.0):
    """Центр экрана через GUI.Text (как ballistic reticle)."""
    global _hud, _hud_token, _hud_q
    if not in_battle():
        return False
    try:
        import GUI
    except Exception:
        return False
    line = text.replace(u'\n', u' ').strip()
    if not line:
        return False
    if _hud is None:
        t = GUI.Text('')
        t.font = 'default_medium.font'
        t.horizontalAnchor = 'CENTER'
        t.verticalAnchor = 'CENTER'
        t.horizontalPositionMode = 'CLIP'
        t.verticalPositionMode = 'CLIP'
        t.colour = (255, 220, 60, 255)
        t.visible = False
        try:
            t.explicitWidth = 920
            t.explicitHeight = 48
        except Exception:
            pass
        GUI.addRoot(t)
        _hud = t
        log_info('[SmartCoach][battle] center_hud created')
    _hud.horizontalAnchor = 'CENTER'
    _hud.verticalAnchor = 'CENTER'
    _hud.horizontalPositionMode = 'CLIP'
    _hud.verticalPositionMode = 'CLIP'
    _hud.position = (0.0, 0.12, 1.0)
    if _hud.visible and _hud.text and line != _hud.text:
        if len(_hud_q) < 4:
            _hud_q.append((line, duration, True))
        return True
    _hud.text = line
    _hud.visible = True
    _hud_token += 1
    tok = _hud_token

    def _hide():
        global _hud, _hud_q
        if tok != _hud_token or _hud is None:
            return
        _hud.visible = False
        if _hud_q:
            nxt, dur, center = _hud_q.pop(0)
            if center:
                _center_hud_show(nxt, dur)
            else:
                _battle_hud_show(nxt, dur)

    try:
        BigWorld.callback(duration, _hide)
    except Exception:
        pass
    return True


def _battle_hud_show(text, duration=7.0):
    global _hud, _hud_token, _hud_q
    if not in_battle():
        return False
    try:
        import GUI
    except Exception:
        return False
    line = text.replace(u'\n', u' ').strip()
    if not line:
        return False
    if _hud is None:
        t = GUI.Text('')
        t.font = 'default_medium.font'
        t.horizontalAnchor = 'CENTER'
        t.verticalAnchor = 'CENTER'
        t.horizontalPositionMode = 'CLIP'
        t.verticalPositionMode = 'CLIP'
        t.position = (0.0, 0.18, 1.0)
        t.colour = (255, 220, 60, 255)
        t.visible = False
        try:
            t.explicitWidth = 900
            t.explicitHeight = 44
        except Exception:
            pass
        GUI.addRoot(t)
        _hud = t
        log_info('[SmartCoach][battle] HUD created')
    if _hud.visible and _hud.text and line != _hud.text:
        if len(_hud_q) < 4:
            _hud_q.append((line, duration, False))
        return True
    _hud.text = line
    _hud.visible = True
    _hud_token += 1
    tok = _hud_token

    def _hide():
        global _hud, _hud_q
        if tok != _hud_token or _hud is None:
            return
        _hud.visible = False
        if _hud_q:
            nxt, dur, center = _hud_q.pop(0)
            if center:
                _center_hud_show(nxt, dur)
            else:
                _battle_hud_show(nxt, dur)

    try:
        BigWorld.callback(duration, _hide)
    except Exception:
        pass
    return True


def clear_battle_hud():
    global _hud, _hud_token, _hud_q, _center_overlay_token
    _hud_token += 1
    _center_overlay_token += 1
    _hud_q = []
    _hide_center_overlay()
    try:
        from gui.mods.smart_guide.smart_coach import coachbox
        coachbox.destroy()
    except Exception:
        pass
    if _hud is not None:
        try:
            import GUI
            GUI.delRoot(_hud)
        except Exception:
            pass
        _hud = None
    reset_battle_hints()


def msg(text, ok=True, chat=False):
    line = text.strip()
    log_info(line)
    if chat or in_battle():
        clear_battle_hud()
    show_user_message(line, ok=ok, chat_fallback=chat)


def cfg(key):
    if key == 'hints_intensity':
        try:
            return max(1, min(3, int(_CFG.get('hints_intensity', 2))))
        except Exception:
            return 2
    if key == 'personal_auto':
        return _CFG.get('personal_auto', True) is not False
    return bool(_CFG.get(key, True))


def _intensity_name(level=None):
    names = {1: u'тихо', 2: u'норма', 3: u'часто'}
    if level is None:
        level = cfg('hints_intensity')
    return names.get(level, u'норма')


def user_cfg_path():
    try:
        cwd = os.getcwd()
        if cwd:
            return os.path.join(cwd, 'res_mods', 'configs', 'wormuzz', 'smart_guide_user.json')
    except Exception:
        pass
    return None


def _load_json_file(path):
    try:
        with open(path, 'rb') as f:
            return json.loads(f.read().decode('utf-8'))
    except Exception:
        return None


def save_cfg():
    path = user_cfg_path()
    if not path:
        info('save_cfg: no path')
        return False
    data = {}
    for key in ('coach', 'hints', 'hints_intensity', 'personal', 'personal_auto'):
        if key in _CFG:
            data[key] = _CFG[key]
    try:
        folder = os.path.dirname(path)
        if not os.path.isdir(folder):
            os.makedirs(folder)
        with open(path, 'wb') as f:
            f.write(json.dumps(data, indent=2, sort_keys=True).encode('utf-8'))
        info('save_cfg OK')
        return True
    except Exception as ex:
        info('save_cfg: %s' % ex)
        return False


def toggle_cfg(key):
    if key == 'hints_intensity':
        return cycle_intensity()
    cur = cfg(key) if key != 'personal_auto' else _CFG.get('personal_auto', True) is not False
    _CFG[key] = not cur
    save_cfg()
    return _CFG[key]


def cycle_intensity():
    n = cfg('hints_intensity') + 1
    if n > 3:
        n = 1
    return set_intensity(n)


def set_intensity(level):
    n = max(1, min(3, int(level)))
    _CFG['hints_intensity'] = n
    if not cfg('hints'):
        _CFG['hints'] = True
    save_cfg()
    return n


def settings_summary():
    on, off = u'вкл', u'выкл'
    cap_n = 0
    try:
        from gui.mods.smart_guide.smart_coach import get_capabilities
        cap_n = len(get_capabilities())
    except Exception:
        pass
    return (
        u'Личный тренер wormuZZ — настройки:\n'
        u'• Разбор после боя: %s\n'
        u'• Возможностей активно: %d\n'
        u'• Подсказки в бою: %s\n'
        u'• Совет по танку в ангаре: %s\n'
        u'• Авто-совет при смене танка: %s\n\n'
        u'Настройки: «Настройка модификаций» -> Личный тренер.'
    ) % (
        on if (cfg('coach') or cfg('personal')) else off,
        cap_n,
        on if cfg('hints') else off,
        on if cfg('personal') else off,
        on if cfg('personal_auto') else off,
    )


def _disk_cfg_paths():
    out = []
    here = os.path.dirname(os.path.abspath(__file__))
    out.append(os.path.normpath(os.path.join(
        here, '..', '..', '..', '..', 'configs', 'wormuzz', 'smart_guide.json')))
    try:
        cwd = os.getcwd()
        if cwd:
            out.append(os.path.join(cwd, 'res_mods', 'configs', 'wormuzz', 'smart_guide.json'))
    except Exception:
        pass
    return out


def load_cfg():
    global _CFG, _CFG_PATHS
    _CFG = {
        'coach': True, 'hints': True, 'hints_intensity': 2,
        'personal': True, 'personal_auto': True,
    }
    _CFG_PATHS = _disk_cfg_paths()
    loaded = False
    try:
        import ResMgr
        for vfs in ('configs/wormuzz/smart_guide.json', 'res/configs/wormuzz/smart_guide.json'):
            try:
                if ResMgr.isFile(vfs):
                    sec = ResMgr.openSection(vfs)
                    if sec is not None:
                        data = json.loads(str(sec.asBinary).decode('utf-8'))
                        _CFG.update(data)
                        loaded = True
                        break
            except Exception:
                pass
    except Exception:
        pass
    if not loaded:
        for path in _CFG_PATHS:
            data = _load_json_file(path)
            if data:
                _CFG.update(data)
                break
    upath = user_cfg_path()
    if upath:
        udata = _load_json_file(upath)
        if udata:
            _CFG.update(udata)


def in_battle():
    try:
        from Avatar import PlayerAvatar
        p = BigWorld.player()
        return p is not None and isinstance(p, PlayerAvatar)
    except Exception:
        return False


def arena_period():
    try:
        from Avatar import PlayerAvatar
        p = BigWorld.player()
        if p is None or not isinstance(p, PlayerAvatar):
            return None
        return int(p.arena.period)
    except Exception:
        return None


def prebattle_countdown():
    """Отсчёт 30 с до старта — подсказки в бою не показываем."""
    period = arena_period()
    if period is None:
        return False
    try:
        from constants import ARENA_PERIOD
        return period == ARENA_PERIOD.PREBATTLE
    except Exception:
        return period == 1


def player_own_vehicle():
    """Свой танк под камерой (не союзник в постмортеме)."""
    try:
        from Avatar import PlayerAvatar
        p = BigWorld.player()
        if p is None or not isinstance(p, PlayerAvatar):
            return None
        my_id = getattr(p, 'playerVehicleID', None)
        veh = p.getVehicleAttached()
        if veh is None or my_id is None:
            return None
        try:
            if int(veh.id) != int(my_id):
                return None
        except Exception:
            return None
        return veh
    except Exception:
        return None


def player_tank_alive():
    """Игрок в своём живом танке (не постмортем / не камера союзника)."""
    try:
        veh = player_own_vehicle()
        if veh is None:
            return False
        alive = getattr(veh, 'isAlive', None)
        if callable(alive):
            return bool(alive())
        if alive is not None:
            return bool(alive)
        return float(getattr(veh, 'health', 0) or 0) > 0
    except Exception:
        return False


def own_battle_stats(p=None, vid=None):
    """Своя статистика в бою: урон, фраги, помощь, полученный урон.

    arena.statistics в клиентах WG 2.4 / Lesta 1.46 нет — тренер всегда читал урон 0 и советовал
    «стоишь без урона — смени фланг» при 1800 урона. Берём как панель урона игры:
    sessionProvider.shared.personalEfficiency (+ фраги из arenaDP). None — данных нет.
    """
    try:
        p = p or BigWorld.player()
        if vid is None:
            vid = getattr(p, 'playerVehicleID', None)
    except Exception:
        pass
    try:
        st = p.arena.statistics.getStats(vid)
        if st:
            return st
    except Exception:
        pass
    try:
        from helpers import dependency
        from skeletons.gui.battle_session import IBattleSessionProvider
        from gui.battle_control.battle_constants import PERSONAL_EFFICIENCY_TYPE as _PET
        sp = dependency.instance(IBattleSessionProvider)
        eff = sp.shared.personalEfficiency
        if eff is None:
            return None

        def _total(name):
            kind = getattr(_PET, name, None)
            if kind is None:
                return 0
            try:
                return int(eff.getTotalEfficiency(kind) or 0)
            except Exception:
                return 0

        frags = 0
        try:
            frags = int(getattr(sp.getArenaDP().getVehicleStats(vid), 'frags', 0) or 0)
        except Exception:
            pass
        assist, spotted = _total('ASSIST_DAMAGE'), _total('DETECTION')
        return {
            'damageDealt': _total('DAMAGE'), 'damageReceived': _total('RECEIVED_DAMAGE'),
            'damageAssistedRadio': assist, 'damageAssistedTrack': 0, 'damageAssistedStun': _total('STUN'),
            'damageBlockedByArmor': _total('BLOCKED_DAMAGE'), 'spotted': spotted,
            'spottedEnemiesCount': spotted, 'killCount': frags, 'frags': frags,
        }
    except Exception:
        return None


def hints_combat_active():
    """Истинный бой: только свой живой танк (не отсчёт, не наблюдение за союзниками)."""
    if not in_battle():
        return False
    if not player_tank_alive():
        return False
    if prebattle_countdown():
        return False
    period = arena_period()
    if period is None:
        return True
    try:
        from constants import ARENA_PERIOD
        if period == ARENA_PERIOD.BATTLE:
            return True
        if hasattr(ARENA_PERIOD, 'BONUS') and period == ARENA_PERIOD.BONUS:
            return True
        end = getattr(ARENA_PERIOD, 'AFTERBATTLE', None)
        if end is not None and period >= end:
            return False
    except Exception:
        return period in (2, 3, 4)
    return False


def in_lobby():
    try:
        from Avatar import PlayerAvatar
        p = BigWorld.player()
        return p is not None and not isinstance(p, PlayerAvatar)
    except Exception:
        return False


def is_lesta_client():
    """Мир танков (Lesta) — Tanki.exe, без gambiter.guiflash."""
    try:
        cwd = os.getcwd()
        for rel in ('Tanki.exe', os.path.join('win64', 'Tanki.exe')):
            if os.path.isfile(os.path.join(cwd, rel)):
                return True
    except Exception:
        pass
    return False


def client_label():
    return 'lesta' if is_lesta_client() else 'wg'


def set_last_arena(arena_id):
    global _last_arena_id
    if arena_id is not None:
        _last_arena_id = arena_id


def last_arena_id():
    return _last_arena_id


def current_vehicle():
    try:
        from CurrentVehicle import g_currentVehicle
        if g_currentVehicle.isPresent():
            return g_currentVehicle.item
    except Exception:
        pass
    try:
        from helpers import dependency
        from skeletons.gui.shared import IItemsCache
        ic = dependency.instance(IItemsCache)
        inv_id = getattr(ic.items, 'selectedVehicleInvID', None)
        if inv_id:
            return ic.items.getVehicle(inv_id)
    except Exception:
        pass
    return None


def user_style_path():
    try:
        cwd = os.getcwd()
        if cwd:
            return os.path.join(cwd, 'res_mods', 'configs', 'wormuzz', 'smart_guide_style.json')
    except Exception:
        pass
    return None


def _load_style_db():
    path = user_style_path()
    if not path:
        return {}
    data = _load_json_file(path)
    return data if isinstance(data, dict) else {}


def _save_style_db(data):
    path = user_style_path()
    if not path:
        return False
    try:
        folder = os.path.dirname(path)
        if not os.path.isdir(folder):
            os.makedirs(folder)
        with open(path, 'wb') as f:
            f.write(json.dumps(data, indent=2).encode('utf-8'))
        return True
    except Exception as ex:
        info('save_style: %s' % ex)
        return False


_CD_KEYS = (
    'typeCompDescr', 'vehTypeCompDescr', 'vehicleTypeCompactDescr',
    'originalVehTypeCompDescr', 'vehCompDescr', 'compactDescr',
)


def _result_field(results, name, default=0):
    if results is None:
        return default
    if isinstance(results, dict):
        v = results.get(name, default)
    else:
        v = getattr(results, name, default)
    return default if v is None else v


def _result_any(results, names, default=0):
    for name in names:
        v = _result_field(results, name, None)
        if v is not None and v != '':
            return v
    return default


def _cd_from_blob(blob):
    if blob is None:
        return None
    if isinstance(blob, dict):
        for k in _CD_KEYS:
            v = blob.get(k)
            if v:
                return int(v)
        return None
    for k in _CD_KEYS:
        v = getattr(blob, k, None)
        if v:
            return v
    return None


def type_comp_descr(comp):
    """vehCompDescr → typeCompDescr; type-only CD проходит как есть."""
    if not comp:
        return None
    try:
        comp = int(comp)
    except Exception:
        return None
    try:
        from items import vehicles
        return int(vehicles.getVehicleTypeCompactDescr(comp))
    except Exception:
        return comp


def clear_live_snapshot():
    global _live_snap
    _live_snap = None


def update_live_snapshot(stats, veh_comp=None):
    """Последняя боевая статистика с арены (fallback до прихода итогов с сервера)."""
    global _live_snap
    if not stats:
        return
    try:
        if isinstance(stats, dict):
            src = stats
        else:
            src = {}
            for name in (
                'damageDealt', 'killCount', 'kills', 'deathCount', 'shotCount',
                'piercedCount', 'damageReceived', 'damageBlockedByArmor',
                'damageAssistedRadio', 'damageAssistedTrack', 'damageAssistedStun',
                'spottedEnemiesCount',
            ):
                v = getattr(stats, name, None)
                if v is not None:
                    src[name] = v
        dmg = int(_result_any(src, ('damageDealt', 'damage'), 0) or 0)
        fr = int(_result_any(src, ('killCount', 'kills', 'frags'), 0) or 0)
        shots = int(_result_any(src, ('shotCount', 'shots'), 0) or 0)
        if dmg == 0 and fr == 0 and shots == 0:
            # хотя бы танк боя — чтобы разбор не терял класс
            if veh_comp:
                if _live_snap is None:
                    _live_snap = {'typeCompDescr': int(veh_comp)}
                else:
                    _live_snap['typeCompDescr'] = int(veh_comp)
            return
        blob = {
            'damageDealt': dmg,
            'killCount': fr,
            'shotCount': shots,
            'piercedCount': int(_result_any(src, ('piercedCount', 'pierced'), 0) or 0),
            'deathCount': int(_result_any(src, ('deathCount',), 0) or 0),
            'damageReceived': int(_result_any(src, ('damageReceived',), 0) or 0),
            'damageBlockedByArmor': int(_result_any(src, ('damageBlockedByArmor', 'blocked'), 0) or 0),
            'damageAssistedRadio': int(_result_any(src, ('damageAssistedRadio',), 0) or 0),
            'damageAssistedTrack': int(_result_any(src, ('damageAssistedTrack',), 0) or 0),
            'damageAssistedStun': int(_result_any(src, ('damageAssistedStun',), 0) or 0),
            'spottedEnemiesCount': int(_result_any(src, (
                'spottedEnemiesCount', 'spotted', 'enemiesSpotted'), 0) or 0),
        }
        if veh_comp:
            blob['typeCompDescr'] = int(veh_comp)
        _live_snap = blob
    except Exception as ex:
        info('live_snap: %s' % ex)


def live_snapshot_blob():
    return _live_snap


def stash_live_snapshot(arena_id=None):
    """Копия снапшота на конец боя — не затирается при старте следующего."""
    global _stashed_snap, _stashed_arena
    if not _live_snap:
        return
    _stashed_snap = dict(_live_snap)
    _stashed_arena = arena_id if arena_id is not None else last_arena_id()


def stashed_snapshot():
    return _stashed_snap


def clear_stashed_snapshot():
    global _stashed_snap, _stashed_arena
    _stashed_snap = None
    _stashed_arena = None


def unwrap_battle_results(*args):
    """Персональная статистика боя из аргументов onBattleResultsReceived."""
    queue = [a for a in args if a is not None]
    seen = set()
    while queue:
        blob = queue.pop(0)
        try:
            oid = id(blob)
        except Exception:
            oid = None
        if oid is not None:
            if oid in seen:
                continue
            seen.add(oid)
        if _cd_from_blob(blob):
            return blob
        if isinstance(blob, dict):
            for k in ('personal', 'avatarResults', 'results', 'data'):
                v = blob.get(k)
                if v is not None:
                    queue.append(v)
            for k, v in blob.iteritems():
                try:
                    if isinstance(k, (int, long)) and k > 255 and isinstance(v, dict):
                        queue.insert(0, v)
                except Exception:
                    pass
    for a in args:
        if a is not None and not isinstance(a, (bool, int, long, float, basestring)):
            return a
    return None


def personal_battle_blob(results):
    """Личная статистика из fullForm / compact / personal dict."""
    if results is None or isinstance(results, bool):
        return None
    blob = unwrap_battle_results(results) or results
    if not isinstance(blob, dict):
        return None
    if _result_any(blob, ('damageDealt', 'damage', 'shotCount'), None) is not None:
        return blob
    personal = blob.get('personal')
    if isinstance(personal, dict):
        veh_blob = None
        avatar_blob = None
        for k, v in personal.iteritems():
            if not isinstance(v, dict):
                continue
            if k == 'avatar':
                if _result_any(v, ('damageDealt', 'damage'), None) is not None:
                    avatar_blob = v
                continue
            try:
                if isinstance(k, (int, long)) and int(k) > 255:
                    return v
            except Exception:
                pass
            if _result_any(v, ('damageDealt', 'damage'), None) is not None:
                veh_blob = v
        return veh_blob or avatar_blob
    for k, v in blob.iteritems():
        try:
            if isinstance(k, (int, long)) and int(k) > 255 and isinstance(v, dict):
                if _result_any(v, ('damageDealt', 'damage'), None) is not None:
                    return v
        except Exception:
            pass
    return None


def cached_battle_results():
    """Fallback: fullForm из локального кэша WG после боя."""
    stashed = stashed_snapshot()
    if stashed:
        return stashed
    aid = last_arena_id()
    if not aid:
        return None
    snap = live_snapshot_blob()
    try:
        from Account import PlayerAccount
        p = BigWorld.player()
        if not isinstance(p, PlayerAccount):
            return snap
        from shared_utils.account_helpers.BattleResultsCache import load, convertToFullForm
        keys = []
        name = getattr(p, 'name', None)
        if name:
            keys.append(name)
        dbid = getattr(p, 'databaseID', None)
        if dbid is not None:
            keys.extend((dbid, str(dbid)))
        seen = set()
        for key in keys:
            if key in seen:
                continue
            seen.add(key)
            try:
                compact = load(key, aid)
                if compact:
                    info('cache_results OK aid=%s' % aid)
                    return convertToFullForm(compact)
            except Exception:
                pass
    except Exception as ex:
        info('cache_results: %s' % ex)
    return snap


def veh_comp_from_vehicle(veh):
    if veh is None:
        return None
    try:
        return veh.intCD
    except Exception:
        pass
    for attr in ('compactDescr', 'typeCompactDescr'):
        v = getattr(veh, attr, None)
        if v:
            return v
    try:
        return veh.type.compactDescr
    except Exception:
        return None


def veh_comp_from_results(results):
    if results is None:
        return None
    personal = personal_battle_blob(results)
    if personal is not None:
        cd = _cd_from_blob(personal)
        if cd:
            return cd
    cd = _cd_from_blob(results)
    if cd:
        return cd
    if isinstance(results, dict):
        personal = results.get('personal')
        if isinstance(personal, dict):
            for k, v in personal.iteritems():
                if isinstance(v, dict):
                    cd = _cd_from_blob(v)
                    if cd:
                        return cd
                try:
                    if isinstance(k, (int, long)) and int(k) > 255:
                        return int(k)
                except Exception:
                    pass
    return None


def stash_battle_vehicle(comp=None, tank_class=None, name=None, tier=None):
    """Танк текущего/последнего боя — не путать с выбранным в ангаре."""
    global _last_battle_veh
    prev = _last_battle_veh or {}
    _last_battle_veh = {
        'comp': comp if comp is not None else prev.get('comp'),
        'class': tank_class if tank_class is not None else prev.get('class'),
        'name': name if name is not None else prev.get('name'),
        'tier': tier if tier is not None else prev.get('tier'),
    }


def last_battle_vehicle():
    return _last_battle_veh


def battle_veh_comp(results=None):
    """КомпактDescr танка из боя (не выбранный сейчас в ангаре)."""
    cd = veh_comp_from_results(results)
    if cd:
        return cd
    for snap in (stashed_snapshot(), live_snapshot_blob()):
        cd = _cd_from_blob(snap)
        if cd:
            return cd
    try:
        from gui.mods.smart_guide.smart_coach import statistics
        sess = statistics.active()
        if sess is not None and getattr(sess, 'veh_comp', None):
            return sess.veh_comp
    except Exception:
        pass
    lb = _last_battle_veh or {}
    return lb.get('comp')


def _find_in_results(results, names):
    """Поиск поля в дереве итогов боя (personal / vehicle / avatar)."""
    if results is None:
        return None
    queue = [results]
    seen = set()
    while queue:
        blob = queue.pop(0)
        try:
            oid = id(blob)
        except Exception:
            oid = repr(blob)
        if oid in seen:
            continue
        seen.add(oid)
        if isinstance(blob, dict):
            val = _result_any(blob, names, None)
            if val is not None and val != '':
                return val
            for v in blob.itervalues():
                if isinstance(v, dict):
                    queue.append(v)
    return None


def _parse_survived(blob, results_root=None):
    """Выжил ли игрок. Без deathCount не считаем погибшим (раньше default=1 ломал разбор)."""
    dc = _result_any(blob, ('deathCount', 'deaths', 'timesDestroyed'), None)
    if dc is None and results_root is not None:
        dc = _find_in_results(results_root, ('deathCount', 'deaths', 'timesDestroyed'))
    if dc is not None:
        return int(dc) == 0
    alive = _result_any(blob, ('isAlive', 'survived', 'alive'), None)
    if alive is None and results_root is not None:
        alive = _find_in_results(results_root, ('isAlive', 'survived', 'alive'))
    if alive is not None:
        if isinstance(alive, (int, long)):
            return int(alive) != 0
        return bool(alive)
    return True


def parse_battle_results(results):
    out = {
        'dmg': 0, 'frags': 0, 'assist': 0, 'shots': 0, 'pierced': 0,
        'survived': True, 'alive': True, 'blocked': 0, 'received': 0,
        'spotted': 0, 'spot_assist': 0,
    }
    if results is None:
        return out
    blob = personal_battle_blob(results) or results
    try:
        out['dmg'] = int(_result_any(blob, ('damageDealt', 'damage'), 0) or 0)
        out['frags'] = int(_result_any(blob, ('killCount', 'kills', 'frags'), 0) or 0)
        out['assist'] = int(_result_any(blob, ('damageAssistedRadio',), 0) or 0)
        out['spot_assist'] = out['assist']
        out['assist'] += int(_result_any(blob, ('damageAssistedTrack', 'damageAssistedStun'), 0) or 0)
        out['spotted'] = int(_result_any(blob, (
            'spottedEnemiesCount', 'spotted', 'enemiesSpotted', 'spotCount'), 0) or 0)
        out['shots'] = int(_result_any(blob, ('shotCount', 'shots', 'directHits'), 0) or 0)
        out['pierced'] = int(_result_any(blob, ('piercedCount', 'piercings', 'pierced'), 0) or 0)
        out['survived'] = _parse_survived(blob, results)
        out['alive'] = out['survived']
        out['blocked'] = int(_result_any(blob, ('damageBlockedByArmor', 'blocked'), 0) or 0)
        out['received'] = int(_result_any(blob, ('damageReceived',), 0) or 0)
        dur = _find_in_results(results, (
            'duration', 'battleLength', 'battleDuration', 'battleTime'))
        if dur is None:
            dur = _result_any(blob, ('duration', 'battleLength', 'battleTime'), 0)
        life = _result_any(blob, (
            'lifeTime', 'avatarLifeTime', 'timeAlive', 'survivalSecs'), None)
        out['battle_duration_sec'] = int(dur or 0)
        out['player_death_time_sec'] = int(life or 0) if life is not None else 0
        if out['survived']:
            out['survival'] = out['battle_duration_sec'] or out['player_death_time_sec']
        elif out['player_death_time_sec'] > 0:
            out['survival'] = out['player_death_time_sec']
        out['battleTime'] = out['battle_duration_sec']
    except Exception:
        pass
    return out


def _stats_survived_battles(rec):
    fn = getattr(rec, 'getSurvivedBattles', None)
    if fn is None:
        return 0
    try:
        return int(fn() or 0)
    except Exception:
        return 0


def vehicle_profile_by_comp(comp_descr):
    out = {
        'battles': 0, 'avg_dmg': 0, 'winrate': 0.0, 'survival': 0.0,
        'avg_frags': 0.0, 'avg_spot': 0.0, 'assist': 0.0,
        'hit_pct': 0.0, 'pierce_pct': 0.0,
    }
    if not comp_descr:
        return out
    dossier = None
    try:
        from helpers import dependency
        from skeletons.gui.shared import IItemsCache
        ic = dependency.instance(IItemsCache)
        dossier = ic.items.getVehicleDossier(comp_descr)
    except Exception:
        pass
    if dossier is None:
        return out
    try:
        rec = dossier.getRandomStats()
        if rec is None:
            return out
        b = int(rec.getBattlesCount() or 0)
        out['battles'] = b
        if not b:
            return out
        out['avg_dmg'] = int(rec.getAvgDamage() or 0)
        try:
            out['winrate'] = float(rec.getWinsEfficiency() or 0.0)
        except Exception:
            w = int(rec.getWinsCount() or 0)
            out['winrate'] = w * 100.0 / b
        try:
            out['survival'] = float(rec.getSurvivedRate() or 0.0)
        except Exception:
            s = _stats_survived_battles(rec)
            out['survival'] = s * 100.0 / b
        try:
            out['avg_frags'] = float(rec.getAvgFrags() or 0.0)
        except Exception:
            out['avg_frags'] = float(rec.getFragsCount() or 0) / b
        shots = int(rec.getShotsCount() or 0)
        pierced = int(rec.getPiercedCount() or 0)
        if shots:
            out['pierce_pct'] = pierced * 100.0 / shots
    except Exception:
        pass
    return out


def record_battle_style(veh_int_cd, results):
    if veh_int_cd is None or results is None:
        return
    try:
        key = str(int(veh_int_cd))
        db = _load_style_db()
        hist = db.get(key, [])
        if not isinstance(hist, list):
            hist = []
        br = parse_battle_results(results)
        hist.append({
            'dmg': br['dmg'],
            'frags': br['frags'],
            'spot': br['spot_assist'],
            'spotted': br['spotted'],
            'shots': br['shots'],
            'pierced': br['pierced'],
            'survived': br['survived'],
        })
        db[key] = hist[-12:]
        _save_style_db(db)
    except Exception as ex:
        info('record_style: %s' % ex)


def recent_style(veh_int_cd, n=6):
    if veh_int_cd is None:
        return None
    hist = _load_style_db().get(str(int(veh_int_cd)), [])
    if not hist:
        return None
    chunk = hist[-n:]
    if not chunk:
        return None
    cnt = float(len(chunk))
    return {
        'battles': len(chunk),
        'avg_dmg': sum(x.get('dmg', 0) for x in chunk) / cnt,
        'avg_frags': sum(x.get('frags', 0) for x in chunk) / cnt,
        'avg_spot': sum(x.get('spot', 0) for x in chunk) / cnt,
        'avg_spotted': sum(x.get('spotted', 0) for x in chunk) / cnt,
        'survival': sum(1 for x in chunk if x.get('survived')) / cnt,
        'hit_pct': (sum(x.get('pierced', 0) for x in chunk) * 100.0
                    / max(sum(x.get('shots', 0) for x in chunk), 1)),
    }


def vehicle_profile(veh):
    """Профиль игрока на этом танке (досье WG)."""
    out = {
        'battles': 0, 'avg_dmg': 0, 'winrate': 0.0, 'survival': 0.0,
        'avg_frags': 0.0, 'avg_spot': 0.0, 'assist': 0.0,
        'hit_pct': 0.0, 'pierce_pct': 0.0,
    }
    if veh is None:
        return out
    dossier = None
    try:
        int_cd = veh.intCD
    except Exception:
        int_cd = None
    if int_cd is not None:
        try:
            from helpers import dependency
            from skeletons.gui.shared import IItemsCache
            ic = dependency.instance(IItemsCache)
            dossier = ic.items.getVehicleDossier(int_cd)
        except Exception:
            pass
    if dossier is None:
        try:
            dossier = veh.getDossier()
        except Exception:
            pass
    if dossier is None:
        return out
    try:
        rec = dossier.getRandomStats()
        if rec is None:
            return out
        b = int(rec.getBattlesCount() or 0)
        out['battles'] = b
        if not b:
            return out
        out['avg_dmg'] = int(rec.getAvgDamage() or 0)
        try:
            out['winrate'] = float(rec.getWinsEfficiency() or 0.0)
        except Exception:
            w = int(rec.getWinsCount() or 0)
            out['winrate'] = w * 100.0 / b
        try:
            out['survival'] = float(rec.getSurvivedRate() or 0.0)
        except Exception:
            s = _stats_survived_battles(rec)
            out['survival'] = s * 100.0 / b
        try:
            out['avg_frags'] = float(rec.getAvgFrags() or 0.0)
        except Exception:
            out['avg_frags'] = float(rec.getFragsCount() or 0) / b
        try:
            out['avg_spot'] = float(rec.getAvgSpottedEnemies() or 0.0)
        except Exception:
            pass
        ar = int(getattr(rec, 'getDamageAssistedRadio', lambda: 0)() or 0)
        at = int(getattr(rec, 'getDamageAssistedTrack', lambda: 0)() or 0)
        if hasattr(rec, 'getDamageAssistedRadio'):
            try:
                ar = int(rec.getDamageAssistedRadio() or 0)
            except Exception:
                pass
        if hasattr(rec, 'getDamageAssistedTrack'):
            try:
                at = int(rec.getDamageAssistedTrack() or 0)
            except Exception:
                pass
        out['assist'] = float(ar + at) / b
        shots = int(rec.getShotsCount() or 0)
        hits = int(rec.getHitsCount() or 0)
        pierced = int(rec.getPiercedCount() or 0)
        if shots:
            out['hit_pct'] = hits * 100.0 / shots
            out['pierce_pct'] = pierced * 100.0 / shots
    except Exception:
        pass
    return out


def vehicle_battle_stats(veh):
    p = vehicle_profile(veh)
    return p['battles'], p['avg_dmg']


def bind_xfw_event(modname, handler):
    try:
        import game as gmod
    except Exception:
        return False
    reg = None
    for name in ('xfw.events', 'xfw'):
        try:
            m = __import__(name, fromlist=['registerEvent'])
            reg = getattr(m, 'registerEvent', None)
            if callable(reg):
                break
        except Exception:
            continue
    if reg is None:
        return False

    @reg(gmod, modname)
    def _wrap(*a, **k):
        try:
            return handler(*a, **k)
        except Exception as ex:
            info('xfw %s: %s' % (modname, ex))
        return None

    return True
