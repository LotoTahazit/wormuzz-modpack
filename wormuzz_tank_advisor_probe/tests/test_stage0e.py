# -*- coding: utf-8 -*-
"""Stage 0E — post-progression selection model tests."""
from __future__ import print_function
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import stage0e as s0e
from core import snapshot as sn
from core import advisor as adv


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _pair_step(step_index, step_id, unlock='available', purchased=None, pair_type=None,
               purchased_idx=None, left=10, right=20, received=True, locked=False):
    return {
        u'step_index': step_index,
        u'step_id': step_id,
        u'is_multi': True,
        u'is_locked': locked,
        u'is_unlocked': (not locked) and (not received),
        u'is_received': received and (not locked),
        u'is_restricted': False,
        u'state_name': u'LOCKED' if locked else (u'RECEIVED' if received else u'UNLOCKED'),
        u'left_action_id': left,
        u'right_action_id': right,
        u'purchased_id': purchased,
        u'purchased_idx': purchased_idx,
        u'pair_type': pair_type,
        u'purchased_known': True,
    }


def test_fully_locked():
    model = s0e.build_post_progression_model([
        _pair_step(0, 100, locked=True, received=False),
        _pair_step(1, 101, locked=True, received=False),
    ])
    _assert(model[u'pairs_count'] == 2, 'pairs')
    for p in model[u'pairs']:
        _assert(p[u'unlock_state'] == u'locked', 'locked')
        _assert(p[u'selected_side'] == u'none', 'no side')
    print('OK: fully_locked')


def test_unlocked_no_choice():
    model = s0e.build_post_progression_model([
        _pair_step(0, 100, purchased=None, received=True),
    ])
    p = model[u'pairs'][0]
    _assert(p[u'unlock_state'] == u'available', 'avail')
    _assert(p[u'selected_side'] == u'none', 'none')
    _assert(p[u'selected_action_id'] is None, 'no id')
    print('OK: unlocked_no_choice')


def test_selected_left():
    model = s0e.build_post_progression_model([
        _pair_step(0, 100, purchased=10, pair_type=s0e.PAIR_TYPE_FIRST),
    ])
    p = model[u'pairs'][0]
    _assert(p[u'selected_side'] == u'left', 'left')
    _assert(p[u'selected_action_id'] == 10, 'id')
    _assert(p[u'left_action_id'] == 10, 'left id')
    print('OK: selected_left')


def test_selected_right():
    class FakeEnum(object):
        name = u'SECOND'
        value = 2

    model = s0e.build_post_progression_model([
        _pair_step(0, 100, purchased=20, pair_type=FakeEnum()),
    ])
    p = model[u'pairs'][0]
    _assert(p[u'selected_side'] == u'right', 'right')
    _assert(p[u'selected_action_id'] == 20, 'id')
    print('OK: selected_right')


def test_single_step():
    model = s0e.build_post_progression_model([{
        u'step_index': 0,
        u'step_id': 50,
        u'is_multi': False,
        u'is_locked': False,
        u'is_unlocked': False,
        u'is_received': True,
        u'state_name': u'RECEIVED',
        u'action_id': 999,
    }])
    _assert(model[u'pairs_count'] == 0, 'no pairs')
    s = model[u'steps'][0]
    _assert(s[u'kind'] == u'single', 'single')
    _assert(s[u'selected_action_id'] == 999, 'aid')
    _assert(s[u'selected_side'] == u'none', 'no side')
    print('OK: single_step')


def test_partial_tree():
    model = s0e.build_post_progression_model([
        _pair_step(0, 100, purchased=10, pair_type=1),
        _pair_step(1, 101, locked=True, received=False),
        _pair_step(2, 102, purchased=None, received=True),
    ])
    _assert(model[u'pairs_count'] == 3, '3')
    _assert(model[u'pairs'][0][u'selected_side'] == u'left', 'l')
    _assert(model[u'pairs'][1][u'unlock_state'] == u'locked', 'lk')
    _assert(model[u'pairs'][2][u'selected_side'] == u'none', 'n')
    print('OK: partial_tree')


def test_unknown_action_id():
    model = s0e.build_post_progression_model([
        _pair_step(0, 100, purchased=77, pair_type=None, purchased_idx=None, left=10, right=20),
    ])
    p = model[u'pairs'][0]
    _assert(p[u'selected_side'] == u'unknown', 'unk side')
    _assert(p[u'selected_action_id'] == 77, 'keep id')
    _assert(model[u'status'] == u'partial', 'partial')
    print('OK: unknown_action')


def test_missing_post_progression():
    model = s0e.build_post_progression_model(None, present=False)
    _assert(model[u'status'] == u'unavailable', 'unavail')
    print('OK: missing_pp')


def test_one_step_exception():
    model = s0e.build_post_progression_model([
        _pair_step(0, 100, purchased=10, pair_type=1),
        {u'step_index': 1, u'step_error': u'boom'},
        _pair_step(2, 102, purchased=20, pair_type=2),
    ])
    _assert(model[u'status'] == u'partial', 'partial')
    _assert(model[u'pairs_count'] == 2, 'pairs ok')
    _assert(len(model[u'steps']) == 3, 'steps')
    print('OK: one_step_exception')


