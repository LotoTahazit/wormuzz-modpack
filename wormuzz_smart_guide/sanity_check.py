# -*- coding: utf-8 -*-
"""Pre-build sanity-check Smart Coach v0.9.2 (py2.7)."""
from __future__ import print_function

import json
import os
import subprocess
import sys
import warnings
import zipfile

warnings.filterwarnings(
    'ignore', category=RuntimeWarning,
    message='.*Parent module .* not found while handling absolute import')

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'src')
FAILS = 0
_SG_STUBS = (
    'gui', 'gui.mods', 'gui.mods.smart_guide', 'gui.mods.smart_guide.smart_coach')


def _sg_client_root():
    return os.path.join(HERE, 'src', 'res', 'scripts', 'client')


def _ensure_sg_stubs(root=None):
    import imp
    root = root or _sg_client_root()
    if root not in sys.path:
        sys.path.insert(0, root)
    if 'BigWorld' not in sys.modules:
        bw = imp.new_module('BigWorld')
        bw.time = lambda: 0.0
        sys.modules['BigWorld'] = bw
    for stub in _SG_STUBS:
        parts = stub.split('.')
        if stub not in sys.modules:
            mod = imp.new_module(stub)
            mod.__path__ = [os.path.join(root, *parts)]
            mod.__package__ = stub
            sys.modules[stub] = mod
        elif not getattr(sys.modules[stub], '__path__', None):
            sys.modules[stub].__path__ = [os.path.join(root, *parts)]
        if len(parts) > 1:
            parent = sys.modules['.'.join(parts[:-1])]
            setattr(parent, parts[-1], sys.modules[stub])


def fail(msg):
    global FAILS
    FAILS += 1
    print('FAIL:', msg)


def ok(msg):
    print('OK:', msg)


def clean_src_pyc():
    removed = 0
    for root, _, files in os.walk(SRC):
        for name in files:
            if name.endswith('.pyc'):
                try:
                    os.remove(os.path.join(root, name))
                    removed += 1
                except Exception:
                    pass
    if removed:
        ok('auto-cleaned %d stale .pyc from src' % removed)


def check_version():
    path = os.path.join(SRC, 'res', 'scripts', 'client', 'gui', 'mods', 'smart_guide', 'common.py')
    with open(path, 'rb') as f:
        txt = f.read()
    if b"_VERSION = '0.9.55'" not in txt:
        fail('common.VERSION is not 0.9.55')
    else:
        ok('common.VERSION 0.9.55')
    if b'rec.getSurvivedBattles()' in txt:
        fail('common.py has bare getSurvivedBattles() call')
    elif b'_stats_survived_battles' not in txt:
        fail('common.py missing _stats_survived_battles helper')
    else:
        ok('vehicle_profile survived fallback')


def check_shipped_settings():
    path = os.path.join(SRC, 'res', 'configs', 'wormuzz', 'smart_coach_settings.json')
    with open(path, 'rb') as f:
        data = json.loads(f.read().decode('utf-8'))
    if data.get('legacy_random_hints') is not False:
        fail('shipped legacy_random_hints is not false')
    else:
        ok('shipped legacy_random_hints=false')
    if data.get('debug_rules') is not False:
        fail('shipped debug_rules is not false')
    else:
        ok('shipped debug_rules=false')
    if data.get('battle_hint_test_mode') is not False:
        fail('shipped battle_hint_test_mode is not false')
    else:
        ok('shipped battle_hint_test_mode=false')
    if data.get('battle_overlay_enabled') is not True:
        fail('shipped battle_overlay_enabled is not true')
    else:
        ok('shipped battle_overlay_enabled=true')
    if data.get('battle_hint_panel') is not False:
        fail('shipped battle_hint_panel is not false')
    else:
        ok('shipped battle_hint_panel=false')
    if data.get('battle_overlay_duplicate_to_panel') is not False:
        fail('shipped battle_overlay_duplicate_to_panel is not false')
    else:
        ok('shipped battle_overlay_duplicate_to_panel=false')
    if data.get('battle_overlay_safe_fallback') is not False:
        fail('shipped battle_overlay_safe_fallback is not false')
    else:
        ok('shipped battle_overlay_safe_fallback=false')
    if data.get('battle_coachbox_y') != 0.72 or data.get('battle_coachbox_text_color') != '#FFFFFF':
        fail('shipped coachbox not below reticle (0.72) or text not light')
    else:
        ok('shipped battle_coachbox_y=0.72, text #FFFFFF')
    if data.get('battle_overlay_backend') != 'text_gui':
        fail('shipped battle_overlay_backend is not text_gui')
    else:
        ok('shipped battle_overlay_backend=text_gui')
    if data.get('schema_version') != 3 or data.get('battle_minimap_only'):
        fail('shipped schema_version != 3 or battle_minimap_only on')
    else:
        ok('shipped schema_version=3, minimap_only off')
    if data.get('battle_advice_audit') is not False:
        fail('shipped battle_advice_audit is not false')
    else:
        ok('shipped battle_advice_audit=false')
    if data.get('battle_advice_style') != 'normal':
        fail('shipped battle_advice_style is not normal')
    else:
        ok('shipped battle_advice_style=normal')
    if data.get('battle_trace_logging') is not False:
        fail('shipped battle_trace_logging is not false')
    else:
        ok('shipped battle_trace_logging=false')
    if data.get('smart_coach_debug_log') is not False:
        fail('shipped smart_coach_debug_log is not false')
    else:
        ok('shipped smart_coach_debug_log=false')
    if int(data.get('battle_coachbox_font_size', 0)) < 24:
        fail('shipped battle_coachbox_font_size < 24')
    else:
        ok('shipped battle_coachbox_font_size>=24')
    if float(data.get('battle_coachbox_bg_alpha', 0)) < 0.82:
        fail('shipped battle_coachbox_bg_alpha < 0.82')
    else:
        ok('shipped battle_coachbox_bg_alpha>=0.82')
    if float(data.get('battle_coachbox_duration', 0)) < 5.0:
        fail('shipped battle_coachbox_duration < 5.0')
    else:
        ok('shipped battle_coachbox_duration>=5.0')
    if not data.get('battle_coachbox_shadow') and not data.get('battle_coachbox_outline'):
        fail('shipped coachbox shadow and outline both false')
    else:
        ok('shipped coachbox shadow/outline enabled')
    if data.get('tactical_recorder_enabled') is not False:
        fail('shipped tactical_recorder_enabled is not false')
    else:
        ok('shipped tactical_recorder_enabled=false')
    if data.get('learn_from_battles') is not True:
        fail('shipped learn_from_battles is not true')
    else:
        ok('shipped learn_from_battles=true')


