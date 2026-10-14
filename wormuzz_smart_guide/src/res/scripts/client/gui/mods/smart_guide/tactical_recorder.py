# -*- coding: utf-8 -*-
"""Smart Coach — dev recorder для tactical_maps_user.json (без UI)."""
from __future__ import print_function

import json
import os
import time

from gui.mods.smart_guide import common

_ENABLED = False
_POLLING = False
_POLL_PREV = {}
_DRAFT = {}
_USER_PATH = None
_LOG_PATH = None
_BATTLE_HOOKED = False
_AUTO_TOKEN = 0
_AUTO_SESSION_SAVED = 0

_AUTO_DELAY = 6.0
_AUTO_INTERVAL = 1.0
_AUTO_MAX_ATTEMPTS = 30

# как minimap_utils.getCellName клиента: буква = строка сверху (без I), цифра = столбец, 10-й → 0
_ROWS = 'ABCDEFGHJK'


def _log(msg):
    line = '[SmartCoach][tactical_recorder] ' + msg
    common.log_info(line)
    global _LOG_PATH
    try:
        if _LOG_PATH is None:
            cwd = os.getcwd()
            if cwd:
                _LOG_PATH = os.path.join(
                    cwd, 'res_mods', 'configs', 'wormuzz', 'tactical_recorder.log')
        if _LOG_PATH:
            folder = os.path.dirname(_LOG_PATH)
            if not os.path.isdir(folder):
                os.makedirs(folder)
            with open(_LOG_PATH, 'ab') as f:
                f.write((line + '\n').encode('utf-8'))
    except Exception:
        pass


def _recorder_flag():
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        return sc_cfg.tactical_recorder_enabled()
    except Exception:
        return False


def _auto_import_flag():
    if not _recorder_flag():
        return False
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        return bool(sc_cfg.tactical_recorder_auto_import())
    except Exception:
        return True


def is_active():
    return bool(_ENABLED and _POLLING and _recorder_flag())


def uses_mouse():
    return False


def _user_path():
    global _USER_PATH
    if _USER_PATH:
        return _USER_PATH
    try:
        cwd = os.getcwd()
        if cwd:
            _USER_PATH = os.path.join(
                cwd, 'res_mods', 'configs', 'wormuzz', 'tactical_maps_user.json')
            return _USER_PATH
    except Exception:
        pass
    return None


def _player_vehicle():
    try:
        from Avatar import PlayerAvatar
        import BigWorld
        p = BigWorld.player()
        if p is None or not isinstance(p, PlayerAvatar):
            return None, None
        veh = p.getVehicleAttached()
        if veh is None:
            return p, None
        return p, veh
    except Exception:
        return None, None


def _arena_bbox(arena):
    try:
        bb = arena.arenaType.boundingBox
        a, b = bb[0], bb[1]
        if len(a) >= 3:
            min_x, min_z = float(a[0]), float(a[2])
            max_x, max_z = float(b[0]), float(b[2])
        else:
            min_x, min_z = float(a[0]), float(a[1])
            max_x, max_z = float(b[0]), float(b[1])
        return min_x, min_z, max_x, max_z
    except Exception:
        return None


def get_current_minimap_pos():
    p, veh = _player_vehicle()
    if p is None or veh is None:
        return None
    try:
        bbox = _arena_bbox(p.arena)
        if bbox is None:
            return None
        min_x, min_z, max_x, max_z = bbox
        pos = veh.position
        w = max(max_x - min_x, 1.0)
        h = max(max_z - min_z, 1.0)
        nx = max(0.0, min(1.0, (pos[0] - min_x) / w))
        nz = max(0.0, min(1.0, (pos[2] - min_z) / h))
        ny = 1.0 - nz
        return [round(nx, 4), round(ny, 4)]
    except Exception:
        return None


def _square_from_norm(pos):
    if not pos or len(pos) < 2:
        return u''
    col = min(9, max(0, int(pos[0] * 10.0)))
    row = min(9, max(0, int(pos[1] * 10.0)))
    return _ROWS[row] + str((col + 1) % 10)


