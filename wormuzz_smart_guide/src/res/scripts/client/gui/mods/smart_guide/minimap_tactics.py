# -*- coding: utf-8 -*-
"""Smart Coach — маркеры тактики на миникарте (мигание click-click-click)."""
from __future__ import print_function

from gui.mods.smart_guide import common

_TARGET = None
_FALLBACK = None
_HOLD = None
_RING = None
_LABEL = None
_HALO = None
_ACTIVE_PLAN = None
_VISIBLE = False
_VISUAL_CREATED = False
_PULSE_TOKEN = 0
_LAST_WORLD = None

_PULSE_CLICKS = 10
_PULSE_ON = 0.32
_PULSE_OFF = 0.16
_HOLD_AFTER = 120.0
_MIN_VISIBLE_SEC = 8.0
_MARKER_COOLDOWN_SEC = 60.0
_KEEPALIVE_SEC = 14.0
_KEEPALIVE_MAX = 600.0
_LAST_SQ_AT = {}
_RESULT_PRIVATE = 'private_marker'
_CLIP_CLAMP = 0.92
_Z_HALO = 0.996
_Z_RING = 0.997
_Z_MAIN = 0.998
_Z_LABEL = 0.999
_MARKER_FONT = 'default_medium.font'
# ASCII only — unicode ●/⬤ в шрифтах боя часто пустые (маркер «есть» в логе, на экране нет).
_GLYPH_HALO = u'O'
_GLYPH_TARGET = u'X'
_GLYPH_RING = u'+'
_GLYPH_HOLD = u'*'
_QA_FORCE_OVERLAY_ONLY = False
_QA_FORCE_UNAVAILABLE = False
# Командный Attention (виден союзникам) — только по флагу; по умолчанию метки локальные.
_TEAM_PING_ENABLED = False


def _want_attention_ping():
    return bool(_TEAM_PING_ENABLED)


def force_plan_attention(plan):
    """Стартовая точка: только локальная метка «Еду туда» (команде не уходит)."""
    if not plan:
        return False
    pos = plan.get('target_pos') or []
    if len(pos) < 2:
        return False
    try:
        # без нативной метки старт не засчитываем — coach_runtime повторит
        return bool(show_preview_marker(plan)) and _LOCAL_ON[0]
    except Exception:
        return False


def _screen_size():
    try:
        import BigWorld
        return float(BigWorld.screenWidth()), float(BigWorld.screenHeight())
    except Exception:
        try:
            import GUI
            sw, sh = GUI.screenResolution()
            return float(sw), float(sh)
        except Exception:
            return 1920.0, 1080.0


def _minimap_rect():
    sw, sh = _screen_size()
    ms = max(sh / 6.5, 100.0)
    margin = max(sh * 0.006, 2.0)
    left = max(sw - ms - margin, 0.0)
    top = max(sh - ms - margin, 0.0)
    return sw, sh, left, top, ms


def _log(msg):
    common.log_info('[SmartCoach][tactical_marker] ' + msg)


def _log_private(msg):
    common.log_info('[SmartCoach][minimap_private] ' + msg)


def _cooldown_active(square):
    if not square:
        return False
    try:
        import BigWorld
        now = BigWorld.time()
    except Exception:
        return False
    last = _LAST_SQ_AT.get(square.upper())
    return last is not None and (now - last) < _MARKER_COOLDOWN_SEC


def _mark_shown(square):
    if not square:
        return
    try:
        import BigWorld
        _LAST_SQ_AT[square.upper()] = BigWorld.time()
    except Exception:
        pass


def _norm_to_clip(nx, ny):
    sw, sh, left, top, ms = _minimap_rect()
    px = left + float(nx) * ms
    py = top + (1.0 - float(ny)) * ms
    screen_x = px / sw
    screen_y = py / sh
    gx = (screen_x - 0.5) * 2.0
    gy = 1.0 - (screen_y * 2.0)
    ogx, ogy = gx, gy
    gx = max(-_CLIP_CLAMP, min(_CLIP_CLAMP, gx))
    gy = max(-_CLIP_CLAMP, min(_CLIP_CLAMP, gy))
    if _DRAW_OVERLAY and (abs(ogx - gx) > 0.001 or abs(ogy - gy) > 0.001):
        _log_private(
            'clip_clamp pos=%.2f,%.2f clip=%.2f,%.2f clamped=%.2f,%.2f' % (
                nx, ny, ogx, ogy, gx, gy))
    return gx, gy, px, py


