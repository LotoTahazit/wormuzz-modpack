# -*- coding: utf-8 -*-
"""Stage 0L-A.1 — unknown raw_id micro-audit mappings (0.1.26)."""
from __future__ import print_function
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import stage0l as s0l

# Exact runtime unknown raw_ids from 0.1.25 python.log (Stage 0L-A PASS session).
RUNTIME_UNKNOWN_RAW_IDS = (
    u'miscAttrs/crewChanceToHitFactor',
    u'miscAttrs/repeatedStunDurationFactor',
    u'miscAttrs/antifragmentationLiningFactor',
    u'miscAttrs/invisibilityFactorAtShot',
    u'miscAttrs/demaskFoliageFactor',
    u'miscAttrs/demaskMovingFactor',
    u'miscAttrs/gun/shotDispersionFactors/afterShot',
    u'miscAttrs/ammoBayReduceFineFactor',
    u'miscAttrs/engineReduceFineFactor',
    u'miscAttrs/gun/shotDispersionFactors/whileGunDamaged',
    u'miscAttrs/rammingFactor',
)

# Still unproven after WG 2.3.1 static audit — must stay unknown.
STILL_UNKNOWN_LEAVES = (
    u'repeatedStunDurationFactor',
    u'engineReduceFineFactor',
)

# Proven mappings (leaf → parameter).
CONFIRMED = {
    u'crewChanceToHitFactor': u'crew_hit_chance',
    u'antifragmentationLiningFactor': u'spalling_resistance',
    u'invisibilityFactorAtShot': u'camouflage_after_shot',
    u'demaskFoliageFactor': u'camouflage_penalty_foliage',
    u'demaskMovingFactor': u'camouflage_penalty_moving',
    u'gun/shotDispersionFactors/afterShot': u'accuracy_after_shot',
    u'gun/shotDispersionFactors/whileGunDamaged': u'dispersion_while_gun_damaged',
    u'ammoBayReduceFineFactor': u'ammo_rack_penalty',
    u'rammingFactor': u'ramming',
}

# Prior 0.1.25 known leaves must not regress.
LEGACY_LEAVES = (
    u'gunReloadTimeFactor', u'gunAimingTimeFactor', u'multShotDispersionFactor',
    u'chassis/shotDispersionFactors/movement', u'chassis/shotDispersionFactors/rotation',
    u'gun/shotDispersionFactors/turretRotation', u'forwardMaxSpeedKMHTerm',
    u'backwardMaxSpeedKMHTerm', u'enginePowerFactor', u'turretRotationSpeed',
    u'onMoveRotationSpeedFactor', u'onStillRotationSpeedFactor',
    u'circularVisionRadiusBaseFactor', u'invisibilityBaseAdditive',
    u'healthFactor', u'chassisHealthFactor', u'ammoBayHealthFactor',
    u'fuelTankHealthFactor', u'gunHealthFactor', u'chassisRepairSpeedFactor',
    u'repairSpeedFactor', u'stunResistanceEffect', u'stunResistanceDuration',
    u'rollingFrictionFactor', u'circularVisionRadiusFactor',
    u'invisibilityAdditiveTerm', u'invisibilityMultFactor',
    u'circularVisionRadius', u'increaseCircularVisionRadius',
)


def _raw(op, attr_name, value, filt=u'common', source=u'simple_mod_underscore_descriptor'):
    return {
        u'op': op, u'attr_type': u'miscAttrs', u'attr_name': attr_name,
        u'value': value, u'filter': filt, u'source': source,
    }