def get_current_square():
    return _square_from_norm(get_current_minimap_pos())


def _world_to_norm(p, wx, wz):
    bbox = _arena_bbox(p.arena)
    if bbox is None:
        return None
    min_x, min_z, max_x, max_z = bbox
    w = max(max_x - min_x, 1.0)
    h = max(max_z - min_z, 1.0)
    nx = max(0.0, min(1.0, (wx - min_x) / w))
    nz = max(0.0, min(1.0, (wz - min_z) / h))
    return [round(nx, 4), round(1.0 - nz, 4)]


def _wotstat_app():
    import sys
    mod = sys.modules.get('gui.mods.mod_wotstat_positions')
    if mod is not None:
        app = getattr(mod, 'wotstatPositions', None)
        if app is not None:
            return app
    mod = sys.modules.get('gui.mods.wotstat_positions')
    if mod is not None:
        app = getattr(mod, 'instance', None)
        if app is not None:
            return app
    try:
        import gui.mods.mod_wotstat_positions as entry
        return getattr(entry, 'wotstatPositions', None)
    except Exception:
        pass
    try:
        import gui.mods.wotstat_positions as pkg
        return getattr(pkg, 'instance', None)
    except Exception:
        pass
    return None


def _wotstat_access():
    """(requester, response, skip_reason) — skip_reason пуст, если response есть."""
    ws_app = _wotstat_app()
    if ws_app is None:
        return None, None, 'app_none'
    req = getattr(ws_app, 'requester', None)
    if req is None:
        return None, None, 'requester_none'
    resp = getattr(req, '_PositionRequester__lastResponse', None)
    if resp is None:
        return req, None, 'response_none'
    return req, resp, ''


def _wotstat_pp_world(pp):
    if pp is None:
        return None, None
    pos = getattr(pp, 'position', None)
    if not pos or len(pos) < 2:
        return None, None
    try:
        return float(pos[0]), float(pos[1])
    except Exception:
        return None, None


def _wotstat_pick_fallback(opening_pp, ideal, pts):
    if len(ideal) > 1:
        return ideal[1]
    if not pts:
        return None
    ranked = sorted(pts, key=lambda p: -float(getattr(p, 'efficiency', 0) or 0))
    for pp in ranked:
        if pp is not opening_pp:
            return pp
    return None