def check_settings_ui():
    ui_path = os.path.join(
        SRC, 'res', 'scripts', 'client', 'gui', 'mods', 'smart_guide',
        'smart_coach', 'settings_ui_modsapi.py')
    with open(ui_path, 'rb') as f:
        txt = f.read().decode('utf-8')
    if 'common.VERSION' not in txt:
        fail('settings UI must use common.VERSION')
    else:
        ok('settings UI uses common.VERSION')
    forbidden = (
        'battle_advice_audit', 'battle_trace_logging', 'smart_coach_debug_log',
        'battle_coachbox_y', 'battle_coachbox_font_size', 'battle_coachbox_duration',
        'battle_coachbox_bg_alpha', 'battle_coachbox_text_color',
        'battle_coachbox_title_color', 'battle_coachbox_shadow',
        'battle_coachbox_outline', 'battle_advice_min_interval',
        'battle_advice_max_per_battle', 'debug_rules', 'dry_run', 'advanced_menu',
        'battle_voice', 'min_confidence', 'intent', 'evidence', 'arbiter', 'trace',
        'tactical_recorder_enabled', 'tactical_recorder', 'Ctrl+Shift',
    )
    for key in forbidden:
        if key in txt:
            fail('settings UI exposes forbidden key: %s' % key)
            return
    ok('settings UI has no debug/internal keys')
    if 'battle_advice_style' not in txt:
        fail('settings UI missing battle_advice_style')
    elif u'Спокойно' not in txt:
        fail('settings UI missing style labels')
    else:
        ok('settings UI has battle_advice_style dropdown')


def check_settings_unknown_keys():
    settings_py = os.path.join(
        SRC, 'res', 'scripts', 'client', 'gui', 'mods', 'smart_guide',
        'smart_coach', 'settings.py')
    with open(settings_py, 'rb') as f:
        txt = f.read()
    for needle, label in (
        (b"'battle_advice_style': 'normal'", 'battle_advice_style default normal'),
        (b"'battle_trace_logging': False", 'battle_trace_logging default false'),
        (b"'smart_coach_debug_log': False", 'smart_coach_debug_log default false'),
        (b"'tactical_recorder_enabled': False", 'tactical_recorder_enabled default false'),
        (b'unknown key ignored', 'unknown keys ignored on load'),
        (b'ui_version=%s style=', 'startup settings log'),
        (b'created default file', 'autocreate settings on first load'),
    ):
        if needle not in txt:
            fail('settings.py missing %s' % label)
            return
    ok('settings.py defaults and unknown-key handling')


def check_no_pyc_in_src():
    bad = []
    for root, _, files in os.walk(SRC):
        for name in files:
            if name.endswith('.pyc'):
                bad.append(os.path.join(root, name))
    if bad:
        fail('stale .pyc in src: %d file(s)' % len(bad))
    else:
        ok('no .pyc in src tree')


def check_wotmod_after_pack():
    wotmod = os.path.join(HERE, 'output', 'wormuzz.smart_guide.wotmod')
    if not os.path.isfile(wotmod):
        fail('wotmod missing — run _pack.py first')
        return
    py_in_zip = []
    pyc_in_zip = 0
    settings_raw = None
    with zipfile.ZipFile(wotmod, 'r') as z:
        for name in z.namelist():
            if name.endswith('.py'):
                py_in_zip.append(name)
            if name.endswith('.pyc'):
                pyc_in_zip += 1
            if name.endswith('smart_coach_settings.json'):
                settings_raw = z.read(name)
    if py_in_zip:
        fail('wotmod contains .py: %s' % py_in_zip[:3])
    else:
        ok('wotmod has no .py (%d .pyc)' % pyc_in_zip)
    if settings_raw:
        data = json.loads(settings_raw.decode('utf-8'))
        if data.get('legacy_random_hints') is not False:
            fail('wotmod settings legacy_random_hints not false')
        else:
            ok('wotmod shipped settings legacy_random_hints=false')
        if data.get('debug_rules') is not False:
            fail('wotmod settings debug_rules not false')
        else:
            ok('wotmod shipped settings debug_rules=false')
        if data.get('battle_hint_test_mode') is not False:
            fail('wotmod settings battle_hint_test_mode not false')
        else:
            ok('wotmod shipped settings battle_hint_test_mode=false')


def check_wotmod_markers():
    wotmod = os.path.join(HERE, 'output', 'wormuzz.smart_guide.wotmod')
    if not os.path.isfile(wotmod):
        fail('wotmod missing for marker check')
        return
    blob = b''
    with zipfile.ZipFile(wotmod, 'r') as z:
        for name in z.namelist():
            if name.endswith('.pyc'):
                blob += z.read(name)
    if b'0.9.55' not in blob:
        fail('wotmod pyc missing v0.9.55 marker')
    else:
        ok('wotmod pyc has v0.9.55')
    if b'[SmartCoach][subrole]' not in blob:
        fail('wotmod pyc missing subrole log')
    else:
        ok('wotmod pyc has subrole log')
    if b'[SmartCoach][trace]' not in blob:
        fail('wotmod pyc missing trace log')
    else:
        ok('wotmod pyc has trace log')
    if b'[SmartCoach][evidence]' not in blob:
        fail('wotmod pyc missing evidence log')
    else:
        ok('wotmod pyc has evidence log')
    if b'[SmartCoach][audit_summary]' not in blob:
        fail('wotmod pyc missing audit_summary log')
    else:
        ok('wotmod pyc has audit_summary log')
    if b'[SmartCoach][snapshot]' not in blob:
        fail('wotmod pyc missing snapshot log')
    else:
        ok('wotmod pyc has snapshot log')
    if b'[SmartCoach][trigger]' not in blob:
        fail('wotmod pyc missing trigger log')
    else:
        ok('wotmod pyc has trigger log')
    if b'[SmartCoach][arbiter]' not in blob:
        fail('wotmod pyc missing arbiter log')
    else:
        ok('wotmod pyc has arbiter log')
    if b'[SmartCoach][quality]' not in blob:
        fail('wotmod pyc missing quality log')
    else:
        ok('wotmod pyc has quality log')
    if b'[SmartCoach][consistency]' not in blob:
        fail('wotmod pyc missing consistency log')
    else:
        ok('wotmod pyc has consistency log')
    if b'death_label=' not in blob:
        fail('wotmod pyc missing death_timing postbattle log')
    else:
        ok('wotmod pyc has death_timing log')
    if b'coachbox(text_gui)' not in blob:
        fail('wotmod pyc missing coachbox(text_gui) delivery marker')
    else:
        ok('wotmod pyc has coachbox(text_gui) marker')
    if b'coachbox=' not in blob:
        fail('wotmod pyc missing coachbox= delivery log')
    else:
        ok('wotmod pyc has coachbox= log')
    if b'screen_y=' not in blob:
        fail('wotmod pyc missing coachbox screen_y position log')
    else:
        ok('wotmod pyc has coachbox position log')
    if b'[SmartCoach][coachbox]' not in blob:
        fail('wotmod pyc missing [SmartCoach][coachbox] log')
    else:
        ok('wotmod pyc has coachbox log')
    if b'[SmartCoach][coachbox] style font=' not in blob:
        fail('wotmod pyc missing coachbox style log')
    else:
        ok('wotmod pyc has coachbox style log')
    if b'labels=3' not in blob or b'markup=false' not in blob:
        fail('wotmod pyc missing coachbox labels=3 markup=false')
    else:
        ok('wotmod pyc has coachbox plain labels marker')
    if b'[SmartCoach][coachbox] bg created=' not in blob:
        fail('wotmod pyc missing coachbox bg log')
    else:
        ok('wotmod pyc has coachbox bg log')
    if b'[SmartCoach][heartbeat]' not in blob:
        fail('wotmod pyc missing heartbeat log')
    else:
        ok('wotmod pyc has heartbeat log')
    if b'visual migrated' not in blob:
        fail('wotmod pyc missing visual migration log')
    else:
        ok('wotmod pyc has visual migration log')
    if b'[SmartCoach][tactical]' not in blob:
        fail('wotmod pyc missing tactical log')
    else:
        ok('wotmod pyc has tactical log')
    if b'[SmartCoach][tactical_marker]' not in blob:
        fail('wotmod pyc missing tactical_marker log')
    else:
        ok('wotmod pyc has tactical_marker log')
    if b'ping skipped reason=arty_sight' not in blob:
        fail('wotmod pyc missing arty_sight ping guard')
    else:
        ok('wotmod pyc has arty_sight ping guard')
    if b'wotstat_imported' not in blob:
        fail('wotmod pyc missing wotstat_imported marker')
    else:
        ok('wotmod pyc has wotstat_import marker')
    if b'ally_base_capturing' not in blob:
        fail('wotmod pyc missing base capture context')
    else:
        ok('wotmod pyc has base capture context')
    if b'[SmartCoach][tactical_recorder]' not in blob:
        fail('wotmod pyc missing tactical_recorder log')
    else:
        ok('wotmod pyc has tactical_recorder log')
    if b'[SmartCoach][tactical_db]' not in blob:
        fail('wotmod pyc missing tactical_db log')
    else:
        ok('wotmod pyc has tactical_db log')
    if b'role=%s subrole=%s' not in blob:
        fail('wotmod pyc missing subrole role= log')
    else:
        ok('wotmod pyc has subrole role= log')
    if b'[SmartCoach][coach]' not in blob:
        fail('wotmod pyc missing [SmartCoach][coach] reason log')
    else:
        ok('wotmod pyc has coach reason log')
    if b'flash/panel/local delivery' in blob:
        fail('wotmod pyc still has old flash/panel/local marker')
    else:
        ok('wotmod pyc no flash/panel/local marker')
    if b'0.9.6.1' in blob:
        fail('wotmod pyc still has v0.9.6.1 marker')
    else:
        ok('wotmod pyc no v0.9.6.1 marker')


