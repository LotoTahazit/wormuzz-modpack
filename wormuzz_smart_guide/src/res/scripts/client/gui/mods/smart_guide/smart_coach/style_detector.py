# -*- coding: utf-8 -*-
"""Smart Coach 2.0 — совместимость: стили → ДНК."""
from __future__ import print_function

from gui.mods.smart_guide.smart_coach import api, dna_profile

_MAP = {
    'aggression': 'aggressive',
    'accuracy': 'sniper',
    'caution': 'cautious',
    'teamplay': 'tactician',
    'mobility': 'rusher',
    'stability': 'universal',
}


def detect(battles=None, window=200):
    name = 'last100' if window >= 100 else 'last50'
    m = api.get_metrics(name)
    if m.get('battles', 0) < 20:
        m = api.get_metrics('overall')
    dna = dna_profile.compute(m)
    if not dna:
        return {}
    out = {}
    for dk, sk in _MAP.iteritems():
        if dk in dna:
            out[sk] = dna[dk]
    return out


def top_styles(weights, n=3):
    if not weights:
        return []
    return sorted(weights.iteritems(), key=lambda x: -x[1])[:n]


def format_bar(style, pct):
    return u'%s %d%%' % (style, pct)


def tank_mismatch(weights, tank_class):
    full = api.get_dna('last50')
    return dna_profile.tank_mismatch(full, tank_class)