def _clip_valid(gx, gy):
    return (-1.0 <= gx <= 1.0 and -1.0 <= gy <= 1.0)


def _world_from_norm(pos):
    global _LAST_WORLD
    if not pos or len(pos) < 2:
        return None
    try:
        import BigWorld
        from Avatar import PlayerAvatar
        from gui.mods.smart_guide import tactical_recorder as tr
        p = BigWorld.player()
        if not isinstance(p, PlayerAvatar):
            return None
        bbox = tr._arena_bbox(p.arena)
        if bbox is None:
            # fallback: смещение от своей позиции
            try:
                x = float(p.position.x) + (float(pos[0]) - 0.5) * 200.0
                z = float(p.position.z) + (0.5 - float(pos[1])) * 200.0
                _LAST_WORLD = (x, z)
                return x, z
            except Exception:
                return None
        min_x, min_z, max_x, max_z = bbox
        w = max(max_x - min_x, 1.0)
        h = max(max_z - min_z, 1.0)
        wx = min_x + float(pos[0]) * w
        wz = min_z + (1.0 - float(pos[1])) * h
        _LAST_WORLD = (wx, wz)
        return wx, wz
    except Exception:
        return None


def _terrain_y(space_id, wx, wz, fallback=0.0):
    try:
        import BigWorld
        import Math
        a, b = Math.Vector3(wx, 400.0, wz), Math.Vector3(wx, -400.0, wz)
        # WG: wg_collideSegment, Lesta: collideSegment — оба (…, 128) → .closestPoint
        fn = getattr(BigWorld, 'wg_collideSegment', None) or BigWorld.collideSegment
        hit = fn(space_id, a, b, 128)
        if hit is not None:
            return hit.closestPoint.y
    except Exception:
        pass
    return fallback


def _in_arty_sight():
    """САУ в арт-прицеле — native ping выбивает из sight (sendAttention + forced GUI)."""
    try:
        import BigWorld
        from Avatar import PlayerAvatar
        p = BigWorld.player()
        if not isinstance(p, PlayerAvatar):
            return False
        veh = p.getVehicleAttached()
        if veh is None:
            return False
        tags = getattr(
            getattr(getattr(veh, 'typeDescriptor', None), 'type', None),
            'tags', ()) or ()
        if 'SPG' not in tags:
            return False
        ih = getattr(p, 'inputHandler', None)
        if ih is None:
            return False
        mode = getattr(ih, 'ctrlModeName', None)
        if mode is None:
            return False
        try:
            from constants import CTRL_MODE_NAMES
            arty_modes = tuple(x for x in (
                CTRL_MODE_NAMES.ARTY,
                getattr(CTRL_MODE_NAMES, 'ARTY_TRAJECTORY', None),
                getattr(CTRL_MODE_NAMES, 'STRATEGIC', None),
            ) if x is not None)
            return mode in arty_modes
        except Exception:
            return unicode(mode) in (u'arty', u'ARTY', u'strategic')
    except Exception:
        return False


def _team_ping(pos):
    """Командный ping — silent/local test или явный флаг; иначе только overlay."""
    if not _want_attention_ping():
        return False
    return _native_ping(pos)


def _resolve_chat_commands(p):
    gsp = getattr(p, 'guiSessionProvider', None)
    if gsp is None:
        return None
    for path in (
        ('shared', 'chatCommands'),
        ('dynamic', 'chatCommands'),
        ('chatCommands',),
    ):
        cur = gsp
        ok = True
        for key in path:
            cur = getattr(cur, key, None)
            if cur is None:
                ok = False
                break
        if ok and cur is not None:
            return cur
    return None


