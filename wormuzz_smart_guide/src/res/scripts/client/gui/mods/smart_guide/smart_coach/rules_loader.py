# -*- coding: utf-8 -*-
"""Smart Coach — загрузка правил из smart_coach_rules.json."""
from __future__ import print_function

import json
import os

from gui.mods.smart_guide import common
from gui.mods.smart_guide.smart_coach import condition_eval
from gui.mods.smart_guide.smart_coach.rule_context import (
    PHASE_BATTLE, PHASE_HANGAR, PHASE_POST,
)
from gui.mods.smart_guide.smart_coach.rule_registry import RuleDef
from gui.mods.smart_guide.smart_coach.rule_result import CATEGORIES, Problem

_VERSION_TAG = 'v0.9.3.0'
_RULES_SCHEMA_VERSION = 1

_ALLOWED_KEYS = frozenset((
    'id', 'category', 'phases', 'triggers', 'problem_id',
    'priority', 'confidence', 'cooldown', 'once_per_battle',
    'conditions', 'reasons', 'enabled',
))
_VALID_PHASES = frozenset((PHASE_BATTLE, PHASE_POST, PHASE_HANGAR))
_VALID_OPS = frozenset(('>', '>=', '<', '<=', '==', '!='))


def _path():
    try:
        cwd = os.getcwd()
        if cwd:
            return os.path.join(cwd, 'res_mods', 'configs', 'wormuzz', 'smart_coach_rules.json')
    except Exception:
        pass
    return None


def _vfs_rules():
    try:
        import ResMgr
        for vfs in (
            'configs/wormuzz/smart_coach_rules.json',
            'res/configs/wormuzz/smart_coach_rules.json',
        ):
            try:
                if ResMgr.isFile(vfs):
                    sec = ResMgr.openSection(vfs)
                    if sec is not None:
                        return json.loads(str(sec.asBinary).decode('utf-8'))
            except Exception:
                pass
    except Exception:
        pass
    return None


def _read_rules():
    path = _path()
    if path and os.path.isfile(path):
        try:
            with open(path, 'rb') as f:
                return json.loads(f.read().decode('utf-8'))
        except Exception as ex:
            common.info('[SmartCoach][rules] json read error: %s' % ex)
            return None
    return _vfs_rules()


def _as_bool(val, default):
    if isinstance(val, bool):
        return val
    if val in (0, 1):
        return bool(val)
    return default


def _validate_conditions(rid, conditions):
    if conditions is None:
        return ()
    if not isinstance(conditions, list):
        common.info('[SmartCoach][rules] %s: conditions must be array' % rid)
        return None
    out = []
    for cond in conditions:
        if not isinstance(cond, list) or len(cond) != 3:
            common.info('[SmartCoach][rules] %s: bad condition %r' % (rid, cond))
            return None
        path, op, val = cond[0], cond[1], cond[2]
        if not isinstance(path, basestring):
            common.info('[SmartCoach][rules] %s: condition path must be string' % rid)
            return None
        if op not in _VALID_OPS:
            common.info('[SmartCoach][rules] %s: unknown op %s' % (rid, op))
            return None
        out.append((path, op, val))
    return tuple(out)


def _validate_rule_obj(obj):
    if not obj or not isinstance(obj, dict):
        return None
    rid = obj.get('id')
    if not rid or not isinstance(rid, basestring):
        common.info('[SmartCoach][rules] skip rule without id')
        return None
    extra = set(obj.keys()) - _ALLOWED_KEYS
    for key in sorted(extra):
        common.info('[SmartCoach][rules] %s: field not allowed: %s' % (rid, key))
    cat = obj.get('category', 'awareness')
    if cat not in CATEGORIES:
        common.info('[SmartCoach][rules] %s: bad category %s' % (rid, cat))
        return None
    phases_raw = obj.get('phases')
    if not isinstance(phases_raw, list) or not phases_raw:
        common.info('[SmartCoach][rules] %s: phases required' % rid)
        return None
    phases = []
    for ph in phases_raw:
        if ph not in _VALID_PHASES:
            common.info('[SmartCoach][rules] %s: bad phase %s' % (rid, ph))
            return None
        phases.append(ph)
    pid = obj.get('problem_id')
    if not pid or not isinstance(pid, basestring):
        common.info('[SmartCoach][rules] %s: problem_id required' % rid)
        return None
    conditions = _validate_conditions(rid, obj.get('conditions'))
    if conditions is None:
        return None
    triggers = obj.get('triggers') or ()
    if not isinstance(triggers, list):
        common.info('[SmartCoach][rules] %s: triggers must be array' % rid)
        return None
    reasons = obj.get('reasons') or ()
    if not isinstance(reasons, list):
        common.info('[SmartCoach][rules] %s: reasons must be array' % rid)
        return None
    try:
        priority = int(obj.get('priority', 50))
        confidence = int(obj.get('confidence', 70))
        cooldown = int(obj.get('cooldown', 180))
    except Exception:
        common.info('[SmartCoach][rules] %s: bad numeric field' % rid)
        return None
    if confidence < 0 or confidence > 100:
        common.info('[SmartCoach][rules] %s: confidence out of range' % rid)
        return None
    if cooldown < 0:
        common.info('[SmartCoach][rules] %s: cooldown out of range' % rid)
        return None
    return {
        'id': rid,
        'category': cat,
        'phases': tuple(phases),
        'triggers': tuple(triggers),
        'problem_id': pid,
        'priority': priority,
        'confidence': confidence,
        'cooldown': cooldown,
        'once_per_battle': _as_bool(obj.get('once_per_battle', False), False),
        'conditions': conditions,
        'reasons': tuple(reasons),
        'enabled': _as_bool(obj.get('enabled', True), True),
    }


def _mk_fn(spec):
    problem_id = spec['problem_id']
    confidence = spec['confidence']
    reasons = list(spec.get('reasons') or ())
    score = int(spec.get('priority', 0))
    conditions = spec.get('conditions') or ()

    def fn(ctx):
        if conditions and not condition_eval.check_all(conditions, ctx):
            return None
        return Problem(problem_id, confidence, reasons, score)

    return fn


def _rule_from_obj(obj):
    spec = _validate_rule_obj(obj)
    if spec is None:
        return None
    return RuleDef(
        spec['id'],
        spec['category'],
        spec['phases'],
        _mk_fn(spec),
        triggers=spec['triggers'],
        cooldown=spec['cooldown'],
        once_per_battle=spec['once_per_battle'],
        priority=spec['priority'],
        candidate_sec=0,
        enabled=spec['enabled'],
    )


def apply_external(rules):
    raw = _read_rules()
    if raw is None:
        return 0
    if not isinstance(raw, list):
        common.info('[SmartCoach][rules] invalid root (expected array)')
        return 0
    by_id = {}
    for rd in rules:
        by_id[rd.rule_id] = rd
    n = 0
    for obj in raw:
        rd = _rule_from_obj(obj)
        if rd is None:
            continue
        if rd.rule_id in by_id:
            common.info('[SmartCoach] external rule override: %s' % rd.rule_id)
        by_id[rd.rule_id] = rd
        n += 1
    rules[:] = list(by_id.values())
    common.info('[SmartCoach] rules schema version: %d' % _RULES_SCHEMA_VERSION)
    common.info('[SmartCoach] %s rules.json loaded: %d rules' % (_VERSION_TAG, n))
    return n
