# -*- coding: utf-8 -*-
"""QA Department — tactical maps validation (Python 2.7)."""
from __future__ import print_function

import imp
import json
import os
import re

from qa_utils import QAResult, SG_ROOT, SG_SRC, setup_import_stubs

_MAPS_PATH = os.path.join(SG_ROOT, 'src', 'res', 'configs', 'wormuzz', 'tactical_maps.json')
_REQUIRED_MAPS = ('prokhorovka', 'malinovka', 'lakeville', 'mines', 'murovanka')
_SUBROLES = (
    'td_sniper', 'td_assault', 'td_support', 'td_ambush', 'td_brawler',
    'spg', 'lt', 'mt', 'ht', 'generic',
)
_DYNAMIC_SECTIONS = frozenset((
    'fallback_by_subrole', 'reset_positions', 'rotate_targets',
    'defend_positions', 'no_shot_reposition', 'endgame_safe_positions',
    'opening_by_subrole',
))
_SQUARE_RE = re.compile(r'^[A-K](?:[1-9]|10)$')


def run_tactical_qa():
    res = QAResult('tactical')
    if not os.path.isfile(_MAPS_PATH):
        res.fail('tactical_maps.json missing')
        return res
    try:
        with open(_MAPS_PATH, 'rb') as f:
            db = json.loads(f.read().decode('utf-8'))
    except Exception as ex:
        res.fail('tactical_maps.json invalid: %s' % ex)
        return res
    for m in _REQUIRED_MAPS:
        if m not in db:
            res.fail('missing map: %s' % m)
        else:
            res.note('map ok: %s' % m)
    checked = 0
    for map_key, spawns in db.items():
        if not isinstance(spawns, dict):
            continue
        for spawn, roles in spawns.items():
            if spawn not in ('north', 'south'):
                continue
            if not isinstance(roles, dict):
                continue
            for subrole, phases in roles.items():
                if subrole in _DYNAMIC_SECTIONS:
                    _check_dynamic_section(res, map_key, spawn, subrole, phases)
                    continue
                if subrole not in _SUBROLES and subrole not in ('medium_support', 'medium_flex'):
                    res.warn('unknown subrole %s on %s/%s' % (subrole, map_key, spawn))
                opening = (phases or {}).get('opening') or []
                for entry in opening:
                    checked += 1
                    _check_entry(res, map_key, spawn, subrole, entry)
    res.note('checked %d opening entries' % checked)
    _run_runtime_tests(res)
    return res


def _check_entry(res, map_key, spawn, subrole, entry):
    sq = entry.get('square') or ''
    if not sq or not _SQUARE_RE.match(sq):
        res.fail('%s/%s/%s bad target square: %s' % (map_key, spawn, subrole, sq))
    pos = entry.get('pos')
    if not pos or len(pos) != 2:
        res.fail('%s/%s/%s missing pos' % (map_key, spawn, subrole))
    else:
        for v in pos:
            if v < 0 or v > 1:
                res.fail('%s/%s/%s pos out of range' % (map_key, spawn, subrole))
    fb = entry.get('fallback') or ''
    if fb and fb == sq:
        res.fail('%s/%s/%s fallback equals target' % (map_key, spawn, subrole))
    fbp = entry.get('fallback_pos')
    if fbp:
        for v in fbp:
            if v < 0 or v > 1:
                res.fail('%s/%s/%s fallback_pos out of range' % (map_key, spawn, subrole))


def _check_dynamic_section(res, map_key, spawn, section, data):
    if not isinstance(data, dict):
        res.fail('%s/%s dynamic section %s not object' % (map_key, spawn, section))
        return
    for key, entries in data.items():
        if key in ('shared', 'any'):
            elist = entries if isinstance(entries, list) else []
        else:
            if key not in _SUBROLES and key not in ('medium_support', 'medium_flex'):
                res.warn('unknown dynamic key %s in %s/%s/%s' % (
                    key, map_key, spawn, section))
            elist = entries if isinstance(entries, list) else []
        for entry in elist:
            _check_entry(res, map_key, spawn, '%s:%s' % (section, key), entry)


def _run_runtime_tests(res):
    setup_import_stubs()
    tmp_path = os.path.join(SG_SRC, 'gui', 'mods', 'smart_guide', 'tactical_map_planner.py')
    try:
        tmp = imp.load_source('gui.mods.smart_guide.tactical_map_planner', tmp_path)
        for missed, label in tmp.sanity_run_tactical_tests():
            if missed:
                res.fail('runtime tactical: %s' % label)
    except Exception as ex:
        res.fail('tactical_map_planner import: %s' % ex)
