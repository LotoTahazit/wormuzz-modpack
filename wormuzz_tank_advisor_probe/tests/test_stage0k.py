# -*- coding: utf-8 -*-
"""Stage 0K-A — installed consumables read-only tests."""
from __future__ import print_function

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import stage0k as s0k
from core import snapshot as snap


def _slot(idx, eid, int_cd=None, reuse=None):
    item = {u'internal_id': eid, u'id': eid, u'int_cd': int_cd}
    if reuse is not None:
        item[u'reuse_count'] = reuse
    return {u'slot_index': idx, u'item': item}


class TestStage0K(unittest.TestCase):

    def test_01_small_trio(self):
        rows = [
            _slot(0, u'smallRepairkit', 1),
            _slot(1, u'smallMedkit', 2),
            _slot(2, u'handExtinguishers', 3),
        ]
        m = s0k.build_consumables_model(rows)
        self.assertEqual(m[u'status'], u'ok')
        self.assertEqual(m[u'slots_count'], 3)
        self.assertEqual(m[u'occupied_count'], 3)
        self.assertEqual(m[u'empty_count'], 0)
        cats = [x[u'category'] for x in m[u'items']]
        self.assertEqual(cats, [u'repair_kit', u'med_kit', u'fire_extinguisher'])
        self.assertEqual(m[u'items'][0][u'variant'], u'small')
        self.assertEqual(m[u'items'][1][u'variant'], u'small')
        self.assertEqual(m[u'items'][2][u'variant'], u'manual')

    def test_02_large_auto(self):
        rows = [
            _slot(0, u'largeRepairkit'),
            _slot(1, u'largeMedkit'),
            _slot(2, u'autoExtinguishers'),
        ]
        m = s0k.build_consumables_model(rows)
        self.assertEqual(m[u'items'][0][u'variant'], u'large')
        self.assertEqual(m[u'items'][1][u'variant'], u'large')
        self.assertEqual(m[u'items'][2][u'variant'], u'automatic')
        # large is NOT assumed premium
        self.assertEqual(m[u'items'][0][u'quality'], u'unknown')

    def test_03_national_food(self):
        rows = [
            _slot(0, u'smallRepairkit'),
            _slot(1, u'smallMedkit'),
            _slot(2, u'ration_japan'),
        ]
        m = s0k.build_consumables_model(rows)
        food = m[u'items'][2]
        self.assertEqual(food[u'category'], u'food')
        self.assertEqual(food[u'variant'], u'national')
        self.assertEqual(food[u'internal_id'], u'ration_japan')

    def test_04_fuel(self):
        rows = [
            _slot(0, u'qualityFuel'),
            _slot(1, u'excellentFuel'),
            {u'slot_index': 2, u'item': None},
        ]
        m = s0k.build_consumables_model(rows)
        self.assertEqual(m[u'items'][0][u'category'], u'fuel')
        self.assertEqual(m[u'items'][1][u'category'], u'fuel')
        self.assertEqual(m[u'empty_count'], 1)

    def test_05_empty_slot_not_error(self):
        rows = [
            _slot(0, u'smallRepairkit'),
            {u'slot_index': 1, u'item': None},
            _slot(2, u'handExtinguishers'),
        ]
        m = s0k.build_consumables_model(rows)
        self.assertNotEqual(m[u'status'], u'error')
        self.assertEqual(m[u'empty_count'], 1)
        self.assertEqual(m[u'occupied_count'], 2)

    def test_06_all_empty(self):
        rows = [
            {u'slot_index': 0, u'item': None},
            {u'slot_index': 1, u'item': None},
            {u'slot_index': 2, u'item': None},
        ]
        m = s0k.build_consumables_model(rows)
        self.assertEqual(m[u'status'], u'empty')
        self.assertEqual(m[u'occupied_count'], 0)
        self.assertEqual(m[u'empty_count'], 3)

    def test_07_unknown_id_keeps_others(self):
        rows = [
            _slot(0, u'smallRepairkit'),
            _slot(1, u'weirdConsumableX99'),
            _slot(2, u'handExtinguishers'),
        ]
        m = s0k.build_consumables_model(rows)
        self.assertEqual(len(m[u'items']), 3)
        self.assertEqual(m[u'items'][1][u'category'], u'unknown')
        self.assertEqual(m[u'items'][1][u'internal_id'], u'weirdConsumableX99')
        self.assertEqual(m[u'items'][0][u'category'], u'repair_kit')
        self.assertEqual(m[u'status'], u'partial')

    def test_08_partial_api_none_fields(self):
        rows = [
            {u'slot_index': 0, u'item': {u'internal_id': u'smallRepairkit', u'int_cd': None}},
            {u'slot_index': 1, u'item': {u'id': None, u'int_cd': 42}},
            {u'slot_index': 2, u'item': None},
        ]
        m = s0k.build_consumables_model(rows)
        self.assertIn(m[u'status'], (u'ok', u'partial'))
        self.assertEqual(m[u'occupied_count'], 2)

    def test_09_slot_zero_occupied(self):
        rows = [
            _slot(0, u'smallMedkit'),
            {u'slot_index': 1, u'item': None},
            {u'slot_index': 2, u'item': None},
        ]
        m = s0k.build_consumables_model(rows)
        self.assertEqual(m[u'items'][0][u'slot_index'], 0)
        self.assertEqual(m[u'occupied_count'], 1)
        self.assertNotEqual(m[u'status'], u'empty')

    def test_10_slot_order_preserved(self):
        rows = [
            _slot(0, u'handExtinguishers'),
            _slot(1, u'smallRepairkit'),
            _slot(2, u'smallMedkit'),
        ]
        m = s0k.build_consumables_model(rows)
        ids = [x[u'internal_id'] for x in m[u'items']]
        self.assertEqual(ids, [u'handExtinguishers', u'smallRepairkit', u'smallMedkit'])
        idxs = [x[u'slot_index'] for x in m[u'items']]
        self.assertEqual(idxs, [0, 1, 2])

    def test_11_battle_booster_not_consumable_category(self):
        cls = s0k.classify_consumable_id(u'rammerBattleBooster')
        self.assertEqual(cls[u'reason'], u'non_consumable_marker')
        self.assertNotEqual(cls[u'category'], u'repair_kit')

    def test_12_equipment_id_unknown_as_consumable(self):
        # optional device id is not in consumable catalog → unknown (not equipment merge)
        cls = s0k.classify_consumable_id(u'coatedOptics')
        self.assertEqual(cls[u'category'], u'unknown')

    def test_13_ammo_not_in_catalog(self):
        cls = s0k.classify_consumable_id(u'_50mm_AP')
        self.assertEqual(cls[u'category'], u'unknown')

    def test_14_mutator_scan_clean(self):
        path = os.path.join(ROOT, 'core', 'stage0k.py')
        text = open(path, 'rb').read().decode('utf-8', 'replace').lower()
        # strip string/comment dens for filter token lists
        for bad in (
            u'.setinstalled(', u'.setconsumables(', u'.mayinstall(',
            u'.install(', u'.remove(', u'.buy(', u'.sell(',
        ):
            self.assertNotIn(bad, text)

    def test_15_no_network_ai_xvm(self):
        path = os.path.join(ROOT, 'core', 'stage0k.py')
        text = open(path, 'rb').read().decode('utf-8', 'replace').lower()
        for bad in (u'urllib', u'http.client', u'openai', u'xvm', u'openwg', u'gameface'):
            self.assertNotIn(bad, text)

    def test_16_pii_and_log_filter(self):
        rows = [
            _slot(0, u'smallRepairkit'),
            _slot(1, u'smallMedkit'),
            _slot(2, u'handExtinguishers'),
        ]
        m = s0k.build_consumables_model(rows)
        for line in s0k.format_stage0k_log_lines(m):
            self.assertFalse(s0k.log_has_pii(line), line)
            self.assertFalse(s0k.log_has_forbidden(line), line)
        # dangerous-looking id must not weaken filter / must serialize safe
        bad = s0k.normalize_consumable_item(
            {u'internal_id': u'evil remove buy@x.com', u'int_cd': 1}, 0
        )
        lines = s0k.format_stage0k_log_lines(
            s0k.build_consumables_model([{u'slot_index': 0, u'item': {
                u'internal_id': u'evil remove buy@x.com', u'int_cd': 9,
            }}])
        )
        joined = u'\n'.join(lines)
        self.assertIn(u'id_redacted', joined)
        self.assertNotIn(u'@x.com', joined)

    def test_17_snapshot_wires_consumables(self):
        rows = [
            _slot(0, u'smallRepairkit'),
            _slot(1, u'smallMedkit'),
            _slot(2, u'handExtinguishers'),
        ]
        model = s0k.build_consumables_model(rows)
        report = snap.build_probe_report({
            u'has_vehicle': True,
            u'compactDescr': 1,
            u'consumables': model,
        })
        self.assertEqual(report.get(u'consumables'), model)
        lines = snap.format_log_lines(report)
        text = u'\n'.join(lines)
        self.assertIn(u'consumables_summary', text)
        self.assertIn(u'consumable_item', text)
        self.assertIn(u'consumables_provenance', text)
        self.assertNotIn(u'consumables_log_redacted', text)

    def test_18_creative_slot_signature(self):
        rows = [
            _slot(0, u'smallRepairkit'),
            {u'slot_index': 1, u'item': None},
            _slot(2, u'ration'),
        ]
        m = s0k.build_consumables_model(rows)
        self.assertTrue(m.get(u'slot_signature'))
        self.assertEqual(len(m[u'slot_signature']), 3)

    def test_19_builtin_repairkit_exact(self):
        cls = s0k.classify_consumable_id(u'builtinRepairkit')
        self.assertEqual(cls[u'category'], u'repair_kit')
        self.assertEqual(cls[u'variant'], u'builtin')
        self.assertNotEqual(cls[u'variant'], u'small')
        self.assertNotEqual(cls[u'variant'], u'large')
        self.assertEqual(cls[u'quality'], u'unknown')
        self.assertEqual(cls[u'confidence'], u'confirmed')
        self.assertEqual(cls[u'reason'], u'builtin_repairkit_confirmed')
        item = s0k.normalize_consumable_item({u'internal_id': u'builtinRepairkit'}, 0)
        self.assertEqual(item[u'compatibility_status'], u'vehicle_only')
        self.assertEqual(item[u'reusable_status'], u'unknown')

    def test_20_builtin_prefix_not_enough(self):
        cls = s0k.classify_consumable_id(u'builtinUnknownThing')
        self.assertEqual(cls[u'category'], u'unknown')
        self.assertNotEqual(cls[u'variant'], u'builtin')

    def test_21_builtin_cobra_snapshot_ok(self):
        rows = [
            _slot(0, u'builtinRepairkit'),
            _slot(1, u'ration_uk'),
            _slot(2, u'smallMedkit'),
        ]
        m = s0k.build_consumables_model(rows)
        self.assertEqual(m[u'status'], u'ok')
        self.assertEqual(m[u'slot_signature'], u'bfm')
        self.assertEqual(m[u'items'][0][u'variant'], u'builtin')
        self.assertEqual(m[u'items'][0][u'category'], u'repair_kit')


if __name__ == '__main__':
    unittest.main()
