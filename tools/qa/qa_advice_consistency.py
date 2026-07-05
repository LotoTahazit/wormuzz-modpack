# -*- coding: utf-8 -*-
"""QA Department — advice consistency matrix (Python 2.7)."""
from __future__ import print_function

import imp
import os

from qa_utils import QAResult, SG_SRC, setup_import_stubs


def _load_ac():
    setup_import_stubs()
    ac_path = os.path.join(
        SG_SRC, 'gui', 'mods', 'smart_guide', 'smart_coach', 'advice_consistency.py')
    return imp.load_source(
        'gui.mods.smart_guide.smart_coach.advice_consistency', ac_path)


def run_advice_qa():
    res = QAResult('advice')
    try:
        ac = _load_ac()
    except Exception as ex:
        res.fail('advice_consistency import: %s' % ex)
        return res
    for missed, label in ac.sanity_run_absurd_tests():
        if missed:
            res.fail('absurd not caught: %s' % label)
    try:
        ap_path = os.path.join(
            SG_SRC, 'gui', 'mods', 'smart_guide', 'smart_coach', 'action_permissions.py')
        ap = imp.load_source(
            'gui.mods.smart_guide.smart_coach.action_permissions', ap_path)
        for passed, label in ap.sanity_run_permission_tests():
            if not passed:
                res.fail('permission: %s' % label)
    except Exception as ex:
        res.warn('action_permissions tests skipped: %s' % ex)
    try:
        arb_path = os.path.join(
            SG_SRC, 'gui', 'mods', 'smart_guide', 'smart_coach', 'advice_arbiter.py')
        arb = imp.load_source(
            'gui.mods.smart_guide.smart_coach.advice_arbiter', arb_path)
        for missed, label in arb.sanity_run_arbiter_tests():
            if missed:
                res.fail('arbiter: %s' % label)
    except Exception as ex:
        res.warn('arbiter tests skipped: %s' % ex)
    _matrix_checks(res, ac)
    return res


def _matrix_checks(res, ac):
    snap_td = ac._snap_from_live({
        'class': 'td', 'vehicle_subrole': 'td_sniper', 'spotted_enemies': 2,
        'lit': False, 'allies_near': 2, 'support_available': True,
    }, 'td')
    txt = ac.td_subrole_battle_text('battle_team_spot', snap_td)
    if u'свету союзников' not in (txt or '').lower():
        res.fail('TD team_spot missing correct wording')
    bad = u'Дай свет команде прямо сейчас.'
    ok, _ = ac.check_absurd(bad, snap_td, ac.INTENT_SUPPORT_FIRE)
    if ok:
        res.fail('TD team_spot allowed give_light text')
    snap_spg = ac._snap_from_live({
        'class': 'spg', 'fired_recently': False, 'shots_same_pos': 0,
        'lit': False, 'enemy_spg_alive': True,
    }, 'spg')
    ok_intent, _, _ = ac.intent_allowed(ac.INTENT_SPG_CB_RISK, snap_spg)
    if ok_intent:
        res.fail('SPG CB risk allowed without shots')
    snap_lt = ac._snap_from_live({'class': 'lt', 'lit': False}, 'lt')
    bad_lt = u'САУ: после залпа смени клетку.'
    ok, _ = ac.check_absurd(bad_lt, snap_lt, ac.INTENT_ROLE_HINT)
    if ok:
        res.fail('LT allowed SPG phrasing')
