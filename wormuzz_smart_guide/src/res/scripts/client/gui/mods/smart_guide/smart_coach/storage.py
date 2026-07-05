# -*- coding: utf-8 -*-
"""Smart Coach 2.0 — JSON-хранилище (сырые бои + кэш окон)."""
from __future__ import print_function

import json
import os
import time

from gui.mods.smart_guide import common
from gui.mods.smart_guide.smart_coach import analyzer, migration

_MAX = 500
_WINDOWS = ('last20', 'last50', 'last100', 'last500', 'overall')


def _path(name):
    try:
        cwd = os.getcwd()
        if cwd:
            return os.path.join(cwd, 'res_mods', 'configs', 'wormuzz', name)
    except Exception:
        pass
    return None


def player_path():
    return _path('smart_coach_player.json')


def _default():
    return {'version': migration.TARGET, 'battles': [], 'achievements': {}, 'cache': {}, 'updated': 0}


def load():
    path = player_path()
    if not path:
        return _default()
    try:
        with open(path, 'rb') as f:
            data = json.loads(f.read().decode('utf-8'))
        return migration.migrate(data)
    except Exception:
        return _default()


def save(data):
    path = player_path()
    if not path:
        return False
    try:
        folder = os.path.dirname(path)
        if not os.path.isdir(folder):
            os.makedirs(folder)
        data['updated'] = int(time.time())
        data['version'] = migration.TARGET
        with open(path, 'wb') as f:
            f.write(json.dumps(data, indent=2).encode('utf-8'))
        return True
    except Exception as ex:
        common.info('coach2 save: %s' % ex)
        return False


def _rebuild_cache(data):
    hist = data.get('battles', [])
    cache = {}
    for name in _WINDOWS:
        if name == 'overall':
            cache[name] = analyzer.compute_metrics(hist, len(hist))
        else:
            n = int(name.replace('last', ''))
            cache[name] = analyzer.compute_metrics(hist, min(n, len(hist)))
    data['cache'] = cache
    return cache


def append_battle(record):
    data = load()
    rec = migration._norm_battle(record)
    if not rec:
        return data
    hist = data['battles']
    hist.append(rec)
    if len(hist) > _MAX:
        data['battles'] = hist[-_MAX:]
    _rebuild_cache(data)
    save(data)
    return data


def battles():
    return load().get('battles', [])


def battle_count():
    return len(battles())


def window(name):
    data = load()
    cache = data.get('cache') or {}
    if name in cache and cache[name]:
        return cache[name]
    hist = data.get('battles', [])
    if name == 'overall':
        return analyzer.compute_metrics(hist, len(hist))
    if name.startswith('last'):
        n = int(name.replace('last', ''))
        return analyzer.compute_metrics(hist, min(n, len(hist)))
    return {}


def cache_all():
    return load().get('cache', {})


def get_meta(key, default=None):
    data = load()
    return data.get('meta', {}).get(key, default)


def set_meta(key, value):
    data = load()
    if 'meta' not in data:
        data['meta'] = {}
    data['meta'][key] = value
    save(data)
