# -*- coding: utf-8 -*-
"""wormuZZ: звук захвата базы с выбором в «Настройка модификаций».

Клиент при старте захвата берёт имя звука из глобалов team_bases_ctrl (_BASE_CAPTURE_SOUND_NAME_ALLY —
захватывают нашу базу, _ENEMY — мы захватываем) и крутит его, пока захват идёт. Мод подменяет эти глобалы.
Таймер / сердцебиение / тишина — события-псевдонимы wormuzz_capture_*: XVM soundMapping (EXPROMT sounds.xc)
отправляет их в звуки банка XVM (installer/_build_capture_chimes.py). «Сирена» — исходное имя клиента.

1.1.0: последние 10 секунд захвата — тот же звук вдвое чаще (*_fast): по timeLeft из
BattleTeamsBasesController.invalidateTeamBasePoints подменяем звук в его __sounds[baseTeam] — дальше
игра сама глушит его, когда захват сбит или кончился. Нашу базу захватили — «банкрот»
(invalidateTeamBaseCaptured), отдельная галочка.

1.2.0: выстрел САУ (Vehicle.showShooting) — курица / «пиу» / вперемешку: случайный звук без повтора подряд,
новые события банка XVM wormuzz_arty_* (installer/_build_capture_chimes.py). Звуки XVM плоские (без
расстояния), поэтому чужая арта — только ближе ARTY_RANGE_M, своя — всегда.
"""
import random
import BigWorld

LINKAGE = 'wormuzz.capture_sound'
VERSION = '1.2.0'
_PREFIX = '[wormuzz.capture_sound] '
_CHOICES = (  # (подпись, событие); None = сирена клиента
    (u'Таймер', 'wormuzz_capture_timer'),
    (u'Сердцебиение', 'wormuzz_capture_heartbeat'),
    (u'Сирена (как в игре)', None),
    (u'Без звука', 'wormuzz_capture_off'),
)
_SLOTS = (('ours', '_BASE_CAPTURE_SOUND_NAME_ALLY'), ('enemy', '_BASE_CAPTURE_SOUND_NAME_ENEMY'))
DEFAULTS = {'enabled': True, 'ours': 0, 'enemy': 3, 'bankrupt': True, 'arty': 0}
_ARTY_CHOICES = (u'Курица', u'«Пиу-пиу»', u'Вперемешку', u'Выключено')
_CHICKEN = tuple('wormuzz_arty_chicken_%d' % i for i in range(1, 8))
_PIU = tuple('wormuzz_arty_piu_%d' % i for i in range(1, 4))
ARTY_RANGE_M = 300.0
_ARTY_DEDUP_S = 0.5  # предсказанный выстрел + серверный — один звук
# последние URGENT_S секунд захвата — тот же звук вдвое чаще; сирена и тишина — без ускорения
URGENT_S = 10.0
_FAST = {'wormuzz_capture_timer': 'wormuzz_capture_timer_fast',
         'wormuzz_capture_heartbeat': 'wormuzz_capture_heartbeat_fast'}
BANKRUPT = 'wormuzz_capture_bankrupt'
_CTRL = '_BattleTeamsBasesController__'
_settings = dict(DEFAULTS)
_vanilla = {}
_registered = False
_attempts = 0
_orig = {}  # исходные методы BattleTeamsBasesController
_urgent = {}  # baseTeam -> звук «последних секунд», который мы поставили
_bankrupt_done = set()
_keep = []  # держим «банкрот», пока звучит
_arty_last = {}  # vid -> время последнего звука
_arty_prev = [None]  # последний звук — не повторяем подряд
_arty_keep = []


def _log(msg):
    print(_PREFIX + msg)


def _event(key):
    try:
        idx = int(_settings.get(key, DEFAULTS[key]))
    except (TypeError, ValueError):
        idx = DEFAULTS[key]
    if not 0 <= idx < len(_CHOICES):
        idx = DEFAULTS[key]
    return _CHOICES[idx][1]


def apply_settings():
    """Глобалы читаются при каждом старте захвата — смена в настройках действует со следующего захвата."""
    try:
        from gui.battle_control.controllers import team_bases_ctrl as tbc
    except ImportError as ex:
        _log('team_bases_ctrl unavailable: %s' % ex)
        return
    for key, attr in _SLOTS:
        if attr not in _vanilla:
            if not hasattr(tbc, attr):
                _log('client has no %s, sound left as is' % attr)
                continue
            _vanilla[attr] = getattr(tbc, attr)
        event = _event(key) if _settings.get('enabled', True) else None
        setattr(tbc, attr, event or _vanilla[attr])
    _patch_ctrl(tbc)
    _patch_vehicle()
    _log('ours=%s enemy=%s arty=%s' % (tuple(getattr(tbc, a, '?') for _, a in _SLOTS)
                                       + (_settings.get('arty', 0),)))


