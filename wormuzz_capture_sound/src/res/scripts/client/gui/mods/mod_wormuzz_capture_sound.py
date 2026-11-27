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

1.3.0: выстрел ЧУЖОЙ САУ — курица / «пиу» / вперемешку, случайный звук без повтора подряд (новые события банка
XVM wormuzz_arty_<клип>_v<0..3>, installer/_build_capture_chimes.py). Своя арта молчит. Триггер — трассер снаряда
(PlayerAvatar.showTracer: старт, скорость, гравитация — приходит и от далёкой арты): по траектории считаем, как
близко снаряд пролетит к игроку, и берём громкость v0 (далеко, тихо) ... v3 («в тебя», громче всего).
1.3.1: на Lesta один выстрел САУ — это несколько showTracer с разными shotID (залп). Раньше каждый трассер
включал свой клип, и за один выстрел орали сразу несколько звуков. Теперь один стрелок — один звук, пока
не пройдёт _ARTY_GAP.
1.4.0: звук выстрела арты убран из сборки модпака: ARTY_ENABLED = False — трассеры не перехватываются, пункта «Выстрел арты»
в настройках нет, событий wormuzz_arty_* в банке XVM тоже. Код и клипы оставлены; чтобы вернуть — ARTY_ENABLED = True,
добавить пункт в окно и положить события в банк (installer/_build_capture_chimes.py, ARTY_ENABLED).
"""
import random
import BigWorld

LINKAGE = 'wormuzz.capture_sound'
VERSION = '1.4.0'
ARTY_ENABLED = False  # выстрел арты вынут из сборки модпака, код оставлен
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
# пролёт снаряда от игрока, м -> уровень громкости (события *_v0..v3); дальше последнего — v0 (тихо)
ARTY_LEVELS_M = (120.0, 35.0, 10.0)
# Lesta: один выстрел САУ — несколько showTracer с разными shotID почти в один миг. Повтор того же
# стрелка в этом окне — тот же выстрел, второй клип не запускаем. Перезарядка САУ много длиннее.
_ARTY_GAP = 0.8
_TRACE_DT = 0.02
_TRACE_MAX_S = 30.0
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
_arty_shots = set()  # shotID, по которым уже кудахтали
_arty_prev = [None]  # последний клип — не повторяем подряд
_arty_keep = []
_arty_last = {}  # shooterID -> время последнего звука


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
    _patch_avatar()
    _log('ours=%s enemy=%s' % tuple(getattr(tbc, a, '?') for _, a in _SLOTS))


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


def _patch_avatar():
    if not ARTY_ENABLED or 'tracer' in _orig:
        return
    try:
        from Avatar import PlayerAvatar
    except ImportError as ex:
        _log('Avatar unavailable: %s' % ex)
        return
    _orig['tracer'] = PlayerAvatar.showTracer
    code = getattr(_orig['tracer'], '__code__', None) or _orig['tracer'].func_code
    _orig['tracer_args'] = code.co_varnames[1:code.co_argcount]  # WG и Lesta: разные сигнатуры
    PlayerAvatar.showTracer = _tracer_hook


def _arty_pool():
    if not ARTY_ENABLED or not _settings.get('enabled', True):
        return ()
    try:
        mode = int(_settings.get('arty', 0))
    except (TypeError, ValueError):
        mode = 0
    return {0: _CHICKEN, 1: _PIU, 2: _CHICKEN + _PIU}.get(mode, ())


def _shooter_is_spg(avatar, shooter_id):
    try:
        return 'SPG' in avatar.arena.vehicles[shooter_id]['vehicleType'].type.tags
    except Exception:
        return False


def _my_pos(avatar):
    """Свой танк (живой) или камера (после смерти)."""
    try:
        veh = BigWorld.entity(avatar.playerVehicleID)
        alive = getattr(veh, 'isAlive', None)
        if veh is not None and (alive() if callable(alive) else alive):
            return veh.position
    except Exception:
        pass
    try:
        return BigWorld.camera().position
    except Exception:
        return None


def closest_approach(start, vel, grav, me, max_dist):
    """Минимальное расстояние от траектории снаряда до точки me (м). grav — число (вниз) или вектор."""
    gx, gy, gz = (grav.x, grav.y, grav.z) if hasattr(grav, 'y') else (0.0, -abs(float(grav)), 0.0)
    hspeed = max(1.0, (vel.x * vel.x + vel.z * vel.z) ** 0.5)
    t_end = min(_TRACE_MAX_S, float(max_dist or 0) / hspeed if max_dist else _TRACE_MAX_S)
    best, t = None, 0.0
    while t <= t_end:
        x = start.x + vel.x * t + 0.5 * gx * t * t
        y = start.y + vel.y * t + 0.5 * gy * t * t
        z = start.z + vel.z * t + 0.5 * gz * t * t
        d = ((x - me.x) ** 2 + (y - me.y) ** 2 + (z - me.z) ** 2) ** 0.5
        if best is None or d < best:
            best = d
        if y < me.y - 5.0 and vel.y + gy * t < 0:  # ниже игрока и падает — уже упал, под землёй не считаем
            break
        t += _TRACE_DT
    return best


def arty_level(dist):
    """0 (далеко, тихо) ... 3 (в тебя)."""
    lvl = 0
    for i, lim in enumerate(ARTY_LEVELS_M):
        if dist is not None and dist <= lim:
            lvl = i + 1
    return lvl


def _arty_now():
    try:
        return float(BigWorld.time())
    except Exception:
        return None


def _arty(avatar, kw):
    pool = _arty_pool()
    shooter = kw.get('shooterID')
    if not pool or kw.get('isRicochet') or shooter == getattr(avatar, 'playerVehicleID', None):
        return
    if not _shooter_is_spg(avatar, shooter):
        return
    shot = kw.get('shotID')
    if shot in _arty_shots:
        return
    if len(_arty_shots) > 500:
        _arty_shots.clear()
    _arty_shots.add(shot)
    now = _arty_now()
    if now is not None:
        prev = _arty_last.get(shooter)
        if prev is not None and 0.0 <= now - prev < _ARTY_GAP:
            return
        _arty_last[shooter] = now
        if len(_arty_last) > 60:
            _arty_last.clear()
            _arty_last[shooter] = now
    me = _my_pos(avatar)
    grav = kw.get('gravity', kw.get('acceleration'))
    dist = None
    if me is not None and kw.get('refStartPoint') is not None and kw.get('velocity') is not None and grav is not None:
        dist = closest_approach(kw['refStartPoint'], kw['velocity'], grav, me, kw.get('maxShotDist'))
    clip = random.choice([e for e in pool if e != _arty_prev[0]] or list(pool))
    _arty_prev[0] = clip
    lvl = arty_level(dist)
    snd = _sound2d('%s_v%d' % (clip, lvl))
    if snd is not None:
        snd.play()
        _arty_keep.append(snd)
        del _arty_keep[:-6]


def _tracer_hook(self, *args, **kwargs):
    out = _orig['tracer'](self, *args, **kwargs)
    try:
        kw = dict(zip(_orig.get('tracer_args', ()), args))
        kw.update(kwargs)
        _arty(self, kw)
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
    column1 = [
        templates.createDropdown(u'Захватывают нашу базу', 'ours', names, _settings['ours']),
        templates.createDropdown(u'Мы захватываем базу врага', 'enemy', names, _settings['enemy']),
        templates.createCheckbox(u'«Банкрот», когда нашу базу захватили', 'bankrupt',
                                 bool(_settings.get('bankrupt', True))),
    ]
    column2 = [
        templates.createLabel(u'Таймер и сердцебиение повторяются, пока идёт захват, '
                              u'а последние 10 секунд — вдвое чаще. «Сирена» — звук самой игры.'),
    ]
    if ARTY_ENABLED:
        column1.append(templates.createDropdown(u'Выстрел арты', 'arty', list(_ARTY_CHOICES),
                                                _settings.get('arty', 0)))
        column2.append(templates.createLabel(u'Выстрел арты: каждый раз другой звук, и чем ближе к тебе летит '
                                             u'снаряд, тем громче. Своя арта молчит, сам выстрел остаётся.'))
    return {
        'modDisplayName': u'wormuZZ · Звук захвата базы',
        'settingsVersion': 4,
        'enabled': bool(_settings.get('enabled', True)),
        'column1': column1,
        'column2': column2,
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
        if 'tracer' in _orig:
            from Avatar import PlayerAvatar
            PlayerAvatar.showTracer = _orig.pop('tracer')
    except Exception:
        pass
