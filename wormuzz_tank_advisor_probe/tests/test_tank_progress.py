# -*- coding: utf-8 -*-
"""TANK-PROGRESS-1 — local progress tracker (0.2.38)."""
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
from core import post_battle_refresh as pbr
from core import player_style_profile as psp
from core import advisor_mvp as mvp


def _snap(cd, battles, role=u'sniper', **kw):
    row = {
        u'int_cd': cd,
        u'vehicle_class': kw.pop(u'vehicle_class', u'TD'),
        u'level': kw.pop(u'level', 10),
        u'battles': battles,
        u'mode': u'random',
        u'dossier_ok': True,
        u'profile_role': role,
        u'role_status': psp.ROLE_STATUS_KNOWN,
        u'damage_avg': kw.pop(u'damage_avg', 1500.0),
        u'frags_avg': kw.pop(u'frags_avg', 0.9),
        u'assist_avg': kw.pop(u'assist_avg', 400.0),
        u'survival_rate': kw.pop(u'survival_rate', 32.0),
        u'blocked_avg': kw.pop(u'blocked_avg', 200.0),
        u'spotted_avg': kw.pop(u'spotted_avg', 1.0),
        u'win_rate': kw.pop(u'win_rate', 50.0),
    }
    row.update(kw)
    return row


