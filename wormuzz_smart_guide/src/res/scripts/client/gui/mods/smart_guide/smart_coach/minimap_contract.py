# -*- coding: utf-8 -*-
"""Smart Coach — minimap action contract for square-bearing advice."""
from __future__ import print_function

import re

from gui.mods.smart_guide import common

_SQUARE_RE = re.compile(r'[A-K]\d{1,2}', re.I)


def _minimap_tactics():
    try:
        from gui.mods.smart_guide import minimap_tactics as mmt
        return mmt
    except Exception:
        pass
    import imp
    import os
    import sys
    full = 'gui.mods.smart_guide.minimap_tactics'
    if full in sys.modules:
        return sys.modules[full]
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(root, 'minimap_tactics.py')
    mmt = imp.load_source(full, path)
    sys.modules[full] = mmt
    pkg = sys.modules.get('gui.mods.smart_guide')
    if pkg is not None:
        setattr(pkg, 'minimap_tactics', mmt)
    return mmt


def first_square(text):
    m = _SQUARE_RE.search(text or u'')
    return m.group(0).upper() if m else None


def _norm_sq(sq):
    return (sq or u'').strip().upper() or None


def _plan_ready(plan):
    if not plan:
        return False
    pos = plan.get('target_pos') or []
    if plan.get('waypoint_only') and len(pos) >= 2:
        return True
    return bool(plan.get('target_square') and len(pos) >= 2)


def validate_square_advice(msg, plan):
    """Pre-show gate: text square must match plan and pos must exist."""
    if plan and plan.get('waypoint_only') and _plan_ready(plan):
        if first_square(msg):
            return {
                'minimap_action_required': True,
                'minimap_square': first_square(msg),
                'minimap_action_result': 'unavailable',
                'blocked': True,
                'reason': 'waypoint_no_text_square',
            }
        p = dict(plan)
        p['marker'] = True
        return {
            'minimap_action_required': True,
            'minimap_square': None,
            'minimap_action_result': None,
            'blocked': False,
            'reason': 'waypoint_ok',
            'plan': p,
        }
    sq_text = first_square(msg)
    if not sq_text:
        return {
            'minimap_action_required': False,
            'minimap_square': None,
            'minimap_action_result': None,
            'blocked': False,
            'reason': 'no_square',
        }
    sq_plan = _norm_sq((plan or {}).get('target_square'))
    sq_fb = _norm_sq((plan or {}).get('fallback_square'))
    if sq_plan and sq_text not in (sq_plan, sq_fb):
        return {
            'minimap_action_required': True,
            'minimap_square': sq_text,
            'minimap_action_result': 'unavailable',
            'blocked': True,
            'reason': 'square_mismatch',
        }
    if not _plan_ready(plan):
        return {
            'minimap_action_required': True,
            'minimap_square': sq_text,
            'minimap_action_result': 'unavailable',
            'blocked': True,
            'reason': 'no_plan_pos',
        }
    p = dict(plan)
    if not p.get('marker'):
        p['marker'] = True
    return {
        'minimap_action_required': True,
        'minimap_square': sq_plan or sq_text,
        'minimap_action_result': None,
        'blocked': False,
        'reason': 'ok',
        'plan': p,
    }


def log_minimap_action(state, blocked=False):
    mode = state.get('minimap_mode') or 'private'
    visible = 'local_only' if state.get('local_only', True) else '-'
    vis = state.get('visible')
    if vis is True:
        visible = 'local_only'
    common.log_info(
        '[SmartCoach][minimap_action] required=%s square=%s mode=%s result=%s visible=%s%s' % (
            'true' if state.get('minimap_action_required') else 'false',
            state.get('minimap_square') or '-',
            mode,
            state.get('minimap_action_result') or '-',
            visible,
            ' blocked=true' if blocked else ''))


def apply_minimap_action(msg, plan, dry_run=False, preview=True):
    """Validate + execute minimap action. Returns (state, msg_or_none)."""
    state = validate_square_advice(msg, plan)
    if state.get('blocked'):
        log_minimap_action(state, blocked=True)
        return state, None
    if not state.get('minimap_action_required'):
        return state, msg
    act_plan = state.get('plan') or plan
    try:
        mmt = _minimap_tactics()
        act = mmt.execute_minimap_action(act_plan, dry_run=dry_run, preview=preview)
    except Exception:
        act = {'minimap_action_result': 'unavailable'}
    state['minimap_action_result'] = act.get('minimap_action_result', 'unavailable')
    state['minimap_mode'] = act.get('minimap_mode', 'private')
    state['local_only'] = act.get('local_only', True)
    state['team_ping'] = act.get('team_ping', False)
    state['visible'] = act.get('visible', False)
    state['visual_created'] = act.get('visual_created', False)
    if state['minimap_action_result'] == 'unavailable':
        state['blocked'] = True
        log_minimap_action(state, blocked=True)
        return state, None
    log_minimap_action(state, blocked=False)
    return state, msg


def attach_contract_fields(target, state):
    if not target or not state:
        return
    for key in ('minimap_action_required', 'minimap_square', 'minimap_action_result'):
        if key in state:
            setattr(target, key, state[key])


def sanity_run_contract_tests():
    """(missed, label) — missed=True если проверка не прошла."""
    tests = []
    plan_ok = {
        'target_square': 'E5', 'target_pos': [0.5, 0.5], 'marker': True,
    }
    msg_ok = u'ПТ-снайпер: займи E5.'
    st, out = apply_minimap_action(msg_ok, plan_ok, dry_run=True, preview=False)
    tests.append((not (not st.get('blocked') and out), 'square_ok_dry'))
    tests.append((not st.get('minimap_action_required'), 'required_true'))
    tests.append((
        st.get('minimap_action_result') != 'private_marker', 'dry_result'))
    tests.append((st.get('team_ping') is True, 'team_ping_off'))

    plan_bad = {'target_square': 'D6', 'target_pos': [0.5, 0.5], 'marker': True}
    st2 = validate_square_advice(msg_ok, plan_bad)
    tests.append((not (st2.get('blocked') and st2.get('reason') == 'square_mismatch'),
                  'mismatch_blocked'))

    st3 = validate_square_advice(msg_ok, {'target_square': 'E5'})
    tests.append((not (st3.get('blocked') and st3.get('minimap_action_result') == 'unavailable'),
                  'no_pos_blocked'))

    st4, out4 = apply_minimap_action(u'Держи угол.', plan_ok, dry_run=True, preview=False)
    tests.append((not (not st4.get('minimap_action_required') and out4), 'no_square_ok'))

    plan_wp = {
        'target_pos': [0.5, 0.3], 'waypoint_only': True, 'marker': True,
    }
    st5 = validate_square_advice(u'Сместись ближе к линии тяжёлых.', plan_wp)
    tests.append((not (st5.get('minimap_action_required') and not st5.get('blocked')), 'waypoint_ok'))
    st6 = validate_square_advice(u'Займи E5.', plan_wp)
    tests.append((not (st6.get('blocked') and st6.get('reason') == 'waypoint_no_text_square'),
                  'waypoint_blocks_text_square'))
    return tests