def import_wotstat_quick(show_feedback=True, skip_if_exists=False, auto=False):
    """WotStat → draft + save. auto: тихий режим после входа в бой."""
    if not is_active():
        _log('wotstat skipped reason=recorder_inactive')
        return False
    _req, resp, skip = _wotstat_access()
    if skip:
        _log('wotstat skipped reason=%s' % skip)
        return False
    p, veh = _player_vehicle()
    if p is None:
        _log('wotstat skipped reason=no_player')
        return False
    map_key = get_current_map_key()
    if not map_key:
        _log('wotstat skipped reason=unknown_map')
        return False
    try:
        ideal = list(resp.getIdealPoints() or [])
        pts = list(resp.getPoints() or [])
    except Exception:
        _log('wotstat skipped reason=parse_error')
        return False
    opening_pp = None
    if ideal:
        opening_pp = ideal[0]
    elif pts:
        opening_pp = max(pts, key=lambda x: float(getattr(x, 'efficiency', 0) or 0))
    if not opening_pp:
        _log('wotstat skipped reason=no_points')
        return False
    wx, wz = _wotstat_pp_world(opening_pp)
    if wx is None:
        _log('wotstat skipped reason=bad_opening_pos')
        return False
    pos = _world_to_norm(p, wx, wz)
    if not pos:
        _log('wotstat skipped reason=arena_bbox_unavailable')
        return False
    square = _square_from_norm(pos)
    global _DRAFT
    ctx = _context_snapshot()
    _DRAFT = _fresh_draft(ctx)
    from gui.mods.smart_guide import tactical_map_planner as tmp
    cls, sub, _blocked = tmp.log_vehicle_class(ctx, veh)
    _DRAFT['vehicle_class'] = cls
    _DRAFT['subrole'] = tmp.resolve_tactical_subrole(ctx, veh)
    _DRAFT['square'] = square
    _DRAFT['pos'] = list(pos)
    _DRAFT['fireline_from'] = square
    _DRAFT['reason'] = 'wotstat_imported'
    _DRAFT['author'] = 'wotstat'
    try:
        _DRAFT['created_at'] = time.strftime('%Y-%m-%d %H:%M:%S')
    except Exception:
        pass
    fb_pp = _wotstat_pick_fallback(opening_pp, ideal, pts)
    if fb_pp:
        fwx, fwz = _wotstat_pp_world(fb_pp)
        if fwx is not None:
            fpos = _world_to_norm(p, fwx, fwz)
            if fpos:
                _DRAFT['fallback'] = _square_from_norm(fpos)
                _DRAFT['fallback_pos'] = list(fpos)
    try:
        spots = resp.getSpotPoints()
        sp_list = getattr(spots, 'points', None) or []
        if sp_list:
            hits = getattr(sp_list[0], 'hits', None) or []
            if hits and len(hits[0]) >= 2:
                hpos = _world_to_norm(p, float(hits[0][0]), float(hits[0][1]))
                if hpos:
                    hsq = _square_from_norm(hpos)
                    _DRAFT['fireline_to'] = hsq
                    _DRAFT['hold'] = u'%s-%s' % (square, hsq)
    except Exception:
        pass
    if skip_if_exists and _entry_exists(
            map_key, _DRAFT.get('spawn'), _DRAFT.get('subrole'),
            _DRAFT.get('phase', 'opening')):
        _log('wotstat skipped reason=already_saved map=%s spawn=%s cls=%s subrole=%s' % (
            map_key, _DRAFT.get('spawn', '?'), _DRAFT.get('vehicle_class', '?'),
            _DRAFT.get('subrole', '?')))
        return False
    tag = 'auto imported' if auto else 'imported'
    _log('wotstat %s map=%s spawn=%s cls=%s subrole=%s square=%s fallback=%s' % (
        tag, map_key, _DRAFT.get('spawn', '?'), _DRAFT.get('vehicle_class', '?'),
        _DRAFT.get('subrole', '?'), square, _DRAFT.get('fallback', '')))
    eff = getattr(opening_pp, 'efficiency', None)
    if show_feedback:
        _show_feedback_wotstat(square, eff, auto=auto)
    if not _save_draft():
        return False
    if auto:
        global _AUTO_SESSION_SAVED
        _AUTO_SESSION_SAVED += 1
        _log('auto session saved=%d' % _AUTO_SESSION_SAVED)
    return True


def _show_feedback_wotstat(square, efficiency=None, auto=False):
    sub = _DRAFT.get('subrole', '?')
    if auto:
        lines = [
            u'Auto WotStat: %s → сохранено' % square,
            u'%s / %s' % (_DRAFT.get('vehicle_class', '?'), sub),
        ]
        duration = 3.0
    else:
        lines = [
            u'WotStat → Coach: %s' % square,
            u'Роль: %s / opening' % sub,
        ]
        duration = 5.0
    if efficiency is not None:
        try:
            lines.append(u'Эффективность WotStat: %d%%' % int(float(efficiency)))
        except Exception:
            pass
    if not auto:
        lines.append(u'Сохранено в tactical_maps_user.json')
    text = u'\n'.join(lines)
    try:
        common.show_battle_hint(text, hint_id='tactical_wotstat', duration=duration)
    except Exception:
        pass
    try:
        from gui.mods.smart_guide import minimap_tactics as mmt
        mmt.show_preview_marker({
            'target_square': _DRAFT.get('square', square),
            'target_pos': _DRAFT.get('pos') or [0.5, 0.5],
            'fallback_square': _DRAFT.get('fallback', ''),
            'fallback_pos': _DRAFT.get('fallback_pos') or [],
            'marker': True,
        })
    except Exception:
        pass