def _patch_ctrl(tbc):
    cls = getattr(tbc, 'BattleTeamsBasesController', None)
    if cls is None or 'points' in _orig:
        return
    _orig['points'] = cls.invalidateTeamBasePoints
    _orig['captured'] = cls.invalidateTeamBaseCaptured
    cls.invalidateTeamBasePoints = _points_hook
    cls.invalidateTeamBaseCaptured = _captured_hook


def _is_enemy_base(ctrl, base_team):
    try:
        return bool(getattr(ctrl, _CTRL + 'battleCtx').getArenaDP().isEnemyTeam(base_team))
    except Exception:
        return int(getattr(BigWorld.player(), 'team', 0) or 0) != int(base_team)


def _sound2d(event):
    import SoundGroups
    return SoundGroups.g_instance.getSound2D(event)


def _hurry(ctrl, base_team, time_left, invaders, stopped):
    """Последние URGENT_S секунд: подменить звук захвата на ускоренный (и обратно, если захват замедлился)."""
    sounds = getattr(ctrl, _CTRL + 'sounds', None)
    if not isinstance(sounds, dict) or base_team not in sounds or not _settings.get('enabled', True):
        _urgent.pop(base_team, None)
        return
    if stopped or not invaders or time_left is None:
        return
    slot = 'enemy' if _is_enemy_base(ctrl, base_team) else 'ours'
    normal = _event(slot)
    fast = _FAST.get(normal)
    if not fast:
        return
    cur = sounds[base_team]
    urgent = cur is not None and cur is _urgent.get(base_team)
    left = float(time_left)
    if left <= URGENT_S and not urgent:
        event = fast
    elif left > URGENT_S + 3.0 and urgent:
        event = normal  # захватчиков стало меньше — снова обычный темп
    else:
        return
    snd = _sound2d(event)
    if snd is None:
        return
    try:
        cur.stop()
    except Exception:
        pass
    snd.play()
    sounds[base_team] = snd
    if event == fast:
        _urgent[base_team] = snd
    else:
        _urgent.pop(base_team, None)
    _log('%s base=%s slot=%s left=%.1f' % ('hurry' if event == fast else 'calm', base_team, slot, left))


def _points_hook(self, *args, **kwargs):
    out = _orig['points'](self, *args, **kwargs)
    try:
        if len(args) >= 6:
            _hurry(self, args[0], args[3], args[4], args[5])
    except Exception as ex:
        _log('hurry failed: %s' % ex)
    return out


def _bankrupt(ctrl, base_team, rest):
    if not _settings.get('enabled', True) or not _settings.get('bankrupt', True):
        return
    if _is_enemy_base(ctrl, base_team):
        return
    key = (id(ctrl), base_team, rest[0] if rest else None)
    if key in _bankrupt_done:
        return
    if len(_bankrupt_done) > 50:
        _bankrupt_done.clear()
    _bankrupt_done.add(key)
    snd = _sound2d(BANKRUPT)
    if snd is not None:
        snd.play()
        del _keep[:]
        _keep.append(snd)
        _log('bankrupt base=%s' % base_team)


def _patch_vehicle():
    if 'shoot' in _orig:
        return
    try:
        from Vehicle import Vehicle
    except ImportError as ex:
        _log('Vehicle unavailable: %s' % ex)
        return
    _orig['shoot'] = Vehicle.showShooting
    Vehicle.showShooting = _shoot_hook


def _arty_pool():
    if not _settings.get('enabled', True):
        return ()
    try:
        mode = int(_settings.get('arty', 0))
    except (TypeError, ValueError):
        mode = 0
    return {0: _CHICKEN, 1: _PIU, 2: _CHICKEN + _PIU}.get(mode, ())


def _is_spg(veh):
    try:
        return 'SPG' in veh.typeDescriptor.type.tags
    except Exception:
        return False


def _far(veh):
    """Дальше ARTY_RANGE_M от камеры (своя арта — никогда)."""
    try:
        if veh.id == BigWorld.player().playerVehicleID:
            return False
        p, c = veh.position, BigWorld.camera().position
        return (p.x - c.x) ** 2 + (p.y - c.y) ** 2 + (p.z - c.z) ** 2 > ARTY_RANGE_M ** 2
    except Exception:
        return False


