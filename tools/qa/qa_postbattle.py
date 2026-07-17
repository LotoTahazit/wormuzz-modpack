# -*- coding: utf-8 -*-
"""QA Department — postbattle / ledger / getStats (Python 2.7).

Ловит живые провалы, которые scenario-QA пропускает:
- getStats как объект без .get → урон 0
- пустой ledger при early leave → stub «цифры недоступны»
- unwrap personal / parse цифр
"""
from __future__ import print_function

import imp
import os
import sys
import tempfile

from qa_utils import QAResult, SG_SRC, setup_import_stubs


class _FakeStatsObj(object):
    """Как arena.statistics.getStats на актуальном клиенте — не dict."""

    def __init__(self, dmg=1529, frags=1, shots=8):
        self.damageDealt = dmg
        self.killCount = frags
        self.shotCount = shots


def _broken_dict_only_read(st):
    """Старый баг: считать что getStats всегда dict."""
    try:
        return int(st.get('damageDealt', 0) or 0)
    except Exception:
        return 0


def _load_common():
    setup_import_stubs()
    return sys.modules['gui.mods.smart_guide.common']


def _with_temp_ledger(common):
    tmp = tempfile.mkdtemp(prefix='wormuzz_pb_')
    path = os.path.join(tmp, 'battle_ledger.json')
    common._ledger_disk_path = lambda: path
    return path


def _reset_battle_state(common):
    common.clear_battle_ledger()
    common.clear_live_snapshot()
    try:
        common.clear_stashed_snapshot()
    except Exception:
        pass
    common._battle_ledger = None
    common._last_battle_veh = None
    try:
        common._last_arena_id = None
    except Exception:
        pass


def run_postbattle_qa():
    res = QAResult('postbattle')
    try:
        common = _load_common()
    except Exception as ex:
        res.fail('import common: %s' % ex)
        return res

    _with_temp_ledger(common)
    _reset_battle_state(common)

    # 1) Регрессия «object not dict» — без normalize QA обязан FAIL
    fake = _FakeStatsObj(1529, 1, 8)
    if _broken_dict_only_read(fake) != 0:
        res.fail('probe broken: dict-only read should return 0 on object')
    if not hasattr(common, 'normalize_battle_stats'):
        res.fail('normalize_battle_stats missing — getStats object → empty debrief')
        return res
    norm = common.normalize_battle_stats(fake)
    if int(norm.get('damageDealt') or 0) != 1529:
        res.fail('normalize_battle_stats drops object attrs (dmg=%s)' % norm.get('damageDealt'))
    if int(norm.get('killCount') or 0) != 1:
        res.fail('normalize_battle_stats drops killCount')

    # 2) live snap / ledger из объекта (не dict)
    _reset_battle_state(common)
    common.set_last_arena(424242)
    common.update_live_snapshot(fake, 555001)
    ledger = common.battle_ledger_blob()
    if not ledger or int(ledger.get('damageDealt') or 0) != 1529:
        res.fail('ledger empty after object getStats (got %s)' % ledger)
    snap = common.live_snapshot_blob()
    if not snap or int(snap.get('damageDealt') or 0) != 1529:
        res.fail('live_snapshot empty after object getStats')

    # 3) disk persist — переживает clear RAM
    common.clear_battle_ledger()
    common._battle_ledger = None
    restored = common.battle_ledger_blob()
    if not restored or int(restored.get('damageDealt') or 0) != 1529:
        res.fail('ledger disk restore failed (got %s)' % restored)

    # 4) unwrap / parse personal WG form
    raw = {
        'personal': {
            987654321: {
                'damageDealt': 2100,
                'killCount': 2,
                'shotCount': 12,
                'typeCompDescr': 555001,
            }
        }
    }
    personal = common.personal_battle_blob(raw)
    br = common.parse_battle_results(raw)
    if not personal or int(personal.get('damageDealt') or 0) != 2100:
        res.fail('personal_battle_blob failed on nested personal')
    if int(br.get('dmg') or 0) != 2100 or int(br.get('frags') or 0) != 2:
        res.fail('parse_battle_results failed dmg=%s fr=%s' % (
            br.get('dmg'), br.get('frags')))

    # 5) early leave: ledger → pending OK; empty → stub text
    _reset_battle_state(common)
    common.set_last_arena(777)
    common.stash_battle_vehicle(comp=555001, name=u'GSOR the TANK', tier=8)
    common.note_battle_ledger(1529, 1, 8, 555001, 777)
    blob = common.battle_ledger_blob()
    if not blob or int(blob.get('damageDealt') or 0) < 1:
        res.fail('note_battle_ledger did not store dmg')

    try:
        bc_path = os.path.join(
            SG_SRC, 'gui', 'mods', 'smart_guide', 'battle_coach.py')
        bc = imp.load_source('gui.mods.smart_guide.battle_coach_qa', bc_path)
        # свежий pending из ledger
        bc._pending = None
        bc._pending_arena = None
        bc._pending_source = None
        pend = bc._ensure_pending()
        if pend is None or bc._pending_source != 'ledger':
            res.fail('leave pending not from ledger (src=%s)' % bc._pending_source)
        elif int(pend.get('damageDealt') or 0) != 1529:
            res.fail('leave pending dmg wrong: %s' % pend.get('damageDealt'))
        else:
            res.note('leave→ledger pending dmg=1529')

        # stub без цифр
        _reset_battle_state(common)
        common.set_last_arena(778)
        common.stash_battle_vehicle(comp=555001, name=u'GSOR the TANK', tier=8)
        queued = []

        class _FakeUI(object):
            @staticmethod
            def queue_postbattle(text):
                queued.append(text)

        sc_pkg = sys.modules.get('gui.mods.smart_guide.smart_coach')
        if sc_pkg is None:
            sc_pkg = imp.new_module('gui.mods.smart_guide.smart_coach')
            sc_pkg.__path__ = [os.path.join(SG_SRC, 'gui', 'mods', 'smart_guide', 'smart_coach')]
            sys.modules['gui.mods.smart_guide.smart_coach'] = sc_pkg
        sc_pkg.ui_delivery = _FakeUI
        sys.modules['gui.mods.smart_guide.smart_coach.ui_delivery'] = _FakeUI

        ok = bc._queue_session_fallback()
        if not ok or not queued:
            res.fail('session fallback did not queue stub')
        else:
            text = queued[0]
            if u'цифры боя недоступны' not in text and u'ранний выход' not in text:
                res.fail('stub text missing early-exit marker: %s' % text)
            if u'GSOR' not in text:
                res.fail('stub missing tank name: %s' % text)
            else:
                res.note('early-leave stub text OK')
    except Exception as ex:
        res.fail('battle_coach leave checks: %s' % ex)

    # 6) read_arena_stats API must exist (else live ticks stay empty)
    if not hasattr(common, 'read_arena_stats'):
        res.fail('read_arena_stats missing — live ledger never fills')

    if not res.critical:
        res.note('postbattle gate: normalize+ledger+unwrap+leave')
    return res
