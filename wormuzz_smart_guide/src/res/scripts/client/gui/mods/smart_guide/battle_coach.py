# -*- coding: utf-8 -*-
"""(1) Разбор после боя — wormuzz.smart_guide."""
from __future__ import print_function

import BigWorld

from gui.mods.smart_guide import common
from gui.mods.smart_guide import personal_build

_inited = False
_hooked = False
_gui_hooked = False
_leave_hooked = False
_pending = None
_pending_arena = None
_pending_source = None  # 'server' | 'snap' | 'cache'
_review_done = False
_reviewed_arena = None
_fallback_only = False  # показали «нет данных» — сервер ещё может прийти
_try_n = 0
_review_gen = 0
_review_arena = None
_MAX_TRIES = 24
_RETRY_SEC = 2.5


def _event_args(*args, **kwargs):
    out = []
    for a in args:
        if a is not None:
            out.append(a)
    for v in kwargs.values():
        if v is not None:
            out.append(v)
    return out


def _drop_stale_pending():
    """Старые итоги прошлого боя не подмешиваем в новый."""
    global _pending, _pending_arena, _pending_source
    aid = common.last_arena_id()
    if _pending is None:
        return
    if _pending_arena and aid and _pending_arena != aid:
        common.info('coach: drop stale pending old=%s now=%s' % (
            _pending_arena, aid))
        _pending = None
        _pending_arena = None
        _pending_source = None


def _set_pending(results, arena_id=None, source='snap'):
    global _pending, _pending_arena, _pending_source
    _pending = results
    _pending_arena = arena_id if arena_id is not None else common.last_arena_id()
    _pending_source = source


def _ensure_pending():
    global _pending, _pending_arena, _pending_source
    _drop_stale_pending()
    if _pending is not None:
        return _pending
    aid = common.last_arena_id()
    if not aid:
        return None
    snap = common.stashed_snapshot() or common.live_snapshot_blob()
    if snap is not None:
        _set_pending(snap, aid, 'snap')
        common.info('coach: pending from live snap aid=%s' % aid)
        return _pending
    # кэш WG по arena id — часто приходит позже leave
    try:
        cached = common.cached_battle_results()
    except Exception:
        cached = None
    if cached is not None and cached is not snap:
        _set_pending(cached, aid, 'cache')
        common.info('coach: pending from wg cache aid=%s' % aid)
        return _pending
    return None


def _store_results(*args):
    global _pending, _pending_arena, _pending_source
    global _review_done, _reviewed_arena, _fallback_only, _try_n, _review_gen
    vals = _event_args(*args)
    if vals and isinstance(vals[0], bool) and not vals[0]:
        common.info('coach: server results failed')
        return None
    results = None
    for a in vals:
        if isinstance(a, bool):
            continue
        results = common.unwrap_battle_results(a)
        if results is not None:
            break
    if results is None:
        results = common.unwrap_battle_results(*vals)
    if results is None:
        results = common.cached_battle_results()
    if results is None:
        return None
    aid = common.last_arena_id()
    _set_pending(results, aid, 'server')
    # серверные итоги важнее fallback — разрешаем переразбор
    _review_done = False
    _fallback_only = False
    if aid and aid == _reviewed_arena:
        _reviewed_arena = None
    _try_n = 0
    _review_gen += 1
    personal = common.personal_battle_blob(results)
    comp = common.battle_veh_comp(results)
    if comp:
        common.record_battle_style(comp, personal or results)
    common.info('coach: results stored aid=%s' % aid)
    return results


def _queue_session_fallback():
    """Минимальный разбор из танка боя, если цифр нет."""
    lb = common.last_battle_vehicle() or {}
    name = lb.get('name')
    if not name:
        return False
    try:
        from gui.mods.smart_guide.smart_coach import ui_delivery
        cls = lb.get('class') or u'?'
        tier = int(lb.get('tier') or 0)
        tier_s = (u'%d ур.' % tier) if tier else u''
        text = u'Разбор · %s %s · итоги боя ещё не пришли, разбор по цифрам будет в следующем.' % (
            name, tier_s)
        ui_delivery.queue_postbattle(text.strip())
        common.log_info('[SmartCoach][postbattle] session fallback name=%s' % name)
        return True
    except Exception as ex:
        common.log_info('[SmartCoach][postbattle] session fallback failed: %s' % ex)
        return False


