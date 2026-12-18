# -*- coding: utf-8 -*-
"""
F10 Random Vehicle (wormuZZ) — Lesta MT edition. v2.2.2

Пул для F10:
  1) Активный **плейлист** (`IVehiclePlaylistsController`) — если выбран.
  2) **CarouselFilter** клиента (Scaleform / gui.filters).
  3) Пересечение с снапшотом data provider (CF∩DP), если DP есть.
  4) Fallback: DP / инвентарь (всё равно режется плейлистом, если он активен).

Исходник терпим к Py2/Py3; .pyc для МТ — только **CPython 2.7** (installer\\_pack_f10.py).
"""
import json
import random

import BigWorld
import Keys


MOD_NAME = '[wormuzz.random_vehicle]'
HOTKEY = Keys.KEY_F10

_initialized = False
_carousel_ids = None  # Снапшот отфильтрованных invID из карусели
_hangar_view = None  # текущий экземпляр Hangar (для чтения dataProvider на F10)
_last_f10_switch = 0.0  # антидребезг при нескольких хуках сразу
_poll_prev_down = False
_xfw_keys_registered = False


def _hangar_ok():
    """Только лобби/ангар: не боевая сцена и (по возможности) пространство ангара."""
    if not _in_hangar():
        return False
    try:
        from gui.app_loader import g_appLoader
        fn = getattr(g_appLoader, 'getActiveSpaceName', None)
        if callable(fn):
            name = fn()
            if name:
                nl = name.lower()
                # Разные билды: hangar / HangarComponent / Lobby + карусель
                if 'hangar' in nl or 'carousel' in nl:
                    return True
                if 'lobby' in nl or 'prb' in nl:
                    return True
                if 'battle' in nl or 'loading' in nl:
                    return False
    except Exception:
        pass
    return True


def _key_from_event(event, gmod):
    # Сначала convertKeyEvent — на Py3 / новых билдах надёжнее, чем event.isKeyDown().
    try:
        t = gmod.convertKeyEvent(event)
        if t and len(t) >= 4:
            return t[0], t[1]
        if t and len(t) >= 2:
            return t[0], t[1]
    except Exception:
        pass
    try:
        return event.isKeyDown(), event.key
    except Exception:
        pass
    return False, None


def _hotkey_capture_active():
    """ModsSettingsAPI ждёт клавишу для назначения: F10 не наш — не листать
    танки и не съедать нажатие (иначе F10 нельзя назначить другому моду)."""
    try:
        from gui.modsSettingsApi import g_modsSettingsApi
        hk = getattr(g_modsSettingsApi, 'hotkeys', None)
        return getattr(hk, 'acceptingKey', None) is not None
    except Exception:
        return False


def _f10_handler_logic(event, gmod):
    if not _hangar_ok() or _hotkey_capture_active():
        return None
    is_down, key = _key_from_event(event, gmod)
    if is_down and key == HOTKEY:
        _switch_random()
        return True
    return None


def _in_hangar():
    """True в лобби (не в бою). F10 в бою не трогаем."""
    try:
        from Avatar import PlayerAvatar
        p = BigWorld.player()
        if p is None:
            return True
        return not isinstance(p, PlayerAvatar)
    except Exception:
        return True


def _log(msg):
    try:
        print('%s %s' % (MOD_NAME, msg))
    except Exception:
        pass


# ─── Инвентарь (fallback) ────────────────────────────────────────────────────
def _iter_inventory_ids():
    try:
        from helpers import dependency
        from skeletons.gui.shared import IItemsCache
        from gui.shared.utils.requesters.ItemsRequester import REQ_CRITERIA
    except Exception as e:
        _log('imports(items) err: %s' % e)
        return []
    try:
        items = dependency.instance(IItemsCache).items
        bag = items.getVehicles(REQ_CRITERIA.INVENTORY)
        try:
            vals = bag.values()
        except AttributeError:
            vals = bag.itervalues()
        out = []
        for v in vals:
            iv = getattr(v, 'invID', None)
            if iv is not None:
                out.append(int(iv))
        return out
    except Exception as e:
        _log('inventory err: %s' % e)
        return []


