# -*- coding: utf-8 -*-
"""Stage 0F.1 — skill group/personal classification regression tests."""
from __future__ import print_function
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import stage0f as s0f


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _member(slot, role, skills, in_progress=None):
    return {
        u'slot_index': slot,
        u'empty': False,
        u'primary_role_id': role,
        u'additional_role_ids': [],
        u'qualification_level': 100,
        u'is_in_native': True,
        u'native_type_cd': 1,
        u'current_type_cd': 1,
        u'skills': list(skills),
        u'skills_in_progress': in_progress,
        u'has_new_skill': False,
        u'new_skills_count': 0,
    }


def _sk(sid, level=100, is_zero=False, role_type=None, state_hint=None):
    return {
        u'skill_id': sid,
        u'level': level,
        u'is_zero': is_zero,
        u'role_type': role_type,
        u'max_level': 100,
    }


def _group_of(sid, **kw):
    g, src, reason = s0f.classify_skill_group(sid, **kw)
    return g, src, reason


def test_firefighting_personal_per_client():
    # WG 2.3.1: fireFighting in RADIOMAN_SKILLS, not COMMON_SKILLS
    g, src, reason = _group_of(u'fireFighting')
    _assert(g == s0f.GROUP_PERSONAL, 'ff group')
    _assert(src in (s0f.GROUP_SOURCE_CONFIRMED_FALLBACK, s0f.GROUP_SOURCE_CLIENT_CATALOG), 'ff src')
    g2, _, _ = _group_of(u'fireFighting', role_type=u'radioman')
    _assert(g2 == s0f.GROUP_PERSONAL, 'ff roleType')
    print('OK: firefighting_personal')


def test_common_trio_group():
    for sid in (u'brotherhood', u'repair', u'camouflage'):
        g, src, _ = _group_of(sid)
        _assert(g == s0f.GROUP_GROUP, sid)
        _assert(src in (
            s0f.GROUP_SOURCE_CONFIRMED_FALLBACK,
            s0f.GROUP_SOURCE_CLIENT_CATALOG,
            s0f.GROUP_SOURCE_DESCRIPTOR,
        ), 'src %s' % sid)
    g, src, _ = _group_of(u'repair', role_type=u'common')
    _assert(g == s0f.GROUP_GROUP and src == s0f.GROUP_SOURCE_DESCRIPTOR, 'rt')
    print('OK: common_trio')


def test_role_skills_personal():
    samples = (
        u'commander_sixthSense',
        u'gunner_sniper',
        u'driver_virtuoso',
        u'loader_pedant',
        u'radioman_finder',
    )
    for sid in samples:
        g, _, _ = _group_of(sid)
        _assert(g == s0f.GROUP_PERSONAL, sid)
    print('OK: role_skills_personal')


def test_unknown_not_personal():
    g, src, reason = _group_of(u'totallyUnknownSkill_xyz')
    _assert(g == s0f.GROUP_UNKNOWN, 'unk')
    _assert(src == s0f.GROUP_SOURCE_UNKNOWN, 'src')
    _assert(g != s0f.GROUP_PERSONAL, 'no personal fallback')
    _assert(u'personal_by_default' not in reason, 'no default')
    print('OK: unknown_not_personal')


def test_client_catalog_override():
    g, src, _ = _group_of(
        u'customCommon',
        client_common_skills=(u'customCommon',),
    )
    _assert(g == s0f.GROUP_GROUP and src == s0f.GROUP_SOURCE_CLIENT_CATALOG, 'cc')
    g2, src2, _ = _group_of(
        u'customRole',
        client_role_skills=(u'customRole',),
    )
    _assert(g2 == s0f.GROUP_PERSONAL and src2 == s0f.GROUP_SOURCE_CLIENT_CATALOG, 'cr')
    print('OK: client_catalog')