def check_absurd_advice():
    import imp
    root = os.path.join(HERE, 'src', 'res', 'scripts', 'client')
    if root not in sys.path:
        sys.path.insert(0, root)
    if 'BigWorld' not in sys.modules:
        bw = imp.new_module('BigWorld')
        bw.time = lambda: 0.0
        sys.modules['BigWorld'] = bw
    _ensure_sg_stubs(root)
    import gui.mods.smart_guide as sg
    common_path = os.path.join(root, 'gui', 'mods', 'smart_guide', 'common.py')
    common = imp.load_source('gui.mods.smart_guide.common', common_path)
    sys.modules['gui.mods.smart_guide.common'] = common
    sg.common = common
    common.info = lambda msg: None
    common.log_info = lambda msg: None
    ac_path = os.path.join(
        root, 'gui', 'mods', 'smart_guide', 'smart_coach', 'advice_consistency.py')
    try:
        ac = imp.load_source(
            'gui.mods.smart_guide.smart_coach.advice_consistency', ac_path)
    except Exception as ex:
        fail('advice_consistency import: %s' % ex)
        return
    for missed, label in ac.sanity_run_absurd_tests():
        if missed:
            fail('absurd not caught: %s' % label)
        else:
            ok('absurd blocked: %s' % label)


def check_td_subrole():
    import imp
    root = os.path.join(HERE, 'src', 'res', 'scripts', 'client')
    if root not in sys.path:
        sys.path.insert(0, root)
    if 'BigWorld' not in sys.modules:
        bw = imp.new_module('BigWorld')
        bw.time = lambda: 0.0
        sys.modules['BigWorld'] = bw
    for stub in ('gui', 'gui.mods', 'gui.mods.smart_guide',
                 'gui.mods.smart_guide.smart_coach'):
        parts = stub.split('.')
        if stub not in sys.modules:
            mod = imp.new_module(stub)
            mod.__path__ = [os.path.join(root, *parts)]
            mod.__package__ = stub
            sys.modules[stub] = mod
        elif not hasattr(sys.modules[stub], '__path__'):
            sys.modules[stub].__path__ = [os.path.join(root, *parts)]
        if len(parts) > 1:
            parent = sys.modules['.'.join(parts[:-1])]
            setattr(parent, parts[-1], sys.modules[stub])
    import gui.mods.smart_guide as sg
    common_path = os.path.join(root, 'gui', 'mods', 'smart_guide', 'common.py')
    common = imp.load_source('gui.mods.smart_guide.common', common_path)
    sys.modules['gui.mods.smart_guide.common'] = common
    sg.common = common
    common.info = lambda msg: None
    common.log_info = lambda msg: None
    vs_path = os.path.join(root, 'gui', 'mods', 'smart_guide', 'vehicle_subrole.py')
    imp.load_source('gui.mods.smart_guide.vehicle_subrole', vs_path)
    ac_path = os.path.join(
        root, 'gui', 'mods', 'smart_guide', 'smart_coach', 'advice_consistency.py')
    ap_path = os.path.join(
        root, 'gui', 'mods', 'smart_guide', 'smart_coach', 'action_permissions.py')
    try:
        ap = imp.load_source(
            'gui.mods.smart_guide.smart_coach.action_permissions', ap_path)
        ac = imp.load_source(
            'gui.mods.smart_guide.smart_coach.advice_consistency', ac_path)
        sys.modules['gui.mods.smart_guide.smart_coach.action_permissions'] = ap
        sys.modules['gui.mods.smart_guide.smart_coach.advice_consistency'] = ac
    except Exception as ex:
        fail('td subrole import: %s' % ex)
        return
    for missed, label in ac.sanity_run_td_subrole_tests():
        if label.startswith('absurd_'):
            if missed:
                fail('td subrole absurd not caught: %s' % label)
            else:
                ok('td subrole absurd blocked: %s' % label)
        elif missed:
            fail('td subrole: %s' % label)
        else:
            ok('td subrole: %s' % label)


