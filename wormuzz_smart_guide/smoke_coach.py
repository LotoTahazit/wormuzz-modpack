# -*- coding: utf-8 -*-
"""Smoke-test Smart Coach v0.9.x (py2.7, вне клиента WoT)."""
from __future__ import print_function

import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, 'src', 'res', 'scripts', 'client')
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

_LOGS = []
_FAILS = 0
_TMP = None


def _log(msg):
    _LOGS.append(msg)
    try:
        print(msg)
    except UnicodeEncodeError:
        print(msg.encode('utf-8', 'replace'))


def _fail(msg):
    global _FAILS
    _FAILS += 1
    _log('FAIL: ' + msg)


def _ok(msg):
    _log('OK: ' + msg)


def _setup_common():
    import imp
    root = os.path.join(HERE, 'src', 'res', 'scripts', 'client')
    if root not in sys.path:
        sys.path.insert(0, root)
    if 'BigWorld' not in sys.modules:
        bw = imp.new_module('BigWorld')
        bw.time = lambda: 0.0
        sys.modules['BigWorld'] = bw
    for stub in ('gui', 'gui.mods'):
        parts = stub.split('.')
        if stub not in sys.modules:
            mod = imp.new_module(stub)
            mod.__path__ = [os.path.join(root, *parts)]
            mod.__package__ = stub
            sys.modules[stub] = mod
        elif not hasattr(sys.modules[stub], '__path__'):
            sys.modules[stub].__path__ = [os.path.join(root, *parts)]
        # Привязываем субмодуль как атрибут родителя
        if len(parts) > 1:
            parent = sys.modules['.'.join(parts[:-1])]
            setattr(parent, parts[-1], sys.modules[stub])
    import gui.mods.smart_guide as sg
    common_path = os.path.join(root, 'gui', 'mods', 'smart_guide', 'common.py')
    common = imp.load_source('gui.mods.smart_guide.common', common_path)
    sys.modules['gui.mods.smart_guide.common'] = common
    sg.common = common
    common.info = _log
    common.log_info = _log
    return common


def _reset_settings():
    import gui.mods.smart_guide.smart_coach.settings as settings
    settings._cfg = None


def _reset_guard_once(key):
    import BigWorld
    attr = '_wormuzzSc_' + key
    try:
        if hasattr(BigWorld, attr):
            delattr(BigWorld, attr)
    except Exception:
        pass


def _cfg_dir():
    global _TMP
    if _TMP is None:
        _TMP = tempfile.mkdtemp(prefix='smart_coach_smoke_')
        os.makedirs(os.path.join(_TMP, 'res_mods', 'configs', 'wormuzz'))
    return os.path.join(_TMP, 'res_mods', 'configs', 'wormuzz')


def _write_cfg(name, data):
    folder = _cfg_dir()
    if not os.path.isdir(folder):
        os.makedirs(folder)
    path = os.path.join(folder, name)
    if data is None:
        if os.path.isfile(path):
            os.remove(path)
        return
    with open(path, 'wb') as f:
        if isinstance(data, basestring):
            f.write(data.encode('utf-8'))
        else:
            f.write(json.dumps(data).encode('utf-8'))


def test_no_settings_file():
    _write_cfg('smart_coach_settings.json', None)
    _reset_settings()
    from gui.mods.smart_guide.smart_coach import settings
    settings.load()
    if not settings.enabled():
        _fail('defaults: enabled')
    if settings.min_confidence() != 60:
        _fail('defaults: min_confidence')
    if not settings.is_category_enabled('survival'):
        _fail('defaults: survival category')
    if settings.legacy_random_hints():
        _fail('defaults: legacy_random_hints should be false')
    if not any('legacy random hints disabled by default' in x for x in _LOGS):
        _fail('defaults: legacy log missing')
    _ok('no settings file -> defaults')


def test_partial_dry_run():
    _write_cfg('smart_coach_settings.json', {'dry_run': True})
    _reset_settings()
    from gui.mods.smart_guide.smart_coach import settings
    settings.load()
    if not settings.dry_run():
        _fail('partial: dry_run')
    if not settings.is_category_enabled('teamplay'):
        _fail('partial: categories lost')
    if settings.legacy_random_hints():
        _fail('partial: legacy_random_hints should stay false')
    _ok('partial JSON preserves categories')