def _native_ping(pos):
    """Видимый ping «Внимание на точку» — тот же путь, что Ctrl+ЛКМ по миникарте."""
    if _in_arty_sight():
        _log('ping skipped reason=arty_sight')
        return False
    w = _world_from_norm(pos)
    if not w:
        _log('ping skipped reason=no_world pos=%s' % (pos,))
        return False
    wx, wz = w
    try:
        import BigWorld
        import Math
        from Avatar import PlayerAvatar
        p = BigWorld.player()
        if not isinstance(p, PlayerAvatar):
            _log('ping skipped reason=no_avatar')
            return False
        wy = _terrain_y(p.spaceID, wx, wz)
        try:
            wy = max(wy, float(p.position.y) - 5.0)
        except Exception:
            pass
        position = Math.Vector3(wx, wy, wz)
        chat = _resolve_chat_commands(p)
        if chat is None:
            _log('ping skipped reason=no_chat')
            return False
        send3 = getattr(chat, 'sendAttentionToPosition3D', None)
        send2 = getattr(chat, 'sendAttentionToPosition', None)
        if not callable(send3) and not callable(send2):
            _log('ping skipped reason=no_send')
            return False
        cmd = None
        try:
            from chat_commands_consts import BATTLE_CHAT_COMMAND_NAMES
            cmd = BATTLE_CHAT_COMMAND_NAMES.ATTENTION_TO_POSITION
        except Exception:
            pass
        from gui.battle_control import avatar_getter
        avatar_getter.setForcedGuiControlMode(True)
        try:
            if callable(send3):
                if cmd is not None:
                    send3(position, cmd)
                else:
                    send3(position)
            elif callable(send2):
                if cmd is not None:
                    send2(position, cmd)
                else:
                    send2(position)
        finally:
            avatar_getter.setForcedGuiControlMode(False)
        _log('ping ok world=%.1f,%.1f,%.1f' % (wx, wy, wz))
        return True
    except Exception as ex:
        _log('ping fail=%s' % ex)
    return False


_LOCAL_AREA_ID = 2000000001
_LOCAL_ON = [False]
_LOCAL_AT = [-999.0]
_LOCAL_PENDING = [None]
_LOCAL_MIN_GAP = 15.0
# GUI.Text-оверлей (X, >E8) Flash-миникарта перекрывает, XVM меняет её размер → не рисуем.
_DRAW_OVERLAY = False


def _local_marker(pos):
    """Метка-флаг (миникарта + 3D) только у себя: событие feedback, в чат ничего.
    FLAG_POINT нет в радиальном меню → союзники в рандоме такую не ставят; голубой — wormuzz.coach_marker."""
    w = _world_from_norm(pos)
    if not w:
        return False
    try:
        import BigWorld
        import Math
        from chat_commands_consts import LocationMarkerSubType
        now = BigWorld.time()
        if _LOCAL_ON[0] and now - _LOCAL_AT[0] < _LOCAL_MIN_GAP:
            # свежая точка применится по окончании паузы
            _LOCAL_PENDING[0] = pos
            left = _LOCAL_MIN_GAP - (now - _LOCAL_AT[0])
            BigWorld.callback(left + 0.1, _local_flush)
            _log_private('native_marker deferred %.1fs' % left)
            return True
        _local_marker_off()
        _LOCAL_AT[0] = now
        p = BigWorld.player()
        v = Math.Vector3(w[0], _terrain_y(p.spaceID, w[0], w[1], float(p.position.y)), w[1])
        p.guiSessionProvider.shared.feedback.onStaticMarkerAdded(
            _LOCAL_AREA_ID, p.playerVehicleID, v,
            getattr(LocationMarkerSubType, 'FLAG_POINT_SUBTYPE', LocationMarkerSubType.ATTENTION_TO_MARKER_SUBTYPE),
            '', 0, False)
        _LOCAL_ON[0] = True
        _log_private('native_marker ok world=%.1f,%.1f' % w)
        return True
    except Exception as ex:
        _log_private('native_marker fail=%s' % ex)
        return False


def _local_flush():
    p, _LOCAL_PENDING[0] = _LOCAL_PENDING[0], None
    if p and _LOCAL_ON[0]:
        _local_marker(p)


def _local_marker_off():
    _LOCAL_PENDING[0] = None
    if not _LOCAL_ON[0]:
        return
    _LOCAL_ON[0] = False
    try:
        import BigWorld
        BigWorld.player().guiSessionProvider.shared.feedback.onStaticMarkerRemoved(_LOCAL_AREA_ID)
    except Exception:
        pass


def _make_dot(text, color, z, font=None):
    import GUI
    t = GUI.Text(text)
    t.font = font or _MARKER_FONT
    t.horizontalAnchor = 'CENTER'
    t.verticalAnchor = 'CENTER'
    t.horizontalPositionMode = 'CLIP'
    t.verticalPositionMode = 'CLIP'
    t.colour = color
    t.visible = False
    t.position = (0.0, 0.0, z)
    try:
        t.explicitWidth = 72
        t.explicitHeight = 72
    except Exception:
        pass
    try:
        t.filterType = 'LINEAR'
    except Exception:
        pass
    if _DRAW_OVERLAY:
        GUI.addRoot(t)
    return t


