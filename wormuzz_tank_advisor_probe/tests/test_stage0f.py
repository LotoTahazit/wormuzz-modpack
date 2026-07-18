# -*- coding: utf-8 -*-
"""Stage 0F — crew / skills model tests."""
from __future__ import print_function
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import stage0f as s0f
from core import snapshot as sn


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _member(slot, role, skills=None, qual=100, native=True, empty=False,
            add_roles=None, in_progress=None, has_new=False, error=None):
    if empty:
        return {u'slot_index': slot, u'empty': True}
    if error:
        return {u'slot_index': slot, u'member_error': error}
    return {
        u'slot_index': slot,
        u'empty': False,
        u'primary_role_id': role,
        u'additional_role_ids': list(add_roles or []),
        u'qualification_level': qual,
        u'is_in_native': native,
        u'native_type_cd': 1 if native else 2,
        u'current_type_cd': 1,
        u'skills': list(skills or []),
        u'skills_in_progress': in_progress,
        u'has_new_skill': has_new,
        u'new_skills_count': 1 if has_new else 0,
    }


def _sk(sid, level, is_zero=False, role_type=None):
    return {
        u'skill_id': sid,
        u'level': level,
        u'is_zero': is_zero,
        u'role_type': role_type,
        u'max_level': 100,
    }


def test_full_crew():
    model = s0f.build_crew_model([
        _member(0, u'commander', [_sk(u'brotherhood', 100)], add_roles=[]),
        _member(1, u'gunner', [_sk(u'smoothTurret', 100)]),
        _member(2, u'driver', [_sk(u'virtuoso', 100)]),
    ], expected_slots=3)
    _assert(model[u'status'] == u'ok', 'ok')
    _assert(model[u'occupied_slots'] == 3 and model[u'empty_slots'] == 0, 'full')
    _assert(model[u'members'][0][u'ordinal'] == 1, 'ord')
    print('OK: full_crew')


def test_empty_slot():
    model = s0f.build_crew_model([
        _member(0, u'commander'),
        _member(1, None, empty=True),
    ], expected_slots=2)
    _assert(model[u'empty_slots'] == 1, 'empty')
    _assert(model[u'members'][1][u'empty'] is True, 'flag')
    print('OK: empty_slot')


def test_fully_empty():
    model = s0f.build_crew_model([
        _member(0, None, empty=True),
        _member(1, None, empty=True),
    ], expected_slots=2)
    _assert(model[u'occupied_slots'] == 0 and model[u'empty_slots'] == 2, 'all empty')
    print('OK: fully_empty')


def test_duplicate_roles():
    model = s0f.build_crew_model([
        _member(0, u'loader'),
        _member(1, u'loader'),
    ], expected_slots=2)
    roles = [m[u'primary_role_id'] for m in model[u'members']]
    _assert(roles == [u'loader', u'loader'], 'dup ok')
    print('OK: duplicate_roles')


def test_combined_roles():
    model = s0f.build_crew_model([
        _member(0, u'commander', add_roles=[u'radioman']),
    ], expected_slots=1)
    m = model[u'members'][0]
    _assert(m[u'primary_role_id'] == u'commander', 'prim')
    _assert(m[u'additional_role_ids'] == [u'radioman'], 'add')
    print('OK: combined_roles')


def test_learned_skill():
    model = s0f.build_crew_model([
        _member(0, u'gunner', [_sk(u'smoothTurret', 100)]),
    ], expected_slots=1)
    sk = model[u'members'][0][u'skills'][0]
    _assert(sk[u'state'] == u'learned' and sk[u'level'] == 100, 'learned')
    print('OK: learned')


def test_learning_skill():
    model = s0f.build_crew_model([
        _member(0, u'gunner', [_sk(u'smoothTurret', 45)], in_progress=[u'smoothTurret']),
    ], expected_slots=1)
    m = model[u'members'][0]
    _assert(m[u'skills'][0][u'state'] == u'learning', 'learning')
    _assert(m[u'current_skill_id'] == u'smoothTurret', 'cur')
    _assert(m[u'current_skill_progress'] == 45, 'prog')
    print('OK: learning')