def _finish_fallback():
    global _review_done, _reviewed_arena, _fallback_only
    aid = common.last_arena_id()
    # без арены — это загрузка клиента, не бой
    if not aid:
        _review_done = True
        common.info('coach: skip fallback no arena')
        return
    # ещё раз кэш WG
    try:
        cached = common.cached_battle_results()
        if cached is not None:
            _set_pending(cached, aid, 'cache')
            if personal_build.post_battle_review(_pending, allow_empty=True):
                _review_done = True
                _reviewed_arena = aid
                _fallback_only = False
                common.clear_stashed_snapshot()
                common.info('coach: review OK from cache fallback aid=%s' % aid)
                return
    except Exception:
        pass
    if personal_build.post_battle_fallback_review(_pending):
        _review_done = True
        _reviewed_arena = aid
        _fallback_only = True
        common.clear_stashed_snapshot()
        return
    if _queue_session_fallback():
        _review_done = True
        _reviewed_arena = aid
        _fallback_only = True
        return
    # молчим: не пугаем «данные недоступны» без крайней нужды
    _review_done = True
    _reviewed_arena = aid
    _fallback_only = True
    common.info('coach: silent fallback aid=%s' % aid)


def _try_review(gen=None):
    global _review_done, _try_n, _pending, _reviewed_arena, _fallback_only
    if gen is not None and gen != _review_gen:
        return
    if _review_done and not _fallback_only:
        return
    if not (common.cfg('personal') or common.cfg('coach')):
        return
    aid = common.last_arena_id()
    if not aid:
        _review_done = True
        return
    if aid == _reviewed_arena and not _fallback_only:
        _review_done = True
        return
    _ensure_pending()
    if _pending is None:
        _try_n += 1
        if _try_n <= _MAX_TRIES:
            if _try_n in (1, 4, 8, 12, 16, 20, 24):
                common.info('coach: wait data try=%d aid=%s' % (_try_n, aid))
            try:
                BigWorld.callback(_RETRY_SEC, lambda g=_review_gen: _try_review(g))
            except Exception:
                pass
            return
        _finish_fallback()
        return
    _try_n += 1
    allow_empty = _pending_source == 'server'
    if personal_build.post_battle_review(_pending, allow_empty=allow_empty):
        _review_done = True
        _reviewed_arena = aid
        _fallback_only = False
        common.clear_stashed_snapshot()
        common.info('coach: review OK try=%d aid=%s src=%s' % (
            _try_n, aid, _pending_source))
    elif _try_n < _MAX_TRIES:
        if _try_n in (1, 4, 8, 12, 16, 20):
            common.info('coach: review retry %d src=%s' % (_try_n, _pending_source))
        try:
            BigWorld.callback(_RETRY_SEC, lambda g=_review_gen: _try_review(g))
        except Exception:
            pass
    else:
        _finish_fallback()


def _begin_review():
    global _review_done, _try_n, _review_gen, _review_arena
    if not (common.cfg('personal') or common.cfg('coach')):
        return
    aid = common.last_arena_id()
    if not aid:
        return
    if aid == _reviewed_arena and not _fallback_only:
        return
    if aid and aid == _review_arena and _try_n > 0 and not _review_done:
        return
    _drop_stale_pending()
    if not _fallback_only:
        _review_done = False
    _try_n = 0
    _review_gen += 1
    _review_arena = aid
    gen = _review_gen
    try:
        from gui.mods.smart_guide import battle_hints
        battle_hints.capture_end_snapshot()
    except Exception:
        pass
    _ensure_pending()
    try:
        BigWorld.callback(0.5, lambda g=gen: _try_review(g))
    except Exception:
        _try_review(gen)


