# -*- coding: utf-8 -*-
"""MVP 0.2.25 actionable advice regression."""
from __future__ import print_function
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import advisor_mvp as mvp
from core import advisor_actionable as aa
from core import advisor_delta as ad
from core import equipment as eq


def _base_fields(name, vclass, cd):
    return {
        u'user_name': {u'status': u'ok', u'value': name},
        u'vehicle_class': {u'status': u'ok', u'value': vclass},
        u'compactDescr': {u'status': u'ok', u'value': cd},
    }


def _metric_row(metric, selected, median, delta_pct, peer_count=12, status=u'ok'):
    return {
        u'metric': metric, u'selected': selected, u'peer_median': median,
        u'delta_percent': delta_pct, u'delta_pct': delta_pct,
        u'peer_count': peer_count, u'status': status, u'relevant': True,
        u'percentile': 50,
    }


def _fit(battles, conf, pos, neg, cohort=u'primary_exact_tier'):
    return {
        u'status': u'mixed', u'signal': u'mixed', u'confidence': conf,
        u'selected_battles': battles, u'cohort': cohort,
        u'evidence_positive': [
            {u'metric': m, u'delta_pct': d, u'side': u'positive', u'relevant': True}
            for m, d in pos
        ],
        u'evidence_negative': [
            {u'metric': m, u'delta_pct': d, u'side': u'negative', u'relevant': True}
            for m, d in neg
        ],
        u'evidence_neutral': [],
    }


def _louis():
    return {
        u'event': u'vehicle_selected',
        u'fields': _base_fields(u'Projet Louis', u'LT', 59201),
        u'vehicle_class': u'LT',
        u'gun': {u'is_clip': True, u'clip_size': 8, u'loading_system': u'magazine'},
        u'equipment_slots': [
            {u'index': 0, u'installed': u'deluxCoatedOptics'},
            {u'index': 1, u'installed': u'additionalInvisibilityDevice_tier1'},
            {u'index': 2, u'installed': u'commandersView'},
        ],
        u'equipment_items': [
            {u'id': u'deluxCoatedOptics', u'name': u'Юстированная оптика',
             u'category': u'optics', u'special': True},
            {u'id': u'additionalInvisibilityDevice_tier1',
             u'name': u'Малошумная система выхлопа (Класс 1)', u'category': u'exhaust'},
            {u'id': u'commandersView', u'name': u'Командирский обзорный прибор',
             u'category': u'commander_vision'},
        ],
        u'equipment_name_map': {
            u'optics': u'Просветлённая оптика', u'exhaust': u'Малошумная система выхлопа',
            u'commander_vision': u'Командирский обзорный прибор',
            u'stabilizer': u'Стабилизатор вертикальной наводки',
        },
        u'effective_params': {u'reload': 18.0, u'view_range': 430, u'aiming_time': 1.6},
        u'setup_advice': {
            u'archetype': u'scout', u'archetype_confidence': u'confirmed',
            u'current_setup': {u'status': u'specialized'},
            u'presets': [],
        },
        u'vehicle_fit': {
            u'status': u'insufficient_data', u'signal': u'unknown',
            u'confidence': u'insufficient', u'selected_battles': 15,
            u'evidence_positive': [], u'evidence_negative': [],
        },
        u'player_baseline': {u'metrics': []},
        u'consumables_advice': {u'current_profile': u'balanced_safe'},
        u'crew_model': {u'status': u'ok', u'members': []},
        u'compatible_equipment': [
            {u'category': c, u'compatible': True} for c in (
                u'optics', u'exhaust', u'commander_vision', u'stabilizer', u'rammer')
        ],
    }


