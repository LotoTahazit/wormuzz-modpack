# -*- coding: utf-8 -*-
"""Smart Coach — безопасная проверка conditions из rules.json (без eval)."""
from __future__ import print_function

from gui.mods.smart_guide import common

_OPS = {
    '>': lambda a, b: a > b,
    '>=': lambda a, b: a >= b,
    '<': lambda a, b: a < b,
    '<=': lambda a, b: a <= b,
    '==': lambda a, b: a == b,
    '!=': lambda a, b: a != b,
}

_ALIASES = {
    ('live', 'hp_percent'): 'hp_pct',
    ('live', 'allies_nearby'): 'allies_near',
}


def _root_obj(ctx, root):
    if root == 'live':
        return ctx.live
    if root == 'features':
        return ctx.features
    if root == 'metrics':
        return ctx.metrics
    if root == 'dna':
        return ctx.dna
    if root == 'progress':
        return ctx.progress
    if root == 'last_battle':
        return ctx.last_battle
    return None


def resolve(ctx, path):
    if not path or not isinstance(path, basestring):
        return None
    parts = path.split('.')
    if len(parts) < 2:
        return None
    obj = _root_obj(ctx, parts[0])
    if obj is None:
        return None
    for key in parts[1:]:
        alias = _ALIASES.get((parts[0], key))
        if alias:
            key = alias
        if not isinstance(obj, dict):
            return None
        if key not in obj:
            return None
        obj = obj.get(key)
    return obj


def check_one(cond, ctx):
    try:
        if not cond or len(cond) != 3:
            return False
        path, op, val = cond[0], cond[1], cond[2]
        if op not in _OPS:
            common.info('[SmartCoach][rules] unknown op: %s' % op)
            return False
        actual = resolve(ctx, path)
        if actual is None:
            return False
        return _OPS[op](actual, val)
    except Exception as ex:
        common.info('[SmartCoach][rules] condition error: %s' % ex)
        return False


def check_all(conditions, ctx):
    if not conditions:
        return True
    for cond in conditions:
        if not check_one(cond, ctx):
            return False
    return True
