# -*- coding: utf-8 -*-
"""F10 — mod_wormuzz_random_vehicle; UI: ПКМ «Случайный танк» + refresh виджета XVM."""

import BigWorld
import logging

MOD_NAME = '[wormuzz.random_vehicle.ui]'
_LOG = logging.getLogger('wormuzz.random_vehicle.ui')
_CM_ID = 'wormuzzRandomPick'
_initialized = False
_hooks_done = False


def _log(msg):
    try:
        print('%s %s' % (MOD_NAME, msg))
    except Exception:
        pass


def _in_hangar():
    try:
        from Avatar import PlayerAvatar
        p = BigWorld.player()
        if p is None:
            return True
        return not isinstance(p, PlayerAvatar)
    except Exception:
        return True


def _xvm_roulette_pick():
    try:
        import sys
        mod = sys.modules.get('wormuzz_random_hangar')
        if mod is None:
            for k, v in sys.modules.items():
                if k.endswith('wormuzz_random_hangar') and hasattr(v, '_start_roulette'):
                    mod = v
                    break
        if mod is not None:
            mod._start_roulette()
            return True
    except Exception:
        pass
    return False


def _invoke_pick():
    if not _in_hangar():
        return
    if _xvm_roulette_pick():
        return
    try:
        import gui.mods.mod_wormuzz_random_vehicle as rv
        fn = getattr(rv, 'wormuzz_random_pick_animated', None)
        if callable(fn):
            fn()
            return
        pick = getattr(rv, 'wormuzz_random_pick', rv._switch_random)
        pick()
    except Exception as e:
        _log('pick err: %s' % e)


def _patch_method(cls, name, factory):
    if cls is None or not name:
        return False
    orig = getattr(cls, name, None)
    if orig is None or getattr(orig, '_wormuzz_ui_wrapped', False):
        return False
    wrapped = factory(orig)
    wrapped._wormuzz_ui_wrapped = True
    setattr(cls, name, wrapped)
    _log('patched %s.%s' % (cls.__name__, name))
    return True


def _patch_context_menu():
    try:
        import gui.Scaleform.daapi.view.lobby.hangar.hangar_cm_handlers as cm
    except Exception as e:
        _log('cm import: %s' % e)
        return False
    cls = getattr(cm, 'VehicleContextMenuHandler', None)
    if cls is None or getattr(cls, '_wormuzz_cm', False):
        return False

    def _opts_wrap(orig_fn):
        def _wrapped(self, ctx=None, *args, **kwargs):
            opts = orig_fn(self, ctx, *args, **kwargs)
            try:
                opts.insert(0, self._makeItem(_CM_ID, u'\u0421\u043b\u0443\u0447\u0430\u0439\u043d\u044b\u0439 \u0442\u0430\u043d\u043a'))
            except Exception:
                pass
            return opts
        return _wrapped

    def _activate_wrap(orig_fn):
        def _wrapped(self, optionId, *args, **kwargs):
            if str(optionId) == _CM_ID:
                _invoke_pick()
                return
            return orig_fn(self, optionId, *args, **kwargs)
        return _wrapped

    ok = _patch_method(cls, '_generateOptions', _opts_wrap)
    for act in ('onOptionSelect', '_onOptionSelect', 'handleOptionSelect'):
        ok = _patch_method(cls, act, _activate_wrap) or ok
    cls._wormuzz_cm = ok
    _log('context menu')
    return ok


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
    b = _patch_context_menu()
    d = _patch_hangar_refresh()
    _log('hooks: menu=%s hangar=%s' % (b, d))


def init():
    global _initialized
    if _initialized:
        return
    _initialized = True
    _LOG.info('init OK (F10 widget + PKM)')
    _apply_all_hooks()
    for delay in (1.0, 3.0, 8.0):
        BigWorld.callback(delay, _apply_all_hooks)


def fini():
    _log('unloaded')