def _on_battle_results(*args, **kwargs):
    if not (common.cfg('personal') or common.cfg('coach')):
        return
    if _store_results(*_event_args(*args, **kwargs)) is None:
        common.info('coach: no results yet, will retry')
        return
    _begin_review()


def _on_hangar_gui(*_a, **_k):
    try:
        from gui.mods.smart_guide.smart_coach import ui_delivery
        ui_delivery.on_hangar_ready()
    except Exception:
        pass
    if not (common.cfg('personal') or common.cfg('coach')):
        return
    aid = common.last_arena_id()
    # загрузка клиента / ангар без боя — не запускаем разбор
    if not aid:
        return
    if aid == _reviewed_arena and not _fallback_only:
        return
    _drop_stale_pending()
    if _pending is None:
        _ensure_pending()
    if not _review_done or _fallback_only:
        _begin_review()


def _on_leave_arena(*_a, **_k):
    if not (common.cfg('personal') or common.cfg('coach')):
        return
    try:
        from gui.mods.smart_guide import battle_hints
        battle_hints.capture_end_snapshot()
    except Exception:
        pass
    try:
        common.stash_live_snapshot()
    except Exception:
        pass
    _drop_stale_pending()
    _begin_review()


def on_battle_start():
    """Сброс очереди разбора при входе в новый бой."""
    global _pending, _pending_arena, _pending_source
    global _review_done, _reviewed_arena, _fallback_only, _try_n
    _pending = None
    _pending_arena = None
    _pending_source = None
    _review_done = False
    _reviewed_arena = None
    _fallback_only = False
    _try_n = 0
    common.info('coach: battle start reset')


def _hook_player_events():
    global _hooked, _gui_hooked, _leave_hooked
    ok = False
    if not _hooked:
        try:
            from PlayerEvents import g_playerEvents
            g_playerEvents.onBattleResultsReceived += _on_battle_results
            _hooked = True
            ok = True
            common.info('coach: onBattleResultsReceived OK')
        except Exception as ex:
            common.info('coach hook results: %s' % ex)
    if not _gui_hooked:
        try:
            from PlayerEvents import g_playerEvents
            g_playerEvents.onAccountShowGUI += _on_hangar_gui
            _gui_hooked = True
            ok = True
            common.info('coach: onAccountShowGUI OK')
        except Exception as ex:
            common.info('coach hook gui: %s' % ex)
    if not _leave_hooked:
        try:
            from PlayerEvents import g_playerEvents
            g_playerEvents.onAvatarBecomeNonPlayer += _on_leave_arena
            _leave_hooked = True
            ok = True
            common.info('coach: onAvatarBecomeNonPlayer OK')
        except Exception as ex:
            common.info('coach hook leave: %s' % ex)
    return ok


def init():
    global _inited
    if _inited:
        common.log_info('[SmartCoach][postbattle] hooks skipped already registered')
        return
    _inited = True
    if not _hook_player_events():
        try:
            BigWorld.callback(2.0, _hook_player_events)
        except Exception:
            pass


def fini():
    global _hooked, _gui_hooked, _leave_hooked
    global _pending, _pending_arena, _pending_source, _review_done
    if _hooked:
        try:
            from PlayerEvents import g_playerEvents
            g_playerEvents.onBattleResultsReceived -= _on_battle_results
        except Exception:
            pass
        _hooked = False
    if _gui_hooked:
        try:
            from PlayerEvents import g_playerEvents
            g_playerEvents.onAccountShowGUI -= _on_hangar_gui
        except Exception:
            pass
        _gui_hooked = False
    if _leave_hooked:
        try:
            from PlayerEvents import g_playerEvents
            g_playerEvents.onAvatarBecomeNonPlayer -= _on_leave_arena
        except Exception:
            pass
        _leave_hooked = False
    _pending = None
    _pending_arena = None
    _pending_source = None
    _review_done = False
