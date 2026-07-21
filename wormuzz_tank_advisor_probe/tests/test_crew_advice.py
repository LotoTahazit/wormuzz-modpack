# -*- coding: utf-8 -*-
"""CREW-ADVICE-2 — crew page 2/3 skill plans (0.2.35)."""
from __future__ import print_function
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import advisor_actionable as aa
from core import advisor_mvp as mvp


def _skill(sid, learned=True, level=None, special=None):
    lv = level if level is not None else (100 if learned else 55)
    st = u'learned' if learned and lv >= 100 else u'learning'
    row = {u'skill_id': sid, u'state': st, u'level': lv}
    if special:
        row[u'special_status'] = special
    return row


def _member(role_id, role_ru, match=u'native', qual=100, empty=False,
            skills=None, current_id=None, current_prog=None, extra_roles=None):
    row = {
        u'primary_role_id': role_id,
        u'primary_role_ru': role_ru,
        u'vehicle_match_status': match,
        u'qualification_level': qual,
        u'empty': empty,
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


class TestCrewAdvice0235(unittest.TestCase):
    def test_commander_learning_and_next(self):
        crew = _crew(_member(
            u'commander', u'Командир',
            current_id=u'repair', current_prog=82,
            skills=[_skill(u'repair', learned=False, level=82)],
        ))
        lines = aa.build_crew_advice_lines(crew, {}, u'active_scout')
        blob = u' '.join(lines)
        self.assertIn(u'изучает «Ремонт» — 82%', blob)
        self.assertIn(u'Шестое чувство', blob)

    def test_gunner_next_with_reason(self):
        crew = _crew(_member(u'gunner', u'Наводчик'))
        lines = aa.build_crew_advice_lines(crew, {}, u'clip_support')
        self.assertTrue(any(u'Плавный поворот башни' in l and u'—' in l for l in lines))
        self.assertTrue(any(u'улучшит стрельбу при движении' in l for l in lines))

    def test_all_crew_roles_have_plan(self):
        role_key = u'active_scout'
        specs = (
            (u'commander', u'Командир', u'Шестое чувство'),
            (u'gunner', u'Наводчик', u'Маскировка'),
            (u'driver', u'Механик-водитель', u'Маскировка'),
            (u'radioman', u'Радист', u'Маскировка'),
            (u'loader', u'Заряжающий', u'Ремонт'),
        )
        for rid, rru, needle in specs:
            lines = aa.build_crew_advice_lines(_crew(_member(rid, rru)), {}, role_key)
            self.assertTrue(any(needle in l for l in lines), msg=rid)

    def test_combined_role_uses_gunner_plan(self):
        crew = _crew(_member(
            u'loader', u'Заряжающий', extra_roles=(u'gunner',),
            skills=[_skill(u'repair'), _skill(u'loader_intuition')],
        ))
        lines = aa.build_crew_advice_lines(crew, {}, u'clip_support')
        self.assertTrue(any(u'Плавный поворот башни' in l for l in lines))

    def test_learned_skill_not_recommended(self):
        crew = _crew(_member(
            u'commander', u'Командир',
            skills=[_skill(u'commander_sixthsense')],
        ))
        lines = aa.build_crew_advice_lines(crew, {}, u'active_scout')
        self.assertFalse(any(u'Шестое чувство' in l and u'далее' in l for l in lines))
        self.assertTrue(any(u'Маскировка' in l for l in lines))

    def test_learning_shown_without_next_duplicate(self):
        crew = _crew(_member(
            u'gunner', u'Наводчик',
            current_id=u'gunner_smoothturret', current_prog=40,
            skills=[_skill(u'gunner_smoothturret', learned=False, level=40)],
        ))
        lines = aa.build_crew_advice_lines(crew, {}, u'clip_support')
        self.assertTrue(any(u'изучает «Плавный поворот башни» — 40%' in l for l in lines))
        self.assertFalse(any(u'далее «Плавный поворот башни»' in l for l in lines))

    def test_zero_skill_learned_not_recommended(self):
        crew = _crew(_member(
            u'commander', u'Командир',
            skills=[_skill(u'brotherhood', special=u'zero')],
        ))
        lines = aa.build_crew_advice_lines(crew, {}, u'ht_front')
        self.assertFalse(any(u'Братство' in l for l in lines))

    def test_merge_same_plan_two_loaders(self):
        crew = _crew(
            _member(u'loader', u'Заряжающий'),
            _member(u'loader', u'Заряжающий'),
        )
        lines = aa.build_crew_advice_lines(crew, {}, u'clip_support')
        loader_lines = [l for l in lines if u'Заряжа' in l]
        self.assertEqual(len(loader_lines), 1)
        self.assertIn(u'Заряжающие', loader_lines[0])

    def test_unavailable_skill_skipped(self):
        crew = _crew(
            _member(u'commander', u'Командир'),
            client_common_skills=(u'repair',),
            client_skills_by_role={
                u'commander': (u'commander_sixthSense',),
            },
        )
        lines = aa.build_crew_advice_lines(crew, {}, u'active_scout')
        self.assertFalse(any(u'Маскировка' in l for l in lines))
        self.assertTrue(any(u'Шестое чувство' in l for l in lines))

    def test_problem_first_low_qualification(self):
        crew = _crew(_member(u'commander', u'Командир', qual=90))
        lines = aa.build_crew_advice_lines(crew, {}, u'active_scout')
        self.assertTrue(lines[0].startswith(u'Квалификация'))
        self.assertTrue(any(u'•' in l for l in lines[1:]))

    def test_no_duplicate_bullets(self):
        crew = _crew(
            _member(u'commander', u'Командир'),
            _member(u'gunner', u'Наводчик'),
            _member(u'driver', u'Механик-водитель'),
        )
        lines = aa.build_crew_advice_lines(crew, {}, u'ht_front')
        bullets = [l for l in lines if l.startswith(u'•')]
        self.assertEqual(len(bullets), len(set(bullets)))

    def test_debug_crew_skill_plan(self):
        report = {}
        crew = _crew(_member(u'commander', u'Командир'))
        aa.build_crew_advice_lines(crew, report, u'active_scout')
        plan = report.get(u'crew_skill_plan')
        self.assertIsInstance(plan, dict)
        self.assertEqual(plan.get(u'role_key'), u'active_scout')
        self.assertTrue(plan.get(u'members'))
        self.assertTrue(plan.get(u'merged'))
        m0 = plan[u'members'][0]
        self.assertIn(u'next', m0)
        self.assertIn(u'skipped', m0)
        self.assertTrue((m0.get(u'next') or [None])[0].get(u'evidence'))

    def test_crew_page_max_ten_lines(self):
        crew = _crew(
            _member(u'commander', u'Командир'),
            _member(u'gunner', u'Наводчик'),
            _member(u'driver', u'Механик-водитель'),
            _member(u'loader', u'Заряжающий'),
            _member(u'radioman', u'Радист'),
        )
        report = {u'crew_model': crew, u'setup_advice': {u'role_key': u'active_scout'}}
        model = mvp.compose_advisor_mvp(report, {u'includeCrewSummary': True})
        pages = (model.get(u'ui_pages') or {}).get(u'detail_pages') or []
        crew_page = (pages[1] if len(pages) > 1 else {}).get(u'lines') or []
        self.assertLessEqual(len(crew_page), mvp.CREW_PAGE_LINE_MAX)
        self.assertEqual(crew_page[0], u'2/4 Экипаж')

    def test_no_raw_skill_ids(self):
        crew = _crew(_member(u'commander', u'Командир'))
        blob = u' '.join(aa.build_crew_advice_lines(crew, {}, u'active_scout'))
        self.assertNotIn(u'commander_sixthsense', blob)
        self.assertNotIn(u'camouflage', blob)


if __name__ == '__main__':
    unittest.main()