def check_arbiter():
    import imp
    root = os.path.join(HERE, 'src', 'res', 'scripts', 'client')
    if root not in sys.path:
        sys.path.insert(0, root)
    if 'BigWorld' not in sys.modules:
        bw = imp.new_module('BigWorld')
        bw.time = lambda: 0.0
        sys.modules['BigWorld'] = bw
    for stub in ('gui', 'gui.mods', 'gui.mods.smart_guide'):
        parts = stub.split('.')
        if stub not in sys.modules:
            mod = imp.new_module(stub)
            mod.__path__ = [os.path.join(root, *parts)]
            mod.__package__ = stub
            sys.modules[stub] = mod
        elif not hasattr(sys.modules[stub], '__path__'):
            sys.modules[stub].__path__ = [os.path.join(root, *parts)]
        if len(parts) > 1:
            parent = sys.modules['.'.join(parts[:-1])]
            setattr(parent, parts[-1], sys.modules[stub])
    import gui.mods.smart_guide as sg
    common_path = os.path.join(root, 'gui', 'mods', 'smart_guide', 'common.py')
    common = imp.load_source('gui.mods.smart_guide.common', common_path)
    sys.modules['gui.mods.smart_guide.common'] = common
    sg.common = common
    common.info = lambda msg: None
    common.log_info = lambda msg: None
    aa_path = os.path.join(
        root, 'gui', 'mods', 'smart_guide', 'smart_coach', 'advice_arbiter.py')
    try:
        aa = imp.load_source(
            'gui.mods.smart_guide.smart_coach.advice_arbiter', aa_path)
    except Exception as ex:
        fail('advice_arbiter import: %s' % ex)
        return
    for missed, label in aa.sanity_run_arbiter_tests():
        if missed:
            fail('arbiter: %s' % label)
        else:
            ok('arbiter: %s' % label)


def check_triggers():
    import imp
    root = os.path.join(HERE, 'src', 'res', 'scripts', 'client')
    if root not in sys.path:
        sys.path.insert(0, root)
    if 'BigWorld' not in sys.modules:
        bw = imp.new_module('BigWorld')
        bw.time = lambda: 0.0
        sys.modules['BigWorld'] = bw
    for stub in ('gui', 'gui.mods', 'gui.mods.smart_guide'):
        parts = stub.split('.')
        if stub not in sys.modules:
            mod = imp.new_module(stub)
            mod.__path__ = [os.path.join(root, *parts)]
            mod.__package__ = stub
            sys.modules[stub] = mod
        elif not hasattr(sys.modules[stub], '__path__'):
            sys.modules[stub].__path__ = [os.path.join(root, *parts)]
        if len(parts) > 1:
            parent = sys.modules['.'.join(parts[:-1])]
            setattr(parent, parts[-1], sys.modules[stub])
    import gui.mods.smart_guide as sg
    common_path = os.path.join(root, 'gui', 'mods', 'smart_guide', 'common.py')
    common = imp.load_source('gui.mods.smart_guide.common', common_path)
    sys.modules['gui.mods.smart_guide.common'] = common
    sg.common = common
    common.info = lambda msg: None
    common.log_info = lambda msg: None
    tr_path = os.path.join(
        root, 'gui', 'mods', 'smart_guide', 'smart_coach', 'trigger_registry.py')
    ss_path = os.path.join(
        root, 'gui', 'mods', 'smart_guide', 'smart_coach', 'situation_snapshot.py')
    sc_root = os.path.join(root, 'gui', 'mods', 'smart_guide', 'smart_coach')
    if 'gui.mods.smart_guide.smart_coach' not in sys.modules:
        sc_pkg = imp.new_module('gui.mods.smart_guide.smart_coach')
        sc_pkg.__path__ = [sc_root]
        sc_pkg.__package__ = 'gui.mods.smart_guide.smart_coach'
        sys.modules['gui.mods.smart_guide.smart_coach'] = sc_pkg
        setattr(sys.modules['gui.mods.smart_guide'], 'smart_coach', sc_pkg)
    try:
        vs_path = os.path.join(root, 'gui', 'mods', 'smart_guide', 'vehicle_subrole.py')
        imp.load_source('gui.mods.smart_guide.vehicle_subrole', vs_path)
        imp.load_source(
            'gui.mods.smart_guide.smart_coach.situation_snapshot', ss_path)
        ac_path = os.path.join(sc_root, 'advice_consistency.py')
        imp.load_source(
            'gui.mods.smart_guide.smart_coach.advice_consistency', ac_path)
        tr = imp.load_source(
            'gui.mods.smart_guide.smart_coach.trigger_registry', tr_path)
    except Exception as ex:
        fail('trigger_registry import: %s' % ex)
        return
    for missed, label in tr.sanity_run_trigger_tests():
        if missed:
            fail('trigger: %s' % label)
        else:
            ok('trigger: %s' % label)
    for missed, label in tr.sanity_run_evidence_tests():
        if missed:
            fail('evidence: %s' % label)
        else:
            ok('evidence: %s' % label)
    for missed, label in tr.sanity_run_alone_support_tests():
        if missed:
            fail('alone_support: %s' % label)
        else:
            ok('alone_support: %s' % label)


def check_coachbox():
    import imp
    root = os.path.join(HERE, 'src', 'res', 'scripts', 'client')
    if root not in sys.path:
        sys.path.insert(0, root)
    if 'BigWorld' not in sys.modules:
        bw = imp.new_module('BigWorld')
        bw.time = lambda: 0.0
        bw.screenWidth = lambda: 1920
        bw.screenHeight = lambda: 1080
        bw.callback = lambda d, f: None
        sys.modules['BigWorld'] = bw
    for stub in ('gui', 'gui.mods', 'gui.mods.smart_guide'):
        parts = stub.split('.')
        if stub not in sys.modules:
            mod = imp.new_module(stub)
            mod.__path__ = [os.path.join(root, *parts)]
            mod.__package__ = stub
            sys.modules[stub] = mod
        elif not hasattr(sys.modules[stub], '__path__'):
            sys.modules[stub].__path__ = [os.path.join(root, *parts)]
        if len(parts) > 1:
            parent = sys.modules['.'.join(parts[:-1])]
            setattr(parent, parts[-1], sys.modules[stub])
    common_path = os.path.join(root, 'gui', 'mods', 'smart_guide', 'common.py')
    common = imp.load_source('gui.mods.smart_guide.common', common_path)
    sys.modules['gui.mods.smart_guide.common'] = common
    sys.modules['gui.mods.smart_guide'].common = common
    common.info = lambda msg: None
    common.log_info = lambda msg: None
    common.in_battle = lambda: True

    class _Text(object):
        def __init__(self, _t):
            self.text = u''
            self.visible = False
            self.multiline = False
            self.position = (0.0, 0.0, 1.0)
            self.colour = (255, 255, 255, 255)
            self.font = ''
            self.horizontalAnchor = 'CENTER'
            self.verticalAnchor = 'CENTER'
            self.horizontalPositionMode = 'CLIP'
            self.verticalPositionMode = 'CLIP'
            self.explicitWidth = 0
            self.explicitHeight = 0

    class _GUI(object):
        @staticmethod
        def Text(t):
            return _Text(t)

        @staticmethod
        def addRoot(_w):
            return None

        @staticmethod
        def delRoot(_w):
            return None

    sys.modules['GUI'] = _GUI()
    sc_root = os.path.join(root, 'gui', 'mods', 'smart_guide', 'smart_coach')
    if 'gui.mods.smart_guide.smart_coach' not in sys.modules:
        sc_pkg = imp.new_module('gui.mods.smart_guide.smart_coach')
        sc_pkg.__path__ = [sc_root]
        sc_pkg.__package__ = 'gui.mods.smart_guide.smart_coach'
        sys.modules['gui.mods.smart_guide.smart_coach'] = sc_pkg
        setattr(sys.modules['gui.mods.smart_guide'], 'smart_coach', sc_pkg)
    settings_path = os.path.join(sc_root, 'settings.py')
    imp.load_source('gui.mods.smart_guide.smart_coach.settings', settings_path)
    cb_path = os.path.join(sc_root, 'coachbox.py')
    try:
        cb = imp.load_source('gui.mods.smart_guide.smart_coach.coachbox', cb_path)
    except Exception as ex:
        fail('coachbox import: %s' % ex)
        return
    try:
        created, err = cb.ensure_created(None)
        if not created:
            fail('coachbox ensure_created failed: %s' % err)
        else:
            ok('coachbox ensure_created ok')
        cb.destroy()
    except Exception as ex:
        fail('coachbox ensure_created exception: %s' % ex)
    for missed, label in cb.sanity_run_coachbox_style_tests():
        if missed:
            fail('coachbox: %s' % label)
        else:
            ok('coachbox: %s' % label)


