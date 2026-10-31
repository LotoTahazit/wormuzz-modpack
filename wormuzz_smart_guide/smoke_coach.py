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


def test_own_battle_stats_from_efficiency():
    """arena.statistics в клиентах нет — урон из personalEfficiency (как панель урона игры)."""
    import imp
    _LOGS[:] = []
    common = sys.modules['gui.mods.smart_guide.common']
    names = ('helpers', 'skeletons', 'skeletons.gui', 'skeletons.gui.battle_session',
             'gui.battle_control', 'gui.battle_control.battle_constants')
    saved = dict((n, sys.modules.get(n)) for n in names)

    class _PET(object):
        DAMAGE, RECEIVED_DAMAGE, ASSIST_DAMAGE, BLOCKED_DAMAGE, DETECTION, STUN = range(6)

    class _Eff(object):
        def getTotalEfficiency(self, kind):
            return {_PET.DAMAGE: 1811, _PET.RECEIVED_DAMAGE: 300, _PET.ASSIST_DAMAGE: 420}.get(kind, 0)

    class _VO(object):
        frags = 2

    class _SP(object):
        shared = type('S', (object,), {'personalEfficiency': _Eff()})()

        def getArenaDP(self):
            return type('DP', (object,), {'getVehicleStats': lambda s, vid: _VO()})()

    try:
        hp = imp.new_module('helpers')
        hp.dependency = type('D', (object,), {'instance': staticmethod(lambda iface: _SP())})
        sys.modules['helpers'] = hp
        for n in names[1:4]:
            sys.modules[n] = imp.new_module(n)
        sys.modules['skeletons.gui.battle_session'].IBattleSessionProvider = object
        sys.modules['gui.battle_control'] = imp.new_module('gui.battle_control')
        bc = imp.new_module('gui.battle_control.battle_constants')
        bc.PERSONAL_EFFICIENCY_TYPE = _PET
        sys.modules['gui.battle_control.battle_constants'] = bc
        player = type('P', (object,), {'playerVehicleID': 7, 'arena': type('A', (object,), {})()})()
        st = common.own_battle_stats(player, 7)
        if not st or st.get('damageDealt') != 1811 or st.get('killCount') != 2 or st.get('damageReceived') != 300:
            _fail('own_battle_stats: damage/frags from personalEfficiency, got %r' % (st,))
        else:
            _ok('own_battle_stats: damage from battle efficiency (arena.statistics absent)')
    finally:
        for n, m in saved.items():
            if m is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = m


def test_stale_advice_needs_targets():
    """«Стоишь без урона — смени фланг / держи угол»: только при известном уроне и врагах в засвете."""
    _LOGS[:] = []
    from gui.mods.smart_guide.smart_coach import dynamic_intents as di

    def snap(team_spot, dmg_known=True, cls='mediumTank'):
        ev = {'stale_seconds': {'value': 40, 'quality': 'reliable'},
              'team_spot': {'value': team_spot, 'quality': 'reliable'},
              'hp_percent': {'value': 100, 'quality': 'reliable'},
              'lit': {'value': False, 'quality': 'reliable'}}
        ev['damage_done'] = ({'value': 0, 'quality': 'reliable'} if dmg_known
                             else {'value': None, 'quality': 'unknown'})
        return {'evidence': ev, 'vehicle_class': cls, 'class': cls, 'battle_phase': 'mid',
                'battle_time': 200}

    got = [di.select_dynamic_intent(snap(0))[0], di.select_dynamic_intent(snap(2, dmg_known=False))[0],
           di.select_dynamic_intent(snap(2))[0]]
    if got[0] == 'rotate_flank' or got[1] == 'rotate_flank' or got[2] != 'rotate_flank':
        _fail('stale advice: no targets / unknown damage must stay silent, targets + 0 dmg -> rotate: %r' % (got,))
    else:
        _ok('stale advice: only with spotted enemies and known damage')


