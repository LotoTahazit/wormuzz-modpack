# -*- coding: utf-8 -*-
"""wormuZZ — фильтр «Курс обмена»: только premium/reward, без элиты из ветки.
Ctrl+Shift+X в ангаре — вкл/выкл (состояние в preferences.xml)."""
from __future__ import print_function

import logging

MOD_LOGGER = 'XPConvertFilter'
_VERSION = '1.10.0'
_PREF_OFF = 'wormuzz_xp_filter_off'

_log = logging.getLogger(MOD_LOGGER)
_initialized = False
_ready = False
_patched = set()
_enabled = True
_hint_shown = False
_poll_prev = False

_WG_MOD = 'gui.impl.lobby.exchange.exchange_free_xp_window'
_WG_CLS = 'ExchangeFreeXPView'
_WG_METHODS = (
    '_ExchangeFreeXPView__updateVehiclesInfoR2',  # WG 2.3+
    '_ExchangeFreeXPView__updateVehiclesInfo',
)
_LESTA_MOD = 'gui.Scaleform.daapi.view.lobby.exchange.ExchangeXPWindow'
_LESTA_PREP = '_ExchangeXPWindow__prepareAndPassVehiclesData'
_LESTA_AS = 'as_vehiclesDataChanged'

_reward_tags = frozenset({
    'premium', 'premiumIGR', 'event_battle', 'events', 'clanWarsBattles',
    'lockExceptProgression', 'battle_royale', 'bob', 'comp7',
})
_cd_cache = {}
_elite_stash = {}


def _info(msg):
    try:
        _log.info(msg)
    except Exception:
        pass


def _notify(text):
    try:
        from gui import SystemMessages
        SystemMessages.pushMessage(text, type=SystemMessages.SM_TYPE.Information)
    except Exception:
        pass


def _load_enabled():
    global _enabled
    try:
        import Settings
        _enabled = not Settings.g_instance.userPrefs.readBool(_PREF_OFF, False)
    except Exception:
        pass


def toggle():
    global _enabled
    _enabled = not _enabled
    try:
        import Settings
        Settings.g_instance.userPrefs.writeBool(_PREF_OFF, not _enabled)
        Settings.g_instance.save()
    except Exception:
        pass
    _info('v%s filter %s' % (_VERSION, 'ON' if _enabled else 'OFF'))
    _notify('Фильтр «Курс обмена»: %s. Переоткрой окно обмена опыта.' % (
        'ВКЛЮЧЁН — только прем / награда / ивент' if _enabled else 'ВЫКЛЮЧЕН — все танки, включая ветки'))


def _hint(hidden):
    global _hint_shown
    if hidden and not _hint_shown:
        _hint_shown = True
        _notify('Фильтр «Курс обмена»: скрыто танков из веток — %d. Ctrl+Shift+X — показать все.' % hidden)


def _poll():
    global _poll_prev
    import BigWorld
    try:
        import Keys
        k = BigWorld.isKeyDown
        down = (k(Keys.KEY_X) and (k(Keys.KEY_LCONTROL) or k(Keys.KEY_RCONTROL))
                and (k(Keys.KEY_LSHIFT) or k(Keys.KEY_RSHIFT)))
        if down and not _poll_prev and 'Account' in type(BigWorld.player()).__name__:
            toggle()
        _poll_prev = down
    except Exception:
        pass
    BigWorld.callback(0.1, _poll)


def _veh_type(cd):
    try:
        from items import vehicles
        _, nation_id, innation_id = vehicles.parseIntCompactDescr(int(cd))
        return vehicles.g_cache.vehicle(nation_id, innation_id)
    except Exception:
        return None


def _keep_cd(cd):
    if cd in _cd_cache:
        return _cd_cache[cd]
    keep = False
    vt = _veh_type(cd)
    if vt is not None:
        tags = set(getattr(vt, 'tags', ()) or ())
        keep = (
            getattr(vt, 'isPremium', False) or getattr(vt, 'isSpecial', False)
            or getattr(vt, 'isCollectible', False) or bool(tags.intersection(_reward_tags))
        )
    _cd_cache[cd] = keep
    return keep


def _cd_from_item(item):
    if isinstance(item, dict):
        for k in ('vehicleCD', 'intCD', 'vehCD', 'compactDescr'):
            if k in item:
                try:
                    return int(item[k])
                except Exception:
                    pass
        return None
    fn = getattr(item, 'getVehicleCD', None)
    if callable(fn):
        try:
            return int(fn())
        except Exception:
            pass
    return None


def _global_stats_elite():
    try:
        from gui.shared import dependency
        from skeletons.gui.shared import IItemsCache
        stats = dependency.instance(IItemsCache).items.stats
        elite = getattr(stats, 'eliteVehicles', None)
        if isinstance(elite, dict):
            return stats, elite
    except Exception:
        pass
    return None, None


def _filter_elite_dict(elite):
    kept = {}
    hidden = 0
    for cd, val in elite.iteritems():
        try:
            icd = int(cd)
        except Exception:
            icd = cd
        if _keep_cd(icd):
            kept[cd] = val
        else:
            hidden += 1
    return kept, hidden