def check_audit_report_tool():
    import imp
    import tempfile
    tool = os.path.join(HERE, 'tools', 'smart_coach_audit_report.py')
    if not os.path.isfile(tool):
        fail('tools/smart_coach_audit_report.py missing')
        return
    ok('audit report tool exists')
    try:
        mod = imp.load_source('smart_coach_audit_report', tool)
    except Exception as ex:
        fail('audit report import: %s' % ex)
        return
    ok('audit report imports')
    fake = '\n'.join([
        '02:10:01 [INFO] [SmartCoach][trace] id=1 start t=60 cls=td',
        '02:10:01 [INFO] [SmartCoach][snapshot] trace=1 cls=TD lit=false/reliable',
        '02:10:01 [INFO] [SmartCoach][evidence] trace=1 field=has_fireline value=None quality=unknown source=not_available',
        '02:10:01 [INFO] [SmartCoach][evidence] trace=1 field=lit value=false quality=reliable source=arena_periodic',
        '02:10:01 [INFO] [SmartCoach][trigger] trace=1 id=td_static_unlit result=created',
        '02:10:01 [INFO] [SmartCoach][trigger] trace=1 id=no_fireline result=skip reason=unknown_fireline',
        '02:10:01 [INFO] [SmartCoach][consistency] trace=1 id=battle_stale problem=stale ok=false reason=no_lit_no_damage',
        '02:10:01 [INFO] [SmartCoach][quality] trace=1 ok=false reason=no_concrete_action id=battle_stale',
        '02:10:01 [INFO] [SmartCoach][arbiter] trace=1 selected id=td_static_unlit intent=positional_risk score=310 reason=selected',
        '02:10:01 [INFO] [SmartCoach][card] trace=1 id=battle_stale card=battle_stale text_mode=normal action=reposition intent=positional_risk',
        '02:10:01 [INFO] [SmartCoach][trace] id=1 selected=td_static_unlit',
        '02:10:02 [INFO] [SmartCoach][trace] id=2 start t=90 cls=mt',
        '02:10:02 [INFO] [SmartCoach][trace] id=2 no_advice reason=cooldown_or_low_score',
        '02:10:03 [INFO] [SmartCoach][audit_summary] candidates_created=2',
        '02:10:03 [INFO] [SmartCoach][audit_summary] blocked_consistency=1',
        '02:10:03 [INFO] [SmartCoach][audit_summary] blocked_quality=1',
        '02:10:03 [INFO] [SmartCoach][audit_summary] selected=td_static_unlit',
        '02:10:03 [INFO] [SmartCoach][audit_summary] no_advice_ticks=1',
        '02:10:03 [INFO] [SmartCoach][audit_summary] top_block_reasons=unknown_fireline:1',
        '02:10:03 [INFO] [SmartCoach][audit_summary] top_selected_ids=td_static_unlit:1',
    ])
    tmp = tempfile.mkdtemp(prefix='sc_audit_')
    log_path = os.path.join(tmp, 'python.log')
    with open(log_path, 'wb') as f:
        f.write(fake.encode('utf-8'))
    try:
        report = mod.run_audit(log_path)
        out_path = os.path.join(tmp, 'smart_coach_audit_report.txt')
        if not os.path.isfile(out_path):
            fail('audit report file not created')
            return
        if 'total_traces' not in report:
            fail('audit report missing total_traces')
        else:
            ok('audit report has total_traces')
        for needle in ('selected_count', 'consistency_blocked', 'Suspicious', 'Verdict'):
            if needle not in report:
                fail('audit report missing %s' % needle)
                return
        ok('audit report has selected/blocked/suspicious/verdict')
    except Exception as ex:
        fail('audit report run: %s' % ex)


def check_settings_visual_migration():
    import imp
    root = os.path.join(HERE, 'src', 'res', 'scripts', 'client')
    if root not in sys.path:
        sys.path.insert(0, root)
    for stub in ('gui', 'gui.mods', 'gui.mods.smart_guide'):
        parts = stub.split('.')
        if stub not in sys.modules:
            mod = imp.new_module(stub)
            mod.__path__ = [os.path.join(root, *parts)]
            mod.__package__ = stub
            sys.modules[stub] = mod
    common_path = os.path.join(root, 'gui', 'mods', 'smart_guide', 'common.py')
    common = imp.load_source('gui.mods.smart_guide.common', common_path)
    sys.modules['gui.mods.smart_guide.common'] = common
    common.info = lambda msg: None
    common.log_info = lambda msg: None
    sc_root = os.path.join(root, 'gui', 'mods', 'smart_guide', 'smart_coach')
    settings_path = os.path.join(sc_root, 'settings.py')
    try:
        sc = imp.load_source('gui.mods.smart_guide.smart_coach.settings', settings_path)
    except Exception as ex:
        fail('settings visual migration import: %s' % ex)
        return
    for missed, label in sc.sanity_run_visual_migration_tests():
        if missed:
            fail('settings visual: %s' % label)
        else:
            ok('settings visual: %s' % label)


