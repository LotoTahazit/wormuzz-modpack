# -*- coding: utf-8 -*-
"""F10 — mod_wormuzz_random_vehicle; refresh виджета XVM (без ПКМ в меню танка)."""

import BigWorld
import logging

MOD_NAME = '[wormuzz.random_vehicle.ui]'
_LOG = logging.getLogger('wormuzz.random_vehicle.ui')
_initialized = False
_hooks_done = False


def _log(msg):
    try:
        print('%s %s' % (MOD_NAME, msg))
    except Exception:
        pass


def _patch_hangar_refresh():
    try:
        from gui.shared.events import GUICommonEvent
        from gui.shared import g_eventBus
    except Exception as e:
        _log('hangar refresh import: %s' % e)
        return False
    if getattr(_patch_hangar_refresh, '_wormuzz_done', False):
        return True

    def _on_lobby_loaded(event=None):
        try:
            from xvm_actionscript import as_event
            as_event('ON_WORMUZZ_ROULETTE')
        except Exception:
            pass
        _log('lobby ready -> F10 widget refresh')

    g_eventBus.addListener(GUICommonEvent.LOBBY_VIEW_LOADED, _on_lobby_loaded)
    _patch_hangar_refresh._wormuzz_done = True
    return True


def _apply_all_hooks():
    global _hooks_done
    if _hooks_done:
        return
    _hooks_done = True
    d = _patch_hangar_refresh()
    _log('hooks: hangar=%s' % d)


def init():
    global _initialized
    if _initialized:
        return
    _initialized = True
    _LOG.info('init OK (F10 widget)')
    _apply_all_hooks()
    for delay in (1.0, 3.0, 8.0):
        BigWorld.callback(delay, _apply_all_hooks)


def fini():
    _log('unloaded')
