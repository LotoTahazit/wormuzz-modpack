# -*- coding: utf-8 -*-
"""Stage 0L-A 0.1.25/0.1.26 — effect decode + source lookup regression."""
from __future__ import print_function
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import stage0l as s0l
from core import stage0e as s0e


class FakeEnum(object):
    def __init__(self, name):
        self.name = name

    def __str__(self):
        return 'MODIFIER_TYPE.%s' % self.name


def _tuple_mod(op_name, attr_type, attr_name, value):
    """Proven readModifiers 5-tuple (filter ignored by coerce of first 4)."""
    return (FakeEnum(op_name), attr_type, attr_name, value, 'common')


def _raw_dict(op, attr_type, attr_name, value, source=u'simple_mod_underscore_descriptor'):
    return {
        u'op': op, u'attr_type': attr_type, u'attr_name': attr_name,
        u'value': value, u'source': source,
    }


def _pair_row(**kw):
    base = {
        u'pair_index': 0,
        u'pair_id': 100,
        u'unlock_state': u'available',
        u'selected_side': u'none',
        u'selected_action_id': None,
        u'left_action_id': 1001,
        u'right_action_id': 1002,
        u'left_modifiers': [
            _raw_dict(u'mul', u'miscAttrs', u'gunReloadTimeFactor', 0.97),
            _raw_dict(u'mul', u'miscAttrs', u'enginePowerFactor', 0.97),
        ],
        u'right_modifiers': [
            _raw_dict(u'mul', u'miscAttrs', u'gunReloadTimeFactor', 1.03),
            _raw_dict(u'mul', u'miscAttrs', u'enginePowerFactor', 1.03),
        ],
        u'source': u'simple_mod_underscore_descriptor',
    }
    base.update(kw)
    return base


class FakeDesc(object):
    def __init__(self, modifiers):
        self.modifiers = modifiers
        self.id = 1001


class FakeSimpleMod(object):
    """Mirrors SimpleModItem: actionID from _descriptor; no public .modifiers."""
    def __init__(self, action_id, modifiers):
        self._descriptor = FakeDesc(modifiers)
        self._descriptor.id = action_id

    @property
    def actionID(self):
        return self._descriptor.id


class FakeEmptyGui(object):
    """0.1.24 failure shape: no modifiers / no descriptor / no getModifiers."""
    actionID = 1001


def _legacy_extract(mod_item):
    """Old 0.1.24 extractor behavior (must fail on SimpleModItem)."""
    if mod_item is None:
        return [], u'mod_none'
    candidates = []
    try:
        if hasattr(mod_item, 'modifiers'):
            candidates.append(getattr(mod_item, 'modifiers'))
    except Exception:
        pass
    try:
        descr = getattr(mod_item, 'descriptor', None)
        if descr is not None and hasattr(descr, 'modifiers'):
            candidates.append(getattr(descr, 'modifiers'))
    except Exception:
        pass
    try:
        if hasattr(mod_item, 'getModifiers'):
            candidates.append(mod_item.getModifiers())
    except Exception:
        pass
    for raw in candidates:
        if raw:
            return list(raw), None
    return [], u'modifiers_empty'


def _new_extract_underscore(mod_item):
    """New primary path: _descriptor.modifiers."""
    if mod_item is None:
        return [], u'mod_none'
    desc = getattr(mod_item, '_descriptor', None)
    if desc is None:
        return [], u'_descriptor_absent'
    raw = getattr(desc, 'modifiers', None)
    if raw is None:
        return [], u'_descriptor_modifiers_absent'
    if not raw:
        return [], u'modifiers_payload_empty'
    return list(raw), None