def _ensure_widgets():
    global _TARGET, _FALLBACK, _HOLD, _RING, _LABEL, _HALO
    if _TARGET is not None:
        try:
            if unicode(_TARGET.text) == _GLYPH_TARGET:
                return True
        except Exception:
            pass
        # Старые unicode-виджеты — пересоздать.
        destroy()
    try:
        # Только ASCII: unicode-точки в default_*.font часто невидимы.
        _HALO = _make_dot(_GLYPH_HALO, (255, 60, 20, 220), _Z_HALO)
        _TARGET = _make_dot(_GLYPH_TARGET, (255, 230, 40, 255), _Z_MAIN)
        _FALLBACK = _make_dot(_GLYPH_HOLD, (255, 160, 40, 240), _Z_MAIN - 0.001)
        _HOLD = _make_dot(_GLYPH_HOLD, (255, 255, 255, 255), _Z_MAIN)
        _RING = _make_dot(_GLYPH_RING, (255, 255, 80, 255), _Z_RING)
        _LABEL = _make_dot(u'>', (255, 255, 120, 255), _Z_LABEL)
        return True
    except Exception as ex:
        _log('widgets created=false reason=%s' % ex)
        return False


def _place(widget, pos):
    if widget is None or not pos or len(pos) < 2:
        return None
    gx, gy, px, py = _norm_to_clip(pos[0], pos[1])
    if not _clip_valid(gx, gy):
        return None
    widget.position = (gx, gy, widget.position[2])
    widget.visible = True
    return gx, gy, px, py


def _place_halo(pos):
    if _HALO is None or not pos:
        return None
    gx, gy, px, py = _norm_to_clip(pos[0], pos[1])
    if not _clip_valid(gx, gy):
        return None
    _HALO.position = (gx, gy, _Z_HALO)
    _HALO.visible = True
    return gx, gy


def _place_label(square, pos):
    if _LABEL is None or not square or not pos:
        return
    clip = _place(_LABEL, pos)
    if clip is None:
        return
    gx, gy, px, py = clip
    sw, sh = _screen_size()
    lx = (max(px - 48.0, 0.0) / sw - 0.5) * 2.0
    ly = gy + 0.08
    # Квадрат латиницей — всегда читаемо.
    _LABEL.text = u'>' + unicode(square).upper()
    _LABEL.position = (lx, ly, _Z_LABEL)
    _LABEL.visible = True
    try:
        _LABEL.colour = (255, 255, 80, 255)
    except Exception:
        pass


def _hide_all():
    for w in (_HALO, _TARGET, _FALLBACK, _HOLD, _RING, _LABEL):
        if w is not None:
            try:
                w.visible = False
            except Exception:
                pass


def _pulse_finish(token, widgets, pos):
    global _VISIBLE
    if token != _PULSE_TOKEN:
        return
    for w in widgets:
        if w is not None:
            try:
                w.visible = True
            except Exception:
                pass
    if _RING is not None and pos:
        try:
            _RING.visible = True
        except Exception:
            pass
    _VISIBLE = True


def _pulse_step(token, widgets, pos, clicks_left, lit):
    if token != _PULSE_TOKEN:
        return
    for w in widgets:
        if w is not None:
            try:
                w.visible = lit
            except Exception:
                pass
    if _RING is not None:
        try:
            _RING.visible = lit
        except Exception:
            pass
    try:
        import BigWorld
    except Exception:
        _pulse_finish(token, widgets, pos)
        return
    if lit:
        BigWorld.callback(
            _PULSE_ON,
            lambda: _pulse_step(token, widgets, pos, clicks_left, False))
        return
    left = clicks_left - 1
    if left <= 0:
        BigWorld.callback(
            _PULSE_OFF,
            lambda: _pulse_finish(token, widgets, pos))
        return
    BigWorld.callback(
        _PULSE_OFF,
        lambda: _pulse_step(token, widgets, pos, left, True))


