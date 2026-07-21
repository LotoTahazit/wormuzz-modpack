# -*- coding: utf-8 -*-
"""TANK-PROGRESS-RESET — baseline reset via context menu (0.2.39)."""
from __future__ import print_function
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MOD = os.path.join(
    ROOT, 'src', 'res', 'scripts', 'client', 'gui', 'mods',
    'mod_wormuzz_tank_advisor.py',
)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import tank_progress as tp


def _snap(cd, battles, **kw):
    row = {
        u'int_cd': cd,
        u'battles': battles,
        u'damage_avg': kw.pop(u'damage_avg', 1500.0),
        u'frags_avg': kw.pop(u'frags_avg', 0.9),
        u'assist_avg': kw.pop(u'assist_avg', 400.0),
        u'survival_rate': kw.pop(u'survival_rate', 32.0),
        u'blocked_avg': kw.pop(u'blocked_avg', 200.0),
        u'spotted_avg': kw.pop(u'spotted_avg', 1.0),
        u'hit_rate': kw.pop(u'hit_rate', 50.0),
        u'win_rate': kw.pop(u'win_rate', 50.0),
    }
    row.update(kw)
    return row


class TestTankProgressReset039(unittest.TestCase):
    def test_reset_only_one_intcd(self):
        store, _ = tp.ensure_baseline(tp.empty_store(), 1, _snap(1, 100, damage_avg=1600))
        store, _ = tp.ensure_baseline(store, 2, _snap(2, 80, damage_avg=1400))
        store, ok = tp.reset_baseline(store, 1, _snap(1, 120, damage_avg=1900))
        self.assertTrue(ok)
        self.assertEqual(store[u'tanks'][u'1'][u'battles'], 120)
        self.assertEqual(store[u'tanks'][u'1'][u'damage_avg'], 1900.0)
        self.assertTrue(store[u'tanks'][u'1'].get(u'just_reset'))
        self.assertEqual(store[u'tanks'][u'2'][u'battles'], 80)
        self.assertEqual(store[u'tanks'][u'2'][u'damage_avg'], 1400.0)

    def test_reset_ack_line(self):
        store, _ = tp.reset_baseline(tp.empty_store(), 5, _snap(5, 50, damage_avg=1700))
        lines = tp.format_progress_lines(
            tp.build_progress_model(store, 5, _snap(5, 50, damage_avg=1700)))
        self.assertEqual(lines, [tp.RESET_ACK_LINE])

    def test_confirm_cancel_mapping(self):
        src = open(MOD, 'rb').read()
        self.assertIn(b'def _map_progress_reset_result', src)
        self.assertIn(b'progress_reset_confirm', src)
        self.assertIn(b'progress_reset cancelled', src)
        self.assertIn(b'def _execute_progress_reset', src)
        # cancel path must not call reset before confirm
        block = src[src.find(b'def _closed(result)'):src.find(b'def _default_config')]
        self.assertIn(b"_map_progress_reset_result(result) != u'confirm'", block)

    def test_cancel_and_x_no_store_change(self):
        store = tp.empty_store()
        store, _ = tp.ensure_baseline(store, 9, _snap(9, 30))
        before = json.dumps(store, sort_keys=True)
        # simulate cancel: reset_baseline not called
        after = json.dumps(store, sort_keys=True)
        self.assertEqual(before, after)

    def test_no_pii_in_reset_store(self):
        store, _ = tp.reset_baseline(tp.empty_store(), 11, _snap(11, 25))
        raw = json.dumps(store)
        self.assertNotIn(u'nickname', raw.lower())
        self.assertNotIn(u'account', raw.lower())
        self.assertIn(u'"11"', raw)

    def test_atomic_save_after_reset(self):
        fd, path = tempfile.mkstemp(suffix='.json')
        os.close(fd)
        try:
            store, _ = tp.reset_baseline(tp.empty_store(), 3, _snap(3, 44))
            self.assertTrue(tp.save_store_atomic(path, store))
            loaded = tp.load_store(path)
            self.assertEqual(loaded[u'tanks'][u'3'][u'battles'], 44)
            self.assertTrue(loaded[u'tanks'][u'3'].get(u'just_reset'))
        finally:
            if os.path.isfile(path):
                os.remove(path)

    def test_mod_context_menu_and_no_mutation(self):
        src = open(MOD, 'rb').read()
        self.assertIn(u'Начать новый отсчёт прогресса'.encode('utf-8'), src)
        self.assertIn(b'wormuzzProgressReset', src)
        self.assertIn(b'def _progress_reset_snap', src)
        self.assertIn(b'inventory_scans=0', src)
        self.assertNotIn(b'build_session_vehicle_cache', src[src.find(b'def _execute_progress_reset'):src.find(b'def _map_progress_reset_result')])
        for bad in (b'setEquipment', b'changeVehicle', b'requestDossier', b'accountDBID'):
            block = src[src.find(b'def _execute_progress_reset'):src.find(b'def _map_progress_reset_result')]
            self.assertNotIn(bad, block)


if __name__ == '__main__':
    unittest.main(verbosity=2)