def _import_req_criteria():
    try:
        from gui.shared.utils.requesters import REQ_CRITERIA
        return REQ_CRITERIA
    except Exception:
        from gui.shared.utils.requesters.ItemsRequester import REQ_CRITERIA
        return REQ_CRITERIA


def _carousel_filter_class():
    """МТ (Lesta): `gui.filters.carousel_filter` в pkg нет — фильтр в Scaleform vehicle_carousel."""
    modules = (
        'gui.Scaleform.daapi.view.common.vehicle_carousel.carousel_filter',
        'gui.filters.carousel_filter',
        'gui.impl.common.vehicle_carousel.carousel_filter',
    )
    for mod in modules:
        try:
            m = __import__(mod, fromlist=['CarouselFilter'])
        except Exception:
            continue
        for clsname in ('CarouselFilter', 'TankCarouselFilter'):
            cls = getattr(m, clsname, None)
            if cls is not None:
                return cls
    return None


def _get_playlist_cds():
    """intCD из активного плейлиста. None = плейлист не выбран / API недоступен."""
    try:
        from helpers import dependency
        from skeletons.gui.game_control import IVehiclePlaylistsController
        ctrl = dependency.instance(IVehiclePlaylistsController)
        if ctrl is None:
            return None
        is_en = getattr(ctrl, 'isEnabled', True)
        if callable(is_en):
            is_en = is_en()
        if not is_en:
            return None
        sel = ctrl.getSelectedID()
        if not sel:
            return None
        raw = ctrl.getPlaylistDataByID(sel)
        if not raw:
            return None
        if isinstance(raw, dict):
            data = raw
        else:
            data = json.loads(raw)
        lst = data.get('list') or []
        if not lst:
            return None
        out = set()
        for x in lst:
            try:
                out.add(int(x))
            except (TypeError, ValueError):
                out.add(x)
        return out if out else None
    except Exception as e:
        _log('playlist err: %s' % e)
        return None


def _veh_int_cd(inv_id):
    try:
        from helpers import dependency
        from skeletons.gui.shared import IItemsCache
        v = dependency.instance(IItemsCache).items.getVehicle(inv_id)
        if v is not None:
            return getattr(v, 'intCD', None)
    except Exception:
        pass
    return None


def _filter_ids_by_playlist(ids, pl_cds):
    if not ids or not pl_cds:
        return list(ids) if ids else []
    out = []
    for iid in ids:
        cd = _veh_int_cd(iid)
        if cd is None:
            continue
        try:
            if int(cd) in pl_cds or cd in pl_cds:
                out.append(iid)
        except (TypeError, ValueError):
            if cd in pl_cds:
                out.append(iid)
    return out


def _ids_via_game_carousel_filter():
    """Совпадает с фильтрами карусели (+ плейлист). None = модуль/кэш недоступны."""
    try:
        CF = _carousel_filter_class()
        if CF is None:
            _log('CarouselFilter: class not found (Scaleform path missing?)')
            return None
        from helpers import dependency
        from skeletons.gui.shared import IItemsCache
        cache = dependency.instance(IItemsCache)
        if cache is None:
            return None
        isy = getattr(cache, 'isSynced', None)
        if callable(isy) and not isy():
            _log('CarouselFilter: items !synced, trying anyway')
        REQ_CRITERIA = _import_req_criteria()
        crit = REQ_CRITERIA.INVENTORY
        try:
            crit |= REQ_CRITERIA.VEHICLE.ACTIVE_IN_NATION_GROUP
        except Exception:
            pass
        bag = cache.items.getVehicles(crit)
        pl_cds = _get_playlist_cds()
        cf = CF()
        cf.load()
        for fn_name in ('update', 'sync', 'invalidate'):
            fn = getattr(cf, fn_name, None)
            if callable(fn):
                try:
                    fn()
                except Exception:
                    pass
                break
        ids = []
        try:
            items = bag.iteritems()
        except AttributeError:
            items = bag.items()
        for cd, v in items:
            if not getattr(v, 'isInInventory', True):
                continue
            if pl_cds is not None:
                try:
                    if int(cd) not in pl_cds and cd not in pl_cds:
                        continue
                except (TypeError, ValueError):
                    if cd not in pl_cds:
                        continue
            try:
                if not cf.apply(v):
                    continue
            except Exception:
                continue
            iv = getattr(v, 'invID', None)
            if iv is not None:
                ids.append(int(iv))
        if pl_cds is not None:
            _log('playlist+CF pool=%s' % len(ids))
        return ids
    except Exception as e:
        _log('CarouselFilter err: %s' % e)
        return None