def test_zero_and_learning_do_not_change_group():
    model = s0f.build_crew_model([
        _member(0, u'radioman', [
            _sk(u'fireFighting', 100, is_zero=True),
            _sk(u'repair', 40),
        ], in_progress=[u'repair']),
    ], expected_slots=1)
    skills = {s[u'skill_id']: s for s in model[u'members'][0][u'skills']}
    _assert(skills[u'fireFighting'][u'special_status'] == u'zero', 'zero')
    _assert(skills[u'fireFighting'][u'group_status'] == u'personal', 'ff')
    _assert(skills[u'repair'][u'state'] == u'learning', 'learn')
    _assert(skills[u'repair'][u'group_status'] == u'group', 'rep')
    _assert(skills[u'repair'][u'reason'] == u'skillsInProgress', 'study reason')
    _assert(skills[u'repair'][u'group_reason'], 'group_reason kept')
    print('OK: zero_learning_group_stable')


def test_same_id_same_group_across_members():
    model = s0f.build_crew_model([
        _member(0, u'commander', [_sk(u'repair', 100)]),
        _member(1, u'gunner', [_sk(u'repair', 50)]),
        _member(2, u'radioman', [_sk(u'fireFighting', 100)]),
        _member(3, u'loader', [_sk(u'fireFighting', 80)]),
    ], expected_slots=4)
    g_rep = [m[u'skills'][0][u'group_status'] for m in model[u'members'][:2]]
    g_ff = [m[u'skills'][0][u'group_status'] for m in model[u'members'][2:]]
    _assert(g_rep == [u'group', u'group'], 'rep')
    _assert(g_ff == [u'personal', u'personal'], 'ff')
    print('OK: same_id_same_group')


def test_log_group_source_no_pii():
    model = s0f.build_crew_model([
        _member(0, u'commander', [
            _sk(u'brotherhood', 100, role_type=u'common'),
            _sk(u'commander_sixthSense', 100),
        ]),
    ], expected_slots=1)
    text = u'\n'.join(s0f.format_stage0f_log_lines(model))
    _assert(u'group_source=' in text, 'gs')
    _assert(u'group_reason=' in text, 'gr')
    _assert(u'group=group' in text, 'g')
    _assert(u'group=personal' in text, 'p')
    _assert(not s0f.log_has_pii(text), 'pii')
    _assert(u'firstname' not in text.lower(), 'name')
    _assert(u'invID' not in text and u'accountDBID' not in text, 'ids')
    print('OK: log_group_source_pii')


def test_no_personal_by_default_in_source():
    path = s0f.__file__.replace('.pyc', '.py')
    src = open(path, 'rb').read()
    _assert(b'personal_by_default' not in src, 'no fallback token')
    print('OK: no_personal_by_default')


def test_mutator_scan_clean():
    path = s0f.__file__.replace('.pyc', '.py')
    src = open(path, 'rb').read().lower()
    for bad in (b'recruit(', b'dismiss(', b'retrain(', b'resetskills(', b'setcrew('):
        _assert(bad not in src, bad)
    print('OK: mutator_scan')


def test_case_insensitive_common_ids():
    for sid in (u'Repair', u'CAMOUFLAGE', u'Brotherhood'):
        g, _, _ = _group_of(sid)
        _assert(g == s0f.GROUP_GROUP, sid)
    g, _, _ = _group_of(u'FireFighting')
    _assert(g == s0f.GROUP_PERSONAL, 'FireFighting')
    print('OK: case_insensitive')


def main():
    test_firefighting_personal_per_client()
    test_common_trio_group()
    test_role_skills_personal()
    test_unknown_not_personal()
    test_client_catalog_override()
    test_zero_and_learning_do_not_change_group()
    test_same_id_same_group_across_members()
    test_log_group_source_no_pii()
    test_no_personal_by_default_in_source()
    test_mutator_scan_clean()
    test_case_insensitive_common_ids()
    print('ALL Stage 0F.1 TESTS PASSED')


if __name__ == '__main__':
    main()