def _bourrasque():
    return {
        u'event': u'vehicle_selected',
        u'fields': _base_fields(u'Bat.-Châtillon Bourrasque', u'MT', 60225),
        u'vehicle_class': u'MT',
        u'gun': {u'is_clip': True, u'clip_size': 2, u'loading_system': u'magazine'},
        u'equipment_slots': [
            {u'index': 0, u'installed': u'trophyUpgradedCoatedOptics'},
            {u'index': 1, u'installed': u'improvedVentilation_tier2'},
            {u'index': 2, u'installed': u'aimingStabilizer_tier1'},
        ],
        u'equipment_items': [
            {u'id': u'trophyUpgradedCoatedOptics', u'name': u'Трофейная оптика',
             u'category': u'optics', u'special': True},
            {u'id': u'improvedVentilation_tier2', u'name': u'Улучшенная вентиляция',
             u'category': u'ventilation'},
            {u'id': u'aimingStabilizer_tier1', u'name': u'Стабилизатор вертикальной наводки',
             u'category': u'stabilizer'},
        ],
        u'equipment_name_map': {
            u'optics': u'Просветлённая оптика', u'ventilation': u'Улучшенная вентиляция',
            u'stabilizer': u'Стабилизатор вертикальной наводки',
            u'rammer': u'Орудийный досылатель', u'turbo': u'Турбонагнетатель',
            u'aiming_drives': u'Усиленные приводы наводки',
        },
        u'effective_params': {
            u'reload': 22.0, u'aiming_time': 3.5, u'view_range': 400, u'speed': 45,
        },
        u'setup_advice': {
            u'archetype': u'clip_support', u'archetype_confidence': u'partial',
            u'current_setup': {u'status': u'partially_matched'},
            u'presets': [{
                u'compatible': True, u'style': u'mobile',
                u'categories': [u'ventilation', u'stabilizer', u'turbo'],
                u'changes_categories': [u'turbo'],
            }],
        },
        u'vehicle_fit': _fit(31, u'limited', [
            (u'assist_avg', 61.1), (u'frags_avg', 41.7), (u'spotted_avg', 52.3),
        ], [
            (u'damage_avg', -5.9), (u'survival_rate', -9.9),
        ]),
        u'player_baseline': {u'metrics': [
            _metric_row(u'damage_avg', 1117.7, 1188.2, -5.9),
            _metric_row(u'assist_avg', 478.8, 297.2, 61.1),
            _metric_row(u'frags_avg', 1.1, 0.77, 41.7),
            _metric_row(u'survival_rate', 29.0, 32.2, -9.9),
        ]},
        u'consumables_advice': {u'current_profile': u'specialized_performance'},
        u'crew_model': {
            u'status': u'ok',
            u'members': [
                {u'primary_role_id': u'commander', u'primary_role_ru': u'Командир',
                 u'vehicle_match_status': u'native',
                 u'current_skill_id': u'camouflage', u'current_skill_progress': 99},
            ],
        },
        u'compatible_equipment': [
            {u'category': c, u'compatible': True}
            for c in (u'ventilation', u'stabilizer', u'turbo', u'optics', u'aiming_drives')
        ] + [
            {u'category': u'rammer', u'compatible': False,
             u'reason': u'all_standard_incompatible', u'api_compatible': False},
        ],
    }