def check_ballistic_hint():
    br_path = os.path.join(
        HERE, '..', 'wormuzz_ballistic_reticle', 'src', 'res', 'scripts',
        'client', 'gui', 'mods', 'mod_wormuzz_ballistic_reticle.py')
    if not os.path.isfile(br_path):
        fail('ballistic reticle source missing')
        return
    with open(br_path, 'rb') as f:
        txt = f.read()
    if (b"_VERSION = '0.14.3'" not in txt and b"_VERSION = '0.14.2'" not in txt
            and b"_VERSION = '0.14.1'" not in txt):
        fail('ballistic reticle version is not >=0.14.1')
    else:
        ok('ballistic reticle v0.14.x')
    if b'AUTO_TIMEOUT_S = 0' not in txt and b'AUTO_TIMEOUT_S = 0.0' not in txt:
        fail('ballistic reticle AUTO_TIMEOUT_S must be 0 (auto-lock off)')
    else:
        ok('ballistic reticle auto-lock off')
    # Точку должен видеть сервер: только shotPointSourceFunctor (setShotPosition в clientMode —
    # no-op; updateRotationAndGunMarker идёт после отправки на сервер — менял только прицел).
    if (b"rotator.shotPointSourceFunctor = functor" not in txt
            or b"cls.setShotPosition" in txt or b"cls.updateRotationAndGunMarker" in txt):
        fail('ballistic must wrap shotPointSourceFunctor, not class methods')
    else:
        ok('ballistic wraps shotPointSourceFunctor')
    import re
    ascii_m = re.search(br"_HINT_TEXT_ASCII = u?'([^']*)'", txt)
    if (re.search(br'_hint_bg\.visible\s*=\s*True', txt) or b'_hint_fg.text = _HINT_TEXT_ASCII' not in txt
            or not ascii_m or re.search(br'[\x80-\xff]', ascii_m.group(1))):
        fail('ballistic GUI.Text fallback must be ASCII without glyph bg')
    else:
        ok('ballistic GUI.Text fallback ASCII, no glyph bg')
    if b'hint scheduled delay=' not in txt:
        fail('ballistic missing hint scheduled log')
    else:
        ok('ballistic hint scheduled log')
    if b'battle hint hidden reason=timeout' not in txt:
        fail('ballistic missing hint hidden log')
    else:
        ok('ballistic hint hidden log')
    if b'_HINT_SCHEDULE_DELAY_S = 1.0' not in txt:
        fail('ballistic hint delay not 1.0s')
    else:
        ok('ballistic hint delay 1.0s')
    if b'_combat_active()' in txt and b'_try_show_battle_hint' in txt:
        # combat gate removed from show path
        idx_show = txt.find(b'def _try_show_battle_hint')
        idx_combat_gate = txt.find(b'if not _combat_active():', idx_show)
        idx_schedule = txt.find(b'_schedule_battle_hint', idx_show)
        if idx_combat_gate > idx_show and idx_combat_gate < idx_schedule + 200:
            fail('ballistic hint still gated on combat_active in show')
        else:
            ok('ballistic hint not combat-gated')


def check_marker_cleanup():
    import re
    base = os.path.join(HERE, 'src', 'res', 'scripts', 'client', 'gui', 'mods', 'smart_guide')

    def body(fname, func):
        with open(os.path.join(base, fname), 'rb') as f:
            m = re.search(br'\ndef ' + func + br'\(.*?(?=\ndef |\Z)', f.read(), re.S)
        return m.group(0) if m else b''
    checks = (
        (b'minimap_tactics.destroy()' in body('battle_hints.py', b'_on_battle_end'), 'battle end destroys minimap overlay'),
        (b'_local_marker_off()' in body('minimap_tactics.py', b'hide_tactical_marker'), 'hide_tactical_marker removes native marker'),
        # жёлтый VEHICLE_MESSAGES (~2 с, центр) игрок не читает — только gold справа
        (b'A.PLAYER_MESSAGES).as_showGoldMessageS' in body('common.py', b'_battle_player_message')
         and b'VEHICLE_MESSAGES' not in body('common.py', b'_battle_player_message'), 'coach text via gold PLAYER_MESSAGES'),
        # закрытие клиента: onStaticMarkerRemoved в рушащийся Flash → crash
        (b'_LOCAL_ON[0] = False' in body('minimap_tactics.py', b'destroy').split(b'hide_tactical_marker')[0]
         and b'onStaticMarkerRemoved' not in body('minimap_tactics.py', b'destroy'),
         'destroy skips native marker removal'),
        (b"'FLAG_POINT_SUBTYPE'" in body('minimap_tactics.py', b'_local_marker'), 'native marker is coach flag (not ally ping)'),
        (re.search(br'(?m)^\s+if w is not None and _DRAW_OVERLAY:', body('minimap_tactics.py', b'destroy').split(b'GUI.delRoot')[0]),
         'destroy delRoot only for added overlay roots'),
        # ModsSettingsAPI.generateSettingsData: template['enabled'] → settings['enabled'] (KeyError = пустое окно)
        (b"vals['enabled']" in body(os.path.join('smart_coach', 'settings_ui_modsapi.py'), b'_ui_values'),
         'ModsSettingsAPI values include enabled'),
    )
    for good, label in checks:
        (ok if good else fail)(label)


def check_battle_diagnostics():
    import imp
    root = os.path.join(HERE, 'src', 'res', 'scripts', 'client')
    if root not in sys.path:
        sys.path.insert(0, root)
    common_path = os.path.join(root, 'gui', 'mods', 'smart_guide', 'common.py')
    common = imp.load_source('gui.mods.smart_guide.common', common_path)
    common.log_info = lambda msg: None
    bd_path = os.path.join(
        root, 'gui', 'mods', 'smart_guide', 'smart_coach', 'battle_diagnostics.py')
    try:
        bd = imp.load_source('gui.mods.smart_guide.smart_coach.battle_diagnostics', bd_path)
    except Exception as ex:
        fail('battle_diagnostics import: %s' % ex)
        return
    for missed, label in bd.sanity_run_heartbeat_tests():
        if missed:
            fail('battle_diagnostics: %s' % label)
        else:
            ok('battle_diagnostics: %s' % label)