def _arty(veh):
    pool = _arty_pool()
    if not pool or not _is_spg(veh) or _far(veh):
        return
    now = BigWorld.time()
    vid = getattr(veh, 'id', None)
    if now - _arty_last.get(vid, -100.0) < _ARTY_DEDUP_S:
        return
    _arty_last[vid] = now
    event = random.choice([e for e in pool if e != _arty_prev[0]] or list(pool))
    _arty_prev[0] = event
    snd = _sound2d(event)
    if snd is not None:
        snd.play()
        _arty_keep.append(snd)
        del _arty_keep[:-4]


def _shoot_hook(self, *args, **kwargs):
    out = _orig['shoot'](self, *args, **kwargs)
    try:
        _arty(self)
    except Exception as ex:
        _log('arty failed: %s' % ex)
    return out


def _captured_hook(self, base_team, *args, **kwargs):
    try:
        _bankrupt(self, base_team, args)
    except Exception as ex:
        _log('bankrupt failed: %s' % ex)
    return _orig['captured'](self, base_team, *args, **kwargs)


def _template(templates):
    names = [c[0] for c in _CHOICES]
    return {
        'modDisplayName': u'wormuZZ · Звук захвата базы',
        'settingsVersion': 3,
        'enabled': bool(_settings.get('enabled', True)),
        'column1': [
            templates.createDropdown(u'Захватывают нашу базу', 'ours', names, _settings['ours']),
            templates.createDropdown(u'Мы захватываем базу врага', 'enemy', names, _settings['enemy']),
            templates.createCheckbox(u'«Банкрот», когда нашу базу захватили', 'bankrupt',
                                     bool(_settings.get('bankrupt', True))),
            templates.createDropdown(u'Выстрел арты (своя и рядом)', 'arty', list(_ARTY_CHOICES),
                                     _settings.get('arty', 0)),
        ],
        'column2': [
            templates.createLabel(u'Таймер и сердцебиение повторяются, пока идёт захват, '
                                  u'а последние 10 секунд — вдвое чаще. «Сирена» — звук самой игры.'),
            templates.createLabel(u'Выстрел арты: каждый раз другой звук. Чужая САУ — ближе 300 м, '
                                  u'своя — всегда. Сам выстрел остаётся.'),
        ],
    }


def _on_changed(linkage, values):
    link = linkage[0] if isinstance(linkage, (tuple, list)) else linkage
    if link != LINKAGE:
        return
    _merge(values)
    apply_settings()


def _merge(values):
    if isinstance(values, dict):
        for k in DEFAULTS:
            if k in values:
                _settings[k] = values[k]


def _try_register():
    global _registered, _attempts
    _attempts += 1
    try:
        from gui.modsSettingsApi import g_modsSettingsApi, templates
    except Exception:
        return False
    try:
        tpl = _template(templates)
        saved = g_modsSettingsApi.getModSettings(LINKAGE, tpl)
        if saved:
            g_modsSettingsApi.registerCallback(LINKAGE, _on_changed, None)
        else:
            saved = g_modsSettingsApi.setModTemplate(LINKAGE, tpl, _on_changed, None)
        _merge(saved)
        _registered = True
        apply_settings()
        return True
    except Exception as ex:
        _log('ModsSettingsAPI register failed: %s' % ex)
        return False


def _retry():
    if _registered or _try_register():
        return
    if _attempts < 8:
        BigWorld.callback(2.0, _retry)
    else:
        _log('ModsSettingsAPI unavailable, defaults: timer / no sound')


def init():
    # Сразу — значения по умолчанию (без окна настроек тоже работает), потом — сохранённые из окна.
    try:
        apply_settings()
        if not _try_register():
            BigWorld.callback(1.5, _retry)
    except Exception as ex:
        _log('init failed: %s' % ex)


def fini():
    try:
        from gui.battle_control.controllers import team_bases_ctrl as tbc
        for attr, name in _vanilla.items():
            setattr(tbc, attr, name)
        cls = getattr(tbc, 'BattleTeamsBasesController', None)
        if cls is not None and 'points' in _orig:
            cls.invalidateTeamBasePoints = _orig.pop('points')
            cls.invalidateTeamBaseCaptured = _orig.pop('captured')
        if 'shoot' in _orig:
            from Vehicle import Vehicle
            Vehicle.showShooting = _orig.pop('shoot')
    except Exception:
        pass