def test_alone_needs_enemies_near():
    """Союзников рядом нет, но и врагов рядом нет (команда давит, враги далеко) — «один, откат» не нужен."""
    _LOGS[:] = []
    from gui.mods.smart_guide import battle_hints as bh
    saved = dict((k, getattr(bh, k)) for k in (
        '_role', '_lit', '_veh_hp', '_nearby_allies', '_team_spotted_enemies', '_phase', '_live_stats',
        '_veh_tags', '_urgent', '_enemies_near', '_battle_start', '_tactical_n'))
    shown = []
    enemies = [0]
    try:
        bh._role = lambda tags: 'mt'
        bh._lit = lambda veh: False
        bh._veh_hp = lambda veh: (1600.0, 1600.0)
        bh._nearby_allies = lambda p, veh: 0
        bh._team_spotted_enemies = lambda p: 0
        bh._phase = lambda: 'late'
        bh._live_stats = lambda p, veh: (1811, 2)
        bh._veh_tags = lambda veh: ()
        bh._urgent = lambda hid, txt: shown.append(hid)
        bh._enemies_near = lambda p, veh, radius=450.0: enemies[0]
        bh._battle_start = 1.0
        bh._tactical_n = 0
        bh._tac_once.clear()
        del bh._dmg_times[:]
        bh._poll_situational(object(), object())
        quiet = list(shown)
        enemies[0] = 2
        bh._poll_situational(object(), object())
        if quiet or shown != ['situ_alone']:
            _fail('alone hint: silent without enemies near, shown with them; got quiet=%r then %r' % (quiet, shown))
        else:
            _ok('alone hint: only when enemies are near')
    finally:
        for k, v in saved.items():
            setattr(bh, k, v)
        bh._tac_once.clear()


def test_no_retreat_when_team_is_near():
    """Урон без засвета: метка назад в тыл — только если своих рядом нет."""
    _LOGS[:] = []
    from gui.mods.smart_guide import tactical_map_planner as tmp
    saved = (tmp._allies_within, tmp._ally_rally_point, tmp._current_pos_sq, tmp.get_active_plan)
    allies = [0]
    try:
        tmp._allies_within = lambda radius: allies[0]
        tmp._ally_rally_point = lambda snapshot=None: ([0.17, 0.97], u'K2')
        tmp._current_pos_sq = lambda: ([0.4, 0.4], u'E5')
        tmp.get_active_plan = lambda: {}
        snap = {'vehicle_class': 'ht', 'class': 'ht'}
        alone = tmp.plan_for_advice('battle_blind_dmg', snap) or {}
        allies[0] = 3
        team = tmp.plan_for_advice('battle_blind_dmg', snap) or {}
        if alone.get('target_square') != u'K2' or team.get('target_square') or team.get('marker'):
            _fail('blind damage: rear marker only without allies near; got alone=%r team=%r' % (
                alone.get('target_square'), team.get('target_square')))
        else:
            _ok('blind damage: no rear marker when the team is near')
    finally:
        tmp._allies_within, tmp._ally_rally_point, tmp._current_pos_sq, tmp.get_active_plan = saved


def test_push_hint_and_damage_phrases():
    """«Давят без засвета — откат» молчит, когда свои рядом; фразы урона по своему классу без отката."""
    _LOGS[:] = []
    from gui.mods.smart_guide import battle_hints as bh
    from gui.mods.smart_guide.hints_phrases import POOLS
    saved = dict((k, getattr(bh, k)) for k in (
        '_role', '_lit', '_veh_hp', '_nearby_allies', '_team_spotted_enemies', '_phase', '_live_stats',
        '_veh_tags', '_urgent', '_enemies_near', '_battle_start', '_tactical_n', '_blind_n'))
    shown = []
    wide = [3]
    try:
        bh._role = lambda tags: 'ht'
        bh._lit = lambda veh: False
        bh._veh_hp = lambda veh: (1600.0, 1600.0)
        bh._nearby_allies = lambda p, veh, radius=120.0: 0 if radius <= 120.0 else wide[0]
        bh._team_spotted_enemies = lambda p: 0
        bh._phase = lambda: 'mid'
        bh._live_stats = lambda p, veh: (500, 0)
        bh._veh_tags = lambda veh: ()
        bh._urgent = lambda hid, txt: shown.append(hid)
        bh._enemies_near = lambda p, veh, radius=450.0: 0
        bh._battle_start = 1.0
        bh._tactical_n = 0
        bh._blind_n = 1
        bh._tac_once.clear()
        del bh._dmg_times[:]
        bh._poll_situational(object(), object())
        with_team = 'situ_push' in shown
        wide[0] = 0
        bh._tac_once.clear()
        bh._poll_situational(object(), object())
        alone = 'situ_push' in shown
    finally:
        for k, v in saved.items():
            setattr(bh, k, v)
        bh._tac_once.clear()
    bad = [t for key in ('dmg_ht', 'dmg_mt', 'dmg_lt') for t in POOLS[key]
           if any(w in t for w in (u'откат', u'отойди', u'уходи', u'от тяжа', u'от СТ', u'от ЛТ'))]
    if with_team or not alone or bad:
        _fail('push hint with team=%r alone=%r; retreat/attacker phrases in damage pools: %r' % (
            with_team, alone, bad[:3]))
    else:
        _ok('push hint only away from the team; damage phrases for own class, no retreat')


