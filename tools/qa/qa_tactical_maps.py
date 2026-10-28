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
    'arty_support', 'light_scout', 'heavy_anchor', 'heavy_push',
)
_DYNAMIC_SECTIONS = frozenset((
    'fallback_by_subrole', 'reset_positions', 'rotate_targets',
    'defend_positions', 'no_shot_reposition', 'endgame_safe_positions',
    'opening_by_subrole',
))
_SQUARE_RE = re.compile(r'^[A-HJK]\d$')


def _client_cell(pos):
    """Подпись клетки как minimap_utils.getCellName: буква = строка сверху (без I), цифра = (столбец+1)%10."""
    row = min(9, max(0, int(pos[1] * 10)))
    col = min(9, max(0, int(pos[0] * 10)))
    return 'ABCDEFGHJK'[row] + str((col + 1) % 10)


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
    _check_recorder_naming(res)
    _check_cover_map(res)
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
        if sq and sq != _client_cell(pos):
            res.fail('%s/%s/%s square %s != client minimap cell %s' % (
                map_key, spawn, subrole, sq, _client_cell(pos)))
    fb = entry.get('fallback') or ''
    if fb and fb == sq:
        res.fail('%s/%s/%s fallback equals target' % (map_key, spawn, subrole))
    fbp = entry.get('fallback_pos')
    if fbp:
        for v in fbp:
            if v < 0 or v > 1:
                res.fail('%s/%s/%s fallback_pos out of range' % (map_key, spawn, subrole))
        if fb and len(fbp) == 2 and fb != _client_cell(fbp):
            res.fail('%s/%s/%s fallback %s != client minimap cell %s' % (
                map_key, spawn, subrole, fb, _client_cell(fbp)))


def _check_recorder_naming(res):
    """Рантайм-именование мода совпадает с клиентом (углы + клетка с I/J/K и столбцом 10)."""
    try:
        setup_import_stubs()
        tr = imp.load_source('gui.mods.smart_guide.tactical_recorder', os.path.join(
            SG_SRC, 'gui', 'mods', 'smart_guide', 'tactical_recorder.py'))
        for pos in ([0.05, 0.05], [0.95, 0.05], [0.05, 0.95], [0.95, 0.85], [0.36, 0.43], [0.18, 0.85]):
            if tr._square_from_norm(pos) != _client_cell(pos):
                res.fail('tactical_recorder square %s != client %s for %s' % (
                    tr._square_from_norm(pos), _client_cell(pos), pos))
    except Exception as ex:
        res.fail('tactical_recorder naming check: %s' % ex)


def _check_cover_map(res):
    """ПТ/ЛТ: точка с открытого поля Малиновки уходит в куст <= SNAP_M, точка в кусте не двигается."""
    try:
        cm = imp.load_source('gui.mods.smart_guide.cover_map', os.path.join(
            SG_SRC, 'gui', 'mods', 'smart_guide', 'cover_map.py'))
        with open(os.path.join(os.path.dirname(_MAPS_PATH), 'cover_map.json'), 'rb') as f:
            cm._DOC = json.loads(f.read().decode('utf-8'))
        if len(cm._DOC.get('maps', {})) < 60:
            res.fail('cover_map.json: too few spaces %d' % len(cm._DOC.get('maps', {})))
        if cm.SNAP_M > 70:
            res.fail('cover_map: SNAP_M %s too far (td sniper loses fireline)' % cm.SNAP_M)
        if not os.path.isfile(os.path.join(os.path.dirname(_MAPS_PATH), 'cover_map_lesta.json')):
            res.fail('cover_map_lesta.json missing (Lesta geometry differs from WG)')
        if cm.snap_world('02_malinovka', -100.0, -60.0) is not None:
            res.fail('cover_map: point with no bush within SNAP_M moved')
        w = cm.snap_world('02_malinovka', 100.0, 200.0)
        if not w or (w[0] - 100.0) ** 2 + (w[1] - 200.0) ** 2 > (cm.SNAP_M + 10) ** 2:
            res.fail('cover_map: open-field malinovka point not snapped to bush: %s' % (w,))
        elif cm.snap_world('02_malinovka', w[0], w[1]) is not None:
            res.fail('cover_map: bush point moved again (not idempotent)')
        else:
            res.note('cover_map ok: %d spaces, malinovka open field -> bush %s' % (
                len(cm._DOC['maps']), (round(w[0]), round(w[1]))))
        # сбить захват: куст в кольце 80..220 м от базы, не на прямой «я→база»
        a = cm.ambush_world('02_malinovka', (0.0, 0.0), (0.0, -500.0), (-500, -500, 500, 500))
        if not a or not 80 <= (a[0] ** 2 + a[1] ** 2) ** 0.5 <= 220 \
                or -a[1] / (a[0] ** 2 + a[1] ** 2) ** 0.5 > 0.7:
            res.fail('cover_map: cap ambush bush wrong %s' % (a,))
    except Exception as ex:
        res.fail('cover_map check: %s' % ex)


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
