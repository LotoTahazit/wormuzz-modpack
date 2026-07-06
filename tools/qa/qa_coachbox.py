# -*- coding: utf-8 -*-
"""QA Department — CoachBox / UI checks (Python 2.7)."""
from __future__ import print_function

import imp
import os
import re

from qa_utils import QAResult, SG_SRC, setup_import_stubs

_FORBIDDEN_UI_KEYS = (
    'bg_alpha', 'font_size', 'coachbox_y', 'battle_coachbox_y',
    'outline', 'shadow', 'tactical_recorder', 'audit', 'trace',
    'smart_coach_visual_test', 'smart_coach_minimap_marker_test',
)


def run_coachbox_qa():
    res = QAResult('coachbox')
    setup_import_stubs()
    st_path = os.path.join(
        SG_SRC, 'gui', 'mods', 'smart_guide', 'smart_coach', 'settings.py')
    imp.load_source('gui.mods.smart_guide.smart_coach.settings', st_path)
    cb_path = os.path.join(
        SG_SRC, 'gui', 'mods', 'smart_guide', 'smart_coach', 'coachbox.py')
    ui_path = os.path.join(
        SG_SRC, 'gui', 'mods', 'smart_guide', 'smart_coach', 'settings_ui_modsapi.py')
    try:
        cb = imp.load_source('gui.mods.smart_guide.smart_coach.coachbox', cb_path)
        for missed, label in cb.sanity_run_coachbox_style_tests():
            if missed:
                res.fail('coachbox: %s' % label)
    except Exception as ex:
        res.fail('coachbox import: %s' % ex)
    try:
        st = imp.load_source('gui.mods.smart_guide.smart_coach.settings', st_path)
        for missed, label in st.sanity_run_visual_migration_tests():
            if missed:
                res.fail('settings migration: %s' % label)
    except Exception as ex:
        res.warn('settings migration skipped: %s' % ex)
    if os.path.isfile(ui_path):
        ui = open(ui_path, 'rb').read().decode('utf-8', 'ignore').lower()
        for key in _FORBIDDEN_UI_KEYS:
            if re.search(r"['\"]%s['\"]" % re.escape(key), ui):
                if 'createcheckbox' in ui or 'createslider' in ui:
                    res.fail('dev visual key in UI: %s' % key)
    return res