def _obj274():
    return {
        u'event': u'vehicle_selected',
        u'fields': _base_fields(u'Объект 274а', u'MT', 32257),
        u'vehicle_class': u'MT',
        u'gun': {u'is_clip': False, u'reload_time': 9.0},
        u'equipment_slots': [
            {u'index': 0, u'installed': u'improvedVentilation_tier2'},
            {u'index': 1, u'installed': u'aimingStabilizer_tier1'},
            {u'index': 2, u'installed': u'tankRammer_tier2'},
        ],
        u'equipment_items': [
            {u'id': u'improvedVentilation_tier2', u'name': u'Улучшенная вентиляция',
             u'category': u'ventilation'},
            {u'id': u'aimingStabilizer_tier1', u'name': u'Стабилизатор вертикальной наводки',
             u'category': u'stabilizer'},
            {u'id': u'tankRammer_tier2', u'name': u'Орудийный досылатель',
             u'category': u'rammer'},
        ],
        u'equipment_name_map': {
            u'ventilation': u'Улучшенная вентиляция',
            u'stabilizer': u'Стабилизатор вертикальной наводки',
            u'rammer': u'Орудийный досылатель',
            u'turbo': u'Турбонагнетатель',
            u'optics': u'Просветлённая оптика',
            u'aiming_drives': u'Усиленные приводы наводки',
        },
        u'effective_params': {u'reload': 9.0, u'aiming_time': 2.7, u'speed': 50, u'view_range': 380},
        u'setup_advice': {
            u'archetype': u'mobile_support', u'archetype_confidence': u'partial',
            u'current_setup': {u'status': u'well_matched'},
            u'presets': [],
        },
        u'vehicle_fit': _fit(25, u'limited', [
            (u'survival_rate', 25.2),
        ], [
            (u'assist_avg', -44.7), (u'frags_avg', -13.7),
        ]),
        u'player_baseline': {u'metrics': [
            _metric_row(u'damage_avg', 1187.2, 1186.0, 0.1),
            _metric_row(u'survival_rate', 40.0, 31.9, 25.2),
            _metric_row(u'assist_avg', 186.6, 337.6, -44.7),
            _metric_row(u'frags_avg', 0.68, 0.79, -13.7),
        ]},
        u'consumables_advice': {u'current_profile': u'balanced_safe'},
        u'crew_model': {
            u'status': u'ok',
            u'members': [
                {u'primary_role_id': u'commander', u'primary_role_ru': u'Командир',
                 u'vehicle_match_status': u'trained_for_other'},
                {u'primary_role_id': u'loader', u'primary_role_ru': u'Заряжающий',
                 u'vehicle_match_status': u'native',
                 u'current_skill_id': u'loader_melee', u'current_skill_progress': 66},
            ],
        },
        u'compatible_equipment': [
            {u'category': c, u'compatible': True}
            for c in (u'ventilation', u'stabilizer', u'rammer', u'optics', u'turbo', u'aiming_drives')
        ],
    }


