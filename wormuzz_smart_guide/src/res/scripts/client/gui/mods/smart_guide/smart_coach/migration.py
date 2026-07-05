# -*- coding: utf-8 -*-
"""Smart Coach 2.0 — миграции smart_coach_player.json."""
from __future__ import print_function

from gui.mods.smart_guide import common

TARGET = 3


def _norm_battle(b):
    if not isinstance(b, dict):
        return None
    bt = int(b.get('battleTime', b.get('battle_time', 600)) or 600)
    surv = int(b.get('survival', bt) or bt)
    alive = b.get('alive', b.get('survived', True))
    if alive is None:
        alive = True
    won = b.get('won', b.get('win'))
    return {
        'ts': int(b.get('ts', 0) or 0),
        'arena': b.get('arena'),
        'map': b.get('map', u'?'),
        'tank': b.get('tank', u'?'),
        'class': b.get('class', 'mt'),
        'veh': b.get('veh'),
        'battleTime': bt,
        'survival': surv,
        'won': won,
        'damage': int(b.get('damage', 0) or 0),
        'assist': int(b.get('assist', 0) or 0),
        'blocked': int(b.get('blocked', 0) or 0),
        'received': int(b.get('received', 0) or 0),
        'shots': int(b.get('shots', 0) or 0),
        'hits': int(b.get('hits', b.get('pierced', 0)) or 0),
        'pens': int(b.get('pens', b.get('pierced', 0)) or 0),
        'spotted': int(b.get('spotted', 0) or 0),
        'distance': int(b.get('distance', 0) or 0),
        'idleSec': int(b.get('idleSec', 0) or 0),
        'alive': bool(alive),
        'deathCause': b.get('deathCause'),
    }


def migrate(data):
    if not isinstance(data, dict):
        data = {}
    old = int(data.get('version', 0) or 0)
    ver = old
    if ver < 1:
        data.setdefault('battles', [])
        data.setdefault('achievements', {})
        ver = 1
    if ver < 2:
        raw = []
        for b in data.get('battles', []):
            nb = _norm_battle(b)
            if nb:
                raw.append(nb)
        data['battles'] = raw
        ver = 2
    if ver < 3:
        data.setdefault('cache', {})
        ver = 3
    if not isinstance(data.get('battles'), list):
        data['battles'] = []
    if not isinstance(data.get('achievements'), dict):
        data['achievements'] = {}
    if not isinstance(data.get('cache'), dict):
        data['cache'] = {}
    data['version'] = TARGET
    if old < TARGET:
        common.info('coach2: migrated v%d -> v%d' % (old, TARGET))
    return data
