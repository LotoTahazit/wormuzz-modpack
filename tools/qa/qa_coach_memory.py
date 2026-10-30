# -*- coding: utf-8 -*-
"""QA Department — память тренера: старт, итоги, сглаживание, сброс, настройки (Python 2.7)."""
from __future__ import print_function

import imp
import os
import sys

from qa_utils import QAResult, SG_SRC, setup_import_stubs

_SC = os.path.join(SG_SRC, 'gui', 'mods', 'smart_guide', 'smart_coach')
_PKG = 'gui.mods.smart_guide.smart_coach.'


def _load(name):
    mod = sys.modules.get(_PKG + name)
    if mod is None:
        mod = imp.load_source(_PKG + name, os.path.join(_SC, name + '.py'))
        sys.modules[_PKG + name] = mod
    setattr(sys.modules[_PKG[:-1]], name, mod)
    return mod


def _check_unit(res, cm):
    failed = [label for missed, label in cm.sanity_run_memory_tests() if missed]
    for label in failed:
        res.fail('coach_memory: %s' % label)
    if not failed:
        res.note('coach_memory unit tests ok')


def _check_settings(res, st, cm):
    """Галочка по умолчанию вкл; круг меню при старте клиента её не гасит; кнопка сбрасывает память."""
    import shutil
    import tempfile
    sb = imp.load_source(_PKG + 'settings_bridge', os.path.join(_SC, 'settings_bridge.py'))
    sys.modules[_PKG + 'settings_bridge'] = sb
    sys.modules[_PKG[:-1]].settings_bridge = sb
    ui = imp.load_source(_PKG + 'settings_ui_modsapi_qa_mem', os.path.join(_SC, 'settings_ui_modsapi.py'))
    old_cfg, old_load, old_save, old_notify = st._cfg, st.load, sb.save, sb.notify
    notes = []
    tmpdir = tempfile.mkdtemp(prefix='wormuzz_qa_mem_ui_')
    try:
        st._cfg = st._validate({})
        st.load = lambda: st._cfg
        sb.save = lambda: True
        sb.notify = lambda text: notes.append(text) or True
        if not st.learn_from_battles():
            res.fail('learn_from_battles default is off')
        vals = ui._ui_values()
        if vals.get('learn_from_battles') is not True:
            res.fail('settings UI value learn_from_battles not true')
        sb.apply_ui_settings(vals, notify_user=False)
        if not st._cfg.get('learn_from_battles'):
            res.fail('startup round-trip disabled learn_from_battles')
        sb.apply_ui_settings(dict(vals, learn_from_battles=False), notify_user=False)
        if st.learn_from_battles():
            res.fail('UI cannot switch learn_from_battles off')
        cm.qa_set_learning(None)
        if cm.learning_enabled():
            res.fail('coach_memory ignores learn_from_battles=false')
        st._cfg['learn_from_battles'] = True
        if not cm.learning_enabled():
            res.fail('coach_memory off while learn_from_battles=true')
        cm.qa_set_path(os.path.join(tmpdir, 'smart_coach_memory.json'))
        cm.qa_reset_state()
        cm.qa_record('malinovka', 'td', u'H3', [0.25, 0.75], [0.5, 0.9])
        cm.save()
        ui._on_button_clicked('wormuzz.smart_guide', 'learn_from_battles', True)
        if cm.battles() or not os.path.isfile(os.path.join(tmpdir, 'smart_coach_memory.bak.json')):
            res.fail('reset button did not clear memory (backup missing)')
        elif not notes or u'сброшена' not in notes[-1]:
            res.fail('reset button: no user notice')
        ui._on_button_clicked('other.mod', 'learn_from_battles', True)
        if len(notes) != 1:
            res.fail('reset button reacts to another mod')
        res.note('settings: learn_from_battles toggle + reset button checked')
    finally:
        st._cfg, st.load, sb.save, sb.notify = old_cfg, old_load, old_save, old_notify
        cm.qa_set_learning(None)
        cm.qa_set_path(None)
        cm.qa_reset_state()
        shutil.rmtree(tmpdir, ignore_errors=True)


def run_memory_qa():
    res = QAResult('memory')
    try:
        setup_import_stubs()
        st = _load('settings')
        cm = _load('coach_memory')
    except Exception as ex:
        res.fail('coach_memory import: %s' % ex)
        return res
    try:
        _check_unit(res, cm)
    except Exception as ex:
        res.fail('coach_memory unit: %s' % ex)
    try:
        _check_settings(res, st, cm)
    except Exception as ex:
        res.fail('coach_memory settings: %s' % ex)
    return res