# ─── Снапшот карусели (в т.ч. после фильтров нации/типа/уровня) ─────────────
_CAROUSEL_ITEM_ATTRS = (
    '_carouselVehicleItems', '_filteredVehicleItems', 'filteredCollection',
    '_filteredCollection', '_filteredItems', 'filteredItems',
    '_displayedVehicles', 'displayedVehicles',
    'vehicleItems', '_vehicleItems', '_vehicles', 'vehicles',
    'collection', '_collection', 'items', '_items',
)
_CALLABLE_SEQUENCE = (
    'getFilteredVehicles', 'getFilteredItems', 'getFilteredVehicleItems',
    'getVehicles', 'getVehicleItems', 'getItems', 'getCollection',
)
_CAROUSEL_OBJ_ATTRS = (
    'vehicleCarousel', 'tankCarousel', 'carousel', '_vehicleCarousel',
    '_tankCarousel', 'hangarCarousel', '_carousel',
)
_DP_ATTRS = (
    'dataProvider', '_dataProvider', 'carouselDataProvider',
    '_carouselDataProvider', 'dp', '_dp',
)


def _extract_inv_id(item):
    """Из элемента карусели (dict или value-object) достаёт invID."""
    if item is None:
        return None
    if isinstance(item, dict):
        for key in ('vehInvID', 'invID', 'inventoryID', 'vehicleID', 'id'):
            v = item.get(key)
            if v is not None:
                try:
                    return int(v)
                except (TypeError, ValueError):
                    continue
        return None
    for key in ('invID', 'vehInvID', 'inventoryID', 'vehicleID'):
        v = getattr(item, key, None)
        if v is not None:
            try:
                return int(v)
            except (TypeError, ValueError):
                continue
    return None


def _normalize_iterable(raw):
    if raw is None:
        return None
    if isinstance(raw, dict):
        try:
            raw = raw.itervalues()
        except AttributeError:
            raw = raw.values()
    if not hasattr(raw, '__iter__'):
        return None
    return raw


def _ids_from_sequence(seq):
    ids = []
    try:
        for itm in seq:
            iv = _extract_inv_id(itm)
            if iv is not None:
                ids.append(iv)
    except Exception:
        return []
    return ids


def _try_callable_sequences(provider):
    for name in _CALLABLE_SEQUENCE:
        fn = getattr(provider, name, None)
        if not callable(fn):
            continue
        try:
            raw = fn()
        except Exception:
            continue
        seq = _normalize_iterable(raw)
        if seq is None:
            continue
        ids = _ids_from_sequence(seq)
        if ids:
            return ids
    return None


def _snapshot_provider(provider):
    """Сохраняет invID: сначала явно «filtered»/items, иначе collection (часто без фильтра)."""
    global _carousel_ids
    try:
        got = _try_callable_sequences(provider)
        if got:
            _carousel_ids = got
            return
        for name in _CAROUSEL_ITEM_ATTRS:
            raw = getattr(provider, name, None)
            if raw is None:
                continue
            seq = _normalize_iterable(raw)
            if seq is None:
                continue
            ids = _ids_from_sequence(seq)
            if ids:
                _carousel_ids = ids
                return
    except Exception as e:
        _log('snapshot err: %s' % e)


