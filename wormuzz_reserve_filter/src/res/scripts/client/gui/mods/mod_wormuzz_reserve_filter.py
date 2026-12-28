# -*- coding: utf-8 -*-
"""wormuZZ: танки в резерве.

Резервные танки не показываются в обычной карусели ангара; отдельный режим показывает только их.

  * Пометка: правая кнопка по танку в карусели -> «В резерв» / «Вернуть из резерва».
  * Режим: пункт «Показать резерв» / «Показать основные танки» в том же меню или кнопка над каруселью
    (её рисует XVM, py_macro wormuzz_reserve_hangar.py вызывает функции этого модуля).
  * Танк, на котором сидишь сейчас, из карусели не пропадает (иначе непонятно, где ты).
  * Хранение: res_mods/configs/wormuzz/reserve_tanks.json, список по каждому аккаунту отдельно.

Карусель устроена по-разному, поэтому хуков два:
  * WG 2.4.2.x, ангар случайных боёв — НОВЫЙ ангар (gui.impl.lobby.hangar.random.random_hangar): карусель рисует
    Gameface по списку танков, который отдают два VehiclesFilterComponent (список всех танков и список танков
    в ангаре). Мод подменяет у этих двух объектов сборку словаря танков — резервные просто не попадают в список
    (так же, как проданный танк), а смена режима пересобирает словарь и шлёт обычное «изменился список».
  * Lesta 1.47 и прочие режимы WG: старая карусель Scaleform — CarouselDataProvider._getCurrentVehicles.
Меню танка — VehicleContextMenuHandler (gui.Scaleform.daapi.view.lobby.hangar.hangar_cm_handlers), одно на оба.
Настоящие данные игры (инвентарь, фильтры, избранное) не меняются — мод только прячет танки из списка карусели.
"""
import json
import os
import sys
import weakref

import BigWorld

LINKAGE = 'wormuzz.reserve_filter'
VERSION = '1.0.1'
_PREFIX = '[wormuzz.reserve_filter] '

MENU_TOGGLE = 'wormuzzReserveToggle'
MENU_VIEW = 'wormuzzReserveView'
_CP_MODULE = 'gui.Scaleform.daapi.view.common.vehicle_carousel.carousel_data_provider'
_CM_MODULE = 'gui.Scaleform.daapi.view.lobby.hangar.hangar_cm_handlers'
_VFC_MODULE = 'gui.impl.lobby.hangar.base.vehicles_filter_component'
_XVM_RESERVE = ('confirmReserveVehicle', 'uncheckReserveVehicle')   # id пунктов меню от xvm_tankcarousel

# cds — множество intCD резервных танков текущего аккаунта; acc — чей это список; view — режим «только резерв»
_st = {'cds': set(), 'acc': None, 'view': False, 'db': {}, 'loaded': False, 'synced': False}
_dps = []          # weakref.ref на CarouselDataProvider (старая карусель Scaleform)
_comps = []        # weakref.ref на VehiclesFilterComponent нового ангара WG
_hooked = {'cp': False, 'cm': False, 'vfc': False, 'cur': False}
_orig = {}
_listeners = []    # функции без аргументов: дернуть при смене (XVM-кнопка обновляет подпись)
_logged = {'filter': False}


def _log(msg):
    try:
        print(_PREFIX + msg)
    except Exception:
        pass


# ---------------------------------------------------------------- хранение

def _cfg_dir():
    return os.path.join(os.getcwd(), 'res_mods', 'configs', 'wormuzz')


def _cfg_path():
    return os.path.join(_cfg_dir(), 'reserve_tanks.json')


def _account_key():
    try:
        p = BigWorld.player()
        dbid = getattr(p, 'databaseID', None)
        if dbid:
            return str(int(dbid))
    except Exception:
        pass
    return 'default'


def _read_db():
    try:
        with open(_cfg_path(), 'rb') as f:
            data = json.loads(f.read().decode('utf-8'))
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return {}


