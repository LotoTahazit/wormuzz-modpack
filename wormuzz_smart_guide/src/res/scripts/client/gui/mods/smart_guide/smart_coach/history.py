# -*- coding: utf-8 -*-
"""Smart Coach 2.0 — история по танку / карте (этап 2)."""
from __future__ import print_function


def _chunk_stats(battles):
    if not battles:
        return None
    n = float(len(battles))
    wins = sum(1 for b in battles if b.get('won'))
    return {
        'battles': len(battles),
        'win_rate': wins * 100.0 / n,
        'avg_damage': sum(b.get('damage', 0) for b in battles) / n,
        'avg_assist': sum(b.get('assist', 0) for b in battles) / n,
    }


def by_tank(battles, tank_name):
    chunk = [b for b in battles if b.get('tank') == tank_name]
    return _chunk_stats(chunk)


def by_map(battles, map_name):
    chunk = [b for b in battles if b.get('map') == map_name]
    return _chunk_stats(chunk)


def format_tank_line(battles, tank_name):
    s = by_tank(battles, tank_name)
    if not s or s['battles'] < 3:
        return None
    return u'%s — %d боёв, ~%d урона, WR %.0f%%' % (
        tank_name, s['battles'], int(s['avg_damage']), s['win_rate'])


def format_map_line(battles, map_name):
    s = by_map(battles, map_name)
    if not s or s['battles'] < 5:
        return None
    return u'%s — %d боёв, WR %.0f%%, ~%d урона' % (
        map_name, s['battles'], s['win_rate'], int(s['avg_damage']))