def _provider_from_hangar(hangar):
    if hangar is None:
        return None
    candidates = [hangar]
    for an in _CAROUSEL_OBJ_ATTRS:
        o = getattr(hangar, an, None)
        if o is not None:
            candidates.append(o)
    for o in candidates:
        for dn in _DP_ATTRS:
            dp = getattr(o, dn, None)
            if dp is not None:
                return dp
        g = getattr(o, 'getDataProvider', None)
        if callable(g):
            try:
                dp = g()
                if dp is not None:
                    return dp
            except Exception:
                pass
    return None


def _refresh_carousel_ids_from_ui():
    """Перед F10: актуальный dataProvider с ангара (после смены фильтров)."""
    try:
        dp = _provider_from_hangar(_hangar_view)
        if dp is not None:
            _snapshot_provider(dp)
    except Exception as e:
        _log('refresh UI err: %s' % e)


def _hook_carousel_classes():
    """Ищет все *CarouselDataProvider* классы в типовых модулях и оборачивает методы
    пересбора списка, чтобы делать снапшот."""
    candidates = (
        'gui.Scaleform.daapi.view.common.vehicle_carousel.carousel_data_provider',
        'gui.Scaleform.daapi.view.lobby.hangar.carousels.carousel_data_provider',
        'gui.Scaleform.daapi.view.lobby.hangar.carousels.basic_carousel_data_provider',
        'gui.Scaleform.daapi.view.lobby.hangar.carousel_data_provider',
        'gui.Scaleform.daapi.view.lobby.hangar.basic_carousel_data_provider',
        'gui.impl.lobby.hangar.carousels.carousel_data_provider',
        'gui.impl.lobby.hangar.carousels.basic_carousel_data_provider',
    )
    target_methods = (
        'buildList', '_buildList', '_buildVehicleItems',
        '_updateVehicleItems', 'rebuildList',
        '_updateFilter', 'updateFilter', '_applyFilters', 'applyFilters',
        'updateFilters', '_invalidateFilter', 'invalidateItems',
        'updateCarouselFilter', '_updateCarouselFilter',
    )
    hooked_any = False
    for mod_name in candidates:
        try:
            mod = __import__(mod_name, fromlist=['*'])
        except Exception:
            continue
        for attr in dir(mod):
            if 'CarouselDataProvider' not in attr:
                continue
            cls = getattr(mod, attr, None)
            if not isinstance(cls, type):
                continue
            if getattr(cls, '_wormuzz_patched', False):
                continue
            for mname in target_methods:
                method = getattr(cls, mname, None)
                if method is None:
                    continue
                def _make(orig):
                    def _wrapped(self, *args, **kwargs):
                        res = orig(self, *args, **kwargs)
                        _snapshot_provider(self)
                        return res
                    return _wrapped
                try:
                    setattr(cls, mname, _make(method))
                    hooked_any = True
                except Exception as e:
                    _log('patch %s.%s err: %s' % (attr, mname, e))
            cls._wormuzz_patched = True
            _log('hooked %s.%s' % (mod_name, attr))
    if not hooked_any:
        _log('carousel data-provider not found (will fallback to inventory)')


def wormuzz_random_pick():
    """Публичный API для UI (кнопка / ПКМ). F10 по-прежнему мгновенный."""
    _switch_random()