def _ensure_loaded():
    """Список резерва текущего аккаунта (перечитывается, если сменился аккаунт)."""
    acc = _account_key()
    if not (_st['loaded'] and _st['acc'] == acc):
        db = _read_db()
        _st['db'] = db
        _st['acc'] = acc
        _st['loaded'] = True
        _st['view'] = False
        _st['synced'] = False
        cds = set()
        try:
            for v in db.get(acc, []):
                cds.add(int(v))
        except Exception:
            pass
        _st['cds'] = cds
    _sync_xvm()


# ---------------------------------------------------------------- синхронизация со встроенным резервом XVM
# XVM хранит свои пометки «резерв» отдельно (xvm/users/<id>/tankcarousel/reserve.dat). Пометки, поставленные
# раньше через меню XVM, наш список не знал — такие танки выбирал F10. Теперь списки объединяются, а любое
# изменение через наше меню пишется в оба.

def _xvm_reserve():
    try:
        import xvm_main.reserve as xr
        if xr._reserve.accountDBID is None:
            return None
        return xr
    except Exception:
        return None


def _sync_xvm():
    if _st.get('synced'):
        return
    xr = _xvm_reserve()
    if xr is None:
        return
    try:
        theirs = set(int(x) for x in xr._reserve.reserve_cache)
        _st['synced'] = True
        added = theirs - _st['cds']
        if added:
            _st['cds'] |= added
            _save()
            _log('merged %d tank(s) from XVM reserve -> %d total' % (len(added), len(_st['cds'])))
            try:
                BigWorld.callback(0.0, refresh)
            except Exception:
                pass
        for cd in _st['cds'] - theirs:
            xr.set_reserved(cd, True)
    except Exception as ex:
        _log('xvm sync: %s' % ex)


def _mirror_xvm(cd, state):
    xr = _xvm_reserve()
    if xr is None:
        return
    try:
        xr.set_reserved(int(cd), bool(state))
    except Exception as ex:
        _log('xvm mirror: %s' % ex)


def _save():
    try:
        db = _st['db']
        db[_st['acc']] = sorted(_st['cds'])
        d = _cfg_dir()
        if not os.path.isdir(d):
            os.makedirs(d)
        tmp = _cfg_path() + '.tmp'
        with open(tmp, 'wb') as f:
            f.write(json.dumps(db, indent=1, sort_keys=True).encode('utf-8'))
        if os.path.exists(_cfg_path()):
            os.remove(_cfg_path())
        os.rename(tmp, _cfg_path())
    except Exception as ex:
        _log('save: %s' % ex)


# ---------------------------------------------------------------- публичные функции (их зовёт XVM-кнопка)

def reserve_count():
    _ensure_loaded()
    return len(_st['cds'])


def is_reserve(int_cd):
    _ensure_loaded()
    try:
        return int(int_cd) in _st['cds']
    except Exception:
        return False


def view_reserve():
    return bool(_st['view'])


def add_listener(fn):
    if fn not in _listeners:
        _listeners.append(fn)


def _notify():
    for fn in list(_listeners):
        try:
            fn()
        except Exception:
            pass


def refresh():
    """Перерисовать карусель (applyFilter заново берёт видимые танки через наш хук)."""
    alive = []
    for ref in _dps:
        dp = ref()
        if dp is None:
            continue
        alive.append(ref)
        try:
            dp.applyFilter(True)
        except Exception as ex:
            _log('applyFilter: %s' % ex)
    _dps[:] = alive
    alive = []
    for ref in _comps:
        comp = ref()
        if comp is None:
            continue
        alive.append(ref)
        try:
            comp._setCriteria(comp.criteria)   # пересобрать словарь танков и сообщить карусели разницу
        except Exception as ex:
            _log('refresh component: %s' % ex)
    _comps[:] = alive
    _notify()