class TestStage0LA1(unittest.TestCase):

    def test_01_runtime_unknowns_listed_in_audit_constant(self):
        self.assertEqual(len(RUNTIME_UNKNOWN_RAW_IDS), 11)
        audit = os.path.join(
            ROOT, 'diag_output', 'wg_api_audit', 'stage0l_a1_unknown_modifiers.md'
        )
        self.assertTrue(os.path.isfile(audit))
        text = open(audit, 'rb').read().decode('utf-8', 'replace')
        for rid in RUNTIME_UNKNOWN_RAW_IDS:
            self.assertIn(rid, text)

    def test_02_confirmed_no_longer_unknown(self):
        for leaf, param in CONFIRMED.items():
            e = s0l.normalize_modifier(_raw(u'mul', leaf, 0.9))
            if leaf == u'rammingFactor':
                e = s0l.normalize_modifier(_raw(u'add', leaf, -0.08))
            self.assertEqual(e[u'parameter'], param, leaf)
            self.assertNotEqual(e[u'parameter'], u'unknown', leaf)

    def test_03_unproven_remain_unknown(self):
        for leaf in STILL_UNKNOWN_LEAVES:
            e = s0l.normalize_modifier(_raw(u'mul', leaf, 0.85))
            self.assertEqual(e[u'parameter'], u'unknown', leaf)
            self.assertEqual(e[u'direction'], u'unknown', leaf)

    def test_04_filter_scope_preserved(self):
        e = s0l.normalize_modifier(_raw(
            u'mul', u'gun/shotDispersionFactors/afterShot', 0.85, filt=u'siege'
        ))
        self.assertEqual(e[u'condition'], u'siege')
        self.assertEqual(e[u'scope'], u'gun')

    def test_05_same_raw_different_filters_distinct(self):
        a = s0l.normalize_modifier(_raw(u'mul', u'chassisHealthFactor', 1.3, filt=u'common'))
        b = s0l.normalize_modifier(_raw(u'mul', u'chassisHealthFactor', 1.3, filt=u'siege'))
        self.assertEqual(a[u'parameter'], b[u'parameter'])
        self.assertEqual(a[u'scope'], u'chassis')
        self.assertNotEqual(a[u'condition'], b[u'condition'])

    def test_06_lower_is_better_direction(self):
        e = s0l.normalize_modifier(_raw(u'mul', u'crewChanceToHitFactor', 0.8))
        self.assertEqual(e[u'direction'], u'improves')
        e2 = s0l.normalize_modifier(_raw(u'mul', u'demaskFoliageFactor', 1.03))
        self.assertEqual(e2[u'direction'], u'worsens')

    def test_07_higher_is_better_direction(self):
        e = s0l.normalize_modifier(_raw(u'mul', u'invisibilityFactorAtShot', 1.06))
        self.assertEqual(e[u'direction'], u'improves')
        e2 = s0l.normalize_modifier(_raw(u'mul', u'antifragmentationLiningFactor', 0.85))
        self.assertEqual(e2[u'direction'], u'worsens')

    def test_08_context_dependent_not_in_benefits_tradeoffs(self):
        side = s0l.build_side_effects(
            2151, u'left',
            [_raw(u'add', u'rammingFactor', 0.08),
             _raw(u'mul', u'enginePowerFactor', 1.03)],
            selected_side=u'left',
        )
        self.assertEqual(side[u'effects'][0][u'direction'], u'context_dependent')
        self.assertNotIn(u'ramming', side[u'benefits'])
        self.assertNotIn(u'ramming', side[u'tradeoffs'])
        self.assertIn(u'engine_power', side[u'benefits'])

    def test_09_zero_not_none(self):
        e = s0l.normalize_modifier(_raw(u'add', u'rammingFactor', 0))
        self.assertEqual(e[u'raw_value'], 0.0)

    def test_10_mul_add_normalization(self):
        mul = s0l.normalize_modifier(_raw(u'mul', u'ammoBayReduceFineFactor', 0.5))
        self.assertAlmostEqual(mul[u'normalized_value'], -50.0)
        add = s0l.normalize_modifier(_raw(u'add', u'rammingFactor', -0.08))
        self.assertAlmostEqual(add[u'normalized_value'], -0.08)

    def test_11_legacy_30_known_ids_no_regression(self):
        for leaf in LEGACY_LEAVES:
            self.assertIn(leaf, s0l._ATTR_MAP, leaf)
            param = s0l._ATTR_MAP[leaf][0]
            self.assertNotEqual(param, u'unknown', leaf)

    def test_12_selected_consistency_stage0e(self):
        ok, reason = s0l.check_selected_consistency(u'left', 2011, 2011, 2012)
        self.assertEqual(ok, u'ok')
        self.assertEqual(reason, u'left_matches')

    def test_13_module_scopes_not_merged(self):
        ch = s0l.normalize_modifier(_raw(u'mul', u'chassisHealthFactor', 1.3))
        am = s0l.normalize_modifier(_raw(u'mul', u'ammoBayHealthFactor', 1.3))
        self.assertEqual(ch[u'parameter'], u'module_durability')
        self.assertEqual(am[u'parameter'], u'module_durability')
        self.assertEqual(ch[u'scope'], u'chassis')
        self.assertEqual(am[u'scope'], u'ammo_rack')
        self.assertNotEqual(ch[u'scope'], am[u'scope'])

    def test_14_log_has_scope_condition(self):
        m = s0l.build_post_progression_effects([{
            u'pair_index': 0, u'pair_id': 301, u'unlock_state': u'available',
            u'selected_side': u'left', u'selected_action_id': 3011,
            u'left_action_id': 3011, u'right_action_id': 3012,
            u'left_modifiers': [_raw(u'mul', u'invisibilityFactorAtShot', 1.06)],
            u'right_modifiers': [_raw(u'mul', u'invisibilityFactorAtShot', 0.94)],
            u'source': u'simple_mod_underscore_descriptor',
        }])
        lines = s0l.format_stage0l_log_lines(m)
        joined = u'\n'.join(lines)
        self.assertIn(u'scope=gun', joined)
        self.assertIn(u'condition=', joined)
        self.assertIn(u'camouflage_after_shot', joined)

    def test_15_runtime_fixture_after_shot(self):
        e = s0l.normalize_modifier(_raw(
            u'mul', u'gun/shotDispersionFactors/afterShot', 0.850000023842,
            source=u'simple_mod_underscore_descriptor',
        ))
        self.assertEqual(e[u'parameter'], u'accuracy_after_shot')
        self.assertEqual(e[u'direction'], u'improves')
        self.assertAlmostEqual(e[u'normalized_value'], -15.0, places=4)


if __name__ == '__main__':
    unittest.main(verbosity=2)
