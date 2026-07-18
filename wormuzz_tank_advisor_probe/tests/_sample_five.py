# -*- coding: utf-8 -*-
import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tests'))
from core import advisor_mvp as mvp
from test_advisor_mvp import _report


def dump(name, **kw):
    r = _report(**kw)
    r[u'fields'] = dict(r.get(u'fields') or {})
    r[u'fields'][u'user_name'] = {u'status': u'ok', u'value': name}
    m = mvp.compose_advisor_mvp(r)
    print('====', name.encode('utf-8'))
    print(mvp.format_dialog_message(m).encode('utf-8'))
    print('')


dump(u'Strv S1')
dump(
    u'M4A1 Revalorise',
    vehicle_class=u'TD',
    fields={
        u'user_name': {u'status': u'ok', u'value': u'M4A1 Revalorise'},
        u'vehicle_class': {u'status': u'ok', u'value': u'TD'},
        u'compactDescr': {u'status': u'ok', u'value': 2},
    },
    setup_advice={
        u'archetype': u'mobile_support',
        u'archetype_confidence': u'partial',
        u'current_setup': {
            u'status': u'partially_matched',
            u'keep_categories': [u'stabilizer', u'rammer'],
            u'review_categories': [u'ventilation'],
        },
        u'presets': [{
            u'compatible': True, u'style': u'mobility',
            u'categories': [u'stabilizer', u'rammer', u'turbo'],
            u'changes_categories': [u'turbo'],
        }],
    },
    equipment_items=[
        {u'category': u'stabilizer', u'name': u'Вертикальный стабилизатор', u'id': u'stabilizer'},
        {u'category': u'rammer', u'name': u'Досылатель', u'id': u'rammer'},
        {u'category': u'ventilation', u'name': u'Улучшенная вентиляция', u'id': u'ventilation'},
    ],
    equipment_projections={
        u'primary': [{
            u'param': u'speed', u'current_value': 45, u'projected_value': 49,
            u'delta': 4, u'unit': u'км/ч', u'confidence': u'approx',
        }],
    },
)
dump(
    u'M47 Iron Arnie',
    vehicle_class=u'MT',
    fields={
        u'user_name': {u'status': u'ok', u'value': u'M47 Iron Arnie'},
        u'vehicle_class': {u'status': u'ok', u'value': u'MT'},
        u'compactDescr': {u'status': u'ok', u'value': 3},
    },
    vehicle_fit={
        u'status': u'ok', u'signal': u'mixed', u'confidence': u'reliable',
        u'selected_battles': 88,
        u'evidence_positive': [{u'metric': u'damage_avg', u'delta_pct': 9, u'side': u'positive'}],
        u'evidence_negative': [{u'metric': u'survival_rate', u'delta_pct': -8, u'side': u'negative'}],
    },
    setup_advice={
        u'archetype': u'mobile_support', u'archetype_confidence': u'partial',
        u'current_setup': {
            u'status': u'well_matched',
            u'keep_categories': [u'stabilizer', u'rammer', u'turbo'],
            u'review_categories': [],
        },
        u'presets': [{
            u'compatible': True, u'style': u'mobility',
            u'categories': [u'stabilizer', u'rammer', u'turbo'],
            u'changes_categories': [],
        }],
    },
    equipment_items=[
        {u'category': u'stabilizer', u'name': u'Вертикальный стабилизатор', u'id': u'stabilizer'},
        {u'category': u'rammer', u'name': u'Досылатель', u'id': u'rammer'},
        {u'category': u'turbo', u'name': u'Турбонагнетатель', u'id': u'turbocharger'},
    ],
)
dump(
    u'Projet Louis',
    vehicle_class=u'LT',
    fields={
        u'user_name': {u'status': u'ok', u'value': u'Projet Louis'},
        u'vehicle_class': {u'status': u'ok', u'value': u'LT'},
        u'compactDescr': {u'status': u'ok', u'value': 4},
    },
    setup_advice={
        u'archetype': u'passive_scout', u'archetype_confidence': u'confirmed',
        u'current_setup': {
            u'status': u'well_matched',
            u'keep_categories': [u'optics', u'exhaust', u'commander_vision'],
            u'review_categories': [],
        },
        u'presets': [{
            u'compatible': True, u'style': u'scout',
            u'categories': [u'optics', u'exhaust', u'commander_vision'],
            u'changes_categories': [],
        }],
    },
    equipment_items=[
        {u'category': u'optics', u'name': u'Просветлённая оптика', u'id': u'coatedOptics'},
        {u'category': u'exhaust', u'name': u'Малошумная система выхлопа', u'id': u'invis'},
        {u'category': u'commander_vision', u'name': u'Командирский обзорный прибор', u'id': u'cv'},
    ],
)
dump(
    u'AA160',
    vehicle_class=u'HT',
    fields={
        u'user_name': {u'status': u'ok', u'value': u'AA160'},
        u'vehicle_class': {u'status': u'ok', u'value': u'HT'},
        u'compactDescr': {u'status': u'ok', u'value': 5},
    },
    vehicle_fit={
        u'status': u'insufficient_data', u'signal': u'unknown',
        u'confidence': u'insufficient', u'selected_battles': 7,
        u'evidence_positive': [], u'evidence_negative': [],
    },
)