def get_current_map_key():
    p, _ = _player_vehicle()
    if p is None:
        return u''
    try:
        from gui.mods.smart_guide import tactical_map_planner as tmp
        return tmp.map_key_from_arena_type(p.arena.arenaType)
    except Exception:
        return u''


def get_current_spawn_side():
    p, veh = _player_vehicle()
    if p is None or veh is None:
        return u''
    try:
        min_x, min_z, max_x, max_z = _arena_bbox(p.arena)
        cz = (min_z + max_z) / 2.0
        return 'north' if veh.position[2] > cz else 'south'
    except Exception:
        return 'north'


def _veh_cls_direct(veh):
    try:
        from gui.mods.smart_guide.smart_coach.live_features import _veh_class
        return _veh_class(veh)
    except Exception:
        return 'mt'


def _context_snapshot():
    p, veh = _player_vehicle()
    if p is None or veh is None:
        return {}
    cls = _veh_cls_direct(veh)
    snap = {'class': cls, 'vehicle_class': cls}
    try:
        from gui.mods.smart_guide.smart_coach import live_features
        built = live_features.build(p, veh, 0.0, 0.0)
        if isinstance(built, dict):
            snap.update(built)
    except Exception:
        pass
    snap['class'] = cls
    snap['vehicle_class'] = cls
    from gui.mods.smart_guide import tactical_map_planner as tmp
    snap['spawn_side'] = get_current_spawn_side()
    try:
        at = p.arena.arenaType
        snap['arena_geometry'] = unicode(
            getattr(at, 'geometryName', '') or getattr(at, 'geometryID', '') or '')
        snap['arena_name'] = unicode(getattr(at, 'name', '') or '')
    except Exception:
        pass
    try:
        from gui.mods.smart_guide.smart_coach import coach_runtime
        pr = getattr(coach_runtime, '_tactic_ctx', {}).get('player_role')
        if isinstance(pr, dict):
            snap['role_profile'] = pr
            snap['role'] = pr
    except Exception:
        pass
    snap['vehicle_subrole'] = tmp.resolve_tactical_subrole(snap, veh)
    return snap


def _draft_subrole(ctx):
    from gui.mods.smart_guide import tactical_map_planner as tmp
    p, veh = _player_vehicle()
    return tmp.resolve_tactical_subrole(ctx, veh)


def _entry_exists(map_key, spawn, subrole, phase='opening'):
    from gui.mods.smart_guide import tactical_map_planner as tmp
    map_key = tmp.normalize_map_key(map_key or '')
    if not map_key:
        return False
    path = _user_path()
    if not path or not os.path.isfile(path):
        return False
    try:
        with open(path, 'rb') as f:
            data = json.loads(f.read().decode('utf-8'))
    except Exception:
        return False
    entries = data.get('entries') if isinstance(data, dict) else None
    if not isinstance(entries, list):
        return False
    key = (map_key, spawn, subrole, phase or 'opening')
    for old in entries:
        if not isinstance(old, dict):
            continue
        ok = (
            tmp.normalize_map_key(old.get('map') or ''), old.get('spawn'),
            old.get('subrole'), old.get('phase', 'opening'))
        if ok == key:
            return True
    return False


def _fresh_draft(ctx):
    from gui.mods.smart_guide import tactical_map_planner as tmp
    sub = _draft_subrole(ctx)
    if not sub:
        sub = 'generic'
    cls, _src = tmp.resolve_vehicle_class(ctx)
    return {
        'map': get_current_map_key(),
        'spawn': get_current_spawn_side(),
        'vehicle_class': cls,
        'subrole': sub,
        'phase': 'opening',
        'square': u'',
        'pos': [],
        'fallback': u'',
        'fallback_pos': [],
        'hold': u'',
        'fireline_from': u'',
        'fireline_to': u'',
        'reason': 'manual_recorded',
        'confidence': 85,
        'author': 'user',
        'created_at': 'runtime',
    }