def test_stable_order():
    model = s0e.build_post_progression_model([
        _pair_step(0, 100, purchased=10, pair_type=1),
        _pair_step(1, 101, purchased=20, pair_type=2),
        _pair_step(2, 102, purchased=None),
    ])
    ids = [p[u'pair_id'] for p in model[u'pairs']]
    _assert(ids == [100, 101, 102], 'order')
    idxs = [p[u'pair_index'] for p in model[u'pairs']]
    _assert(idxs == [1, 2, 3], 'pair index')
    print('OK: stable_order')


def test_dedupe_snapshot():
    _assert(sn.should_emit(1, 1) is False, 'same')
    _assert(sn.should_emit(1, 2) is True, 'chg')
    print('OK: dedupe')


def test_no_mutators_in_mod():
    mod = os.path.join(
        ROOT, 'src', 'res', 'scripts', 'client', 'gui', 'mods',
        'mod_wormuzz_tank_advisor_probe.py',
    )
    src = open(mod, 'rb').read().lower()
    for bad in (
        b'purchasepostprogressionpair',
        b'discardpostprogressionpairs',
        b'.setpair(',
        b'.removepair(',
        b'buy_pair',
    ):
        _assert(bad not in src, bad)
    _assert(s0e.is_forbidden_pp_mutator_name(u'PurchasePostProgressionPair') is True, 'forbid')
    _assert(s0e.is_forbidden_pp_mutator_name(u'getPurchasedID') is False, 'ro ok')
    print('OK: no_mutators')


def test_zero_not_unknown():
    model = s0e.build_post_progression_model([
        _pair_step(0, 0, purchased=0, pair_type=1, left=0, right=1),
    ])
    p = model[u'pairs'][0]
    _assert(p[u'pair_id'] == 0, 'pid0')
    _assert(p[u'selected_action_id'] == 0, 'aid0')
    _assert(p[u'selected_side'] == u'left', 'left')
    print('OK: zero_ok')


def test_old_api_partial():
    model = s0e.build_post_progression_model([{
        u'step_index': 0,
        u'step_id': 1,
        # is_multi missing → unknown kind
    }])
    _assert(model[u'status'] == u'partial', 'partial')
    _assert(model[u'steps'][0][u'kind'] == u'unknown', 'unk kind')
    print('OK: old_api_partial')


def test_log_lines():
    model = s0e.build_post_progression_model([
        _pair_step(0, 100, purchased=10, pair_type=1),
    ])
    lines = s0e.format_stage0e_log_lines(model)
    blob = u'\n'.join(lines)
    _assert(u'post_progression_summary status=' in blob, 'sum')
    _assert(u'post_progression_pair index=' in blob, 'pair')
    _assert(u'selected_side=left' in blob, 'side')
    print('OK: log_lines')


def test_legacy_and_advisor_no_advice():
    model = s0e.build_post_progression_model([
        _pair_step(0, 100, purchased=10, pair_type=1),
        _pair_step(1, 101, purchased=20, pair_type=2),
    ])
    legacy = s0e.legacy_selected_pairs(model)
    _assert(legacy[0][u'state'] == u'left' and legacy[1][u'state'] == u'right', 'legacy')
    raw = {
        u'has_vehicle': True, u'compactDescr': 1, u'vehicle_class': u'MT',
        u'gun_present': True, u'gun_avg_damage': 300, u'gun_damage_status': u'ok',
        u'gun_reload_time': 8.0, u'gun_source': u'descriptor',
        u'gun_clip_size': 1, u'gun_is_clip': False,
        u'post_progression_present': True,
        u'pp_step_count': model[u'steps_count'],
        u'pp_pair_step_count': model[u'pairs_count'],
        u'pp_selected_pairs': legacy,
        u'post_progression_model': model,
    }
    r = sn.build_probe_report(raw)
    text = u'\n'.join(sn.format_log_lines(r))
    _assert(u'post_progression_summary' in text, '0e log')
    _assert(u'selected=[1:left;2:right]' in text, 'legacy log')
    a = adv.analyze(r)
    blob = u'%s' % a
    for bad in (u'поставь', u'выбери', u'левый', u'правый вариант'):
        _assert(bad not in blob.lower(), bad)
    print('OK: legacy_advisor')


def test_locked_not_selected():
    model = s0e.build_post_progression_model([
        _pair_step(0, 100, locked=True, purchased=10, pair_type=1, received=False),
    ])
    p = model[u'pairs'][0]
    _assert(p[u'unlock_state'] == u'locked', 'locked')
    _assert(p[u'selected_side'] == u'none', 'not selected')
    _assert(p[u'selected_action_id'] is None, 'no id')
    print('OK: locked_not_selected')


def main():
    test_fully_locked()
    test_unlocked_no_choice()
    test_selected_left()
    test_selected_right()
    test_single_step()
    test_partial_tree()
    test_unknown_action_id()
    test_missing_post_progression()
    test_one_step_exception()
    test_stable_order()
    test_dedupe_snapshot()
    test_no_mutators_in_mod()
    test_zero_not_unknown()
    test_old_api_partial()
    test_log_lines()
    test_legacy_and_advisor_no_advice()
    test_locked_not_selected()
    print('=== stage 0E tests passed ===')
    return 0


if __name__ == '__main__':
    sys.exit(main())
