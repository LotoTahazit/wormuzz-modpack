# -*- coding: utf-8 -*-
"""wormuZZ: голосовая связь — повтор подключения вместо окна «сервис временно недоступен».

Клиент при первой же неудаче инициализации голосового чата (VOIP.VOIPManager.onVoipInited: Vivox не
подключился к серверу голоса) больше не пробует, и голоса нет до перезахода. WG 2.4.1 ещё и сразу зовёт
onFailedToConnect -> окно «Ошибка инициализации голосовой связи: сервис временно недоступен»; Lesta 1.46
молчит. Разовый сбой сервера (в game.log VOIPManager «ERROR: '0' - ''», в voip-<дата>.txt UnregisterHandler
id=0) так портит весь сеанс. Vivox советует повторять подключение — клиент этого не делает.

Мод: неудача -> состояние как у клиента (не инициализирован, автомат в NONE), но без окна; через
RETRY_DELAYS секунд тот же initialize(...) с теми же аргументами, что дал клиент. Получилось — дальше всё как
обычно. Все попытки не удались или ответа нет WATCHDOG_S секунд — исходная обработка клиента (WG — то же
окно, что без мода). Проверено в игре (WG 2.4.1.1): первая попытка с битым сервером («couldn't resolve host
name») -> через 3 с повтор -> голос подключён, окна нет. Выход из аккаунта / finalise / destroy / новый initialize клиента отменяют ожидающий повтор.
"""
import sys
import weakref

import BigWorld

LINKAGE = 'wormuzz.voice_retry'
VERSION = '1.0.0'
_PREFIX = '[wormuzz.voice_retry] '
RETRY_DELAYS = (3.0, 8.0, 15.0)
WATCHDOG_S = 30.0

_orig = {}
# args/kwargs последнего initialize клиента; tries — сделано повторов; fail — данные последней неудачи;
# cb/dog — id отложенных BigWorld.callback (повтор / сторож); own — сейчас initialize зовёт сам мод
_st = {'args': None, 'tries': 0, 'fail': None, 'cb': None, 'dog': None, 'own': False}


def _log(msg):
    print(_PREFIX + msg)


def _cancel(key):
    cid = _st.get(key)
    _st[key] = None
    if cid is not None:
        try:
            BigWorld.cancelCallback(cid)
        except Exception:
            pass


def _reset():
    _cancel('cb')
    _cancel('dog')
    _st['tries'] = 0
    _st['fail'] = None


def _ref(obj):
    try:
        return weakref.ref(obj)
    except TypeError:
        return lambda: obj


def _succeeded(mgr, data):
    """Код возврата инициализации, как его читает сам клиент; непонятный ответ — считаем успехом (не трогаем)."""
    try:
        vc = getattr(sys.modules[type(mgr).__module__], 'VOIPCommon')
        return int(data[vc.KEY_RETURN_CODE]) == vc.CODE_SUCCESS
    except Exception:
        return True


def _initialize_hook(self, *args, **kwargs):
    if not _st['own']:  # клиент начинает инициализацию сам (вход в аккаунт, смена сервера голоса)
        _reset()
        _st['args'] = (args, kwargs)
    return _orig['initialize'](self, *args, **kwargs)


def _inited_hook(self, data):
    _cancel('dog')
    try:
        if _succeeded(self, data):
            if _st['tries']:
                _log('voice chat connected after %d retr%s' % (_st['tries'], 'y' if _st['tries'] == 1 else 'ies'))
            _reset()
        elif _st['args'] is not None and _st['tries'] < len(RETRY_DELAYS):
            delay = RETRY_DELAYS[_st['tries']]
            _st['tries'] += 1
            _st['fail'] = data
            # то же, что клиент делает при неудаче, кроме onFailedToConnect (окна)
            self._VOIPManager__initialized = False
            self._VOIPManager__fsm.reset()
            _log('voice chat init failed (%r), retry %d/%d in %.0f s'
                 % (data, _st['tries'], len(RETRY_DELAYS), delay))
            _st['cb'] = BigWorld.callback(delay, lambda ref=_ref(self): _retry(ref))
            return None
        else:
            if _st['tries']:
                _log('voice chat init failed after %d retries, giving up' % _st['tries'])
            _reset()
    except Exception as ex:
        _log('inited hook failed: %s' % ex)
    return _orig['inited'](self, data)


def _retry(ref):
    _st['cb'] = None
    mgr = ref()
    if mgr is None or _st['args'] is None:
        return
    try:
        if mgr.isInitialized() or not mgr.isNotInitialized():
            return  # клиент уже сам что-то делает с голосом — не мешаем
        args, kwargs = _st['args']
        _st['own'] = True
        try:
            mgr.initialize(*args, **kwargs)
        finally:
            _st['own'] = False
        _st['dog'] = BigWorld.callback(WATCHDOG_S, lambda: _watchdog(ref))
    except Exception as ex:
        _log('retry failed: %s' % ex)
        _give_up(mgr)


def _watchdog(ref):
    _st['dog'] = None
    mgr = ref()
    if mgr is not None and not mgr.isInitialized():
        _log('no answer from voice chat for %.0f s, giving up' % WATCHDOG_S)
        _give_up(mgr)


def _give_up(mgr):
    """Как без мода: исходная обработка неудачи (окно клиента)."""
    data = _st['fail']
    _reset()
    if data is not None:
        try:
            _orig['inited'](mgr, data)
        except Exception as ex:
            _log('give up failed: %s' % ex)


def _stop_hook(name):
    def hook(self, *args, **kwargs):
        _reset()
        _st['args'] = None
        return _orig[name](self, *args, **kwargs)
    hook.__name__ = '_%s_hook' % name
    return hook


def init():
    try:
        from VOIP.VOIPManager import VOIPManager
    except ImportError as ex:
        _log('VOIPManager unavailable: %s' % ex)
        return
    if 'inited' in _orig:
        return
    _orig['inited'] = VOIPManager.onVoipInited
    _orig['initialize'] = VOIPManager.initialize
    VOIPManager.onVoipInited = _inited_hook
    VOIPManager.initialize = _initialize_hook
    for name in ('logout', 'finalise', 'destroy'):  # у Lesta нет finalise
        if hasattr(VOIPManager, name):
            _orig[name] = getattr(VOIPManager, name)
            setattr(VOIPManager, name, _stop_hook(name))
    _log('%s ready' % VERSION)


def fini():
    _reset()
    try:
        from VOIP.VOIPManager import VOIPManager
        for name, attr in (('inited', 'onVoipInited'), ('initialize', 'initialize'),
                           ('logout', 'logout'), ('finalise', 'finalise'), ('destroy', 'destroy')):
            if name in _orig:
                setattr(VOIPManager, attr, _orig.pop(name))
    except Exception:
        pass