def record_current_position(tag=None):
    if not is_active():
        _log('record skipped reason=recorder_inactive')
        return False
    tag = tag or 'opening'
    global _DRAFT
    ctx = _context_snapshot()
    map_key = get_current_map_key()
    if not map_key:
        _log('record skipped reason=unknown_map')
        return False
    pos = get_current_minimap_pos()
    if not pos:
        _log('record skipped reason=unknown_pos')
        return False
    square = get_current_square()
    if not _DRAFT or _DRAFT.get('map') != map_key:
        _DRAFT = _fresh_draft(ctx)
    subrole = _DRAFT.get('subrole') or 'generic'
    if not ctx.get('vehicle_subrole'):
        _log('warning subrole=generic')
        _DRAFT['subrole'] = subrole if subrole else 'generic'
    try:
        _DRAFT['created_at'] = time.strftime('%Y-%m-%d %H:%M:%S')
    except Exception:
        _DRAFT['created_at'] = 'runtime'
    if tag == 'opening':
        _DRAFT['square'] = square
        _DRAFT['pos'] = list(pos)
        _DRAFT['fireline_from'] = square
    elif tag == 'fallback':
        _DRAFT['fallback'] = square
        _DRAFT['fallback_pos'] = list(pos)
    elif tag == 'hold':
        base_sq = _DRAFT.get('square') or square
        _DRAFT['fireline_to'] = square
        _DRAFT['fireline_from'] = base_sq
        _DRAFT['hold'] = u'%s-%s' % (base_sq, square)
    _log('recorded type=%s square=%s pos=%.2f,%.2f map=%s spawn=%s subrole=%s' % (
        tag, square, pos[0], pos[1], map_key,
        _DRAFT.get('spawn', '?'), _DRAFT.get('subrole', '?')))
    _show_feedback(tag, square)
    return True


def _show_feedback(tag, square):
    sub = _DRAFT.get('subrole', '?')
    phase = _DRAFT.get('phase', 'opening')
    text = u'\n'.join([
        u'Позиция записана: %s' % square,
        u'Роль: %s / %s' % (sub, phase),
        u'Ctrl+Shift+S — сохранить',
    ])
    try:
        common.show_battle_hint(text, hint_id='tactical_record', duration=4.0)
    except Exception:
        pass
    try:
        from gui.mods.smart_guide import minimap_tactics as mmt
        plan = {
            'target_square': _DRAFT.get('square', square),
            'target_pos': _DRAFT.get('pos') or get_current_minimap_pos() or [0.5, 0.5],
            'fallback_square': _DRAFT.get('fallback', ''),
            'fallback_pos': _DRAFT.get('fallback_pos') or [],
            'marker': True,
        }
        mmt.show_preview_marker(plan)
    except Exception:
        pass


def save_recorded_position(entry):
    if not entry:
        return False
    from gui.mods.smart_guide import tactical_map_planner as tmp
    entry = dict(entry)
    map_key = tmp.normalize_map_key(entry.get('map') or '')
    entry['map'] = map_key
    if not map_key:
        _log('save skipped reason=unknown_map')
        return False
    pos = entry.get('pos') or []
    if not pos or len(pos) < 2:
        _log('save skipped reason=unknown_pos')
        return False
    if not entry.get('square'):
        entry['square'] = get_current_square()
    path = _user_path()
    if not path:
        _log('save skipped reason=no_path')
        return False
    data = {'entries': []}
    if os.path.isfile(path):
        try:
            with open(path, 'rb') as f:
                data = json.loads(f.read().decode('utf-8'))
        except Exception:
            data = {'entries': []}
    if not isinstance(data, dict):
        data = {'entries': []}
    entries = data.get('entries')
    if not isinstance(entries, list):
        entries = []
    replaced = False
    key = (entry.get('map'), entry.get('spawn'), entry.get('subrole'),
           entry.get('phase', 'opening'))
    out_entries = []
    for old in entries:
        if not isinstance(old, dict):
            continue
        ok = (
            tmp.normalize_map_key(old.get('map') or ''), old.get('spawn'),
            old.get('subrole'), old.get('phase', 'opening'))
        if ok == key:
            out_entries.append(dict(entry))
            replaced = True
        else:
            out_entries.append(old)
    if not replaced:
        out_entries.append(dict(entry))
    data['entries'] = out_entries
    folder = os.path.dirname(path)
    if not os.path.isdir(folder):
        try:
            os.makedirs(folder)
        except Exception:
            _log('save failed reason=mkdir')
            return False
    try:
        with open(path, 'wb') as f:
            f.write(json.dumps(data, indent=2, sort_keys=True).encode('utf-8'))
    except Exception as ex:
        _log('save failed reason=%s' % ex)
        return False
    _log('saved entries=%d' % len(out_entries))
    try:
        from gui.mods.smart_guide import tactical_map_planner as tmp
        tmp.invalidate_map_db()
    except Exception:
        pass
    return True