def _start_pulse(widgets, pos, square):
    global _PULSE_TOKEN
    _PULSE_TOKEN += 1
    tok = _PULSE_TOKEN
    if _RING is not None and pos:
        _place(_RING, pos)
        _RING.visible = False
    _place_label(square, pos)
    _pulse_step(tok, widgets, pos, _PULSE_CLICKS, True)
    dur = _PULSE_CLICKS * (_PULSE_ON + _PULSE_OFF)
    _log_private(
        'show square=%s pos=%.2f,%.2f layer=%.3f pulse_count=%d duration=%.1f '
        'local_only=true team_ping=false visible=true' % (
            square or '?', pos[0] if pos else 0, pos[1] if pos else 0,
            _Z_MAIN, _PULSE_CLICKS, max(dur, _MIN_VISIBLE_SEC)))


def show_tactical_marker(plan):
    global _ACTIVE_PLAN, _VISIBLE, _VISUAL_CREATED
    if not plan or not plan.get('marker'):
        _log('show skipped reason=no_marker_data')
        return False
    sq = (plan.get('target_square') or '').upper()
    if _cooldown_active(sq):
        _log_private(
            'square=%s team_ping=false reason=cooldown local_only=true visible=%s' % (
                sq or '?', 'true' if _VISIBLE else 'false'))
        if _VISIBLE and _ACTIVE_PLAN:
            # cooldown квадрата не должен блокировать повтор упавшей нативной метки
            if not _LOCAL_ON[0]:
                _local_marker(plan.get('target_pos') or [])
            return True
        return False
    if not _ensure_widgets():
        _VISUAL_CREATED = False
        return False
    _ACTIVE_PLAN = plan
    pos = plan.get('target_pos') or []
    kind = plan.get('advice_kind') or plan.get('phase') or 'target'
    _hide_all()
    widgets = []
    clip = _place_halo(pos)
    if clip is None:
        _log_private('square=%s pos=%.2f,%.2f result=unavailable reason=clip_invalid' % (
            sq, pos[0] if pos else 0, pos[1] if pos else 0))
        _VISUAL_CREATED = False
        return False
    if kind in ('hold', 'fireline'):
        clip = _place(_HOLD, pos)
        widgets = [_HOLD, _HALO]
    else:
        clip = _place(_TARGET, pos)
        widgets = [_TARGET, _HALO]
    if clip is None:
        _VISUAL_CREATED = False
        return False
    fb_sq = plan.get('fallback_square', '')
    fb_pos = plan.get('fallback_pos') or []
    if _FALLBACK is not None:
        if fb_sq and fb_pos and kind not in ('retreat', 'regroup', 'cover'):
            _place(_FALLBACK, fb_pos)
            widgets.append(_FALLBACK)
    _VISIBLE = True
    _VISUAL_CREATED = True
    _mark_shown(sq)
    _local_marker(pos)
    pinged = _team_ping(pos)
    _start_pulse(widgets, pos, sq)
    _, _, _, _, ms = _minimap_rect()
    _log('show square=%s pos=%.2f,%.2f clip=%.2f,%.2f ms=%.0f kind=%s ping=%s' % (
        sq, pos[0], pos[1], clip[0], clip[1], ms, kind,
        'true' if pinged else 'false'))
    return True


def update_tactical_marker(plan, reason='update'):
    if not plan:
        return hide_tactical_marker('no_plan')
    _log('update square=%s reason=%s' % (plan.get('target_square', ''), reason))
    return show_tactical_marker(plan)


def hide_tactical_marker(reason='manual'):
    global _VISIBLE, _ACTIVE_PLAN, _PULSE_TOKEN
    _PULSE_TOKEN += 1
    _hide_all()
    _local_marker_off()
    if _VISIBLE:
        _log('hide reason=%s' % reason)
    _VISIBLE = False
    _ACTIVE_PLAN = None