def test_partial_progress():
    lv = s0f.normalize_skill_level(33.3, 100)
    _assert(abs(lv - 33.3) < 1e-9, 'keep')
    # must not round 99.9 to 100
    lv2 = s0f.normalize_skill_level(99.9, 100)
    _assert(abs(lv2 - 99.9) < 1e-9, 'no round')
    print('OK: partial_progress')


def test_no_next_skill():
    model = s0f.build_crew_model([
        _member(0, u'driver', [_sk(u'virtuoso', 100)], in_progress=[], has_new=False),
    ], expected_slots=1)
    m = model[u'members'][0]
    _assert(m[u'current_skill_id'] is None, 'no cur')
    _assert(m[u'free_skill_slot_status'] == u'no', 'no free')
    print('OK: no_next')


def test_free_slot():
    model = s0f.build_crew_model([
        _member(0, u'driver', [_sk(u'virtuoso', 100)], has_new=True),
    ], expected_slots=1)
    _assert(model[u'members'][0][u'free_skill_slot_status'] == u'yes', 'free')
    print('OK: free_slot')


def test_trained_other():
    model = s0f.build_crew_model([
        _member(0, u'commander', native=False),
    ], expected_slots=1)
    _assert(model[u'members'][0][u'vehicle_match_status'] == u'trained_for_other', 'other')
    print('OK: trained_other')


def test_qualification_zero():
    model = s0f.build_crew_model([
        _member(0, u'loader', qual=0),
    ], expected_slots=1)
    _assert(model[u'members'][0][u'qualification_level'] == 0.0, 'zero')
    print('OK: qual_zero')


def test_progress_zero():
    model = s0f.build_crew_model([
        _member(0, u'gunner', [_sk(u'x', 0)], in_progress=[u'x']),
    ], expected_slots=1)
    _assert(model[u'members'][0][u'current_skill_progress'] == 0.0, 'prog0')
    print('OK: progress_zero')


def test_unknown_skill_id():
    model = s0f.build_crew_model([
        _member(0, u'gunner', [{u'level': 50, u'max_level': 100}]),
    ], expected_slots=1)
    sk = model[u'members'][0][u'skills'][0]
    _assert(sk[u'reason'] == u'missing_skill_id', 'miss')
    print('OK: unknown_skill_id')


def test_one_member_exception():
    model = s0f.build_crew_model([
        _member(0, u'commander'),
        _member(1, None, error=u'boom'),
        _member(2, u'driver'),
    ], expected_slots=3)
    _assert(model[u'status'] == u'partial', 'partial')
    _assert(len(model[u'members']) == 3, 'keep all')
    print('OK: one_member_exception')


def test_missing_crew_api():
    model = s0f.build_crew_model(None, present=False)
    _assert(model[u'status'] == u'unavailable', 'unavail')
    print('OK: missing_api')


def test_stable_sort():
    model = s0f.build_crew_model([
        _member(0, u'gunner', [_sk(u'zebra', 100), _sk(u'alpha', 50)],
                in_progress=[u'alpha'], add_roles=[u'radioman', u'loader']),
    ], expected_slots=1)
    ids = [s[u'skill_id'] for s in model[u'members'][0][u'skills']]
    _assert(ids == [u'alpha', u'zebra'], 'skills sorted')
    _assert(model[u'members'][0][u'additional_role_ids'] == [u'loader', u'radioman'], 'roles')
    print('OK: stable_sort')


def test_dedupe():
    _assert(sn.should_emit(5, 5) is False, 'same')
    _assert(sn.should_emit(5, 6) is True, 'diff')
    print('OK: dedupe')


def test_log_no_pii():
    model = s0f.build_crew_model([
        _member(0, u'commander', [_sk(u'brotherhood', 100, role_type=u'common')]),
    ], expected_slots=1)
    blob = u'\n'.join(s0f.format_stage0f_log_lines(model))
    _assert(not s0f.log_has_pii(blob), 'pii')
    _assert(u'firstname' not in blob.lower(), 'name')
    _assert(u'invID' not in blob and u'database' not in blob.lower(), 'ids')
    _assert(u'crew_summary' in blob and u'crew_member' in blob, 'lines')
    print('OK: log_no_pii')


