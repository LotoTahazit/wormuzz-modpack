# -*- coding: utf-8 -*-
"""Загрузка списка special по compactDescr; логика категорий — только здесь."""
from __future__ import print_function

import json
import os
import traceback

_special_ids = frozenset()
_json_path = None
_loaded_once = False
_load_error = None
# Новые списки из JSON добавляйте сюда и в цикл ниже — carousel.xc не трогать.
_CATEGORY_KEYS = ('special',)


def _path_json():
    global _json_path
    if _json_path is None:
        base = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'EXPROMT_MAX'))
        _json_path = os.path.join(base, 'special_tanks.json')
    return _json_path


def reload_special_ids():
    """Перечитать JSON с диска. При ошибке — пустой набор, детали в _load_error."""
    global _special_ids, _loaded_once, _load_error
    path = _path_json()
    _load_error = None
    _loaded_once = True
    try:
        with open(path, 'rb') as f:
            raw = f.read().decode('utf-8-sig')
        data = json.loads(raw)
    except Exception as ex:
        _special_ids = frozenset()
        _load_error = ex
        traceback.print_exc()
        return
    ids = []
    try:
        for key in _CATEGORY_KEYS:
            chunk = data.get(key)
            if not chunk:
                continue
            for x in chunk:
                ids.append(int(x))
    except (TypeError, ValueError):
        _special_ids = frozenset()
        _load_error = ValueError('lists in JSON must contain integers (compactDescr)')
        traceback.print_exc()
        return
    _special_ids = frozenset(ids)


def ensure_loaded():
    if not _loaded_once:
        reload_special_ids()


def last_load_error():
    return _load_error


def is_special(vehicle):
    """True, если compactDescr танка в списке special из JSON."""
    if vehicle is None:
        return False
    ensure_loaded()
    cd = getattr(vehicle, 'compactDescr', None)
    if cd is None:
        cd = getattr(vehicle, 'intCD', None)
    if cd is None:
        return False
    try:
        cd = int(cd)
    except (TypeError, ValueError):
        return False
    return cd in _special_ids
