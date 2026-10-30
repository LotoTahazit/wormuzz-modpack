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
    _check_coach_memory_planner(res)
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


def _check_coach_memory_planner(res):
    """Стартовая метка с памятью тренера: база → своя клетка (3+ боя) → карта без базы → выкл."""
    import shutil
    import sys
    import tempfile
    setup_import_stubs()
    tmpdir = tempfile.mkdtemp(prefix='wormuzz_qa_mem_plan_')
    try:
        tmp = sys.modules.get('gui.mods.smart_guide.tactical_map_planner') or imp.load_source(
            'gui.mods.smart_guide.tactical_map_planner',
            os.path.join(SG_SRC, 'gui', 'mods', 'smart_guide', 'tactical_map_planner.py'))
        cm = sys.modules.get('gui.mods.smart_guide.smart_coach.coach_memory') or imp.load_source(
            'gui.mods.smart_guide.smart_coach.coach_memory',
            os.path.join(SG_SRC, 'gui', 'mods', 'smart_guide', 'smart_coach', 'coach_memory.py'))
        cm.qa_set_path(os.path.join(tmpdir, 'smart_coach_memory.json'))
        cm.qa_set_learning(True)
        cm.qa_reset_state()
        home = [0.5, 0.9]
        snap = {'arena_name': 'malinovka', 'vehicle_class': 'td', 'class': 'td',
                'vehicle_subrole': 'td_sniper', 'battle_elapsed': 5}

        def plan_for(s):
            tmp.reset_battle()
            tmp._SPAWN_POS = list(home if s.get('arena_name') == 'malinovka' else [0.1, 0.1])
            return tmp.choose_opening_position(dict(s)) or {}

        base = plan_for(snap)
        db_sq = base.get('target_square')
        if not db_sq:
            res.fail('coach memory planner: malinovka td has no DB square')
            return
        for _ in range(2):
            cm.qa_record('malinovka', 'td', u'H3', [0.25, 0.75], home, won=True, dmg=3000)
        p2 = plan_for(snap)
        if p2.get('target_square') != db_sq:
            res.fail('coach memory planner: 2 battles moved start %s -> %s' % (
                db_sq, p2.get('target_square')))
        cm.qa_record('malinovka', 'td', u'H3', [0.24, 0.76], home, won=False, alive=False, dmg=900)
        cm.qa_record('malinovka', 'td', u'H3', [0.26, 0.74], home, won=True, dmg=2600)
        p4 = plan_for(snap)
        txt = p4.get('text') or []
        if p4.get('target_square') != u'H3' or p4.get('reason') != 'player_memory':
            res.fail('coach memory planner: learned square not used (got %s)' % p4.get('target_square'))
        elif not p4.get('marker') or p4.get('target_pos') != [0.25, 0.75]:
            res.fail('coach memory planner: learned marker/pos wrong %s' % p4.get('target_pos'))
        elif len(txt) > 3 or not [l for l in txt if u'По вашему опыту: H3' in l]:
            res.fail('coach memory planner: start hint lacks experience line')
        else:
            res.note(u'coach memory: malinovka td %s -> H3 (4 боя, 3 победы)' % db_sq)
        unk = {'arena_name': 'qa_unknown_map', 'vehicle_class': 'lt', 'class': 'lt',
               'vehicle_subrole': 'light_scout', 'battle_elapsed': 5}
        if plan_for(unk).get('target_square'):
            res.fail('coach memory planner: unknown map got a square without memory')
        for _ in range(2):
            cm.qa_record('qa_unknown_map', 'lt', u'D4', [0.35, 0.35], [0.1, 0.1], won=True,
                         dmg=1800, spotted=5)
        pu = plan_for(unk)
        if pu.get('target_square') != u'D4' or not pu.get('marker'):
            res.fail('coach memory planner: unknown map ignores learned D4 (got %s)' % pu.get(
                'target_square'))
        cm.qa_set_learning(False)
        poff = plan_for(snap)
        if poff.get('target_square') != db_sq or poff.get('memory'):
            res.fail('coach memory planner: learning off still uses memory')
    except Exception as ex:
        res.fail('coach memory planner: %s' % ex)
    finally:
        try:
            cm.qa_set_learning(None)
            cm.qa_set_path(None)
            cm.qa_reset_state()
            tmp._SPAWN_POS = None
            tmp.reset_battle()
        except Exception:
            pass
        shutil.rmtree(tmpdir, ignore_errors=True)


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
        # откуда не ждут: тебя видели с востока (+x) — куст не с той стороны
        u = cm.ambush_world('02_malinovka', (0.0, 0.0), (0.0, -500.0), (-500, -500, 500, 500),
                            avoid=[(300.0, 0.0)])
        if not u or u[0] / (u[0] ** 2 + u[1] ** 2) ** 0.5 > 0.5:
            res.fail('cover_map: ambush on the side where you were seen %s' % (u,))
        elif a and a[0] / (a[0] ** 2 + a[1] ** 2) ** 0.5 > 0.5 and u == a:
            res.fail('cover_map: last-seen side ignored')
        t = cm.ambush_world('02_malinovka', (0.0, 0.0), (0.0, -500.0), (-500, -500, 500, 500),
                            threats=[(a[0], a[1])] if a else [])
        if a and t and (t[0] - a[0]) ** 2 + (t[1] - a[1]) ** 2 < 200.0 ** 2:
            res.fail('cover_map: ambush bush next to a visible enemy %s' % (t,))
        import sys as _sys
        lf = _sys.modules.get('gui.mods.smart_guide.smart_coach.live_features') or imp.load_source(
            'gui.mods.smart_guide.smart_coach.live_features',
            os.path.join(SG_SRC, 'gui', 'mods', 'smart_guide', 'smart_coach', 'live_features.py'))
        lf.reset()
        lf.note_seen(True, (300.0, 0.0), 10.0)
        lf.note_seen(False, (0.0, 0.0), 20.0)
        if lf.last_seen_xz(30.0) != (300.0, 0.0) or lf.last_seen_xz(10.0 + 181.0) is not None:
            res.fail('live_features: last seen position not kept 3 min')
        lf.reset()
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
