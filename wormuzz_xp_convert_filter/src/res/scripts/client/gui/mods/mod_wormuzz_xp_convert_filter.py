# -*- coding: utf-8 -*-
"""wormuZZ — фильтр «Курс обмена»: только premium/reward, без элиты из ветки."""
from __future__ import print_function

import logging

MOD_LOGGER = 'XPConvertFilter'
_VERSION = '1.9.0'

_log = logging.getLogger(MOD_LOGGER)
_initialized = False
_ready = False
_patched = set()

_VIEW_MOD = 'gui.impl.lobby.exchange.exchange_free_xp_window'
_VIEW_CLS = 'ExchangeFreeXPView'
_UV_METHOD = '_ExchangeFreeXPView__updateVehiclesInfo'

_reward_tags = frozenset({
    'premium', 'premiumIGR', 'event_battle', 'events', 'clanWarsBattles',
    'lockExceptProgression', 'battle_royale', 'bob', 'comp7',
})
_cd_cache = {}


def _info(msg):
    try:
        _log.info(msg)
    except Exception:
        pass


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


def _row_cd(row):
    if row is None:
        return None
    fn = getattr(row, 'getVehicleCD', None)
    if callable(fn):
        try:
            return int(fn())
        except Exception:
            pass
    val = getattr(row, 'getVehicleCD', None)
    if val is not None and not callable(val):
        try:
            return int(val)
        except Exception:
            pass
    return None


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
            cd = _row_cd(row)
            if cd is not None and not _keep_cd(cd):
                if _array_remove(sel, i):
                    hidden += 1
        inv = getattr(sel, 'invalidate', None)
        if callable(inv) and hidden:
            inv()
    except Exception:
        pass
    return hidden


def _wrap_update_vehicles(orig):
    def _wrapped(self, model, *args, **kwargs):
        res = orig(self, model, *args, **kwargs)
        try:
            hidden = _purge_model(model)
            if hidden:
                _info('v%s: removed %d tree-elite from exchange list' % (_VERSION, hidden))
        except Exception as ex:
            _info('purge err: %s' % ex)
        return res
    _wrapped._xp_filter = True
    return _wrapped


def _patch_exchange():
    global _ready
    try:
        mod = __import__(_VIEW_MOD, fromlist=[_VIEW_CLS])
        cls = getattr(mod, _VIEW_CLS, None)
    except Exception:
        return False
    if cls is None:
        return False
    key = (cls.__module__, cls.__name__, _UV_METHOD)
    if key in _patched:
        return True
    m = getattr(cls, _UV_METHOD, None)
    if m is None or not callable(m) or getattr(m, '_xp_filter', False):
        return False
    try:
        setattr(cls, _UV_METHOD, _wrap_update_vehicles(m))
        _patched.add(key)
        _info('hooked %s (ViewModel post-purge)' % _UV_METHOD)
        _ready = True
        return True
    except Exception:
        return False


def _install():
    if _patch_exchange():
        return True
    if not _ready:
        _info('exchange hooks not ready yet')
    return _ready


def init():
    global _initialized
    if _initialized:
        return
    _initialized = True
    _info('v%s loaded (premium/reward only, no tree elite)' % _VERSION)
    _install()
    try:
        import BigWorld
        for t in (0.5, 2.0, 5.0, 15.0):
            BigWorld.callback(t, _install)
    except Exception:
        pass


def fini():
    _info('unloaded')