def test_mutators_forbidden():
    for name in (u'recruit', u'dismissTankman', u'retrain', u'resetSkills', u'setCrew'):
        _assert(s0f.is_forbidden_crew_mutator_name(name) is True, name)
    _assert(s0f.is_forbidden_crew_mutator_name(u'hasNewSkill') is False, 'ro')
    mod = os.path.join(
        ROOT, 'src', 'res', 'scripts', 'client', 'gui', 'mods',
        'mod_wormuzz_tank_advisor_probe.py',
    )
    src = open(mod, 'rb').read().lower()
    for bad in (b'.recruit(', b'dismiss(', b'retrain(', b'resetskills(', b'setcrew('):
        _assert(bad not in src, bad)
    print('OK: mutators')


def test_no_xvm_deps():
    path = s0f.__file__.replace('.pyc', '.py')
    src = open(path, 'rb').read().lower()
    _assert(b'openwg' not in src and b'gameface' not in src and b'xvm' not in src, 'deps')
    print('OK: no_xvm')


def test_fini_unsubscribe():
    mod = os.path.join(
        ROOT, 'src', 'res', 'scripts', 'client', 'gui', 'mods',
        'mod_wormuzz_tank_advisor_probe.py',
    )
    src = open(mod, 'rb').read()
    _assert(b'onChanged +=' in src, 'sub')
    _assert(b'onChanged -=' in src, 'unsub')
    _assert(b'def fini' in src or b'def _unhook' in src, 'fini')
    print('OK: fini_unsub')


def test_zero_skill_and_group():
    model = s0f.build_crew_model([
        _member(0, u'commander', [
            _sk(u'brotherhood', 100, is_zero=True, role_type=u'common'),
            _sk(u'commander_sixthSense', 100),
        ]),
    ], expected_slots=1)
    skills = {s[u'skill_id']: s for s in model[u'members'][0][u'skills']}
    _assert(skills[u'brotherhood'][u'special_status'] == u'zero', 'zero')
    _assert(skills[u'brotherhood'][u'group_status'] == u'group', 'group')
    _assert(skills[u'commander_sixthSense'][u'group_status'] == u'personal', 'pers')
    print('OK: zero_group')


def test_snapshot_log_integration():
    model = s0f.build_crew_model([
        _member(0, u'commander', [_sk(u'repair', 80)], in_progress=[u'repair']),
    ], expected_slots=1)
    raw = {
        u'has_vehicle': True, u'compactDescr': 11, u'vehicle_class': u'MT',
        u'gun_present': True, u'gun_avg_damage': 300, u'gun_damage_status': u'ok',
        u'gun_reload_time': 8.0, u'gun_source': u'descriptor',
        u'gun_clip_size': 1, u'gun_is_clip': False,
        u'crew_model': model,
    }
    r = sn.build_probe_report(raw)
    text = u'\n'.join(sn.format_log_lines(r))
    _assert(u'crew_summary' in text, 'sum')
    _assert(u'crew_skill member=1' in text, 'sk')
    _assert(not s0f.log_has_pii(text), 'pii')
    print('OK: snapshot_log')


def test_availability_matrix():
    _assert(len(s0f.AVAILABILITY_MATRIX) >= 15, 'rows')
    statuses = set([row[2] for row in s0f.AVAILABILITY_MATRIX])
    _assert(u'AVAILABLE' in statuses and u'PARTIAL' in statuses, 'st')
    print('OK: matrix')


def main():
    test_full_crew()
    test_empty_slot()
    test_fully_empty()
    test_duplicate_roles()
    test_combined_roles()
    test_learned_skill()
    test_learning_skill()
    test_partial_progress()
    test_no_next_skill()
    test_free_slot()
    test_trained_other()
    test_qualification_zero()
    test_progress_zero()
    test_unknown_skill_id()
    test_one_member_exception()
    test_missing_crew_api()
    test_stable_sort()
    test_dedupe()
    test_log_no_pii()
    test_mutators_forbidden()
    test_no_xvm_deps()
    test_fini_unsubscribe()
    test_zero_skill_and_group()
    test_snapshot_log_integration()
    test_availability_matrix()
    print('=== stage 0F tests passed ===')
    return 0


if __name__ == '__main__':
    sys.exit(main())