def toggle_vehicle(int_cd):
    if int_cd is None:
        return False
    _ensure_loaded()
    cd = int(int_cd)
    if cd in _st['cds']:
        _st['cds'].discard(cd)
        state = False
    else:
        _st['cds'].add(cd)
        state = True
    _save()
    _mirror_xvm(cd, state)
    # режим «только резерв» с пустым списком смысла не имеет
    if _st['view'] and not _st['cds']:
        _st['view'] = False
    refresh()
    _say(cd, state)
    return state


def _say(int_cd, state):
    """Сообщение в центр уведомлений: куда ушёл танк (иначе по меню не видно, что что-то случилось)."""
    try:
        from helpers import dependency
        from skeletons.gui.shared import IItemsCache
        from gui import SystemMessages
        veh = dependency.instance(IItemsCache).items.getItemByCD(int(int_cd))
        name = veh.userName if veh is not None else u''
        if state:
            text = u'Танк «%s» отправлен в резерв. Показать резерв: пункт «Показать резерв» в меню танка.' % name
        else:
            text = u'Танк «%s» возвращён из резерва.' % name
        SystemMessages.pushMessage(text, type=SystemMessages.SM_TYPE.Information)
    except Exception as ex:
        _log('message: %s' % ex)


def toggle_current():
    """Пометить/снять пометку у танка, на котором сидишь (для кнопки над каруселью)."""
    try:
        from CurrentVehicle import g_currentVehicle
        item = g_currentVehicle.item
        if item is None:
            return None
        return toggle_vehicle(item.intCD)
    except Exception as ex:
        _log('toggle_current: %s' % ex)
        return None


def current_is_reserve():
    try:
        from CurrentVehicle import g_currentVehicle
        item = g_currentVehicle.item
        return item is not None and is_reserve(item.intCD)
    except Exception:
        return False


def set_view(on):
    _ensure_loaded()
    on = bool(on)
    if on and not _st['cds']:
        on = False
    if on == _st['view']:
        return _st['view']
    _st['view'] = on
    refresh()
    return _st['view']


def toggle_view():
    return set_view(not _st['view'])


# ---------------------------------------------------------------- фильтр карусели

def _filter_vehicles(dp, vehicles):
    """Оставить в списке видимых танков карусели нужную часть: только резерв или всё, кроме резерва."""
    _ensure_loaded()
    cds = _st['cds']
    if not cds:
        return vehicles
    if not _logged['filter']:
        _logged['filter'] = True
        _log('filter active: %d reserve tank(s), view=%s' % (len(cds), _st['view']))
    cur = getattr(dp, '_currentVehicleInvID', None)
    out = []
    for v in vehicles:
        in_res = v.intCD in cds
        if _st['view']:
            if in_res:
                out.append(v)
        else:
            if not in_res or (cur is not None and getattr(v, 'invID', None) == cur):
                out.append(v)
    return out


def _current_inv_id():
    try:
        from CurrentVehicle import g_currentVehicle
        return g_currentVehicle.invID
    except Exception:
        return None


def _filter_dict(vehicles):
    """Новый ангар WG: словарь {intCD: танк}. В обычной карусели танк, на котором сидишь, остаётся всегда;
    в режиме «Показать резерв» — только если он сам в резерве."""
    _ensure_loaded()
    cds = _st['cds']
    if not cds:
        return vehicles
    if not _logged['filter']:
        _logged['filter'] = True
        _log('filter active (new hangar): %d reserve tank(s), view=%s' % (len(cds), _st['view']))
    cur = _current_inv_id()
    view = _st['view']
    out = {}
    for cd, v in vehicles.items():
        in_res = cd in cds
        is_cur = bool(cur) and getattr(v, 'invID', None) == cur
        if (is_cur and not view) or (in_res if view else not in_res):
            out[cd] = v
    return out