def _save_draft():
    if not _DRAFT:
        _log('save skipped reason=empty_draft')
        return False
    return save_recorded_position(dict(_DRAFT))


def _cancel_auto_import():
    global _AUTO_TOKEN
    _AUTO_TOKEN += 1


def _schedule_auto_import():
    global _AUTO_TOKEN
    if not is_active() or not _auto_import_flag():
        return
    _AUTO_TOKEN += 1
    token = _AUTO_TOKEN
    _log('auto import scheduled delay=%.0fs' % _AUTO_DELAY)
    try:
        import BigWorld
        BigWorld.callback(_AUTO_DELAY, lambda: _auto_import_tick(token, 0))
    except Exception:
        pass


def _auto_import_tick(token, attempt):
    if token != _AUTO_TOKEN:
        return
    if not is_active() or not _auto_import_flag() or not common.in_battle():
        return
    _req, resp, skip = _wotstat_access()
    if not skip:
        import_wotstat_quick(show_feedback=True, skip_if_exists=True, auto=True)
        return
    if attempt >= _AUTO_MAX_ATTEMPTS:
        _log('auto import gave up reason=%s attempts=%d' % (skip, attempt + 1))
        return
    try:
        import BigWorld
        BigWorld.callback(_AUTO_INTERVAL, lambda: _auto_import_tick(token, attempt + 1))
    except Exception:
        pass


def _on_battle_enter(*_a, **_k):
    _cancel_auto_import()
    _schedule_auto_import()


def _hook_battle_events():
    global _BATTLE_HOOKED
    if _BATTLE_HOOKED or not _recorder_flag():
        return
    try:
        from PlayerEvents import g_playerEvents
        g_playerEvents.onAvatarReady += _on_battle_enter
        _BATTLE_HOOKED = True
    except Exception:
        pass


def _unhook_battle_events():
    global _BATTLE_HOOKED
    if not _BATTLE_HOOKED:
        return
    try:
        from PlayerEvents import g_playerEvents
        g_playerEvents.onAvatarReady -= _on_battle_enter
    except Exception:
        pass
    _BATTLE_HOOKED = False


def _hotkey_edge(num):
    import BigWorld
    try:
        import Keys
    except Exception:
        return False
    ctrl = (BigWorld.isKeyDown(getattr(Keys, 'KEY_LCONTROL', 0))
            or BigWorld.isKeyDown(getattr(Keys, 'KEY_RCONTROL', 0)))
    shift = (BigWorld.isKeyDown(getattr(Keys, 'KEY_LSHIFT', 0))
             or BigWorld.isKeyDown(getattr(Keys, 'KEY_RSHIFT', 0)))
    if not ctrl or not shift:
        return False
    if num == 's':
        k = getattr(Keys, 'KEY_S', None)
    elif num == 'w':
        k = getattr(Keys, 'KEY_W', None)
    else:
        k = getattr(Keys, 'KEY_%d' % int(num), None)
    if k is None:
        return False
    return bool(BigWorld.isKeyDown(k))


