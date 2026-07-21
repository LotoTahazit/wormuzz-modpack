# -*- coding: utf-8 -*-
"""CREW-SKILL-CATALOG-AUDIT-1 — WG 2.3.1 skill catalog validation."""
from __future__ import print_function

import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import advisor_actionable as aa
from core import stage0f as s0f


def _skill(sid, learned=True, level=None, special=None):
    lv = level if level is not None else (100 if learned else 55)
    st = u'learned' if learned and lv >= 100 else u'learning'
    row = {u'skill_id': sid, u'state': st, u'level': lv}
    if special:
        row[u'special_status'] = special
    return row


def _member(role_id, role_ru, skills=None, current_id=None, current_prog=None,
            extra_roles=None):
    row = {
        u'primary_role_id': role_id,
        u'primary_role_ru': role_ru,
        u'vehicle_match_status': u'native',
        u'qualification_level': 100,
        u'empty': False,
        u'skills': list(skills or []),
    }
    if extra_roles:
        row[u'additional_role_ids'] = list(extra_roles)
    if current_id is not None:
        row[u'current_skill_id'] = current_id
        row[u'current_skill_progress'] = current_prog
    return row


def _crew(*members, **kw):
    base = {u'status': u'ok', u'members': list(members)}
    base.update(kw)
    return base


class TestCrewSkillCatalogAudit1(unittest.TestCase):
    def test_wg_catalog_sizes(self):
        commons, by_role, all_valid = s0f.resolve_skill_catalogs()
        self.assertEqual(len(commons), 3)
        self.assertEqual(len(by_role[u'commander']), 9)
        self.assertEqual(len(by_role[u'gunner']), 8)
        self.assertIn(u'firefighting', by_role[u'radioman'])
        self.assertEqual(len(all_valid), 44)

    def test_obsolete_id_rejected(self):
        member = _member(u'commander', u'Командир')
        commons, by_role, _ = s0f.resolve_skill_catalogs()
        ok, reason = s0f.member_skill_allowed(
            member, u'armorpatching', commons, by_role)
        self.assertFalse(ok)
        self.assertEqual(reason, u'unknown_skill_id')

    def test_role_only_skill_for_matching_role(self):
        member = _member(u'gunner', u'Наводчик')
        commons, by_role, _ = s0f.resolve_skill_catalogs()
        ok, _ = s0f.member_skill_allowed(
            member, u'gunner_sniper', commons, by_role)
        self.assertTrue(ok)
        cmd = _member(u'commander', u'Командир')
        ok2, reason = s0f.member_skill_allowed(
            cmd, u'gunner_sniper', commons, by_role)
        self.assertFalse(ok2)
        self.assertEqual(reason, u'role_mismatch')

    def test_combined_role_gunner_skill(self):
        member = _member(
            u'loader', u'Заряжающий', extra_roles=(u'gunner',),
            skills=[_skill(u'repair'), _skill(u'loader_intuition')],
        )
        lines = aa.build_crew_advice_lines(_crew(member), {}, u'clip_support')
        blob = u' '.join(lines)
        self.assertIn(u'Плавный поворот башни', blob)
        self.assertNotIn(u'gunner_', blob.lower())

    def test_learned_and_current_not_recommended(self):
        crew = _crew(_member(
            u'commander', u'Командир',
            skills=[_skill(u'commander_sixthsense')],
        ))
        lines = aa.build_crew_advice_lines(crew, {}, u'active_scout')
        blob = u' '.join(lines)
        self.assertFalse(u'Шестое чувство' in blob and u'далее' in blob)

        crew2 = _crew(_member(
            u'gunner', u'Наводчик',
            current_id=u'gunner_smoothTurret', current_prog=40,
            skills=[_skill(u'gunner_smoothturret', learned=False, level=40)],
        ))
        lines2 = aa.build_crew_advice_lines(crew2, {}, u'clip_support')
        self.assertTrue(any(u'изучает «Плавный поворот башни»' in l for l in lines2))
        self.assertFalse(any(u'далее «Плавный поворот башни»' in l for l in lines2))

    def test_zero_skill_not_counted_learned(self):
        crew = _crew(_member(
            u'commander', u'Командир',
            skills=[_skill(u'brotherhood', special=u'zero')],
        ))
        lines = aa.build_crew_advice_lines(crew, {}, u'ht_front')
        self.assertFalse(any(u'Боевое братство' in l or u'Братство' in l for l in lines))

    def test_unavailable_skill_id_skipped(self):
        crew = _crew(
            _member(u'commander', u'Командир'),
            client_common_skills=(u'repair',),
            client_skills_by_role={
                u'commander': (u'commander_sixthSense',),
            },
        )
        lines = aa.build_crew_advice_lines(crew, {}, u'active_scout')
        blob = u' '.join(lines)
        self.assertNotIn(u'Маскировка', blob)
        self.assertIn(u'Шестое чувство', blob)

    def test_all_planned_skills_learned_all_clear(self):
        commons, by_role, _ = s0f.resolve_skill_catalogs()
        members = []
        role_key = u'active_scout'
        plan = aa._crew_skill_plan(role_key)
        for role in (u'commander', u'gunner', u'driver', u'radioman', u'loader'):
            chain = plan.get(role) or aa._DEFAULT_SKILL_PLAN.get(role) or ()
            skills = []
            for sid, _benefit in chain:
                if s0f.member_skill_allowed(
                    _member(role, role), sid, commons, by_role)[0]:
                    skills.append(_skill(sid))
            members.append(_member(
                role, role,
                skills=skills + [_skill(u'repair'), _skill(u'camouflage')],
            ))
        lines = aa.build_crew_advice_lines(_crew(*members), {}, role_key)
        self.assertTrue(any(u'срочных изменений нет' in l for l in lines))

    def test_role_archetypes_have_valid_next(self):
        specs = (
            (u'ht_front', u'commander', u'Ремонт'),
            (u'universal_mt', u'gunner', u'Ремонт'),
            (u'active_scout', u'commander', u'Шестое чувство'),
            (u'sniper_td', u'gunner', u'Плавный поворот башни'),
            (u'spg', u'commander', u'Орлиный глаз'),
            (u'clip_support', u'loader', u'Интуиция'),
        )
        for role_key, rid, needle in specs:
            lines = aa.build_crew_advice_lines(
                _crew(_member(rid, rid)), {}, role_key)
            blob = u' '.join(lines)
            self.assertIn(needle, blob, msg=role_key + '/' + rid)

    def test_no_internal_ids_in_ui(self):
        crew = _crew(
            _member(u'commander', u'Командир'),
            _member(u'gunner', u'Наводчик'),
            _member(u'driver', u'Механик-водитель'),
        )
        blob = u' '.join(aa.build_crew_advice_lines(crew, {}, u'ht_front'))
        self.assertNotIn(u'commander_sixthsense', blob)
        self.assertNotIn(u'gunner_smoothturret', blob)
        self.assertFalse(re.search(r'[a-z]+_[a-z]+', blob))


if __name__ == '__main__':
    unittest.main(verbosity=2)