def test_postbattle_one_switch():
    """«Разбор после боя» — одна галка: показ в ангаре идёт за ней, отдельной «Окно разбора» нет."""
    _LOGS[:] = []
    from gui.mods.smart_guide.smart_coach import settings
    from gui.mods.smart_guide.smart_coach import settings_ui_modsapi as ui
    got = []
    for analysis, popup in ((False, True), (True, False)):
        _write_cfg('smart_coach_settings.json', {'postbattle_analysis': analysis, 'postbattle_popup': popup})
        _reset_guard_once('settings_loaded')
        _reset_settings()
        settings.load()
        got.append(settings.postbattle_popup())
    keys = set(ui._ui_values())
    if got != [False, True] or 'postbattle_popup' in keys:
        _fail('postbattle: popup must follow analysis %r, no separate UI key %r' % (got, sorted(keys)))
    else:
        _ok('postbattle: one switch for analysis and showing it')
    _write_cfg('smart_coach_settings.json', {})
    _reset_guard_once('settings_loaded')
    _reset_settings()
    settings.load()


def test_settings_window_modes():
    """Окно: взаимоисключающее — одним списком; список раскладывается в прежние ключи файла."""
    _LOGS[:] = []
    from gui.mods.smart_guide.smart_coach import settings
    from gui.mods.smart_guide.smart_coach import settings_ui_modsapi as ui
    from gui.mods.smart_guide.smart_coach import settings_bridge as sb
    rec = []

    class _T(object):
        def __getattr__(self, name):
            return lambda *a, **k: rec.append((name, a[0] if a else None, a[1] if len(a) > 1 else None)) or {}

    ui._build_template(_T())
    controls = [(n, v) for n, _l, v in rec if n in ('createCheckbox', 'createDropdown')]
    names = [v for _n, v in controls]
    bad = [k for k in ('battle_hints', 'battle_minimap_only', 'battle_advice_style', 'tank_advice',
                       'auto_tank_advice', 'postbattle_popup') if k in names]
    cases = (
        ({'battle_hints': False}, 0), ({'battle_hints': True, 'battle_minimap_only': True}, 1),
        ({'battle_hints': True, 'battle_minimap_only': False, 'battle_advice_style': 'active'}, 4))
    got = [ui.hints_mode(c) for c, _m in cases]
    saved_save = sb.save
    sb.save = lambda: True
    flags = []
    try:
        for mode in range(5):
            _write_cfg('smart_coach_settings.json', {})
            _reset_guard_once('settings_loaded')
            _reset_settings()
            settings.load()
            sb.apply_ui_settings({'battle_hints_mode': mode, 'tank_advice_mode': mode % 3}, notify_user=False)
            c = settings._get()
            flags.append((bool(c.get('battle_hints')), bool(c.get('battle_minimap_only')),
                          c.get('battle_advice_style'), bool(c.get('tank_advice')), bool(c.get('auto_tank_advice'))))
    finally:
        sb.save = saved_save
    want = [(False, False, 'normal', False, False), (True, True, 'normal', True, False),
            (True, False, 'quiet', True, True), (True, False, 'normal', False, False),
            (True, False, 'active', True, False)]
    if bad or 'battle_hints_mode' not in names or 'tank_advice_mode' not in names or got != [0, 1, 4] \
            or flags != want:
        _fail('settings window: separate controls %r, modes %r, flags %r' % (bad, got, flags))
    else:
        _ok('settings window: hints and tank advice are one choice each')
    _write_cfg('smart_coach_settings.json', {})
    _reset_guard_once('settings_loaded')
    _reset_settings()
    settings.load()


