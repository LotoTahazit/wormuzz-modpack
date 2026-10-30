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
"""
import BigWorld

LINKAGE = 'wormuzz.capture_sound'
VERSION = '1.1.0'
_PREFIX = '[wormuzz.capture_sound] '
_CHOICES = (  # (подпись, событие); None = сирена клиента
    (u'Таймер', 'wormuzz_capture_timer'),
    (u'Сердцебиение', 'wormuzz_capture_heartbeat'),
    (u'Сирена (как в игре)', None),
    (u'Без звука', 'wormuzz_capture_off'),
)
_SLOTS = (('ours', '_BASE_CAPTURE_SOUND_NAME_ALLY'), ('enemy', '_BASE_CAPTURE_SOUND_NAME_ENEMY'))
DEFAULTS = {'enabled': True, 'ours': 0, 'enemy': 3, 'bankrupt': True}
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
    _log('ours=%s enemy=%s' % tuple(getattr(tbc, a, '?') for _, a in _SLOTS))


def _patch_ctrl(tbc):
    cls = getattr(tbc, 'BattleTeamsBasesController', None)
    if cls is None or _orig:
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
        'settingsVersion': 2,
        'enabled': bool(_settings.get('enabled', True)),
        'column1': [
            templates.createDropdown(u'Захватывают нашу базу', 'ours', names, _settings['ours']),
            templates.createDropdown(u'Мы захватываем базу врага', 'enemy', names, _settings['enemy']),
            templates.createCheckbox(u'«Банкрот», когда нашу базу захватили', 'bankrupt',
                                     bool(_settings.get('bankrupt', True))),
        ],
        'column2': [
            templates.createLabel(u'Таймер и сердцебиение повторяются, пока идёт захват, '
                                  u'а последние 10 секунд — вдвое чаще. «Сирена» — звук самой игры.'),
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
        if cls is not None and _orig:
            cls.invalidateTeamBasePoints = _orig.pop('points')
            cls.invalidateTeamBaseCaptured = _orig.pop('captured')
    except Exception:
        pass