def check_tactical_planner():
    import imp
    root = os.path.join(HERE, 'src', 'res', 'scripts', 'client')
    if root not in sys.path:
        sys.path.insert(0, root)
    common_path = os.path.join(root, 'gui', 'mods', 'smart_guide', 'common.py')
    common = imp.load_source('gui.mods.smart_guide.common', common_path)
    common.log_info = lambda msg: None
    tmp_path = os.path.join(root, 'gui', 'mods', 'smart_guide', 'tactical_map_planner.py')
    mmt_path = os.path.join(root, 'gui', 'mods', 'smart_guide', 'minimap_tactics.py')
    try:
        tmp = imp.load_source('gui.mods.smart_guide.tactical_map_planner', tmp_path)
        mmt = imp.load_source('gui.mods.smart_guide.minimap_tactics', mmt_path)
    except Exception as ex:
        fail('tactical planner import: %s' % ex)
        return
    maps_path = os.path.join(HERE, 'src', 'res', 'configs', 'wormuzz', 'tactical_maps.json')
    if not os.path.isfile(maps_path):
        fail('tactical_maps.json missing')
    else:
        ok('tactical_maps.json shipped')
    for missed, label in tmp.sanity_run_tactical_tests():
        if missed:
            fail('tactical: %s' % label)
        else:
            ok('tactical: %s' % label)
    try:
        vi_path = os.path.join(
            root, 'gui', 'mods', 'smart_guide', 'smart_coach', 'vehicle_identity.py')
        vi = imp.load_source('gui.mods.smart_guide.smart_coach.vehicle_identity', vi_path)
        for missed, label in vi.sanity_run_identity_tests():
            if missed:
                fail('vehicle_identity: %s' % label)
            else:
                ok('vehicle_identity: %s' % label)
    except Exception as ex:
        fail('vehicle_identity import: %s' % ex)
    try:
        voice_path = os.path.join(
            root, 'gui', 'mods', 'smart_guide', 'smart_coach', 'voice.py')
        voice = imp.load_source('gui.mods.smart_guide.smart_coach.voice', voice_path)
        for missed, label in voice.sanity_run_goal_tests():
            if missed:
                fail('goal_text: %s' % label)
            else:
                ok('goal_text: %s' % label)
    except Exception as ex:
        fail('voice goal import: %s' % ex)
    for missed, label in mmt.sanity_run_minimap_tests():
        if missed:
            fail('minimap_tactics: %s' % label)
        else:
            ok('minimap_tactics: %s' % label)
    try:
        mmc_path = os.path.join(
            root, 'gui', 'mods', 'smart_guide', 'smart_coach', 'minimap_contract.py')
        if 'gui.mods.smart_guide.minimap_tactics' not in sys.modules:
            imp.load_source('gui.mods.smart_guide.minimap_tactics', mmt_path)
        sg_pkg = sys.modules.get('gui.mods.smart_guide')
        if sg_pkg is not None:
            setattr(sg_pkg, 'minimap_tactics',
                    sys.modules['gui.mods.smart_guide.minimap_tactics'])
        mmc = imp.load_source(
            'gui.mods.smart_guide.smart_coach.minimap_contract', mmc_path)
        for missed, label in mmc.sanity_run_contract_tests():
            if missed:
                fail('minimap_contract: %s' % label)
            else:
                ok('minimap_contract: %s' % label)
    except Exception as ex:
        fail('minimap_contract: %s' % ex)
    vague = u'переедь'
    try:
        ac_path = os.path.join(
            root, 'gui', 'mods', 'smart_guide', 'smart_coach', 'advice_consistency.py')
        ac = imp.load_source('gui.mods.smart_guide.smart_coach.advice_consistency', ac_path)
        snap = {'cls': 'td', 'lit': False, 'recent_damage_taken': False,
                'allies_near': 1, 'team_spot': 0, 'vehicle_subrole': 'td_sniper',
                'support_available': True}
        bad, _ = ac.check_absurd(vague, snap, ac.INTENT_TACTICAL_PLAN)
        if bad:
            fail('tactical vague move without square allowed')
        else:
            ok('tactical blocks vague without square')
    except Exception as ex:
        fail('tactical absurd check: %s' % ex)


def check_tactical_recorder():
    import imp
    root = os.path.join(HERE, 'src', 'res', 'scripts', 'client')
    if root not in sys.path:
        sys.path.insert(0, root)
    for stub in ('gui', 'gui.mods', 'gui.mods.smart_guide', 'gui.mods.smart_guide.smart_coach'):
        parts = stub.split('.')
        if stub not in sys.modules:
            mod = imp.new_module(stub)
            mod.__path__ = [os.path.join(root, *parts)]
            mod.__package__ = stub
            sys.modules[stub] = mod
    common_path = os.path.join(root, 'gui', 'mods', 'smart_guide', 'common.py')
    common = imp.load_source('gui.mods.smart_guide.common', common_path)
    sys.modules['gui.mods.smart_guide.common'] = common
    common.log_info = lambda msg: None
    common.info = lambda msg: None
    common.in_battle = lambda: False
    common.show_battle_hint = lambda *a, **k: None
    sc_root = os.path.join(root, 'gui', 'mods', 'smart_guide', 'smart_coach')
    settings_path = os.path.join(sc_root, 'settings.py')
    try:
        sc = imp.load_source('gui.mods.smart_guide.smart_coach.settings', settings_path)
        sys.modules['gui.mods.smart_guide.smart_coach.settings'] = sc
    except Exception as ex:
        fail('tactical_recorder settings import: %s' % ex)
        return
    if sc.tactical_recorder_enabled():
        fail('tactical_recorder_enabled default not false')
    else:
        ok('tactical_recorder_enabled default false')
    tr_path = os.path.join(root, 'gui', 'mods', 'smart_guide', 'tactical_recorder.py')
    try:
        tr = imp.load_source('gui.mods.smart_guide.tactical_recorder', tr_path)
    except Exception as ex:
        fail('tactical_recorder import: %s' % ex)
        return
    for missed, label in tr.sanity_run_recorder_tests():
        if missed:
            fail('tactical_recorder: %s' % label)
        else:
            ok('tactical_recorder: %s' % label)


def check_coach_memory():
    """Память тренера: старт, итоги, сглаживание, карта без базы, сброс, выкл обучения."""
    import imp
    root = _sg_client_root()
    _ensure_sg_stubs(root)
    common_path = os.path.join(root, 'gui', 'mods', 'smart_guide', 'common.py')
    common = imp.load_source('gui.mods.smart_guide.common', common_path)
    sys.modules['gui.mods.smart_guide.common'] = common
    sys.modules['gui.mods.smart_guide'].common = common
    common.info = lambda msg: None
    common.log_info = lambda msg: None
    sc_root = os.path.join(root, 'gui', 'mods', 'smart_guide', 'smart_coach')
    try:
        sc = imp.load_source('gui.mods.smart_guide.smart_coach.settings',
                             os.path.join(sc_root, 'settings.py'))
        sys.modules['gui.mods.smart_guide.smart_coach.settings'] = sc
        cm = imp.load_source('gui.mods.smart_guide.smart_coach.coach_memory',
                             os.path.join(sc_root, 'coach_memory.py'))
    except Exception as ex:
        fail('coach_memory import: %s' % ex)
        return
    if not sc._DEFAULT.get('learn_from_battles'):
        fail('learn_from_battles default not true')
    else:
        ok('learn_from_battles default true')
    for missed, label in cm.sanity_run_memory_tests():
        if missed:
            fail('coach_memory: %s' % label)
        else:
            ok('coach_memory: %s' % label)
    ui_path = os.path.join(sc_root, 'settings_ui_modsapi.py')
    with open(ui_path, 'rb') as f:
        ui = f.read().decode('utf-8')
    if u'Учиться на моих боях' not in ui or u'Сбросить память тренера' not in ui:
        fail('settings UI missing coach memory toggle/reset')
    elif '_on_button_clicked)' not in ui:
        fail('settings UI reset button handler not registered')
    else:
        ok('settings UI has coach memory toggle + reset button')