def _filter_scaleform_data(data):
    hidden = 0
    if not isinstance(data, dict):
        return 0
    for key in ('vehicleList', 'vehiclesData', 'exchangeVehiclesXP'):
        lst = data.get(key)
        if not isinstance(lst, list):
            continue
        out = []
        for item in lst:
            cd = _cd_from_item(item)
            if cd is None or _keep_cd(cd):
                out.append(item)
            else:
                hidden += 1
        data[key] = out
    return hidden


def _with_elite_filter(fn, self, *args, **kwargs):
    if not _enabled:
        return fn(self, *args, **kwargs)
    stats, elite = _global_stats_elite()
    if stats is not None:
        filtered, hidden = _filter_elite_dict(elite)
        stats.eliteVehicles = filtered
        _elite_stash[id(stats)] = elite
        if hidden:
            _info('v%s Lesta: elite %d -> %d kept (%d tree hidden)' % (
                _VERSION, len(elite), len(filtered), hidden))
            _hint(hidden)
    try:
        return fn(self, *args, **kwargs)
    finally:
        if stats is not None and id(stats) in _elite_stash:
            stats.eliteVehicles = _elite_stash.pop(id(stats))


def _array_len(arr):
    for fn in ('getLength', '__len__'):
        f = getattr(arr, fn, None)
        if callable(f):
            try:
                return int(f())
            except Exception:
                pass
    return 0


def _array_get(arr, idx):
    for fn in ('getValue', 'getItem', '__getitem__'):
        f = getattr(arr, fn, None)
        if callable(f):
            try:
                return f(idx)
            except Exception:
                pass
    return None


def _array_remove(arr, idx):
    for fn in ('remove', 'removeAt', 'removeItem', 'pop'):
        f = getattr(arr, fn, None)
        if callable(f):
            try:
                f(idx)
                return True
            except Exception:
                pass
    return False


def _purge_model(model):
    hidden = 0
    try:
        sel = model.getVehiclesSelection()
    except Exception:
        return 0
    if sel is None:
        return 0
    try:
        for i in xrange(_array_len(sel) - 1, -1, -1):
            row = _array_get(sel, i)
            cd = _cd_from_item(row)
            if cd is not None and not _keep_cd(cd):
                if _array_remove(sel, i):
                    hidden += 1
        inv = getattr(sel, 'invalidate', None)
        if callable(inv) and hidden:
            inv()
    except Exception:
        pass
    return hidden


def _wrap_wg(orig):
    def _wrapped(self, model, *args, **kwargs):
        res = orig(self, model, *args, **kwargs)
        hidden = _purge_model(model) if _enabled else 0
        if hidden:
            _info('v%s WG: removed %d tree-elite' % (_VERSION, hidden))
            _hint(hidden)
        return res
    _wrapped._xp_filter = True
    return _wrapped


def _wrap_lesta_prepare(orig):
    def _wrapped(self, *args, **kwargs):
        return _with_elite_filter(orig, self, *args, **kwargs)
    _wrapped._xp_filter = True
    return _wrapped


def _wrap_lesta_as(orig):
    def _wrapped(self, *args, **kwargs):
        args = list(args)
        if _enabled and args and isinstance(args[0], dict):
            hidden = _filter_scaleform_data(args[0])
            if hidden:
                _info('v%s Lesta: UI list hidden %d tree-elite' % (_VERSION, hidden))
        return _with_elite_filter(orig, self, *args, **kwargs)
    _wrapped._xp_filter = True
    return _wrapped


def _patch_method(mod_path, cls_name, method_name, wrapper, tag):
    global _ready
    try:
        mod = __import__(mod_path, fromlist=[cls_name])
        cls = getattr(mod, cls_name, None)
    except Exception:
        return False
    if cls is None:
        return False
    key = (cls.__module__, cls.__name__, method_name)
    if key in _patched:
        return True
    m = getattr(cls, method_name, None)
    if m is None or not callable(m) or getattr(m, '_xp_filter', False):
        return False
    try:
        setattr(cls, method_name, wrapper(m))
        _patched.add(key)
        _info('hooked %s (%s)' % (method_name, tag))
        _ready = True
        return True
    except Exception:
        return False


def _install():
    ok = False
    for method in _WG_METHODS:
        if _patch_method(_WG_MOD, _WG_CLS, method, _wrap_wg, 'WG Gameface'):
            ok = True
            break
    if not ok:
        ok = (
            _patch_method(_LESTA_MOD, 'ExchangeXPWindow', _LESTA_PREP, _wrap_lesta_prepare, 'Lesta prepare')
            or _patch_method(_LESTA_MOD, 'ExchangeXPWindow', _LESTA_AS, _wrap_lesta_as, 'Lesta as_vehicles')
        )
    if not ok and not _ready:
        _info('exchange hooks not ready yet')
    return _ready


def init():
    global _initialized
    if _initialized:
        return
    _initialized = True
    try:
        _load_enabled()
        _info('v%s loaded by wormuZZ (premium/reward only), filter %s' % (_VERSION, 'ON' if _enabled else 'OFF'))
        _install()
        import BigWorld
        for t in (0.5, 2.0, 5.0, 15.0):
            BigWorld.callback(t, _install)
        BigWorld.callback(0.5, _load_enabled)
        BigWorld.callback(1.0, _poll)
    except Exception as ex:
        _info('v%s init skipped: %s' % (_VERSION, ex))


def fini():
    _info('unloaded')