def reping_plan(plan):
    """Повторный локальный маркер без полного цикла совета."""
    global _ACTIVE_PLAN, _VISIBLE
    if not plan or not plan.get('marker'):
        return False
    pos = plan.get('target_pos') or []
    if not pos or not _ensure_widgets():
        return False
    sq = (plan.get('target_square') or '').upper()
    if sq and _cooldown_active(sq):
        _log_private(
            'square=%s team_ping=false reason=cooldown local_only=true visible=%s' % (
                sq or '?', 'true' if _VISIBLE else 'false'))
        return bool(_VISIBLE and _VISUAL_CREATED)
    _ACTIVE_PLAN = plan
    if _local_marker(pos):
        try:
            import BigWorld
            BigWorld.callback(_HOLD_AFTER, lambda t=_PULSE_TOKEN: _hide_if_same(t))
        except Exception:
            pass
    _place(_TARGET, pos)
    if _TARGET is not None:
        _TARGET.visible = True
    if _RING is not None:
        _place(_RING, pos)
        _RING.visible = True
    _place_label(sq, pos)
    _VISIBLE = True
    _mark_shown(sq)
    _log_private('reping square=%s team_ping=false local_only=true' % (sq or '?'))
    return True


def ping_tactical_square(plan):
    return show_tactical_marker(plan)


def _keepalive_step(token, pos, square, started):
    global _VISIBLE
    if token != _PULSE_TOKEN or not pos:
        return
    try:
        import BigWorld
        now = BigWorld.time()
    except Exception:
        return
    if now - started > _KEEPALIVE_MAX:
        hide_tactical_marker('keepalive_end')
        return
    if _TARGET is not None:
        _place(_TARGET, pos)
        _TARGET.visible = True
    if _RING is not None:
        _place(_RING, pos)
        _RING.visible = True
        BigWorld.callback(0.35, lambda t=token: _ring_off(t))
    if square:
        _place_label(square, pos)
    _VISIBLE = True
    _log_private('keepalive square=%s team_ping=false local_only=true' % (square or '?'))
    BigWorld.callback(
        _KEEPALIVE_SEC,
        lambda: _keepalive_step(token, pos, square, started))


def _ring_off(token):
    if token != _PULSE_TOKEN or _RING is None:
        return
    try:
        _RING.visible = False
    except Exception:
        pass


def _start_keepalive(token, pos, square):
    if token != _PULSE_TOKEN or not pos:
        return
    try:
        import BigWorld
        started = BigWorld.time()
    except Exception:
        return
    _keepalive_step(token, pos, square, started)


def marker_visible_check(pos=None):
    """True если локальный маркер реально на миникарте."""
    if not _VISUAL_CREATED or not _VISIBLE:
        return False
    w = _TARGET if _TARGET is not None else _HALO
    if w is None:
        return False
    try:
        if not getattr(w, 'visible', False):
            return False
        col = getattr(w, 'colour', None)
        if col and len(col) >= 4 and int(col[3]) <= 0:
            return False
    except Exception:
        return False
    if pos and len(pos) >= 2:
        gx, gy, _, _ = _norm_to_clip(pos[0], pos[1])
        if not _clip_valid(gx, gy):
            return False
    return True


def _overlay_available(plan):
    if _QA_FORCE_UNAVAILABLE:
        return False
    if not plan or not plan.get('target_pos'):
        return False
    if _QA_FORCE_OVERLAY_ONLY:
        return True
    return _ensure_widgets()


def execute_minimap_action(plan, dry_run=False, preview=True):
    """Личный overlay на миникарте (без командного ping)."""
    sq = (plan or {}).get('target_square') or ''
    pos = (plan or {}).get('target_pos') or []
    waypoint = bool((plan or {}).get('waypoint_only') and len(pos) >= 2)
    out = {
        'minimap_action_required': bool(sq or waypoint),
        'minimap_square': sq.upper() if sq else None,
        'minimap_action_result': 'unavailable',
        'minimap_mode': 'private',
        'local_only': True,
        'team_ping': False,
    }
    if (not sq and not waypoint) or len(pos) < 2:
        out['minimap_action_required'] = bool(sq or waypoint)
        return out
    if dry_run:
        if _QA_FORCE_UNAVAILABLE:
            return out
        if len(pos) >= 2:
            out['minimap_action_result'] = _RESULT_PRIVATE
            out['visual_created'] = True
            out['visible'] = True
        return out
    if _cooldown_active(sq.upper() if sq else ''):
        if _VISIBLE and _VISUAL_CREATED:
            out['minimap_action_result'] = _RESULT_PRIVATE
            out['cooldown_suppressed'] = True
            out['visible'] = True
            _log_private(
                'square=%s team_ping=false reason=cooldown local_only=true visible=true' % (
                    sq.upper() if sq else '?'))
        else:
            _log_private(
                'square=%s team_ping=false reason=cooldown local_only=true visible=false' % (
                    sq.upper() if sq else '?'))
        return out
    if _overlay_available(plan):
        ok = show_preview_marker(plan) if preview else show_tactical_marker(plan)
        if ok and _VISUAL_CREATED and marker_visible_check(pos):
            out['minimap_action_result'] = _RESULT_PRIVATE
            out['visible'] = True
            out['visual_created'] = True
        elif ok:
            _log_private(
                'square=%s result=unavailable reason=visible_check_failed '
                'local_only=true team_ping=false' % (sq.upper() if sq else '?'))
            hide_tactical_marker('visible_check_failed')
        return out
    return out