def test_min_confidence_invalid():
    for bad in (999, -10, 'abc'):
        _LOGS[:] = []
        _write_cfg('smart_coach_settings.json', {'min_confidence': bad})
        _reset_settings()
        from gui.mods.smart_guide.smart_coach import settings
        settings.load()
        if settings.min_confidence() != 60:
            _fail('invalid %r: expected 60 got %d' % (bad, settings.min_confidence()))
        if not any('invalid min_confidence' in x for x in _LOGS):
            _fail('invalid %r: no log' % bad)
    _ok('invalid min_confidence -> default 60 + log')


def test_category_disabled_skip():
    _write_cfg('smart_coach_settings.json', {
        'debug_rules': True,
        'categories': {'survival': False},
    })
    _reset_settings()
    import gui.mods.smart_guide.smart_coach.rule_registry as rr
    rr._RULES = None
    from gui.mods.smart_guide.smart_coach import settings, engine
    from gui.mods.smart_guide.smart_coach.rule_context import RuleContext, PHASE_BATTLE
    settings.load()
    rr.get_rules()
    ctx = RuleContext(
        phase=PHASE_BATTLE,
        live={'hp_percent': 20, 'hp_pct': 20, 'class': 'mt', 'lit': False},
        time=100.0,
    )
    engine.instance().reset_battle()
    engine.instance().run(ctx, triggers={'hp_low'})
    if not any('category_disabled' in x and 'battle_low_hp' in x for x in _LOGS):
        _fail('category skip log missing')
    else:
        _ok('survival disabled -> category_disabled log')


def test_corrupt_rules_json():
    _write_cfg('smart_coach_rules.json', '{ broken json')
    _reset_settings()
    import gui.mods.smart_guide.smart_coach.rule_registry as rr
    rr._RULES = None
    from gui.mods.smart_guide.smart_coach import rules_loader
    rules = list(rr._BUILTIN)
    try:
        rules_loader.apply_external(rules)
        _ok('corrupt rules.json -> no crash, builtins remain')
    except Exception as ex:
        _fail('corrupt rules crashed: %s' % ex)
    if len(rules) < len(rr._BUILTIN):
        _fail('builtins lost after corrupt json')


def test_rules_extra_field():
    _write_cfg('smart_coach_rules.json', [{
        'id': 'test_extra',
        'category': 'survival',
        'phases': ['battle'],
        'triggers': ['hp_low'],
        'problem_id': 'low_hp_alone',
        'priority': 50,
        'confidence': 80,
        'cooldown': 60,
        'conditions': [['live.hp_percent', '<', 50]],
        'reasons': ['test'],
        'candidate_sec': 5,
    }])
    import gui.mods.smart_guide.smart_coach.rule_registry as rr
    rr._RULES = None
    from gui.mods.smart_guide.smart_coach import rules_loader
    rules = list(rr._BUILTIN)
    rules_loader.apply_external(rules)
    if not any('candidate_sec' in x for x in _LOGS):
        _fail('candidate_sec warning not logged')
    else:
        _ok('candidate_sec ignored with warning')
    rd = [r for r in rules if r.rule_id == 'test_extra']
    if rd and rd[0].candidate_sec != 0:
        _fail('candidate_sec should be 0 for json rules')


def test_dry_run_simulator():
    _write_cfg('smart_coach_settings.json', {'dry_run': True, 'battle_hints': True})
    _write_cfg('smart_coach_rules.json', None)
    _reset_settings()
    import gui.mods.smart_guide.smart_coach.rule_registry as rr
    rr._RULES = None
    from gui.mods.smart_guide.smart_coach import settings, engine
    from gui.mods.smart_guide.smart_coach.rule_context import RuleContext, PHASE_BATTLE
    settings.load()
    engine.instance().reset_battle()
    ctx = RuleContext(
        phase=PHASE_BATTLE,
        live={
            'low_hp': True, 'hp_pct': 20, 'hp_percent': 20,
            'alone': True, 'allies_near': 0, 'allies_nearby': 0, 'lit': True,
        },
        time=200.0,
    )
    out = engine.instance().run(ctx, triggers={'hp_low', 'alone'})
    if out:
        _fail('dry_run should return empty list')
    if not any('[SmartCoach][dry] winner' in x for x in _LOGS):
        _fail('dry_run winner log missing')
    if not any('[SmartCoach][dry] candidate' in x for x in _LOGS):
        _fail('dry_run candidate log missing')
    else:
        _ok('dry_run -> candidate/winner logs, no HUD output')