def _patch_component(comp):
    """Подменить сборку словаря танков у конкретного VehiclesFilterComponent (его создал RandomHangar)."""
    attr = '_VehiclesFilterComponent__createVehiclesDict'
    orig = getattr(comp, attr, None)
    if orig is None or getattr(comp, '_wormuzz_reserve', False):
        return

    def create():
        orig()
        try:
            comp._vehicles = _filter_dict(comp._vehicles)
        except Exception as ex:
            _log('filter dict: %s' % ex)
    setattr(comp, attr, create)
    comp._wormuzz_reserve = True
    try:
        _comps.append(weakref.ref(comp))
    except TypeError:
        _comps.append(lambda: comp)
    _log('new hangar vehicle list hooked (%d lists)' % len(_comps))


def _hook_new_hangar():
    if _hooked['vfc']:
        return True
    try:
        mod = __import__(_VFC_MODULE, fromlist=['VehiclesFilterComponent'])
        cls = mod.VehiclesFilterComponent
    except Exception as ex:
        _log('new hangar import: %s' % ex)
        return False
    if getattr(cls, '_wormuzz_reserve_hooked', False):
        _hooked['vfc'] = True
        return True
    orig_init = cls.__init__
    _orig['vfc'] = (cls, orig_init)

    def __init__(self, *args, **kwargs):
        orig_init(self, *args, **kwargs)
        try:
            # только списки ангара случайных боёв (окно выбора танка и прочее не трогаем)
            caller = sys._getframe(1).f_locals.get('self')
            if caller is not None and caller.__class__.__name__ == 'RandomHangar':
                _patch_component(self)
        except Exception as ex:
            _log('vfc init: %s' % ex)

    cls.__init__ = __init__
    cls._wormuzz_reserve_hooked = True
    _hooked['vfc'] = True
    _log('new hangar hooked')
    return True


def _hook_current_vehicle():
    """Сменил танк — прежний текущий (если он в резерве) уходит из карусели, новый остаётся."""
    if _hooked['cur']:
        return True
    try:
        from CurrentVehicle import g_currentVehicle

        def _on_changed(*_a, **_k):
            if _st['cds'] and _comps:
                refresh()
        g_currentVehicle.onChanged += _on_changed
        _orig['curveh'] = (g_currentVehicle, _on_changed)
        _hooked['cur'] = True
        return True
    except Exception as ex:
        _log('current vehicle hook: %s' % ex)
        return False


def _hook_carousel():
    if _hooked['cp']:
        return True
    try:
        mod = __import__(_CP_MODULE, fromlist=['CarouselDataProvider'])
        cls = mod.CarouselDataProvider
    except Exception as ex:
        _log('carousel import: %s' % ex)
        return False
    if getattr(cls, '_wormuzz_reserve_hooked', False):
        _hooked['cp'] = True
        return True
    orig_cur = cls._getCurrentVehicles
    orig_apply = cls.applyFilter
    _orig['cur'] = (cls, orig_cur)
    _orig['apply'] = (cls, orig_apply)

    def _getCurrentVehicles(self):
        res = orig_cur(self)
        try:
            return _filter_vehicles(self, res)
        except Exception as ex:
            _log('filter: %s' % ex)
            return res

    def applyFilter(self, *args, **kwargs):
        try:
            ref = weakref.ref(self)
            if not any(r() is self for r in _dps):
                _dps.append(ref)
        except Exception:
            pass
        return orig_apply(self, *args, **kwargs)

    cls._getCurrentVehicles = _getCurrentVehicles
    cls.applyFilter = applyFilter
    cls._wormuzz_reserve_hooked = True
    _hooked['cp'] = True
    _log('carousel hooked (%s)' % cls.__name__)
    return True


# ---------------------------------------------------------------- контекстное меню танка

_T_ADD = u'В резерв'
_T_DEL = u'Вернуть из резерва'
_T_SHOW = u'Показать резерв'
_T_HIDE = u'Показать основные танки'