class TestStage0L(unittest.TestCase):

    def test_01_benefit_tradeoff_each_side(self):
        m = s0l.build_post_progression_effects([_pair_row()])
        p = m[u'pairs'][0]
        self.assertIn(u'reload', p[u'left'][u'benefits'])
        self.assertIn(u'engine_power', p[u'left'][u'tradeoffs'])
        self.assertEqual(m[u'status'], u'ok')

    def test_02_reload_decrease_improves(self):
        e = s0l.normalize_modifier(_raw_dict(u'mul', u'miscAttrs', u'gunReloadTimeFactor', 0.97))
        self.assertEqual(e[u'direction'], u'improves')
        self.assertAlmostEqual(e[u'normalized_value'], -3.0)

    def test_03_aiming_decrease_improves(self):
        e = s0l.normalize_modifier(_raw_dict(u'mul', u'miscAttrs', u'gunAimingTimeFactor', 0.95))
        self.assertEqual(e[u'direction'], u'improves')

    def test_04_dispersion_decrease_improves(self):
        e = s0l.normalize_modifier(_raw_dict(u'mul', u'miscAttrs', u'multShotDispersionFactor', 0.99))
        self.assertEqual(e[u'direction'], u'improves')

    def test_05_speed_increase_improves(self):
        e = s0l.normalize_modifier(_raw_dict(u'add', u'miscAttrs', u'forwardMaxSpeedKMHTerm', 2.0))
        self.assertEqual(e[u'direction'], u'improves')

    def test_06_view_range_increase_improves(self):
        e = s0l.normalize_modifier(_raw_dict(u'mul', u'miscAttrs', u'circularVisionRadiusFactor', 1.03))
        self.assertEqual(e[u'direction'], u'improves')

    def test_07_unknown_modifier(self):
        e = s0l.normalize_modifier(_raw_dict(u'mul', u'miscAttrs', u'someFutureAttrXYZ', 0.5))
        self.assertEqual(e[u'parameter'], u'unknown')
        self.assertEqual(e[u'direction'], u'unknown')

    def test_08_zero_not_none(self):
        e = s0l.normalize_modifier(_raw_dict(u'add', u'miscAttrs', u'invisibilityBaseAdditive', 0))
        self.assertEqual(e[u'raw_value'], 0.0)

    def test_09_locked_pair_with_effects(self):
        m = s0l.build_post_progression_effects([_pair_row(
            unlock_state=u'locked', selected_side=u'none',
        )])
        p = m[u'pairs'][0]
        self.assertEqual(p[u'selected_side'], u'none')
        self.assertEqual(p[u'left'][u'selected'], u'no')
        self.assertTrue(len(p[u'left'][u'effects']) >= 1)

    def test_10_available_none_selected(self):
        m = s0l.build_post_progression_effects([_pair_row()])
        self.assertEqual(m[u'pairs'][0][u'left'][u'selected'], u'no')

    def test_11_selected_left(self):
        m = s0l.build_post_progression_effects([_pair_row(
            selected_side=u'left', selected_action_id=1001,
        )])
        self.assertEqual(m[u'pairs'][0][u'left'][u'selected'], u'yes')

    def test_12_selected_right(self):
        m = s0l.build_post_progression_effects([_pair_row(
            selected_side=u'right', selected_action_id=1002,
        )])
        self.assertEqual(m[u'pairs'][0][u'right'][u'selected'], u'yes')

    def test_13_single_step_not_in_pairs(self):
        m = s0l.build_post_progression_effects([])
        self.assertEqual(m[u'pairs_count'], 0)

    def test_14_partial_side_keeps_other(self):
        m = s0l.build_post_progression_effects([_pair_row(
            left_modifiers=[],
            left_error=u'all_effect_sources_empty',
            right_modifiers=[_raw_dict(u'mul', u'miscAttrs', u'enginePowerFactor', 1.03)],
        )])
        p = m[u'pairs'][0]
        self.assertEqual(p[u'right'][u'status'], u'resolved')
        self.assertEqual(p[u'left'][u'status'], u'unavailable')
        self.assertEqual(m[u'status'], u'partial')

    def test_15_getter_fail_snapshot_alive(self):
        m = s0l.build_post_progression_effects(None, present=True, error=u'boom')
        self.assertEqual(m[u'status'], u'error')

    def test_16_selected_id_matches_side(self):
        ok, _ = s0l.check_selected_consistency(u'left', 1001, 1001, 1002)
        self.assertEqual(ok, u'ok')

    def test_17_conflict_no_fix(self):
        m = s0l.build_post_progression_effects([_pair_row(
            selected_side=u'left', selected_action_id=1002,
        )])
        self.assertEqual(m[u'pairs'][0][u'comparison_status'], u'conflict')

    def test_18_no_recommendations(self):
        m = s0l.build_post_progression_effects([_pair_row()])
        self.assertTrue(m[u'no_recommendations'])

    def test_19_mutator_scan_clean(self):
        path = os.path.join(ROOT, 'core', 'stage0l.py')
        text = open(path, 'rb').read().decode('utf-8', 'replace').lower()
        for bad in (u'purchasepostprogressionpair(', u'discardpostprogressionpairs(',
                    u'.setpair(', u'installpostprogression('):
            self.assertNotIn(bad, text)

    def test_20_network_ai_ui_clean(self):
        path = os.path.join(ROOT, 'core', 'stage0l.py')
        text = open(path, 'rb').read().decode('utf-8', 'replace').lower()
        for bad in (u'urllib', u'httplib', u'requests', u'openai', u'scaleform'):
            self.assertNotIn(bad, text)

    def test_21_regression_stage0e_sides(self):
        side, _ = s0e.side_from_pair_type(s0e.PAIR_TYPE_FIRST)
        self.assertEqual(side, u'left')

    def test_22_runtime_regression_gui_empty_underscore_has_payload(self):
        """0.1.24 FAIL fixture: GUI wrapper empty; _descriptor has modifiers."""
        mods = [
            _tuple_mod(u'MUL', u'miscAttrs', u'gunReloadTimeFactor', 0.97),
            _tuple_mod(u'MUL', u'miscAttrs', u'enginePowerFactor', 1.03),
        ]
        item = FakeSimpleMod(2011, mods)
        empty = FakeEmptyGui()
        old_raw, old_err = _legacy_extract(item)
        self.assertEqual(old_raw, [])
        self.assertEqual(old_err, u'modifiers_empty')
        old2, err2 = _legacy_extract(empty)
        self.assertEqual(old2, [])
        new_raw, new_err = _new_extract_underscore(item)
        self.assertIsNone(new_err)
        self.assertEqual(len(new_raw), 2)
        # coerce through stage0l
        coerced = []
        for t in new_raw:
            coerced.append({
                u'op': s0l._normalize_op(t[0]),
                u'attr_type': t[1],
                u'attr_name': t[2],
                u'value': t[3],
                u'source': u'simple_mod_underscore_descriptor',
            })
        m = s0l.build_post_progression_effects([_pair_row(
            left_modifiers=coerced,
            right_modifiers=coerced,
            selected_side=u'left', selected_action_id=2011,
            left_action_id=2011, right_action_id=2012,
        )])
        self.assertEqual(m[u'status'], u'ok')
        self.assertTrue(m[u'unresolved_count'] == 0)
        self.assertIn(m[u'pairs'][0][u'comparison_status'], (
            u'descriptor_only', u'confirmed_in_effective_parameters',
        ))
        self.assertIn(u'descriptor_modifiers_resolved', m[u'pairs'][0][u'reason'])
        self.assertTrue(len(m[u'pairs'][0][u'left'][u'effects']) >= 1)

    def test_23_all_sources_empty_unavailable(self):
        m = s0l.build_post_progression_effects([_pair_row(
            left_modifiers=[], right_modifiers=[],
            left_error=u'all_effect_sources_empty',
            right_error=u'all_effect_sources_empty',
        )])
        self.assertEqual(m[u'status'], u'unavailable')
        self.assertTrue(m[u'unresolved_count'] >= 2)
        self.assertEqual(m[u'pairs'][0][u'comparison_status'], u'unresolved')
        # no fake descriptor_only
        self.assertNotEqual(m[u'pairs'][0][u'comparison_status'], u'descriptor_only')

    def test_24_both_resolved_ok(self):
        m = s0l.build_post_progression_effects([_pair_row()])
        self.assertEqual(m[u'status'], u'ok')
        self.assertEqual(m[u'unresolved_count'], 0)

    def test_25_enum_mul_op(self):
        e = s0l.normalize_modifier({
            u'op': FakeEnum(u'MUL'),
            u'attr_type': u'miscAttrs',
            u'attr_name': u'gunReloadTimeFactor',
            u'value': 0.97,
        })
        self.assertEqual(e[u'direction'], u'improves')

    def test_26_no_descriptor_only_when_empty(self):
        st, reason = s0l.comparison_for_pair(
            u'available', u'none', None, u'unavailable', u'unavailable', u'ok',
            left_has_effects=False, right_has_effects=False,
        )
        self.assertEqual(st, u'unresolved')
        self.assertIn(u'empty', reason)

    def test_27_log_inventory_passthrough(self):
        m = s0l.build_post_progression_effects([_pair_row()])
        m[u'source_inventory_lines'] = [
            u'pp_effect_source_inventory action_id=1 side=left source=simple_mod_underscore_descriptor '
            u'lookup=found object_type=Modification descriptors=1 modifiers=2 reason=cache_descriptor_found'
        ]
        m[u'source_summary_line'] = (
            u'pp_effect_source_summary cache_available=yes cache_type=PostProgressionCache '
            u'lookups=3 found=1 empty=1 errors=0'
        )
        lines = s0l.format_stage0l_log_lines(m)
        joined = u'\n'.join(lines)
        self.assertIn(u'pp_effect_source_inventory', joined)
        self.assertIn(u'pp_effect_source_summary', joined)
        self.assertNotIn(u'repr(', joined.lower())


if __name__ == '__main__':
    unittest.main(verbosity=2)