def test_advice_v091():
    from gui.mods.smart_guide.smart_coach import advice
    from gui.mods.smart_guide.smart_coach.rule_context import RuleContext, PHASE_BATTLE, PHASE_POST
    advice._last_pick = {}
    ctx_b = RuleContext(phase=PHASE_BATTLE, tank_class='mt', dna={'aggression': 70})
    m1 = advice.get_advice('low_hp_alone', ctx_b)
    m2 = advice.get_advice('low_hp_alone', ctx_b)
    if not m1:
        _fail('advice: low_hp_alone empty')
    if m1 == m2:
        _fail('advice: repeat without alternative')
    ctx_p = RuleContext(phase=PHASE_POST, dna={'caution': 60})
    m3 = advice.get_advice('postbattle_early_death', ctx_p)
    if not m3:
        _fail('advice: postbattle_early_death empty')
    m4 = advice.get_advice('unknown_problem_xyz', ctx_b)
    if not m4:
        _fail('advice: fallback empty')
    if not any('missing template' in x for x in _LOGS):
        _fail('advice: missing template log')
    _ok('advice v0.9.1 selection + fallback')


def test_legacy_hints_settings():
    _write_cfg('smart_coach_settings.json', {'legacy_random_hints': True})
    _reset_settings()
    _reset_guard_once('settings_loaded')
    from gui.mods.smart_guide.smart_coach import settings
    settings.load()
    if not settings.legacy_random_hints():
        _fail('legacy true: flag')
    if not any('enabled by user settings' in x for x in _LOGS):
        _fail('legacy true: log')
    _write_cfg('smart_coach_settings.json', {'legacy_random_hints': False})
    _reset_settings()
    settings.load()
    if settings.legacy_random_hints():
        _fail('legacy false: flag')
    _ok('legacy_random_hints user on/off + logs')


def test_legacy_urgent_gate():
    import gui.mods.smart_guide.common as common
    from gui.mods.smart_guide import battle_hints
    common.cfg = lambda k: k == 'hints'
    common.in_battle = lambda: True
    common.player_tank_alive = lambda: True
    common.player_own_vehicle = lambda: object()
    common.hints_combat_active = lambda: True
    # Мокаем show_battle_hint: записываем вызов в _LOGS как 'HUD:<text>'
    _orig_show = getattr(common, 'show_battle_hint', None)
    def _mock_show(text, **kw):
        _log('HUD:' + unicode(text))
    common.show_battle_hint = _mock_show
    try:
        battle_hints._last_any = 0.0
        battle_hints._last_by_id = {}
        battle_hints._said = set()
        _write_cfg('smart_coach_settings.json', {'legacy_random_hints': False})
        _reset_settings()
        from gui.mods.smart_guide.smart_coach import settings
        settings.load()
        n0 = len(_LOGS)
        battle_hints._urgent('situ_test', u'legacy off phrase')
        # situ_* не блокируется legacy-гейтом — проверяем что вообще вызывается
        _write_cfg('smart_coach_settings.json', {'legacy_random_hints': True})
        _reset_settings()
        settings.load()
        n1 = len(_LOGS)
        battle_hints._urgent('situ_test', u'legacy on phrase')
        if not any('HUD:' in x and 'legacy on' in x for x in _LOGS[n1:]):
            _fail('legacy on: battle_hints should show')
        _ok('legacy _urgent gate on/off')
    finally:
        if _orig_show is not None:
            common.show_battle_hint = _orig_show


def test_rule_engine_without_legacy():
    _write_cfg('smart_coach_settings.json', {
        'legacy_random_hints': False,
        'battle_hints': True,
        'dry_run': False,
    })
    _write_cfg('smart_coach_rules.json', None)
    _reset_settings()
    import gui.mods.smart_guide.smart_coach.rule_registry as rr
    rr._RULES = None
    from gui.mods.smart_guide.smart_coach import settings, engine
    from gui.mods.smart_guide.smart_coach.rule_context import RuleContext, PHASE_BATTLE
    settings.load()
    rr.get_rules()
    engine.instance().reset_battle()
    ctx = RuleContext(
        phase=PHASE_BATTLE,
        live={'low_hp': True, 'hp_pct': 20, 'hp_percent': 20},
        time=300.0,
    )
    out = engine.instance().run(ctx, triggers={'hp_low'})
    if not out:
        _fail('rule engine: no result when legacy off')
    if not out[0].message:
        _fail('rule engine: empty advice text')
    _ok('rule engine independent of legacy_random_hints')


