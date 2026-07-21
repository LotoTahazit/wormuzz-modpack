# -*- coding: utf-8 -*-
"""TANK-PROGRESS-STORAGE-HARDENING-1 — tank_progress.json resilience."""
from __future__ import print_function

import glob
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import tank_progress as tp


def _snap(cd, battles, **kw):
    row = {
        u'int_cd': cd,
        u'battles': battles,
        u'damage_avg': kw.pop(u'damage_avg', 1500.0),
        u'assist_avg': kw.pop(u'assist_avg', 400.0),
        u'survival_rate': kw.pop(u'survival_rate', 32.0),
        u'win_rate': kw.pop(u'win_rate', 50.0),
    }
    row.update(kw)
    return row


class TestTankProgressStorageHardening041(unittest.TestCase):
    def _path(self):
        fd, path = tempfile.mkstemp(suffix='.json')
        os.close(fd)
        self.addCleanup(self._cleanup, path)
        return path

    def _cleanup(self, path):
        for p in [path, path + u'.tmp'] + glob.glob(path + u'.corrupt_*'):
            try:
                if os.path.isfile(p):
                    os.remove(p)
            except Exception:
                pass

    def test_missing_and_empty_file(self):
        path = self._path()
        os.remove(path)
        self.assertEqual(tp.load_store(path), tp.empty_store())
        open(path, 'wb').close()
        self.assertEqual(tp.load_store(path), tp.empty_store())

    def test_corrupt_json_backup_and_empty(self):
        path = self._path()
        logs = []
        with open(path, 'wb') as f:
            f.write(b'{broken')
        store = tp.load_store(path, log_callback=logs.append)
        self.assertEqual(store, tp.empty_store())
        self.assertEqual(len(logs), 1)
        self.assertIn(u'corrupt', logs[0])
        self.assertTrue(glob.glob(path + u'.corrupt_*'))

    def test_invalid_schema_backup(self):
        path = self._path()
        logs = []
        with open(path, 'wb') as f:
            f.write(json.dumps({u'tanks': []}).encode('utf-8'))
        store = tp.load_store(path, log_callback=logs.append)
        self.assertEqual(store, tp.empty_store())
        self.assertTrue(logs)
        self.assertTrue(glob.glob(path + u'.corrupt_*'))

    def test_migrate_v1_schema(self):
        path = self._path()
        legacy = {
            u'v': 1,
            u'tanks': {u'11': {u'battles': 20, u'damage_avg': 1200.0}},
        }
        with open(path, 'wb') as f:
            f.write(json.dumps(legacy).encode('utf-8'))
        store = tp.load_store(path)
        self.assertEqual(store[u'schema_version'], tp.SCHEMA_VERSION)
        self.assertEqual(store[u'tanks'][u'11'][u'battles'], 20)

    def test_reject_negative_and_unknown_cd(self):
        raw = {
            u'schema_version': tp.SCHEMA_VERSION,
            u'tanks': {
                u'abc': {u'battles': 10, u'damage_avg': 1000.0},
                u'2': {u'battles': -5, u'damage_avg': 1000.0},
                u'3': {u'battles': 8, u'damage_avg': -1.0, u'survival_rate': 150.0},
            },
        }
        store = tp.validate_store(raw)
        self.assertNotIn(u'abc', store[u'tanks'])
        self.assertNotIn(u'2', store[u'tanks'])
        row = store[u'tanks'][u'3']
        self.assertEqual(row[u'battles'], 8)
        self.assertIsNone(row.get(u'damage_avg'))
        self.assertEqual(row.get(u'survival_rate'), 100.0)

    def test_atomic_save_and_no_tmp_left(self):
        path = self._path()
        store, _ = tp.ensure_baseline(tp.empty_store(), 5, _snap(5, 30))
        self.assertTrue(tp.save_store_atomic(path, store))
        self.assertFalse(os.path.isfile(path + u'.tmp'))
        loaded = tp.load_store(path)
        self.assertEqual(loaded[u'tanks'][u'5'][u'battles'], 30)

    def test_reset_keeps_other_tanks(self):
        store = tp.empty_store()
        store, _ = tp.ensure_baseline(store, 1, _snap(1, 100, damage_avg=1600))
        store, _ = tp.ensure_baseline(store, 2, _snap(2, 50, damage_avg=900))
        store, _ = tp.reset_baseline(store, 1, _snap(1, 120, damage_avg=1700))
        self.assertEqual(store[u'tanks'][u'1'][u'battles'], 120)
        self.assertEqual(store[u'tanks'][u'2'][u'battles'], 50)
        self.assertTrue(store[u'tanks'][u'1'].get(u'just_reset'))

    def test_trim_oldest_baselines(self):
        store = tp.empty_store()
        tanks = {}
        for i in xrange(tp.MAX_TANK_BASELINES + 3):
            tanks[unicode(i + 1)] = {
                u'battles': 10,
                u'baseline_ts': i + 1,
                u'damage_avg': 1000.0,
            }
        store[u'tanks'] = tanks
        trimmed = tp.validate_store(store)
        self.assertEqual(len(trimmed[u'tanks']), tp.MAX_TANK_BASELINES)
        self.assertNotIn(u'1', trimmed[u'tanks'])
        self.assertNotIn(u'2', trimmed[u'tanks'])
        self.assertNotIn(u'3', trimmed[u'tanks'])
        self.assertIn(unicode(tp.MAX_TANK_BASELINES + 3), trimmed[u'tanks'])

    def test_recover_after_corrupt_then_save(self):
        path = self._path()
        with open(path, 'wb') as f:
            f.write(b'not-json')
        self.assertEqual(tp.load_store(path), tp.empty_store())
        store, _ = tp.ensure_baseline(tp.empty_store(), 9, _snap(9, 44))
        self.assertTrue(tp.save_store_atomic(path, store))
        loaded = tp.load_store(path)
        self.assertEqual(loaded[u'tanks'][u'9'][u'battles'], 44)


if __name__ == '__main__':
    unittest.main(verbosity=2)
