# -*- coding: utf-8 -*-
"""wormuZZ: автоматический выбор сервера при входе — только EU1, EU2, EU3.

Клиент WG при «автовыборе» сервера (predefined_hosts._PreDefinedHostList._determineRecommendHost) берёт
лучший по пингу/рекомендации CSIS из списка peripheries(), ограниченного доступными для маршрутной группы
игрока (в game.log: «Peripheries for autoconnect» -> «Chosen periphery for autoconnect: WOT EU5»). Мод на время
этого выбора оставляет в списке доступных только ALLOWED (peripheryID 201..203 = EU1..EU3). Если из них нет
ни одного доступного — всё как у клиента (вход не блокируем). Ручной выбор сервера в списке входа не трогаем.
"""
VERSION = '1.0.0'
_PREFIX = '[wormuzz.server_pick] '
ALLOWED = (201, 202, 203)   # peripheryID: WOT EU1, EU2, EU3
_ATTR = '_PreDefinedHostList__availablePeripheriesByRoutingGroup'

_orig = {}


def _log(msg):
    try:
        print(_PREFIX + msg)
    except Exception:
        pass


def _hook(base):
    def _determineRecommendHost(self):
        old = getattr(self, _ATTR, None)
        patched = False
        try:
            hosts = list(self.peripheries())
            avail = set(old) if old else set(h.peripheryID for h in hosts)
            allowed = [p for p in avail if p in ALLOWED]
            if allowed:
                setattr(self, _ATTR, allowed)
                patched = True
            else:
                _log('no EU1-EU3 available (%s), leaving the client choice' % sorted(avail))
        except Exception as ex:
            _log('filter failed: %s' % ex)
        try:
            result = base(self)
        finally:
            if patched:
                setattr(self, _ATTR, old)
        try:
            _log('autoconnect -> %s' % (getattr(result, 'shortName', result),))
        except Exception:
            pass
        return result
    return _determineRecommendHost


def init():
    try:
        import predefined_hosts
        cls = predefined_hosts._PreDefinedHostList
        if getattr(cls, '_wormuzz_server_pick', False):
            return
        _orig['det'] = cls._determineRecommendHost
        cls._determineRecommendHost = _hook(_orig['det'])
        cls._wormuzz_server_pick = True
        _log('init v%s: autoconnect limited to EU1-EU3' % VERSION)
    except Exception as ex:
        _log('init failed: %s' % ex)


def fini():
    try:
        import predefined_hosts
        cls = predefined_hosts._PreDefinedHostList
        if 'det' in _orig:
            cls._determineRecommendHost = _orig.pop('det')
            cls._wormuzz_server_pick = False
    except Exception:
        pass