def _poll_hotkeys():
    global _POLL_PREV
    if not _ENABLED or not _recorder_flag():
        _POLL_PREV = {}
        try:
            import BigWorld
            BigWorld.callback(0.12, _poll_hotkeys)
        except Exception:
            pass
        return
    if not common.in_battle():
        _POLL_PREV = {}
    else:
        combos = (
            ('w', 'wotstat_import'),
            ('1', 'opening'),
            ('2', 'fallback'),
            ('3', 'hold'),
            ('s', 'save'),
        )
        for key, action in combos:
            down = _hotkey_edge(key)
            was = _POLL_PREV.get(key, False)
            if down and not was:
                if action == 'save':
                    _save_draft()
                elif action == 'wotstat_import':
                    import_wotstat_quick()
                else:
                    record_current_position(action)
            _POLL_PREV[key] = down
    try:
        import BigWorld
        BigWorld.callback(0.12, _poll_hotkeys)
    except Exception:
        pass


def enable_recorder():
    global _ENABLED, _POLLING
    if not _recorder_flag():
        _ENABLED = False
        return False
    _ENABLED = True
    if not _POLLING:
        _POLLING = True
        try:
            import BigWorld
            BigWorld.callback(0.5, _poll_hotkeys)
        except Exception:
            pass
    _log('enabled hotkeys: W=wotstat+save 1/2/3=manual S=save auto=%s' % (
        'on' if _auto_import_flag() else 'off'))
    _hook_battle_events()
    return True


def disable_recorder():
    global _ENABLED, _POLLING, _DRAFT, _POLL_PREV
    _cancel_auto_import()
    _unhook_battle_events()
    _ENABLED = False
    _POLLING = False
    _DRAFT = {}
    _POLL_PREV = {}
    _log('disabled')


def init():
    if _recorder_flag():
        enable_recorder()
    else:
        disable_recorder()


def fini():
    disable_recorder()


def sanity_run_recorder_tests():
    tests = []
    tests.append((_recorder_flag(), 'default_flag_off'))
    disable_recorder()
    tests.append((is_active(), 'inactive_when_disabled'))
    ok_map = save_recorded_position({'map': '', 'pos': [0.5, 0.5], 'square': 'E5'})
    tests.append((ok_map, 'unknown_map_blocked'))
    ok_pos = save_recorded_position({'map': 'malinovka', 'pos': [], 'square': 'E5'})
    tests.append((ok_pos, 'unknown_pos_blocked'))
    entry = {
        'map': 'malinovka', 'spawn': 'north', 'vehicle_class': 'td',
        'subrole': 'td_sniper', 'phase': 'opening', 'square': 'E5',
        'pos': [0.52, 0.46], 'fallback': 'D6', 'fallback_pos': [0.43, 0.57],
        'hold': 'E5-F6', 'reason': 'manual_recorded', 'confidence': 85,
        'author': 'user', 'created_at': 'test',
    }
    for k in ('map', 'spawn', 'square', 'subrole'):
        tests.append((not entry.get(k), 'entry_missing_%s' % k))
    tests.append((not entry.get('pos'), 'entry_missing_pos'))
    tests.append((uses_mouse(), 'no_mouse'))
    tests.append((import_wotstat_quick(), 'wotstat_no_response_blocked'))
    try:
        from gui.mods.smart_guide import tactical_map_planner as tmp

        class _T(object):
            pass

        class _Veh(object):
            type = _T()
            type.tags = ('heavyTank',)

        tests.append((_veh_cls_direct(_Veh()) != 'ht', 'veh_direct_ht'))
        tests.append((tmp.resolve_vehicle_class({}, _Veh())[0] != 'ht', 'resolve_vehicle_ht'))
        tests.append((tmp.resolve_vehicle_class({}, _Veh())[1] != 'vehicle_direct', 'resolve_source_vehicle'))
        tests.append((tmp.resolve_vehicle_class({})[0] != 'unknown', 'unknown_without_vehicle'))
    except Exception:
        tests.append((True, 'veh_class_tests_exception'))
    return tests