def wormuzz_random_pick_animated(on_step=None, on_done=None):
    """Горизонтальная «рулетка»: карусель прокручивается, затем финальный танк."""
    global _last_f10_switch
    if not _hangar_ok():
        return
    try:
        import time
        now = time.time()
        if now - _last_f10_switch < 0.35:
            return
        _last_f10_switch = now
    except Exception:
        pass
    pool, pick = _random_pool_and_pick()
    if not pool or pick is None:
        return
    steps = min(32, max(20, len(pool) // 2 + 14))
    seq = [random.choice(pool) for _ in xrange(steps - 1)] + [pick]

    def _veh_label(inv_id):
        try:
            from helpers import dependency
            from skeletons.gui.shared import IItemsCache
            v = dependency.instance(IItemsCache).items.getVehicle(inv_id)
            if v is not None:
                return getattr(v, 'userName', None) or unicode(inv_id)
        except Exception:
            pass
        return unicode(inv_id)

    def _select(inv_id):
        try:
            from CurrentVehicle import g_currentVehicle
            try:
                g_currentVehicle.selectVehicle(inv_id)
            except TypeError:
                g_currentVehicle.selectVehicle(inv_id, True)
        except Exception as e:
            _log('selectVehicle err: %s' % e)

    _FINAL_MARK = u'@@FINAL@@'
    _FINAL_PAUSE = 2.5

    def _finish_last(inv_id):
        _select(inv_id)
        _log('roulette stop invID=%s' % inv_id)
        if callable(on_done):
            try:
                on_done(_veh_label(inv_id))
            except Exception:
                pass

    def _run(i):
        if i >= len(seq):
            return
        inv = seq[i]
        is_last = (i + 1 >= len(seq))
        lbl = _veh_label(inv)
        if is_last:
            lbl = _FINAL_MARK + lbl
        if callable(on_step):
            try:
                on_step(lbl)
            except Exception:
                pass
        if is_last:
            BigWorld.callback(_FINAL_PAUSE, lambda iid=inv: _finish_last(iid))
            return
        delay = 0.045 + (i * 0.004)
        if i + 2 >= len(seq):
            delay = max(delay, 0.12)
        if i + 1 >= len(seq):
            delay = max(delay, 0.22)
        BigWorld.callback(0.0 if i == 0 else delay, lambda idx=i: _run(idx + 1))

    _run(0)


def _reserve_state():
    """(множество intCD танков в резерве, включён ли показ «только резерв»). Резерв — мод wormuzz.reserve_filter."""
    try:
        import sys
        for name in ('gui.mods.mod_wormuzz_reserve_filter', 'mod_wormuzz_reserve_filter'):
            m = sys.modules.get(name)
            if m is not None and hasattr(m, '_ensure_loaded'):
                m._ensure_loaded()
                return set(m._st.get('cds') or ()), bool(m._st.get('view'))
    except Exception as e:
        _log('reserve module err: %s' % e)
    try:
        import os
        with open(os.path.join(os.getcwd(), 'res_mods', 'configs', 'wormuzz', 'reserve_tanks.json'), 'rb') as f:
            data = json.loads(f.read().decode('utf-8'))
        dbid = getattr(BigWorld.player(), 'databaseID', None)
        return set(int(x) for x in data.get(str(int(dbid)), [])), False
    except Exception:
        return set(), False


def _apply_reserve(ids):
    """Танки в резерве в случайный выбор не попадают. Если в ангаре включён «Показать резерв» — берём только их."""
    if not ids:
        return ids
    cds, view = _reserve_state()
    if not cds:
        return ids
    out = []
    for iid in ids:
        cd = _veh_int_cd(iid)
        if cd is None:
            continue
        try:
            in_res = int(cd) in cds
        except (TypeError, ValueError):
            in_res = False
        if in_res == bool(view):
            out.append(iid)
    _log('reserve: pool %s -> %s (view=%s)' % (len(ids), len(out), view))
    return out


def _random_pool_and_pick():
    try:
        from CurrentVehicle import g_currentVehicle
    except Exception as e:
        _log('CurrentVehicle err: %s' % e)
        return None, None
    cur = None
    try:
        if g_currentVehicle.isPresent():
            cur = int(g_currentVehicle.invID)
    except Exception:
        pass
    _refresh_carousel_ids_from_ui()
    cf_ids = _ids_via_game_carousel_filter()
    dp_ids = list(_carousel_ids) if _carousel_ids else []
    pl_cds = _get_playlist_cds()
    ids = None
    if cf_ids is not None and dp_ids:
        inter = list(set(cf_ids) & set(dp_ids))
        ids = inter if inter else list(cf_ids)
    elif cf_ids is not None:
        ids = list(cf_ids)
        if not ids:
            _log('CarouselFilter: empty pool (filters?)')
            return None, None
    elif dp_ids:
        ids = dp_ids
    else:
        ids = _iter_inventory_ids()
    # CF не знает плейлист — если CF-путь не сработал, режем DP/инвентарь сами.
    if pl_cds is not None and ids:
        clipped = _filter_ids_by_playlist(ids, pl_cds)
        if clipped:
            ids = clipped
        else:
            _log('playlist: empty after clip (pool was %s)' % len(ids))
            return None, None
        _log('playlist clip pool=%s' % len(ids))
    ids = _apply_reserve(ids)
    if not ids:
        _log('nothing to choose from')
        return None, None
    pool = [i for i in ids if i != cur] or list(ids)
    return pool, random.choice(pool)


# ─── Выбор случайного танка ──────────────────────────────────────────────────
def _switch_random():
    global _last_f10_switch
    if not _hangar_ok() or _hotkey_capture_active():
        return
    try:
        import time
        now = time.time()
        if now - _last_f10_switch < 0.35:
            return
        _last_f10_switch = now
    except Exception:
        pass
    pool, pick = _random_pool_and_pick()
    if pick is None:
        return
    try:
        from CurrentVehicle import g_currentVehicle
        g_currentVehicle.selectVehicle(pick)
        _log('selected invID=%s' % pick)
    except TypeError:
        try:
            from CurrentVehicle import g_currentVehicle
            g_currentVehicle.selectVehicle(pick, True)
            _log('selected invID=%s (2-arg)' % pick)
        except Exception as e2:
            _log('selectVehicle err: %s' % e2)
    except Exception as e:
        _log('selectVehicle err: %s' % e)


def _try_xfw_register_keys():
    """Цепочка xfw: иначе после XVM перезаписывается game.handleKeyEvent и F10 не доходит."""
    global _xfw_keys_registered
    if _xfw_keys_registered:
        return True
    try:
        import game as gmod
    except Exception as e:
        _log('xfw hook: game import err: %s' % e)
        return False
    reg = None
    for modname in ('xfw.events', 'xfw'):
        try:
            m = __import__(modname, fromlist=['registerEvent'])
            reg = getattr(m, 'registerEvent', None)
            if callable(reg):
                break
        except Exception:
            continue
    if reg is None:
        return False

    @reg(gmod, 'handleKeyEvent')
    def _wormuzz_f10_xfw(event):
        try:
            ret = _f10_handler_logic(event, gmod)
            if ret is True:
                return True
        except Exception as e:
            _log('xfw hke err: %s' % e)
        return None

    _log('xfw registerEvent(game.handleKeyEvent) OK')
    _xfw_keys_registered = True
    return True


def _poll_f10_loop():
    global _poll_prev_down
    try:
        down = BigWorld.isKeyDown(HOTKEY)
    except Exception:
        down = False
    if down and not _poll_prev_down and _hangar_ok() and not _hotkey_capture_active():
        _switch_random()
    _poll_prev_down = down
    BigWorld.callback(0.05, _poll_f10_loop)


def _start_poll_f10():
    try:
        BigWorld.callback(0.05, _poll_f10_loop)
        _log('F10 poll (BigWorld.isKeyDown) started')
    except Exception as e:
        _log('poll start err: %s' % e)


# ─── Хоткей F10 в ангаре ─────────────────────────────────────────────────────
def _wire_keys_in_hangar():
    try:
        from gui.Scaleform.daapi.view.lobby.hangar.Hangar import Hangar
    except Exception as e:
        _log('Hangar import err: %s' % e)
        return

    if getattr(Hangar, '_wormuzz_patched', False):
        return
    _orig_populate = Hangar._populate

    def _populate(self):
        _orig_populate(self)
        global _hangar_view
        _hangar_view = self
        try:
            if hasattr(self, '_wormuzz_keys_attached'):
                return
            self._wormuzz_keys_attached = True
            _orig_hke = getattr(self, 'handleKeyEvent', None)

            def _hke(event, _orig=_orig_hke):
                try:
                    import game as gmod
                    ret = _f10_handler_logic(event, gmod)
                    if ret is True:
                        return True
                except Exception as e:
                    _log('hke err: %s' % e)
                if _orig is not None:
                    return _orig(event)
                return False

            self.handleKeyEvent = _hke
            # Повторная попытка зацепить data-provider — после первого открытия ангара
            # классы карусели гарантированно импортированы.
            _hook_carousel_classes()
            _log('keys wired on hangar instance')
        except Exception as e:
            _log('populate-hook err: %s' % e)

    Hangar._populate = _populate
    Hangar._wormuzz_patched = True
    _log('Hangar._populate hook installed')


def _wire_game_keys():
    """Вешаем наш обработчик снаружи цепочки: XVM/другие моды могут позже подменить handleKeyEvent."""
    try:
        import game as gmod
    except Exception as e:
        _log('game import err: %s' % e)
        return
    _orig = getattr(gmod, 'handleKeyEvent', None)
    if _orig is None:
        _log('game.handleKeyEvent missing')
        return
    if getattr(_orig, '_wormuzz_wrapped', False):
        return

    def _wrapped(event):
        try:
            ret = _f10_handler_logic(event, gmod)
            if ret is True:
                return True
        except Exception as e:
            _log('game key err: %s' % e)
        return _orig(event)

    _wrapped._wormuzz_wrapped = True
    gmod.handleKeyEvent = _wrapped
    _log('game.handleKeyEvent hooked (outer)')


def _ensure_outermost_game_keys():
    """Повторно оборачиваем, если другой мод перезаписал handleKeyEvent после нашего init."""
    try:
        import game as gmod
    except Exception:
        return
    fn = getattr(gmod, 'handleKeyEvent', None)
    if fn is None or getattr(fn, '_wormuzz_wrapped', False):
        return
    _orig = fn

    def _wrapped(event):
        try:
            ret = _f10_handler_logic(event, gmod)
            if ret is True:
                return True
        except Exception:
            pass
        return _orig(event)

    _wrapped._wormuzz_wrapped = True
    gmod.handleKeyEvent = _wrapped
    _log('game.handleKeyEvent re-hooked (outermost)')


# ─── Точка входа ─────────────────────────────────────────────────────────────
def init():
    global _initialized
    if _initialized:
        return
    _initialized = True
    _log('init v2.3.0 (Lesta CarouselFilter scaleform path, reserve excluded)')
    if not _try_xfw_register_keys():
        _log('xfw N/A — game.handleKeyEvent only')
    _wire_game_keys()
    # Ранний хук — может пройти, может нет (модуль карусели ещё не импортирован).
    _hook_carousel_classes()
    _wire_keys_in_hangar()
    _start_poll_f10()

    def _late_hook():
        _hook_carousel_classes()
        if not _xfw_keys_registered:
            _try_xfw_register_keys()
        _ensure_outermost_game_keys()

    BigWorld.callback(0.5, _ensure_outermost_game_keys)
    BigWorld.callback(1.0, _late_hook)
    BigWorld.callback(2.0, _ensure_outermost_game_keys)
    BigWorld.callback(3.0, _hook_carousel_classes)
    BigWorld.callback(5.0, _ensure_outermost_game_keys)


def fini():
    _log('unloaded')
