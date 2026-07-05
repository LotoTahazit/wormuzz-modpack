# -*- coding: utf-8 -*-
"""QA Department — static source checks (Python 2.7)."""
from __future__ import print_function

import os
import re

from qa_utils import (
    QAResult, SG_SRC, SG_ROOT, read_text, read_bytes, list_py_files,
    smart_guide_version, grep_files, INSTALLER_DIR,
)

_FORBIDDEN_UI_KEYS = (
    'audit', 'trace', 'intent', 'evidence', 'score', 'confidence',
    'battle_coachbox_y', 'bg_alpha', 'font_size', 'tactical_recorder',
    'debug', 'developer', 'battle_advice_audit', 'battle_trace_logging',
)

_REQUIRED_UI_LABELS = (
    u'Личный тренер включён',
    u'Подсказки в бою',
    u'Разбор после боя',
    u'Совет по выбранному танку',
    u'Авто-совет при смене танка',
    u'Окно разбора после боя',
    u'Стиль подсказок',
)


def run_static_qa():
    res = QAResult('static')
    sg_py = list_py_files(os.path.join(SG_SRC, 'gui', 'mods', 'smart_guide'))
    for path in sg_py:
        rel = os.path.relpath(path, SG_ROOT)
        raw = read_bytes(path)
        txt = read_text(path)
        if re.search(r'(?<![a-zA-Z0-9_])f["\']', txt):
            res.fail('f-string in %s' % rel)
        if b'from dataclasses' in raw or b'import dataclasses' in raw:
            res.fail('dataclasses in %s' % rel)
        if b'from pathlib' in raw or b'import pathlib' in raw:
            res.fail('pathlib in %s' % rel)
        if b'eval(' in raw:
            res.fail('eval() in %s' % rel)
        if b'exec(' in raw:
            res.fail('exec() in %s' % rel)
        txt = read_text(path)
        if re.search(r'def\s+\w+\([^)]*:\s*\w+', txt):
            res.warn('possible type hint in %s' % rel)
    coachbox = os.path.join(SG_SRC, 'gui', 'mods', 'smart_guide', 'smart_coach', 'coachbox.py')
    if os.path.isfile(coachbox):
        cb = read_text(coachbox)
        for tag in ('<font', '</font>', '<b>', '</b>', '<br', '<br/>'):
            if tag in cb and 'coachbox' in coachbox:
                if tag in cb and '_strip_markup' not in cb and tag != '<br':
                    res.warn('HTML tag %s in coachbox source' % tag)
    common = os.path.join(SG_SRC, 'gui', 'mods', 'smart_guide', 'common.py')
    if not os.path.isfile(common):
        res.fail('common.py missing')
    elif "_VERSION = '" not in read_text(common):
        res.fail('common.VERSION missing')
    ui_path = os.path.join(
        SG_SRC, 'gui', 'mods', 'smart_guide', 'smart_coach', 'settings_ui_modsapi.py')
    if os.path.isfile(ui_path):
        ui = read_text(ui_path)
        if 'common.VERSION' not in ui:
            res.fail('UI version not from common.VERSION')
        for label in _REQUIRED_UI_LABELS:
            if label not in ui:
                res.warn('UI missing label: %s' % label.encode('utf-8'))
        low = ui.lower()
        for key in _FORBIDDEN_UI_KEYS:
            if key in low and 'createcheckbox' in low:
                if ("'%s'" % key) in ui or ('"%s"' % key) in ui:
                    res.fail('dev key in ModsSettingsAPI UI: %s' % key)
    settings_py = os.path.join(
        SG_SRC, 'gui', 'mods', 'smart_guide', 'smart_coach', 'settings.py')
    if os.path.isfile(settings_py):
        st = read_text(settings_py)
        for key in _FORBIDDEN_UI_KEYS:
            if re.search(r"['\"]%s['\"]" % re.escape(key), st):
                if 'default' in st[max(0, st.find(key) - 80):st.find(key) + 80].lower():
                    res.warn('dev default key in settings.py: %s' % key)
    res.note('Smart Coach version %s' % smart_guide_version())
    res.note('scanned %d py files' % len(sg_py))
    return res