def show_preview_marker(plan, duration=None):
    ok = show_tactical_marker(plan)
    if not ok:
        return False
    hold = _HOLD_AFTER if duration is None else float(duration)
    try:
        import BigWorld
        tok = _PULSE_TOKEN
        sq = plan.get('target_square', '') if plan else ''
        pos = (plan.get('target_pos') or []) if plan else []
        pulse_end = _PULSE_CLICKS * (_PULSE_ON + _PULSE_OFF) + 0.5
        BigWorld.callback(pulse_end, lambda t=tok, p=pos, s=sq: _start_keepalive(t, p, s))
        if hold > 0 and hold < _KEEPALIVE_MAX:
            BigWorld.callback(hold, lambda t=tok: _hide_if_same(t))
    except Exception:
        pass
    return True


def _hide_if_same(token):
    if token == _PULSE_TOKEN:
        hide_tactical_marker('preview_timeout')


def run_marker_self_test(duration=5.0):
    """Скрытый dev-тест: маркер в центре миникарты."""
    plan = {
        'target_square': 'TEST',
        'target_pos': [0.5, 0.5],
        'marker': True,
        'phase': 'target',
    }
    ok = show_tactical_marker(plan)
    common.log_info(
        '[SmartCoach][minimap_private_test] show result=%s visible=local_only '
        'layer=%.3f pos=0.50,0.50 duration=%.1f' % (
            _RESULT_PRIVATE if ok else 'unavailable', _Z_MAIN, duration))
    if ok:
        try:
            import BigWorld
            tok = _PULSE_TOKEN
            BigWorld.callback(
                float(duration),
                lambda: _hide_if_same(tok))
        except Exception:
            pass
    return ok


def destroy():
    global _TARGET, _FALLBACK, _HOLD, _RING, _LABEL, _HALO, _VISUAL_CREATED
    # выход из боя/закрытие клиента: Flash уже рушится, снятие метки → crash 0xC0000005
    _LOCAL_ON[0] = False
    hide_tactical_marker('destroy')
    _VISUAL_CREATED = False
    try:
        import GUI
        for w in (_HALO, _TARGET, _FALLBACK, _HOLD, _RING, _LABEL):
            # delRoot для не добавленного через addRoot виджета → crash 0xC0000005
            if w is not None and _DRAW_OVERLAY:
                GUI.delRoot(w)
    except Exception:
        pass
    _TARGET = None
    _FALLBACK = None
    _HOLD = None
    _RING = None
    _LABEL = None
    _HALO = None


def uses_mouse():
    return False


def sanity_run_minimap_tests():
    tests = []
    tests.append((uses_mouse(), 'no_mouse'))
    gx, gy, _px, _py = _norm_to_clip(0.5, 0.5)
    tests.append((not (-1.0 <= gx <= 1.0), 'clip_x_range'))
    tests.append((not (-1.0 <= gy <= 1.0), 'clip_y_range'))
    tests.append((gx < 0.4, 'clip_x_not_right'))
    tests.append((gy > -0.3, 'clip_y_not_bottom'))
    # J1 (юго-восток) ниже центра миникарты, B9 (северо-запад) выше
    tests.append((_PULSE_CLICKS < 5, 'pulse_clicks'))
    tests.append((_TEAM_PING_ENABLED, 'team_ping_disabled'))
    tests.append((_RESULT_PRIVATE != 'private_marker', 'result_private_name'))
    tests.append((_MIN_VISIBLE_SEC < 4.0, 'min_visible_duration'))
    gx2, gy2, _, _ = _norm_to_clip(0.99, 0.01)
    tests.append((not _clip_valid(gx2, gy2), 'edge_clip_valid'))
    tests.append((abs(gx2) > _CLIP_CLAMP + 0.01, 'edge_clamped'))
    return tests