def _hook_menu():
    if _hooked['cm']:
        return True
    try:
        mod = __import__(_CM_MODULE, fromlist=['VehicleContextMenuHandler'])
        cls = mod.VehicleContextMenuHandler
    except Exception as ex:
        _log('menu import: %s' % ex)
        return False
    if getattr(cls, '_wormuzz_reserve_hooked', False):
        _hooked['cm'] = True
        return True
    orig_gen = cls._generateOptions
    orig_sel = cls.onOptionSelect
    _orig['gen'] = (cls, orig_gen)
    _orig['sel'] = (cls, orig_sel)

    def _generateOptions(self, ctx=None):
        options = orig_gen(self, ctx)
        try:
            # только карусель ангара (у подклассов — дерево исследований и т.п. — своё меню)
            if type(self) is not cls or not options:
                return options
            vehicle = self.itemsCache.items.getVehicle(self.getVehInvID())
            if vehicle is None:
                return options
            _ensure_loaded()
            in_res = vehicle.intCD in _st['cds']
            # встроенные пункты резерва XVM («Отметить как «резерв»» / «Снять отметку») не нужны — есть наши
            options = [o for o in options if o.get('id') not in _XVM_RESERVE]
            options.append(self._makeSeparator())
            options.append(self._makeItem(MENU_TOGGLE, _T_DEL if in_res else _T_ADD))
            if _st['view']:
                options.append(self._makeItem(MENU_VIEW, _T_HIDE))
            elif _st['cds']:
                options.append(self._makeItem(MENU_VIEW, _T_SHOW))
        except Exception as ex:
            _log('menu options: %s' % ex)
        return options

    def onOptionSelect(self, optionId):
        if optionId == MENU_TOGGLE:
            try:
                toggle_vehicle(self.getVehCD())
            except Exception as ex:
                _log('menu toggle: %s' % ex)
            return None
        if optionId == MENU_VIEW:
            try:
                toggle_view()
            except Exception as ex:
                _log('menu view: %s' % ex)
            return None
        return orig_sel(self, optionId)

    cls._generateOptions = _generateOptions
    cls.onOptionSelect = onOptionSelect
    cls._wormuzz_reserve_hooked = True
    _hooked['cm'] = True
    _log('context menu hooked')
    return True


# ---------------------------------------------------------------- запуск

def _apply_hooks():
    cp = _hook_carousel()
    cm = _hook_menu()
    nh = _hook_new_hangar()
    _hook_current_vehicle()
    if cp or nh:
        refresh()
    return (cp or nh) and cm


def _retry(n):
    if _apply_hooks() or n <= 0:
        return
    try:
        BigWorld.callback(3.0, lambda: _retry(n - 1))
    except Exception:
        pass


def init():
    _log('init v%s' % VERSION)
    if not _apply_hooks():
        try:
            BigWorld.callback(1.0, lambda: _retry(8))
        except Exception:
            pass
    try:
        from gui.shared import g_eventBus
        from gui.shared.events import GUICommonEvent

        def _on_lobby(_e=None):
            # аккаунт мог смениться (список перечитается сам) — перерисовать карусель
            _apply_hooks()
            refresh()
        g_eventBus.addListener(GUICommonEvent.LOBBY_VIEW_LOADED, _on_lobby)
    except Exception as ex:
        _log('lobby listener: %s' % ex)


def fini():
    item = _orig.get('curveh')
    if item:
        try:
            item[0].onChanged -= item[1]
        except Exception:
            pass
        _hooked['cur'] = False
    names = {'cur': '_getCurrentVehicles', 'apply': 'applyFilter', 'gen': '_generateOptions',
             'sel': 'onOptionSelect', 'vfc': '__init__'}
    for key, name in names.items():
        item = _orig.get(key)
        if not item:
            continue
        cls, fn = item
        try:
            setattr(cls, name, fn)
            cls._wormuzz_reserve_hooked = False
        except Exception:
            pass
    _hooked['cp'] = False
    _hooked['cm'] = False
    _hooked['vfc'] = False
    _log('unloaded')