class TestTankProgress038(unittest.TestCase):
    def test_baseline_saved_once(self):
        store = tp.empty_store()
        snap = _snap(1, 100, damage_avg=1600)
        store, c1 = tp.ensure_baseline(store, 1, snap)
        self.assertTrue(c1)
        store, c2 = tp.ensure_baseline(store, 1, _snap(1, 107, damage_avg=1850))
        self.assertFalse(c2)
        self.assertEqual(store[u'tanks'][u'1'][u'battles'], 100)
        self.assertEqual(store[u'tanks'][u'1'][u'damage_avg'], 1600.0)

    def test_pending_before_five_battles(self):
        store, _ = tp.ensure_baseline(tp.empty_store(), 1, _snap(1, 100))
        lines = tp.format_progress_lines(
            tp.build_progress_model(store, 1, _snap(1, 103), role=u'sniper'))
        self.assertEqual(lines, [u'Прогресс появится после ещё 2 боёв.'])

    def test_progress_after_five_plus(self):
        store, _ = tp.ensure_baseline(tp.empty_store(), 1, _snap(
            1, 100, damage_avg=1650, frags_avg=0.9, hit_rate=50, survival_rate=30))
        cur = _snap(1, 107, damage_avg=1848, frags_avg=1.1, hit_rate=50, survival_rate=30)
        model = tp.build_progress_model(store, 1, cur, role=u'sniper')
        lines = tp.format_progress_lines(model)
        self.assertEqual(model.get(u'status'), u'ok')
        self.assertEqual(model.get(u'new_battles'), 7)
        blob = u'\n'.join(lines)
        self.assertIn(u'За 7 новых боёв', blob)
        self.assertIn(u'1848', blob)
        self.assertIn(u'+12%', blob)
        self.assertIn(u'1.1', blob)
        self.assertIn(u'+22%', blob)
        self.assertIn(u'точность без заметного изменения', blob)

    def test_zero_and_negative_deltas(self):
        store, _ = tp.ensure_baseline(tp.empty_store(), 2, _snap(
            2, 50, damage_avg=2000, assist_avg=700, survival_rate=40))
        cur = _snap(2, 56, damage_avg=2000, assist_avg=700, survival_rate=40)
        blob = u'\n'.join(tp.format_progress_lines(
            tp.build_progress_model(store, 2, cur, role=u'sniper')))
        self.assertIn(u'без заметного изменения', blob)
        cur2 = _snap(2, 56, damage_avg=1700, assist_avg=560, survival_rate=35)
        blob2 = u'\n'.join(tp.format_progress_lines(
            tp.build_progress_model(store, 2, cur2, role=u'sniper')))
        self.assertIn(u'-15%', blob2)

    def test_role_relevant_metrics_scout(self):
        store, _ = tp.ensure_baseline(tp.empty_store(), 3, _snap(
            3, 80, role=u'scout', vclass=u'LT',
            assist_avg=500, spotted_avg=2.0, survival_rate=35, damage_avg=400))
        cur = _snap(3, 88, role=u'scout', vclass=u'LT',
                    assist_avg=620, spotted_avg=2.8, survival_rate=35, damage_avg=400)
        blob = u'\n'.join(tp.format_progress_lines(
            tp.build_progress_model(store, 3, cur, role=u'scout')))
        self.assertIn(u'помощь', blob)
        self.assertIn(u'засвет', blob)
        self.assertNotIn(u'средний урон', blob)

    def test_broken_json_safe(self):
        fd, path = tempfile.mkstemp(suffix='.json')
        os.close(fd)
        try:
            with open(path, 'wb') as f:
                f.write(b'{not json')
            self.assertEqual(tp.load_store(path), tp.empty_store())
        finally:
            os.remove(path)

    def test_store_has_no_pii(self):
        store, _ = tp.ensure_baseline(tp.empty_store(), 99, _snap(99, 20))
        raw = json.dumps(store)
        self.assertNotIn(u'nickname', raw.lower())
        self.assertNotIn(u'account', raw.lower())
        self.assertIn(u'"99"', raw)
        self.assertIn(u'battles', raw)

    def test_atomic_save(self):
        fd, path = tempfile.mkstemp(suffix='.json')
        os.close(fd)
        try:
            store, _ = tp.ensure_baseline(tp.empty_store(), 5, _snap(5, 30))
            self.assertTrue(tp.save_store_atomic(path, store))
            loaded = tp.load_store(path)
            self.assertEqual(loaded[u'tanks'][u'5'][u'battles'], 30)
        finally:
            if os.path.isfile(path):
                os.remove(path)
            tmp = path + u'.tmp'
            if os.path.isfile(tmp):
                os.remove(tmp)

    def test_reuse_post_battle_refresh(self):
        store = tp.empty_store()
        base = _snap(7, 40, damage_avg=1500, assist_avg=500)
        store, _ = tp.ensure_baseline(store, 7, base)
        after = dict(base)
        after[u'battles'] = 46
        after[u'damage_avg'] = 1700
        after[u'assist_avg'] = 590
        store2, model, lines, _created, _dirty = pbr.progress_after_resync(store, 7, after, role=u'sniper')
        self.assertEqual(store2[u'tanks'][u'7'][u'battles'], 40)
        self.assertIn(u'За 6 новых боёв', u'\n'.join(lines))
        self.assertEqual(model.get(u'status'), u'ok')

    def test_ui_page4_progress_block(self):
        report = {
            u'event': u'vehicle_selected',
            u'fields': {
                u'compactDescr': {u'status': u'ok', u'value': 1},
                u'vehicle_class': {u'status': u'ok', u'value': u'TD'},
                u'level': {u'status': u'ok', u'value': 10},
            },
            u'vehicle_class': u'TD',
            u'gun': {u'is_clip': False, u'loading_system': u'single_shot'},
            u'setup_advice': {
                u'archetype': u'sniper', u'archetype_confidence': u'partial',
                u'archetype_evidence': [],
            },
            u'vehicle_fit': {
                u'status': u'ok', u'signal': u'mixed', u'confidence': u'reliable',
                u'selected_battles': 50,
                u'evidence_positive': [],
                u'evidence_negative': [],
            },
            u'style_profile': {u'status': u'insufficient'},
            u'owned_vehicle_snaps': [],
            u'equipment_slots': [],
            u'compatible_equipment': [],
            u'tank_progress_lines': [
                u'За 7 новых боёв: средний урон 1850 (+12%), помощь 640 (+18%).',
            ],
        }
        model = mvp.compose_advisor_mvp(report)
        pages = (model.get(u'ui_pages') or {}).get(u'detail_pages') or []
        page4 = u'\n'.join((pages[3] or {}).get(u'lines') or [])
        self.assertIn(u'4/4 Прогресс и подбор', page4)
        self.assertIn(u'За 7 новых боёв', page4)
        self.assertLessEqual(len(model.get(u'progress_lines') or []), 3)

    def test_mod_static_hooks(self):
        src = open(MOD, 'rb').read()
        self.assertIn(b'tank_progress', src)
        self.assertIn(b'apply_single_vehicle_cache_refresh', src)
        self.assertIn(b'_extract_tank_progress', src)
        self.assertIn(b'tank_progress.json', src)


if __name__ == '__main__':
    unittest.main(verbosity=2)