class _FakeEvent(object):
    def __init__(self):
        self._h = []

    def __iadd__(self, fn):
        self._h.append(fn)
        return self

    def __call__(self, *a):
        for fn in self._h:
            fn(*a)


class _FakeModsSettingsApi(object):
    """Логика izeberg ModsSettingsAPI 1.7.1 (api.py): шаблон/значения, сравнение версий, сборка окна."""

    def __init__(self, state):
        self.state = state
        self.saves = 0
        self.onSettingsChanged = _FakeEvent()
        self.onButtonClicked = _FakeEvent()

    def saveState(self):
        self.saves += 1

    def compareTemplates(self, new, old):
        if 'settingsVersion' in new and 'settingsVersion' in old:
            return new['settingsVersion'] > old['settingsVersion']
        return json.dumps(new, sort_keys=True) != json.dumps(old, sort_keys=True)

    def getSettingsFromTemplate(self, tpl):
        res = {}
        if 'enabled' in tpl:
            res['enabled'] = tpl['enabled']
        for col in ('column1', 'column2'):
            for comp in tpl.get(col, []):
                if 'varName' in comp and 'value' in comp:
                    res[comp['varName']] = comp['value']
        return res

    def setModTemplate(self, link, tpl, cb, btn=None):
        cur = self.state['templates'].get(link)
        if not cur or self.compareTemplates(tpl, cur):
            self.state['templates'][link] = tpl
            self.state['settings'][link] = self.getSettingsFromTemplate(tpl)
            self.saveState()
        self.onSettingsChanged += cb
        if btn is not None:
            self.onButtonClicked += btn
        return self.getModSettings(link, self.state['templates'][link])

    def getModSettings(self, link, tpl):
        cur = self.state['templates'].get(link)
        if tpl and cur and not self.compareTemplates(tpl, cur):
            return self.state['settings'].get(link)
        return None

    def registerCallback(self, link, cb, btn=None):
        self.onSettingsChanged += cb
        if btn is not None:
            self.onButtonClicked += btn

    def updateModSettings(self, link, vals):
        self.state['settings'][link] = vals
        self.onSettingsChanged(link, vals)

    def generateSettingsData(self):
        import copy
        out = []
        for link in sorted(self.state['templates']):
            tpl = copy.deepcopy(self.state['templates'][link])
            vals = self.getModSettings(link, tpl)
            if 'enabled' in tpl:
                tpl['enabled'] = vals['enabled']
            for col in ('column1', 'column2'):
                for comp in tpl.get(col, []):
                    if 'varName' in comp:
                        comp['value'] = vals[comp['varName']]
            out.append(tpl)
        return out


class _FakeTemplates(object):
    @staticmethod
    def createLabel(text, tooltip=''):
        return {'type': 'Label', 'text': text}

    @staticmethod
    def createEmpty(height=0):
        return {'type': 'Empty', 'height': height}

    @staticmethod
    def createButton(width=0, height=0, text=''):
        return {'width': width, 'height': height, 'text': text}

    @staticmethod
    def createCheckbox(text, varName, value, tooltip='', button=None):
        return {'type': 'CheckBox', 'text': text, 'varName': varName, 'value': value}

    @staticmethod
    def createDropdown(text, varName, options, value, tooltip='', button=None):
        return {'type': 'Dropdown', 'text': text, 'varName': varName, 'value': value,
                'options': [{'label': o} for o in options]}