def check_damage_record():
    """3885 < dossier 5865 → не рекорд (боевой баг «лучший урон — рекорд!»)."""
    import imp
    root = _sg_client_root()
    if root not in sys.path:
        sys.path.insert(0, root)
    _ensure_sg_stubs(root)
    import gui.mods.smart_guide as sg
    common_path = os.path.join(root, 'gui', 'mods', 'smart_guide', 'common.py')
    common = imp.load_source('gui.mods.smart_guide.common', common_path)
    sys.modules['gui.mods.smart_guide.common'] = common
    sg.common = common
    common.info = lambda msg: None
    common.log_info = lambda msg: None
    path = os.path.join(root, 'gui', 'mods', 'smart_guide', 'personal_build.py')
    try:
        pb = imp.load_source('gui.mods.smart_guide.personal_build', path)
    except Exception as ex:
        fail('personal_build import: %s' % ex)
        return
    fn = getattr(pb, '_is_damage_record', None)
    if fn is None:
        fail('_is_damage_record missing')
        return
    cases = (
        (3885, 2000, 5865, False, 'user_case_below_dossier'),
        (5865, 5865, 5865, False, 'equal_dossier_same_prev'),
        (5865, 4000, 5865, True, 'equal_dossier_above_prev'),
        (6000, 5865, 5865, True, 'above_stale_dossier'),
        (4000, 1000, 0, False, 'no_dossier_silence'),
        (400, 100, 5000, False, 'below_min_dmg'),
    )
    for dmg, prev, official, expect, label in cases:
        got = bool(fn(dmg, prev, official))
        if got != expect:
            fail('damage_record %s: got=%s expect=%s' % (label, got, expect))
        else:
            ok('damage_record %s' % label)
    # Wheeled MT (Saladin) must not become LT for postbattle tips.
    ct = getattr(pb, '_class_tags', None)
    if ct is None:
        fail('personal_build _class_tags missing')
    else:
        saladin = ct(set(('mediumTank', 'wheeledVehicle')))
        ebr = ct(set(('lightTank', 'wheeledVehicle')))
        if saladin != 'mt':
            fail('personal_build saladin_wheeled_mt: got=%s' % saladin)
        else:
            ok('personal_build saladin_wheeled_mt')
        if ebr != 'lt':
            fail('personal_build ebr_wheeled_lt: got=%s' % ebr)
        else:
            ok('personal_build ebr_wheeled_lt')


def check_qa_department():
    repo = os.path.normpath(os.path.join(HERE, '..'))
    qa_dir = os.path.join(repo, 'tools', 'qa')
    runner = os.path.join(qa_dir, 'run_smart_coach_qa.py')
    if not os.path.isfile(runner):
        fail('QA runner missing: tools/qa/run_smart_coach_qa.py')
        return
    ok('QA runner exists')
    for prof in ('wg.json', 'lesta.json'):
        path = os.path.join(qa_dir, 'platform_profiles', prof)
        if not os.path.isfile(path):
            fail('QA profile missing: %s' % prof)
        else:
            ok('QA profile %s' % prof)
    scen_dir = os.path.join(qa_dir, 'scenarios')
    td_found = False
    tac_found = False
    if os.path.isdir(scen_dir):
        for name in os.listdir(scen_dir):
            if not name.endswith('.json'):
                continue
            low = name.lower()
            if 'td' in low and ('allies' in low or 'support' in low):
                td_found = True
            if 'tactical_known' in low:
                tac_found = True
    if not td_found:
        fail('QA: no TD/support scenario')
    else:
        ok('QA TD/support scenario present')
    if not tac_found:
        fail('QA: no tactical known map scenario')
    else:
        ok('QA tactical known map scenario present')
    py = os.environ.get('WORMUZZ_MT_PY27')
    if not py or not os.path.isfile(py):
        py = os.path.join(HERE, '..', 'installer', '.cache', 'py27', 'tools', 'python.exe')
    if not os.path.isfile(py):
        fail('py2.7 not found for QA dry-run')
        return
    for plat in ('wg', 'lesta', 'all'):
        rc = subprocess.call(
            [py, runner, '--platform', plat, '--dry-run'],
            cwd=repo)
        if rc != 0:
            fail('QA dry-run failed platform=%s (rc=%d)' % (plat, rc))
        else:
            ok('QA dry-run platform=%s' % plat)
    report = os.path.join(qa_dir, 'reports', 'smart_coach_qa_report.txt')
    if not os.path.isfile(report):
        fail('QA report not created')
        return
    txt = open(report, 'rb').read().decode('utf-8', 'ignore')
    if 'Final verdict' not in txt:
        fail('QA report missing Final verdict')
    else:
        ok('QA report contains Final verdict')


def run_smoke():
    smoke = os.path.join(HERE, 'smoke_coach.py')
    py = os.environ.get('WORMUZZ_MT_PY27')
    if not py or not os.path.isfile(py):
        py = os.path.join(HERE, '..', 'installer', '.cache', 'py27', 'tools', 'python.exe')
    if not os.path.isfile(py):
        fail('py2.7 not found for smoke')
        return
    rc = subprocess.call([py, smoke], cwd=HERE)
    if rc != 0:
        fail('smoke_coach.py failed (rc=%d)' % rc)
    else:
        ok('smoke_coach.py passed')


def main():
    print('=== sanity-check v0.9.2 ===')
    _ensure_sg_stubs()
    clean_src_pyc()
    check_version()
    check_shipped_settings()
    check_settings_ui()
    check_settings_unknown_keys()
    check_no_pyc_in_src()
    check_absurd_advice()
    check_td_subrole()
    check_arbiter()
    check_triggers()
    check_coachbox()
    check_settings_visual_migration()
    check_battle_diagnostics()
    check_ballistic_hint()
    check_marker_cleanup()
    check_tactical_planner()
    check_tactical_recorder()
    check_coach_memory()
    check_audit_report_tool()
    check_damage_record()
    check_qa_department()
    run_smoke()
    pack_py = os.path.join(HERE, '_pack.py')
    py = os.path.join(HERE, '..', 'installer', '.cache', 'py27', 'tools', 'python.exe')
    if os.path.isfile(pack_py) and os.path.isfile(py):
        subprocess.call([py, pack_py], cwd=HERE)
        check_wotmod_after_pack()
        check_wotmod_markers()
    print('=== done: %d failures ===' % FAILS)
    code = 1 if FAILS else 0
    print('Final result: %s' % ('PASS' if not FAILS else 'FAIL'))
    print('Exit code: %d' % code)
    return code


if __name__ == '__main__':
    sys.exit(main())