class TestActionable023(unittest.TestCase):

    def test_01_high_assist_low_damage(self):
        r = _bourrasque()
        text = mvp.format_dialog_message(mvp.compose_advisor_mvp(r))
        self.assertIn(u'Сильная сторона', text)
        self.assertIn(u'помощ', text.lower())
        self.assertIn(u'Главная проблема', text)
        self.assertIn(u'урон', text.lower())

    def test_02_high_damage_low_survival(self):
        r = _obj274()
        r[u'vehicle_fit'] = _fit(60, u'reliable', [(u'damage_avg', 20)], [(u'survival_rate', -25)])
        text = mvp.format_dialog_message(mvp.compose_advisor_mvp(r))
        self.assertIn(u'выживаем', text.lower())
        self.assertIn(u'Главные действия', text)

    def test_03_high_survival_low_damage(self):
        r = _obj274()
        r[u'vehicle_fit'] = _fit(60, u'reliable', [(u'survival_rate', 25)], [(u'damage_avg', -18)])
        text = mvp.format_dialog_message(mvp.compose_advisor_mvp(r))
        self.assertIn(u'урон', text.lower())
        self.assertTrue(u'осторож' in text.lower() or u'реализ' in text.lower() or u'позиц' in text.lower())

    def test_04_low_accuracy_sniper(self):
        r = _obj274()
        r[u'vehicle_class'] = u'TD'
        r[u'fields'][u'vehicle_class'][u'value'] = u'TD'
        r[u'setup_advice'][u'archetype'] = u'sniper'
        r[u'vehicle_fit'] = _fit(55, u'reliable', [(u'damage_avg', 10)], [(u'hit_rate', -22)])
        text = mvp.format_dialog_message(mvp.compose_advisor_mvp(r))
        self.assertTrue(u'сведен' in text.lower() or u'точн' in text.lower() or u'улучшить' in text.lower())

    def test_05_low_scouting_lt(self):
        r = _louis()
        r[u'vehicle_fit'] = _fit(40, u'limited', [(u'survival_rate', 5)], [
            (u'assist_avg', -30), (u'spotted_avg', -25)])
        text = mvp.format_dialog_message(mvp.compose_advisor_mvp(r))
        self.assertIn(u'развед', text.lower())

    def test_06_strong_multi_metric_fit(self):
        r = _bourrasque()
        r[u'vehicle_fit'] = _fit(60, u'reliable', [
            (u'assist_avg', 40), (u'frags_avg', 30), (u'damage_avg', 15)], [])
        m = mvp.compose_advisor_mvp(r)
        self.assertTrue(u'Подходит' in m.get(u'fit_text_ru', u'') or u'подходит' in m.get(u'fit_text_ru', u'').lower())

    def test_07_multiple_negative_core(self):
        r = _obj274()
        r[u'vehicle_fit'] = _fit(80, u'reliable', [], [
            (u'damage_avg', -20), (u'frags_avg', -18), (u'survival_rate', -15)])
        m = mvp.compose_advisor_mvp(r)
        self.assertIn(u'тяжелее', m.get(u'fit_text_ru', u'').lower())

    def test_08_battles_under_20(self):
        text = mvp.format_dialog_message(mvp.compose_advisor_mvp(_louis()))
        self.assertIn(u'мало боёв', text.lower())
        self.assertIn(u'15', text)
        self.assertNotIn(u'Подходит вам.', text)
        self.assertNotIn(u'не для вас', text.lower())

    def test_09_battles_20_49_cautious(self):
        m = mvp.compose_advisor_mvp(_bourrasque())
        fit = m.get(u'fit_text_ru', u'').lower()
        self.assertTrue(u'скорее' in fit or u'неоднознач' in fit or u'стиля' in fit)

    def test_10_reliable_50_plus(self):
        r = _bourrasque()
        r[u'vehicle_fit'] = _fit(60, u'reliable', [
            (u'assist_avg', 40), (u'frags_avg', 25)], [(u'damage_avg', -6)])
        m = mvp.compose_advisor_mvp(r)
        self.assertTrue(len(m.get(u'fit_text_ru') or u'') > 5)

    def test_11_no_meaningful_weakness(self):
        r = _bourrasque()
        r[u'vehicle_fit'] = _fit(60, u'reliable', [
            (u'assist_avg', 40), (u'damage_avg', 20), (u'frags_avg', 15)], [])
        text = mvp.format_dialog_message(mvp.compose_advisor_mvp(r))
        self.assertTrue(
            u'слабого показателя не найдено' in text.lower() or u'Что улучшить' not in text)

    def test_12_equipment_gain_and_loss(self):
        signed = ad.project_swap_signed(
            {u'reload': 9.0, u'view_range': 430, u'aiming_time': 2.0},
            u'optics', u'rammer')
        sides = set(e.get(u'side') for e in signed)
        self.assertIn(u'gain', sides)
        # optics→rammer may only gain reload if view loss needs optics remove
        signed2 = ad.project_swap_signed(
            {u'reload': 9.0, u'view_range': 430}, u'optics', u'rammer')
        gains = [e for e in signed2 if e.get(u'side') == u'gain']
        losses = [e for e in signed2 if e.get(u'side') == u'loss']
        self.assertTrue(gains)
        self.assertTrue(losses)
        g = ad.format_signed_delta_bullet(gains[0])
        l = ad.format_signed_delta_bullet(losses[0])
        self.assertTrue(g.startswith(u'+'))
        self.assertTrue(l.startswith(u'-'))

    def test_13_equipment_without_delta_suppressed(self):
        r = _obj274()
        # force weakness that wants rotation with no formula in params
        r[u'vehicle_fit'] = _fit(40, u'limited', [(u'survival_rate', 10)], [(u'damage_avg', -15)])
        r[u'effective_params'] = {}  # no numbers
        text = mvp.format_dialog_message(mvp.compose_advisor_mvp(r))
        # should not invent fake seconds
        self.assertNotIn(u'→', text.split(u'Оборудование')[-1] if u'Оборудование' in text else u'')

    def test_14_setup_matches_style_no_change(self):
        text = mvp.format_all_dialog_text(mvp.compose_advisor_mvp(_louis()))
        self.assertIn(u'Оборудование', text)
        self.assertTrue(u'оставить' in text.lower() or u'не нужно' in text.lower())

    def test_15_mixed_tier_no_absolute_target(self):
        r = _louis()
        r[u'vehicle_fit'] = _fit(40, u'limited', [(u'survival_rate', 5)], [(u'damage_avg', -10)],
                                 cohort=u'fallback_tier_band')
        r[u'player_baseline'] = {u'metrics': [
            _metric_row(u'damage_avg', 700, 900, -20, status=u'tier_mixed_not_comparable'),
        ]}
        text = mvp.format_dialog_message(mvp.compose_advisor_mvp(r))
        # should not show fake absolute damage target from mixed tier
        self.assertNotIn(u'Ориентир по средний урон: сейчас 700', text)

    def test_16_win_rate_alone_no_verdict(self):
        fit = {
            u'selected_battles': 40, u'confidence': u'limited', u'cohort': u'primary_exact_tier',
            u'evidence_positive': [
                {u'metric': u'win_rate', u'delta_pct': 30, u'side': u'positive'},
            ],
            u'evidence_negative': [],
        }
        key, txt = aa.build_fit_verdict(fit, u'universal_mt', u'MT')
        self.assertNotIn(u'Подходит вам.', txt)

    def test_17_bourrasque_runtime(self):
        m = mvp.compose_advisor_mvp(_bourrasque())
        text = mvp.format_all_dialog_text(m)
        overview = mvp.format_dialog_message(m)
        self.assertIn(u'магазинный танк поддержки', overview.lower())
        self.assertIn(u'Подходит ли вам', overview)
        self.assertIn(u'Главные действия', overview)
        self.assertNotIn(u'досылател', text.lower())
        self.assertNotIn(u'Орудийный досылатель', text)
        # valuable equipment: named swap with numbers OR keep-with-why
        eq = text.split(u'Оборудование')[-1]
        self.assertTrue(
            (u'привод' in eq.lower() and (u'+' in eq or u'−' in eq or u'-' in eq))
            or aa._KEEP_SET_MSG in eq
            or u'не нужно' in eq.lower(),
            msg=eq.encode('utf-8'))
        self.assertNotEqual(overview, mvp.format_dialog_message(mvp.compose_advisor_mvp(_louis())))

    def test_18_louis_runtime(self):
        m = mvp.compose_advisor_mvp(_louis())
        text = mvp.format_all_dialog_text(m)
        overview = mvp.format_dialog_message(m)
        self.assertIn(u'магазинный разведчик', overview.lower())
        self.assertIn(u'мало боёв', overview.lower())
        self.assertIn(u'15', overview)
        self.assertIn(u'Главные действия', overview)
        self.assertTrue(
            aa._KEEP_SET_MSG in text or u'комплект устраивает' in text,
            msg=text.encode('utf-8'))
        self.assertTrue(
            u'после 20' in overview.lower() or u'не менее 20' in overview.lower())
        self.assertNotIn(u'Подходит вам.', overview)

    def test_19_obj274_runtime(self):
        overview = mvp.format_dialog_message(mvp.compose_advisor_mvp(_obj274()))
        self.assertIn(u'Подходит ли вам', overview)
        self.assertIn(u'Главные действия', overview)
        # not Bourrasque copy
        self.assertNotIn(u'магазинный танк поддержки', overview.lower())
        self.assertNotEqual(
            overview,
            mvp.format_dialog_message(mvp.compose_advisor_mvp(_bourrasque())))

    def test_20_ui_has_direct_sections(self):
        for r in (_louis(), _bourrasque(), _obj274()):
            m = mvp.compose_advisor_mvp(r)
            overview = mvp.format_dialog_message(m)
            detail_eq = mvp.format_dialog_message(m, mvp.UI_MODE_DETAIL, 0)
            self.assertIn(u'Роль:', overview)
            self.assertIn(u'Подходит ли вам:', overview)
            self.assertIn(u'Главные действия', overview)
            self.assertIn(u'1/4 Оборудование', detail_eq)
            self.assertIn(u'Оборудование:', detail_eq)

    def test_21_no_empty_generic(self):
        for r in (_louis(), _bourrasque(), _obj274()):
            text = mvp.format_dialog_message(mvp.compose_advisor_mvp(r))
            self.assertNotIn(u'Текущая сборка подходит танку. Менять оборудование не обязательно.', text)
            self.assertNotIn(u'другое оборудование', text.lower())

    def test_22_context_menu_hotkey(self):
        path = os.path.join(
            ROOT, 'src', 'res', 'scripts', 'client', 'gui', 'mods',
            'mod_wormuzz_tank_advisor.py',
        )
        raw = open(path, 'rb').read()
        self.assertIn(b'wormuzzTankAdvisor', raw)
        self.assertIn(b'VehicleContextMenuHandler', raw)
        self.assertIn(b'CTRL+SHIFT+A', raw)
        self.assertIn(b'0.2.41', raw)

    def test_23_readonly_scan(self):
        path = os.path.join(ROOT, 'core', 'advisor_actionable.py')
        raw = open(path, 'rb').read()
        for bad in (b'write(', b'os.remove', b'shutil.rmtree', b'open(path, \'w\''):
            self.assertNotIn(bad, raw)

    def test_24_skill_ru_still(self):
        self.assertEqual(mvp._skill_display_name(u'camouflage', u'camouflage'), u'Маскировка')
        self.assertEqual(mvp._skill_display_name(u'loader_melee', None), u'Ближний бой')

    def test_25_meta_version(self):
        meta = open(os.path.join(ROOT, 'src', 'meta.xml'), 'rb').read()
        self.assertIn(b'0.2.41', meta)

    def test_26_rammer_veto_magazine_compat_false(self):
        r = {u'gun': {u'is_clip': True, u'clip_size': 2, u'loading_system': u'magazine'},
             u'compatible_equipment': [{u'category': u'rammer', u'compatible': False}]}
        veto, reason, conflict = aa.rammer_hard_veto(r)
        self.assertTrue(veto)
        self.assertFalse(conflict)
        self.assertFalse(aa.family_allowed_for_install(r, u'rammer'))

    def test_27_rammer_veto_false_compatible_true_mock(self):
        r = {u'gun': {u'is_clip': True, u'clip_size': 2, u'loading_system': u'magazine'},
             u'compatible_equipment': [{u'category': u'rammer', u'compatible': True}]}
        veto, reason, conflict = aa.rammer_hard_veto(r)
        self.assertTrue(veto)
        self.assertTrue(conflict)
        self.assertFalse(aa.family_allowed_for_install(r, u'rammer'))

    def test_28_rammer_veto_clip_size(self):
        r = {u'gun': {u'clip_size': 2, u'is_clip': False, u'loading_system': u'single_shot'},
             u'compatible_equipment': [{u'category': u'rammer', u'compatible': True}]}
        veto, _, _ = aa.rammer_hard_veto(r)
        self.assertTrue(veto)
        self.assertFalse(aa.family_allowed_for_install(r, u'rammer'))

    def test_29_rammer_veto_autoreloader(self):
        r = {u'gun': {u'loading_system': u'autoreloader', u'clip_size': 1},
             u'compatible_equipment': [{u'category': u'rammer', u'compatible': True}]}
        veto, _, _ = aa.rammer_hard_veto(r)
        self.assertTrue(veto)

    def test_30_rammer_allowed_single_shot(self):
        r = {u'gun': {u'is_clip': False, u'clip_size': 1, u'loading_system': u'single_shot'},
             u'compatible_equipment': [{u'category': u'rammer', u'compatible': True}]}
        veto, _, _ = aa.rammer_hard_veto(r)
        self.assertFalse(veto)
        self.assertTrue(aa.family_allowed_for_install(r, u'rammer'))

    def test_31_bourrasque_no_rammer_gain_loss(self):
        r = _bourrasque()
        m = mvp.compose_advisor_mvp(r)
        text = mvp.format_all_dialog_text(m)
        self.assertNotIn(u'досылател', text.lower())
        weak = {u'metric': u'damage_avg', u'text': u'x'}
        lines = aa.build_equipment_set_advice(r, u'clip_support')
        blob = u' '.join(lines).lower()
        self.assertNotIn(u'досылател', blob)
        self.assertNotIn(u'rammer', blob)
        self.assertTrue(
            u'компромисс' in blob or aa._KEEP_SET_MSG.lower() in blob
            or (u'привод' in blob and u'+' in blob),
            msg=blob.encode('utf-8'))
        self.assertIn(u'Главные действия', text)
        self.assertTrue(u'Ориентир' in text or u'ориентир' in text)

    def test_32_bourrasque_diag_line(self):
        r = _bourrasque()
        veto, reason, conflict = aa.rammer_hard_veto(r)
        gun = r[u'gun']
        row = aa._compat_row(r, u'rammer')
        self.assertEqual(gun.get(u'clip_size'), 2)
        self.assertTrue(gun.get(u'is_clip'))
        self.assertEqual(row.get(u'compatible'), False)
        self.assertTrue(veto)
        self.assertFalse(conflict)
        r2 = dict(r)
        r2[u'compatible_equipment'] = [
            {u'category': u'rammer', u'compatible': True}]
        v2, _, c2 = aa.rammer_hard_veto(r2)
        self.assertTrue(v2 and c2)

    def test_33_louis_obj274_no_regression(self):
        louis = mvp.format_dialog_message(mvp.compose_advisor_mvp(_louis()))
        self.assertIn(u'магазинный разведчик', louis.lower())
        self.assertNotIn(u'досылател', louis.lower())
        obj = mvp.format_dialog_message(mvp.compose_advisor_mvp(_obj274()))
        self.assertIn(u'Подходит ли вам', obj)
        self.assertNotIn(u'магазинный танк поддержки', obj.lower())

    def test_34_runtime_slot_installed_item_id(self):
        """Stage0D slots use installed_item_id — must not say slots unread."""
        r = _bourrasque()
        r[u'equipment_slots'] = [
            {u'slot_index': 0, u'installed_item_id': u'trophyUpgradedCoatedOptics'},
            {u'slot_index': 1, u'installed_item_id': u'improvedVentilation_tier2'},
            {u'slot_index': 2, u'installed_item_id': u'aimingStabilizer_tier1'},
        ]
        text = mvp.format_all_dialog_text(mvp.compose_advisor_mvp(r))
        self.assertNotIn(u'Слоты оборудования не прочитаны', text)
        self.assertTrue(
            u'Рекомендуемый комплект' in text or u'Компромиссный' in text
            or aa._KEEP_SET_MSG in text,
            msg=text.encode('utf-8'))
        occ = [s for s in aa._installed_slots(r) if s.get(u'occupied')]
        self.assertEqual(len(occ), 3)

    def test_35_no_tankovat_phrases_ru_ui(self):
        """Forbidden slang: танковете / танкуете урон / танкование урона."""
        forbidden = (
            u'танковете', u'танкуете урон', u'танкование урона',
            u'танковать', u'танкует урон',
        )
        # Source scan (RU UI literals)
        for rel in (
            'core/advisor_actionable.py',
            'core/advisor_mvp.py',
            'src/res/scripts/client/gui/mods/wormuzz_tank_advisor/advisor_actionable.py',
            'src/res/scripts/client/gui/mods/wormuzz_tank_advisor/advisor_mvp.py',
        ):
            path = os.path.join(ROOT, *rel.split('/'))
            if not os.path.isfile(path):
                continue
            raw = open(path, 'rb').read().decode('utf-8', 'replace').lower()
            for bad in forbidden:
                self.assertNotIn(bad, raw, msg=u'%s in %s' % (bad, rel))
        # Runtime strength line for blocked
        fit = _fit(80, u'reliable', [(u'blocked_avg', 36.2)], [])
        strengths = aa.pick_strengths(fit, u'ht_front', 2)
        blob = u' '.join(s[u'text'] for s in strengths).lower()
        for bad in forbidden:
            self.assertNotIn(bad, blob)
        self.assertTrue(any(
            u'эффективно используете броню' in s[u'text'].lower()
            and u'выше, чем на похожих танках' in s[u'text'].lower()
            for s in strengths
        ), msg=[s[u'text'] for s in strengths])

    def test_36_field_mods_debug_only_not_in_dialog(self):
        r = _louis()
        r[u'pp_effects'] = {
            u'pairs': [{
                u'pair_index': 2,
                u'unlock_state': u'available',
                u'left': {
                    u'effects': [
                        {u'parameter': u'view_range', u'direction': u'improves'},
                        {u'parameter': u'concealment', u'direction': u'improves'},
                    ],
                },
                u'right': {
                    u'effects': [
                        {u'parameter': u'view_range', u'direction': u'worsens'},
                        {u'parameter': u'concealment', u'direction': u'worsens'},
                    ],
                },
            }],
        }
        model = mvp.compose_advisor_mvp(r)
        text = mvp.format_dialog_message(model)
        self.assertTrue(r.get(u'pp_effects'))
        self.assertNotIn(u'ПМ, пара', text)
        self.assertNotIn(u'левая сторона', text.lower())
        self.assertNotIn(u'правая сторона', text.lower())
        self.assertTrue(any(u'ПМ, пара' in ln for ln in (model.get(u'field_mod_summary') or [])))

    def test_37_field_mods_neutral_hidden(self):
        r = _louis()
        r[u'pp_effects'] = {
            u'pairs': [{
                u'pair_index': 1,
                u'unlock_state': u'available',
                u'left': {
                    u'effects': [
                        {u'parameter': u'view_range', u'direction': u'improves'},
                    ],
                },
                u'right': {
                    u'effects': [
                        {u'parameter': u'concealment', u'direction': u'improves'},
                    ],
                },
            }],
        }
        text = mvp.format_dialog_message(mvp.compose_advisor_mvp(r))
        self.assertNotIn(u'ПМ, пара', text)
        self.assertNotIn(u'явного преимущества', text)

    def test_38_field_mods_flag_off(self):
        r = _louis()
        r[u'pp_effects'] = {
            u'pairs': [{
                u'pair_index': 1,
                u'unlock_state': u'available',
                u'left': {
                    u'effects': [{u'parameter': u'view_range', u'direction': u'improves'}],
                },
                u'right': {
                    u'effects': [{u'parameter': u'view_range', u'direction': u'worsens'}],
                },
            }],
        }
        text = mvp.format_dialog_message(
            mvp.compose_advisor_mvp(r, {u'includeFieldModsAdvice': False}))
        self.assertNotIn(u'ПМ, пара', text)


if __name__ == '__main__':
    unittest.main(verbosity=2)