def test_settings_window_never_breaks():
    """Пустое окно «Настройка модификаций» (KeyError в generateSettingsData): поверх 2.2.2 поставили
    старую сборку — шаблон в памяти окна новый, значения старые. Тренер чинит своё и чужое."""
    import copy
    import imp
    _LOGS[:] = []
    from gui.mods.smart_guide.smart_coach import settings
    from gui.mods.smart_guide.smart_coach import settings_ui_modsapi as ui
    _write_cfg('smart_coach_settings.json', {})
    _reset_guard_once('settings_loaded')
    _reset_settings()
    settings.load()
    own = ui._build_template(_FakeTemplates())
    old_vals = {'enabled': True, 'coach_enabled': True, 'battle_hints': True, 'battle_minimap_only': False,
                'battle_advice_style': 0, 'postbattle_analysis': True, 'tank_advice': False,
                'auto_tank_advice': False, 'learn_from_battles': True}
    future = copy.deepcopy(own)
    future['settingsVersion'] = ui._SETTINGS_VERSION + 1
    future['column1'].append(_FakeTemplates.createCheckbox(u'Новое', 'future_key', True))
    other = {'modDisplayName': u'Другой мод', 'settingsVersion': 3, 'enabled': True,
             'column1': [_FakeTemplates.createCheckbox(u'Галка', 'x', True)], 'column2': []}
    cases = (
        ('fresh', {}, {}),
        ('upgrade', {ui._MOD_LINKAGE: dict(own, settingsVersion=ui._SETTINGS_VERSION - 1)}, {ui._MOD_LINKAGE: old_vals}),
        ('old build over new', {ui._MOD_LINKAGE: copy.deepcopy(own)}, {ui._MOD_LINKAGE: old_vals}),
        ('newer template stored', {ui._MOD_LINKAGE: future}, {ui._MOD_LINKAGE: dict(old_vals, future_key=True)}),
        ('other mod missing value', {'other.mod': other}, {'other.mod': {'enabled': True}}),
    )
    mod = imp.new_module('gui.modsSettingsApi')
    mod.templates = _FakeTemplates
    saved_mod = sys.modules.get('gui.modsSettingsApi')
    sys.modules['gui.modsSettingsApi'] = mod
    bad = []
    try:
        for name, tpls, vals in cases:
            api = _FakeModsSettingsApi({'templates': copy.deepcopy(tpls), 'settings': copy.deepcopy(vals),
                                        'storage': {}})
            mod.g_modsSettingsApi = api
            ui._registered = False
            ui._attempts = 0
            if not ui._try_register():
                bad.append('%s: not registered' % name)
                continue
            try:
                data = api.generateSettingsData()
            except Exception as ex:
                bad.append('%s: window %s %s' % (name, type(ex).__name__, ex))
                continue
            mine = [t for t in data if t.get('modDisplayName') == ui._DISPLAY_NAME]
            if not mine or mine[0].get('settingsVersion') != ui._SETTINGS_VERSION:
                bad.append('%s: own template %r' % (name, mine and mine[0].get('settingsVersion')))
    finally:
        ui._registered = False
        ui._attempts = 0
        if saved_mod is None:
            sys.modules.pop('gui.modsSettingsApi', None)
        else:
            sys.modules['gui.modsSettingsApi'] = saved_mod
    if bad:
        _fail('settings window must never break: %s' % '; '.join(bad))
    else:
        _ok('settings window: own template and values always match, missing values filled')
    _write_cfg('smart_coach_settings.json', {})
    _reset_guard_once('settings_loaded')
    _reset_settings()
    settings.load()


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
        test_own_battle_stats_from_efficiency()
        test_stale_advice_needs_targets()
        test_alone_needs_enemies_near()
        test_no_retreat_when_team_is_near()
        test_push_hint_and_damage_phrases()
        test_postbattle_one_switch()
        test_settings_window_modes()
        test_settings_window_never_breaks()
    finally:
        os.chdir(old_cwd)
        shutil.rmtree(_TMP, ignore_errors=True)
    _log('=== done: %d failures ===' % _FAILS)
    return 1 if _FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
