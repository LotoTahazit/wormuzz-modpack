# -*- coding: utf-8 -*-
"""Smart Coach — регистрация возможностей платформы."""
from __future__ import print_function

from gui.mods.smart_guide import common

_CAPS = {}


def register(cap_id, title=u'', description=u'', cfg_key=None, always_on=False):
    _CAPS[cap_id] = {
        'id': cap_id,
        'title': title,
        'description': description,
        'cfg_key': cfg_key,
        'always_on': always_on,
    }


def all_caps():
    return list(_CAPS.itervalues())


def is_available(cap_id):
    return cap_id in _CAPS


def is_enabled(cap_id):
    c = _CAPS.get(cap_id)
    if not c:
        return False
    if c.get('always_on'):
        return True
    key = c.get('cfg_key')
    if key:
        return bool(common.cfg(key))
    return True


def enabled_list():
    return [c for c in all_caps() if is_enabled(c['id'])]


def _register_defaults():
    if _CAPS:
        return
    register('battleHints', u'Подсказки в бою', cfg_key='hints')
    register('postBattleAnalysis', u'Разбор после боя', cfg_key='coach')
    register('dna', u'ДНК игрока', cfg_key='coach')
    register('personalAdvice', u'Совет по танку', cfg_key='personal')
    register('tankHistory', u'История по танку/карте', cfg_key='coach')
    register('achievements', u'Обучающие достижения', cfg_key='coach')
    register('ruleEngine', u'Единый Rule Engine', cfg_key='coach')
    register('contextCoach', u'Контекстные советы', cfg_key='coach')


def init():
    _register_defaults()
