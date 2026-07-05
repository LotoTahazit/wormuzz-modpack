# -*- coding: utf-8 -*-
"""Smart Coach 2.0 — перехват событий → EventBus."""
from __future__ import print_function

import BigWorld

from gui.mods.smart_guide import common
from gui.mods.smart_guide.smart_coach import event_bus, statistics

_inited = False
_hooked = False
_kill_hooked = False
_poll_on = False


def _avatar():
    try:
        from Avatar import PlayerAvatar
        p = BigWorld.player()
        return p if isinstance(p, PlayerAvatar) else None
    except Exception:
        return None


def _on_ready(*_a, **_k):
    p = _avatar()
    if p is None:
        return
    try:
        arena = p.arena
        veh = p.getVehicleAttached()
        if arena is not None and veh is not None:
            try:
                from gui.mods.smart_guide import battle_coach
                battle_coach.on_battle_start()
            except Exception:
                pass
            statistics.start(arena, veh)
            event_bus.publish('battle.start', arena=arena, veh=veh)
    except Exception:
        pass


def _on_death(*args, **_k):
    sess = statistics.active()
    if sess is None:
        return
    p = _avatar()
    if p is None:
        return
    my = getattr(p, 'playerVehicleID', None)
    victim = args[0] if args else None
    if my is not None and victim is not None:
        try:
            if int(victim) != int(my):
                return
        except Exception:
            return
    sess.note_death(alone=True)
    try:
        from gui.mods.smart_guide import minimap_tactics as mmt
        mmt.hide_tactical_marker('player_dead')
    except Exception:
        pass


def _poll():
    global _poll_on
    if not common.cfg('coach'):
        _poll_on = False
        return
    p = _avatar()
    if p is not None:
        try:
            # только свой танк — не камера союзника после смерти
            if not common.player_tank_alive():
                pass
            else:
                veh = common.player_own_vehicle()
                if veh is not None:
                    statistics.tick(p, veh)
                    event_bus.publish('battle.tick', p=p, veh=veh)
        except Exception:
            pass
        try:
            BigWorld.callback(1.0, _poll)
        except Exception:
            _poll_on = False
        return
    _poll_on = False


def _start_poll():
    global _poll_on
    if _poll_on:
        return
    _poll_on = True
    try:
        BigWorld.callback(1.0, _poll)
    except Exception:
        _poll_on = False


def _hook():
    global _hooked, _kill_hooked
    if _hooked:
        return True
    try:
        from PlayerEvents import g_playerEvents
        g_playerEvents.onAvatarReady += _on_ready
        if hasattr(g_playerEvents, 'onVehicleKilled'):
            g_playerEvents.onVehicleKilled += _on_death
            _kill_hooked = True
        _hooked = True
        return True
    except Exception as ex:
        common.info('coach2 events: %s' % ex)
        return False


def init():
    global _inited
    if not common.guard_once('battle_events_init'):
        return
    _inited = True
    if not common.cfg('coach'):
        return
    if not _hook():
        try:
            BigWorld.callback(2.0, _hook)
        except Exception:
            pass


def on_battle_end(results_blob=None, win=None):
    global _poll_on
    _poll_on = False
    sess = statistics.active()
    if sess is not None:
        rec = sess.finalize(results_blob, win)
        statistics.clear()
        event_bus.publish('battle.end', record=rec, results_blob=results_blob, win=win)
        return rec
    if results_blob is not None:
        rec = statistics.from_results(results_blob, win)
        event_bus.publish('battle.end', record=rec, results_blob=results_blob, win=win)
        return rec
    return None


def fini():
    global _hooked, _kill_hooked, _poll_on
    if _hooked:
        try:
            from PlayerEvents import g_playerEvents
            g_playerEvents.onAvatarReady -= _on_ready
            if _kill_hooked and hasattr(g_playerEvents, 'onVehicleKilled'):
                g_playerEvents.onVehicleKilled -= _on_death
        except Exception:
            pass
        _hooked = False
        _kill_hooked = False
    _poll_on = False
    statistics.clear()