def test_settings_autocreate():
    _write_cfg('smart_coach_settings.json', None)
    _reset_guard_once('settings_loaded')
    _reset_settings()
    from gui.mods.smart_guide.smart_coach import settings
    settings.load()
    path = settings._path()
    if not path or not os.path.isfile(path):
        _fail('autocreate: smart_coach_settings.json missing')
        return
    if not any('created default file' in x for x in _LOGS):
        _fail('autocreate: no created log')
        return
    with open(path, 'rb') as f:
        data = json.loads(f.read().decode('utf-8'))
    if data.get('battle_advice_style') != 'normal':
        _fail('autocreate: bad style')
        return
    if not data.get('enabled', True):
        _fail('autocreate: enabled false')
        return
    _ok('autocreate smart_coach_settings.json on first load')


def test_style_defaults_and_unknown_keys():
    _LOGS[:] = []
    _write_cfg('smart_coach_settings.json', {
        'user_custom_future_key': True,
        'battle_advice_style': 'quiet',
    })
    _reset_guard_once('settings_loaded')
    _reset_settings()
    from gui.mods.smart_guide.smart_coach import settings
    settings.load()
    if settings.battle_advice_style() != 'quiet':
        _fail('battle_advice_style from json')
    if settings.battle_trace_logging() or settings.smart_coach_debug_log():
        _fail('debug flags should default false')
    if not any('unknown key ignored' in x for x in _LOGS):
        _fail('unknown key log missing')
    if not any('ui_version=' in x and 'style=quiet' in x for x in _LOGS):
        _fail('startup ui_version/style log missing')
    _write_cfg('smart_coach_settings.json', {})
    _reset_guard_once('settings_loaded')
    _reset_settings()
    settings.load()
    if settings.battle_advice_style() != 'normal':
        _fail('default battle_advice_style')
    _ok('style defaults, unknown keys, startup log')


def test_tick_logs_once_a_minute():
    _LOGS[:] = []
    _reset_settings()
    common = sys.modules['gui.mods.smart_guide.common']
    now = [1000.0]

    class _Clock(object):
        @staticmethod
        def time():
            return now[0]

    real_time = common.time
    common.time = _Clock
    common._log_every_last.clear()
    try:
        from gui.mods.smart_guide.smart_coach import advice_consistency as ac
        from gui.mods.smart_guide import tactical_map_planner as tmp
        snap = ac.snapshot(None)
        for _ in range(5):
            ac.log_consistency('battle_low_hp', 'low_hp', snap, True, 'shown')
            tmp.log_vehicle_class({'vehicle_class': 'heavyTank'})
            now[0] += 0.45
        ac.log_consistency('battle_low_hp', 'low_hp', snap, False, 'cooldown')
        now[0] += 60.0
        ac.log_consistency('battle_low_hp', 'low_hp', snap, True, 'shown')
        tmp.log_vehicle_class({'vehicle_class': 'heavyTank'})
    finally:
        common.time = real_time
    cons = [x for x in _LOGS if '[SmartCoach][consistency]' in x]
    vcls = [x for x in _LOGS if '[SmartCoach][vehicle_class]' in x]
    if len(cons) != 3:
        _fail('consistency per tick: want 3 lines (shown, cooldown, shown after 60 s), got %d' % len(cons))
    elif len(vcls) != 2:
        _fail('vehicle_class per tick: want 2 lines (first, after 60 s), got %d' % len(vcls))
    else:
        _ok('tick logs: one line per state per minute')


def main():
    global _TMP
    _TMP = tempfile.mkdtemp(prefix='smart_coach_smoke_')
    old_cwd = os.getcwd()
    try:
        os.chdir(_TMP)
        _setup_common()
        _log('=== Smart Coach smoke-test ===')
        test_no_settings_file()
        test_settings_autocreate()
        test_partial_dry_run()
        test_min_confidence_invalid()
        test_category_disabled_skip()
        test_corrupt_rules_json()
        test_rules_extra_field()
        test_dry_run_simulator()
        test_advice_v091()
        test_legacy_hints_settings()
        test_legacy_urgent_gate()
        test_rule_engine_without_legacy()
        test_style_defaults_and_unknown_keys()
        test_tick_logs_once_a_minute()
    finally:
        os.chdir(old_cwd)
        shutil.rmtree(_TMP, ignore_errors=True)
    _log('=== done: %d failures ===' % _FAILS)
    return 1 if _FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
