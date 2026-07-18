# -*- coding: utf-8 -*-
"""Stage 0K-B — consumables advice contract tests."""
from __future__ import print_function

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import stage0k as s0k
from core import stage0k_advice as adv


def _cons(ids, empty_slots=0, slots=None):
    rows = []
    for i, eid in enumerate(ids):
        rows.append({u'slot_index': i, u'item': {u'internal_id': eid, u'id': eid}})
    start = len(ids)
    n_empty = empty_slots
    if slots is None:
        slots = start + n_empty
    for j in range(n_empty):
        rows.append({u'slot_index': start + j, u'item': None})
    while len(rows) < slots:
        rows.append({u'slot_index': len(rows), u'item': None})
    return s0k.build_consumables_model(rows)


def _crew_ff(learned=0, learning=0):
    members = []
    for i in range(learned):
        members.append({
            u'skills': [{u'skill_id': u'fireFighting', u'state': u'learned', u'level': 100}],
        })
    for i in range(learning):
        members.append({
            u'skills': [{u'skill_id': u'fireFighting', u'state': u'learning', u'level': 40}],
        })
    return {u'members': members}


def _need(model, name):
    for n in model.get(u'needs') or []:
        if n.get(u'need') == name:
            return n
    return {}


class TestStage0KAdvice(unittest.TestCase):

    def test_01_balanced_small_manual(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'smallMedkit', u'handExtinguishers']),
        })
        self.assertEqual(m[u'current_profile'], u'balanced_safe')
        self.assertEqual(m[u'no_final_user_advice'], True)

    def test_02_balanced_large_auto(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'largeRepairkit', u'largeMedkit', u'autoExtinguishers']),
        })
        self.assertEqual(m[u'current_profile'], u'balanced_safe')
        self.assertNotIn(u'premium', u' '.join(m.get(u'reason_codes') or []))

    def test_03_food_specialized(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'smallMedkit', u'ration_uk']),
        })
        self.assertEqual(m[u'current_profile'], u'specialized_performance')
        self.assertNotEqual(m[u'current_profile'], u'incomplete')

    def test_04_fuel_specialized(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'smallMedkit', u'qualityFuel']),
        })
        self.assertEqual(m[u'current_profile'], u'specialized_mobility')

    def test_05_builtin_food(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'builtinRepairkit', u'smallMedkit', u'hotCoffee']),
        })
        self.assertEqual(m[u'current_profile'], u'builtin_supported')
        self.assertEqual(_need(m, u'repair_coverage').get(u'status'), u'covered')
        for a in m.get(u'alternatives') or []:
            self.assertTrue(a.get(u'preserves_builtin'))
        # no change that replaces builtin with ordinary repair as sole goal
        blob = u' '.join([u','.join(a.get(u'changes') or []) for a in (m.get(u'alternatives') or [])])
        self.assertNotIn(u'replace_builtin', blob)

    def test_06_one_empty(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'smallMedkit'], empty_slots=1),
        })
        self.assertEqual(m[u'current_profile'], u'incomplete')
        self.assertEqual(_need(m, u'empty_slot_fill').get(u'status'), u'missing')

    def test_07_all_empty(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([], empty_slots=3, slots=3),
        })
        self.assertEqual(m[u'current_profile'], u'incomplete')
        self.assertEqual(_need(m, u'repair_coverage').get(u'status'), u'missing')
        self.assertEqual(_need(m, u'crew_recovery').get(u'status'), u'missing')

    def test_08_no_repair(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallMedkit', u'handExtinguishers'], empty_slots=1),
        })
        self.assertEqual(_need(m, u'repair_coverage').get(u'status'), u'missing')
        self.assertEqual(_need(m, u'repair_coverage').get(u'priority'), u'high')

    def test_09_no_med(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'handExtinguishers'], empty_slots=1),
        })
        self.assertEqual(_need(m, u'crew_recovery').get(u'status'), u'missing')
        self.assertEqual(_need(m, u'crew_recovery').get(u'priority'), u'high')

    def test_10_no_fe_but_food(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'smallMedkit', u'chocolate']),
        })
        self.assertEqual(m[u'current_profile'], u'specialized_performance')
        fe = _need(m, u'fire_protection')
        self.assertNotEqual(fe.get(u'priority'), u'high')

    def test_11_firefighting_learned(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'smallMedkit'], empty_slots=1),
            u'crew_model': _crew_ff(learned=1),
        })
        fe = _need(m, u'fire_protection')
        self.assertIn(fe.get(u'priority'), (u'medium', u'low'))
        self.assertNotEqual(fe.get(u'status'), u'not_applicable')

    def test_12_firefighting_learning(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'smallMedkit'], empty_slots=1),
            u'crew_model': _crew_ff(learning=1),
        })
        fe = _need(m, u'fire_protection')
        self.assertEqual(fe.get(u'confidence'), u'partial')

    def test_13_unknown_alive(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'weirdX', u'smallMedkit']),
        })
        self.assertIn(m[u'status'], (u'ok', u'partial', u'insufficient_data'))
        self.assertTrue(m.get(u'needs'))

    def test_14_builtin_not_small_large(self):
        cons = _cons([u'builtinRepairkit', u'smallMedkit', u'handExtinguishers'])
        it = cons[u'items'][0]
        self.assertEqual(it[u'variant'], u'builtin')
        self.assertNotEqual(it[u'variant'], u'small')
        self.assertNotEqual(it[u'quality'], u'premium')

    def test_15_food_other_nation_not_forced(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'smallMedkit', u'handExtinguishers']),
            u'vehicle_class': u'HT',
        })
        ids = [a[u'id'] for a in (m.get(u'alternatives') or [])]
        self.assertNotIn(u'performance_focused', ids)
        self.assertIn(u'skipped_food_unproven', m.get(u'reason_codes') or [])

    def test_16_fuel_not_from_lt(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'smallMedkit', u'handExtinguishers']),
            u'vehicle_class': u'LT',
        })
        ids = [a[u'id'] for a in (m.get(u'alternatives') or [])]
        self.assertNotIn(u'mobility_focused', ids)

    def test_17_fit_ignored(self):
        a = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'smallMedkit', u'handExtinguishers']),
            u'vehicle_fit': {u'status': u'mismatch', u'score': 0},
        })
        b = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'smallMedkit', u'handExtinguishers']),
            u'vehicle_fit': {u'status': u'ok', u'score': 99},
        })
        self.assertEqual(a[u'current_profile'], b[u'current_profile'])

    def test_18_alt_dedupe_and_three_funcs(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'smallMedkit', u'ration']),
        })
        seen = set()
        for a in m.get(u'alternatives') or []:
            key = frozenset(a[u'categories'])
            self.assertNotIn(key, seen)
            seen.add(key)
            self.assertEqual(len(a[u'categories']), 3)
            self.assertEqual(len(key), 3)

    def test_19_no_unknown_compat_confident(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'smallMedkit'], empty_slots=1),
        })
        for a in m.get(u'alternatives') or []:
            self.assertNotEqual(a.get(u'compatibility_status'), u'unknown')
            self.assertIn(a.get(u'confidence'), (u'confirmed', u'partial'))

    def test_20_availability_never_owned(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'smallMedkit', u'handExtinguishers']),
        })
        for a in m.get(u'alternatives') or []:
            self.assertNotEqual(a.get(u'availability_status'), u'owned')

    def test_21_improves_need_ids(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'smallMedkit', u'ration']),
        })
        need_ids = set(n[u'need'] for n in m.get(u'needs') or [])
        for a in m.get(u'alternatives') or []:
            for x in a.get(u'improves_needs') or []:
                self.assertIn(x, need_ids)

    def test_22_reasons_nonempty_slots(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'smallMedkit', u'handExtinguishers']),
        })
        for it in m.get(u'current_slots') or []:
            self.assertTrue(it.get(u'reason'))

    def test_23_mutator_scan(self):
        path = os.path.join(ROOT, 'core', 'stage0k_advice.py')
        text = open(path, 'rb').read().decode('utf-8', 'replace').lower()
        for bad in (u'.setinstalled(', u'.mayinstall(', u'.buy(', u'.sell('):
            self.assertNotIn(bad, text)

    def test_24_no_network_ai(self):
        path = os.path.join(ROOT, 'core', 'stage0k_advice.py')
        text = open(path, 'rb').read().decode('utf-8', 'replace').lower()
        for bad in (u'urllib', u'openai', u'xvm', u'openwg', u'gameface'):
            self.assertNotIn(bad, text)

    def test_25_log_filter(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'smallMedkit', u'handExtinguishers']),
        })
        for line in adv.format_stage0k_advice_log_lines(m):
            self.assertFalse(adv.log_has_pii(line), line)
            self.assertFalse(adv.log_has_forbidden(line), line)

    def test_26_food_alt_when_installed(self):
        m = adv.build_consumables_advice({
            u'consumables': _cons([u'smallRepairkit', u'smallMedkit', u'handExtinguishers']),
        })
        # without food installed, performance alt skipped
        self.assertTrue(any(r == u'skipped_food_unproven' for r in (m.get(u'reason_codes') or [])))


if __name__ == '__main__':
    unittest.main()
