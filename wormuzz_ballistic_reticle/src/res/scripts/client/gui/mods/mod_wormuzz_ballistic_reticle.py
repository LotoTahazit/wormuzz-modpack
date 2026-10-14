# -*- coding: utf-8 -*-
"""
Фиксация баллистической дистанции (WG, py2.7) — wormuZZ, модпак.

Самостоятельная реализация по мотивам BalCalcMod (оригинал — Evgeni Kiselev / ktod;
далее Ktulho; GUI-сборка Aslain). Исходный код BalCalcMod не использовался.

Зачем: когда цель прячется за укрытие или движется, прицел «улетает» на дальний
фон (холм/небо ~600 м), и снаряд ПЕРЕЛЕТАЕТ цель. Мод фиксирует дистанцию наводки —
пушка держит нужный угол, снаряд ложится на дистанцию цели, а не за ней.

Как:
  • держишь клавишу фиксации (по умолч. E) — дистанция замораживается;
  • авто-фиксация: при наведении на врага в снайпере, ещё AUTO_TIMEOUT_S с после потери засвета;
  • перехват VehicleGunRotator.setShotPosition: точку наводки заменяем на ту же
    директорию прицела, но на зафиксированной дистанции (correctAim);
  • индикатор: число метров зафиксированной дистанции у прицела.

Своих фигур в прицеле не рисуем. Берём расчёт траектории клиента, не выдумываем.
"""
from __future__ import print_function

import io
import logging
import os

import BigWorld

_VERSION = '0.12.10'
_log = logging.getLogger('wormuzz.ballistic_reticle')
_LOGFILE = os.path.join(os.path.expanduser('~'), 'wormuzz_ballistic_reticle.log')

# Период опроса, c.
PERIOD = 0.05
# Авто-фиксация: держать дистанцию N c после потери цели (0 — авто выключено).
AUTO_TIMEOUT_S = 3.0
# Не фиксировать ближе этого — у домов/стен short aim + старый lock задирает пушку.
MIN_LOCK_M = 100.0
# Клавиша фиксации (Keys.*). Только E — Q не трогаем (часто занята снаряжением).
LOCK_KEY_NAMES = ('KEY_E',)

# Индикатор дистанции (CLIP: чуть выше центра прицела).
INDICATOR_POS = (0.0, 0.10, 1.0)
COLOR_LOCK_RGBA = (76, 217, 100, 255)
_HINT_TEXT = u'Дистанция: удерживай E'
_HINT_TEXT_ASCII = u'Hold E: lock distance'
_HINT_DURATION_S = 3.0
_HINT_SCHEDULE_DELAY_S = 1.0
_HINT_RETRY_S = 0.5
_HINT_RETRY_MAX_S = 5.0
_HINT_REASON = 'battle_start'
# Подсказка — по центру экрана, после старта боя (не на отсчёте).
HINT_PANEL_POS = (0.0, -0.06, 1.05)
HINT_PANEL_W = 720
HINT_PANEL_H = 48
HINT_COLOR_RGBA = (255, 244, 176, 255)
HINT_BG_ALPHA = 200

_initialized = False
_running = False
_patched_cls = None
_orig_ssp = None
_lock_keys = ()
_lock_key_ids = set()
_key_hold = False
_ih_cb_down = None
_ih_cb_up = None
_key_was = False
_key_lock_active = False
_auto_until = 0.0
_auto_dist = 0.0
_hud = None
_hint_bg = None
_hint_fg = None
_hint_shown_battle = False
_hint_scheduled = False
_hint_retry_t0 = 0.0
_period_hooked = False
_last_shown = None
_last_lock_on = None
_hint_until = 0.0
_hint_hide_token = 0
# Общее состояние фиксации (читается перехватчиком наводки).
_LOCK = {'on': False, 'dist': 0.0, 'last': 0.0}


def _info(msg):
    line = '[ballistic_reticle] ' + msg
    try:
        _log.info(line)
    except Exception:
        pass
    try:
        with io.open(_LOGFILE, 'a', encoding='utf-8') as f:
            f.write(line + u'\n')
    except Exception:
        pass


def _dist(a, b):
    dx = a.x - b.x
    dy = a.y - b.y
    dz = a.z - b.z
    return (dx * dx + dy * dy + dz * dz) ** 0.5


def _is_vec3(v):
    return v is not None and hasattr(v, 'x') and hasattr(v, 'y') and hasattr(v, 'z')


def _shot_pos_index(args):
    """WG 2.3: setShotPosition(shotPos, shotVec, ang) или (vehicleID, shotPos, shotVec, …)."""
    if not args:
        return None
    if _is_vec3(args[0]):
        return 0
    if len(args) > 1 and _is_vec3(args[1]):
        return 1
    return None


def _shot_vec_index(args, sp_idx):
    if sp_idx is None:
        return None
    vi = sp_idx + 1
    if len(args) > vi and _is_vec3(args[vi]):
        return vi
    return None


def _gun_ref(rotator, player=None):
    """Точка отсчёта наводки — дуло/корпус, не камера."""
    if rotator is not None:
        for name in ('_VehicleGunRotator__startPoint', 'startPoint', '_startPoint'):
            p = getattr(rotator, name, None)
            if _is_vec3(p):
                return p
    if player is None:
        try:
            player = BigWorld.player()
        except Exception:
            player = None
    if player is not None:
        try:
            m = player.getOwnVehicleMatrix()
            if m is not None:
                return m.translation
        except Exception:
            pass
    return BigWorld.camera().position


def _clamp_to_dist(ref, sp, lock_dist, shot_vec=None):
    import Math
    if shot_vec is not None:
        try:
            vx, vy, vz = shot_vec.x, shot_vec.y, shot_vec.z
            d = (vx * vx + vy * vy + vz * vz) ** 0.5
            if d > 0.01:
                k = lock_dist / d
                return Math.Vector3(ref.x + vx * k, ref.y + vy * k, ref.z + vz * k), lock_dist
        except Exception:
            pass
    vx, vy, vz = sp.x - ref.x, sp.y - ref.y, sp.z - ref.z
    d = (vx * vx + vy * vy + vz * vz) ** 0.5
    if d < 1.0:
        return sp, d
    k = lock_dist / d
    return Math.Vector3(ref.x + vx * k, ref.y + vy * k, ref.z + vz * k), d


def _patch_class(cls):
    global _patched_cls, _orig_ssp
    if cls is None or cls is _patched_cls:
        return cls is not None
    orig = getattr(cls, 'setShotPosition', None)
    if orig is None:
        return False

    def wrapper(self, *args, **kw):
        try:
            idx = _shot_pos_index(args)
            if idx is not None:
                sp = args[idx]
                svi = _shot_vec_index(args, idx)
                sv = args[svi] if svi is not None else None
                ref = _gun_ref(self)
                _, d = _clamp_to_dist(ref, sp, 1.0, sv)
                if d > 1.0:
                    _LOCK['last'] = d
                # Только укорачиваем дальние промахи (небо/холм).
                # Если луч уже короче lock (дом/стена) — не тянуть наружу: иначе пушка задирается.
                lock_d = _LOCK['dist']
                if (
                    _LOCK['on']
                    and lock_d >= MIN_LOCK_M
                    and d > lock_d + 1.0
                ):
                    new_sp, _ = _clamp_to_dist(ref, sp, lock_d, sv)
                    args = args[:idx] + (new_sp,) + args[idx + 1:]
        except Exception:
            pass
        return orig(self, *args, **kw)

    wrapper.wormuzz_br = True
    cls.setShotPosition = wrapper
    _patched_cls = cls
    _orig_ssp = orig
    _info('gunRotator patched: %s' % cls.__name__)
    return True


def _unpatch():
    global _patched_cls, _orig_ssp
    if _patched_cls is not None and _orig_ssp is not None:
        try:
            _patched_cls.setShotPosition = _orig_ssp
        except Exception:
            pass
    _patched_cls = None
    _orig_ssp = None


def _patch_alive():
    if _patched_cls is None or _orig_ssp is None:
        return False
    try:
        fn = getattr(_patched_cls, 'setShotPosition', None)
        return fn is not None and fn is not _orig_ssp
    except Exception:
        return False


def _ensure_patch(player=None):
    global _patched_cls, _orig_ssp
    if _patch_alive():
        return True
    _patched_cls = None
    _orig_ssp = None
    try:
        from VehicleGunRotator import VehicleGunRotator
        if _patch_class(VehicleGunRotator):
            return True
    except Exception as ex:
        _info('VehicleGunRotator import: %s' % ex)
    if player is not None:
        gr = getattr(player, 'gunRotator', None)
        if gr is not None:
            return _patch_class(gr.__class__)
    return False


def _patch_gun_rotator(player):
    _ensure_patch(player)


def _my_team(player):
    try:
        return player.team
    except Exception:
        pass
    try:
        return player.publicInfo.team
    except Exception:
        return None


def _target_distance(player):
    t = getattr(player, 'target', None)
    if t is None:
        return 0.0
    try:
        from Vehicle import Vehicle
        if not isinstance(t, Vehicle):
            return 0.0
        alive = getattr(t, 'isAlive', None)
        if callable(alive) and not alive():
            return 0.0
        my = _my_team(player)
        pub = getattr(t, 'publicInfo', None)
        if my is not None and pub is not None and pub.team == my:
            return 0.0
        return _dist(_gun_ref(None, player), t.position)
    except Exception:
        return 0.0


def _ctrl_mode(player):
    ih = getattr(player, 'inputHandler', None)
    return getattr(ih, 'ctrlModeName', None) if ih is not None else None


def _live_aim_distance(player):
    """Дистанция прицела без _LOCK — для обновления last."""
    ref = _gun_ref(getattr(player, 'gunRotator', None), player)
    ih = getattr(player, 'inputHandler', None)
    if ih is not None:
        fn = getattr(ih, 'getDesiredShotPoint', None)
        if callable(fn):
            try:
                p = fn()
                if p is not None:
                    d = _dist(ref, p)
                    if d > 1.0:
                        return d
            except Exception:
                pass
    gr = getattr(player, 'gunRotator', None)
    if gr is not None:
        mi = getattr(gr, 'markerInfo', None)
        if mi and len(mi) > 1 and _is_vec3(mi[1]):
            try:
                d = _dist(ref, mi[1])
                if d > 1.0:
                    return d
            except Exception:
                pass
    return 0.0


def _aim_range(player):
    """Дистанция для фиксации: цель → live aim → last."""
    tdist = _target_distance(player)
    if tdist > 0:
        return tdist
    live = _live_aim_distance(player)
    if live > 1.0:
        return live
    if _LOCK['last'] > 1.0:
        return _LOCK['last']
    return 0.0


def _sniper_mode(player):
    mode = _ctrl_mode(player)
    if mode is None:
        return False
    m = str(mode).lower()
    return m == 'sniper' or m.endswith('sniper')


# --- логика фиксации --------------------------------------------------------

def _key_down():
    if _key_hold:
        return True
    for k in _lock_keys:
        try:
            if BigWorld.isKeyDown(k):
                return True
        except Exception:
            pass
    return False


def _ih_key_down(ev):
    global _key_hold
    try:
        if ev.key in _lock_key_ids:
            _key_hold = True
    except Exception:
        pass


def _ih_key_up(ev):
    global _key_hold
    try:
        if ev.key in _lock_key_ids:
            _key_hold = False
    except Exception:
        pass


def _bind_ih():
    global _ih_cb_down, _ih_cb_up
    try:
        from gui import InputHandler
        g = InputHandler.g_instance
        if g is None:
            return
        _ih_cb_down = _ih_key_down
        _ih_cb_up = _ih_key_up
        g.onKeyDown += _ih_cb_down
        g.onKeyUp += _ih_cb_up
    except Exception as ex:
        _info('InputHandler bind: %s' % ex)


def _unbind_ih():
    global _ih_cb_down, _ih_cb_up, _key_hold
    _key_hold = False
    if _ih_cb_down is None:
        return
    try:
        from gui import InputHandler
        g = InputHandler.g_instance
        if g is not None:
            g.onKeyDown -= _ih_cb_down
            g.onKeyUp -= _ih_cb_up
    except Exception:
        pass
    _ih_cb_down = None
    _ih_cb_up = None


def _update_lock():
    global _key_was, _key_lock_active, _auto_until, _auto_dist, _last_lock_on, _last_shown
    player = BigWorld.player()
    if player is None:
        _LOCK['on'] = False
        return
    now = BigWorld.time()
    tdist = _target_distance(player)
    live = _live_aim_distance(player)
    if live > 1.0:
        _LOCK['last'] = live
    aim = tdist if tdist > 0 else (live if live > 0 else _LOCK['last'])

    key_down = _key_down()

    key_lock = False
    if key_down:
        if not _key_was or _LOCK['dist'] < MIN_LOCK_M:
            if aim >= MIN_LOCK_M:
                _LOCK['dist'] = aim
            elif live >= MIN_LOCK_M:
                _LOCK['dist'] = live
            elif not _key_was:
                _info('lock key skip dist=%.0f (need >=%.0f; target=%.0f live=%.0f last=%.0f)' % (
                    aim, MIN_LOCK_M, tdist, live, _LOCK['last']))
        if _LOCK['dist'] >= MIN_LOCK_M:
            key_lock = True
    _key_was = key_down
    _key_lock_active = key_lock

    auto_lock = False
    if AUTO_TIMEOUT_S > 0:
        aim_d = live if live > 0 else (tdist if tdist > 0 else _LOCK['last'])
        if aim_d >= MIN_LOCK_M and _sniper_mode(player):
            _auto_dist = aim_d
            _auto_until = now + AUTO_TIMEOUT_S
        if now < _auto_until and _auto_dist >= MIN_LOCK_M:
            auto_lock = True

    if key_lock:
        _LOCK['on'] = True
    elif auto_lock:
        _LOCK['on'] = True
        _LOCK['dist'] = _auto_dist
    else:
        _LOCK['on'] = False

    if _LOCK['on'] != _last_lock_on:
        _last_lock_on = _LOCK['on']
        _last_shown = None
        _info('lock %s dist=%.0f' % ('ON' if _LOCK['on'] else 'OFF', _LOCK['dist']))


# --- индикатор --------------------------------------------------------------

def _combat_period():
    try:
        from constants import ARENA_PERIOD
        return ARENA_PERIOD.BATTLE
    except Exception:
        return 2


def _combat_active():
    try:
        from Avatar import PlayerAvatar
        p = BigWorld.player()
        if p is None or not isinstance(p, PlayerAvatar):
            return False
        arena = p.arena
        if arena is None:
            return False
        return int(arena.period) == int(_combat_period())
    except Exception:
        return False


def _bg_fill(cols, rows):
    row = u'\u2588' * cols
    return u'\n'.join([row] * rows)


def _hud_create():
    global _hud
    if _hud is not None:
        return
    try:
        import GUI
        t = GUI.Text('')
        t.font = 'default_medium.font'
        t.horizontalAnchor = 'CENTER'
        t.verticalAnchor = 'CENTER'
        t.horizontalPositionMode = 'CLIP'
        t.verticalPositionMode = 'CLIP'
        t.position = INDICATOR_POS
        t.colour = COLOR_LOCK_RGBA
        GUI.addRoot(t)
        t.visible = False
        _hud = t
        _info('HUD created')
    except Exception as ex:
        _info('HUD create failed: %s' % ex)


def _hint_layer_create():
    global _hint_bg, _hint_fg
    if _hint_fg is not None:
        return
    try:
        import GUI
        bg = GUI.Text('')
        bg.font = 'default_medium.font'
        bg.horizontalAnchor = 'CENTER'
        bg.verticalAnchor = 'CENTER'
        bg.horizontalPositionMode = 'CLIP'
        bg.verticalPositionMode = 'CLIP'
        bg.position = HINT_PANEL_POS
        try:
            bg.multiline = True
        except Exception:
            pass
        cols = max(40, HINT_PANEL_W // 14)
        rows = max(2, HINT_PANEL_H // 20)
        bg.text = _bg_fill(cols, rows)
        bg.colour = (0, 0, 0, HINT_BG_ALPHA)
        bg.visible = False
        GUI.addRoot(bg)
        fg = GUI.Text('')
        fg.font = 'default_medium.font'
        fg.horizontalAnchor = 'CENTER'
        fg.verticalAnchor = 'CENTER'
        fg.horizontalPositionMode = 'CLIP'
        fg.verticalPositionMode = 'CLIP'
        fg.position = HINT_PANEL_POS
        fg.colour = HINT_COLOR_RGBA
        fg.visible = False
        try:
            fg.explicitWidth = HINT_PANEL_W - 40
            fg.explicitHeight = HINT_PANEL_H
        except Exception:
            pass
        GUI.addRoot(fg)
        _hint_bg = bg
        _hint_fg = fg
        _info('hint panel created')
    except Exception as ex:
        _info('hint panel create failed: %s' % ex)


def _hint_layer_destroy():
    global _hint_bg, _hint_fg
    for ref in (_hint_fg, _hint_bg):
        if ref is not None:
            try:
                import GUI
                GUI.delRoot(ref)
            except Exception:
                pass
    _hint_bg = None
    _hint_fg = None


def _hud_update():
    global _last_shown
    if _hud is None:
        return
    show = _key_lock_active and _LOCK['dist'] > 1.0
    nodist = _key_down() and not show and _LOCK['last'] <= 1.0
    val = int(round(_LOCK['dist'])) if show else None
    if val == _last_shown and not nodist and (show or not _hud.visible):
        return
    _last_shown = val if show else (-1 if nodist else None)
    try:
        if show:
            # GUI.Text: шрифты клиента — символы 32–255, кириллица = каракули.
            _hud.text = u'%d m' % val
            _hud.visible = True
        elif nodist:
            _hud.text = u'-- m'
            _hud.visible = True
        else:
            _hud.text = u''
            _hud.visible = False
    except Exception:
        pass


def _player_msg(text):
    """Панель сообщений боя (Flash, кириллица работает)."""
    try:
        from frameworks.wulf import WindowLayer
        from helpers import dependency
        from skeletons.gui.app_loader import IAppLoader
        from gui.Scaleform.genConsts.BATTLE_VIEW_ALIASES import BATTLE_VIEW_ALIASES
        app = dependency.instance(IAppLoader).getDefBattleApp()
        page = app.containerManager.getContainer(WindowLayer.VIEW).getView()
        page.getComponent(BATTLE_VIEW_ALIASES.PLAYER_MESSAGES).as_showGoldMessageS('wormuzz_baldist', text)
        return True
    except Exception as ex:
        _info('player message failed: %s' % ex)
        return False


def _hud_hint():
    global _hint_until, _hint_hide_token
    _hint_layer_create()
    if _hint_fg is None:
        return
    _hint_hide_token += 1
    tok = _hint_hide_token
    try:
        now = BigWorld.time()
        _hint_fg.text = _HINT_TEXT_ASCII
        _hint_fg.visible = True
        _hint_until = now + _HINT_DURATION_S
        combat = 'true' if _combat_active() else 'false'
        _info('battle hint show %.1fs combat=%s reason=%s' % (
            _HINT_DURATION_S, combat, _HINT_REASON))
        BigWorld.callback(_HINT_DURATION_S, lambda t=tok: _hud_hint_hide(t))
    except Exception as ex:
        _info('battle hint failed: %s' % ex)


def _hud_hint_hide(tok=None):
    global _hint_until
    if tok is not None and tok != _hint_hide_token:
        return
    _hint_until = 0.0
    try:
        if _hint_fg is not None:
            _hint_fg.visible = False
        if _hint_bg is not None:
            _hint_bg.visible = False
    except Exception:
        pass
    _info('battle hint hidden reason=timeout')


def _hint_ui_ready():
    _hint_layer_create()
    return _hint_fg is not None


def _hint_retry_show():
    global _hint_shown_battle
    if not _running or _hint_shown_battle:
        return
    if _player_msg(_HINT_TEXT):
        _hint_shown_battle = True
        _info('battle hint show via player_messages reason=%s' % _HINT_REASON)
        return
    try:
        elapsed = BigWorld.time() - _hint_retry_t0
    except Exception:
        elapsed = _HINT_RETRY_MAX_S
    if elapsed < _HINT_RETRY_MAX_S:
        try:
            BigWorld.callback(_HINT_RETRY_S, _hint_retry_show)
        except Exception:
            pass
        return
    if _hint_ui_ready():
        _hint_shown_battle = True
        _hud_hint()


def _schedule_battle_hint():
    global _hint_scheduled, _hint_retry_t0
    if not _running or _hint_shown_battle or _hint_scheduled:
        return
    _hint_scheduled = True
    try:
        _hint_retry_t0 = BigWorld.time()
    except Exception:
        _hint_retry_t0 = 0.0
    _info('hint scheduled delay=%.1fs duration=%.1fs reason=%s' % (
        _HINT_SCHEDULE_DELAY_S, _HINT_DURATION_S, _HINT_REASON))
    try:
        BigWorld.callback(_HINT_SCHEDULE_DELAY_S, _hint_retry_show)
    except Exception:
        _hint_retry_show()


def _try_show_battle_hint():
    """Legacy hook — hint fires once via _schedule_battle_hint."""
    if not _hint_shown_battle and not _hint_scheduled:
        _schedule_battle_hint()


def _poll_combat_hint():
    if not _running or _hint_shown_battle or _hint_scheduled:
        return
    _schedule_battle_hint()


def _on_period_change(period, *_a, **_k):
    pass


def _hook_period():
    global _period_hooked
    if _period_hooked:
        return
    try:
        from PlayerEvents import g_playerEvents
        if hasattr(g_playerEvents, 'onArenaPeriodChanged'):
            g_playerEvents.onArenaPeriodChanged += _on_period_change
            _period_hooked = True
            _info('subscribed onArenaPeriodChanged')
    except Exception as ex:
        _info('period hook failed: %s' % ex)


def _show_battle_hint_delayed():
    _try_show_battle_hint()


def _hud_destroy():
    global _hud, _last_shown
    if _hud is not None:
        try:
            import GUI
            GUI.delRoot(_hud)
        except Exception:
            pass
    _hud = None
    _last_shown = None
    _hint_layer_destroy()


# --- цикл -------------------------------------------------------------------

def _tick():
    if not _running:
        return
    try:
        _patch_gun_rotator(BigWorld.player())
        _update_lock()
        _hud_update()
    except Exception:
        pass
    try:
        BigWorld.callback(PERIOD, _tick)
    except Exception:
        pass


# --- события боя ------------------------------------------------------------

def _resolve_keys():
    global _lock_keys, _lock_key_ids
    ids = []
    key_set = set()
    try:
        import Keys
        for name in LOCK_KEY_NAMES:
            k = getattr(Keys, name, None)
            if k is not None and k not in key_set:
                ids.append(k)
                key_set.add(k)
    except Exception:
        pass
    _lock_keys = tuple(ids)
    _lock_key_ids = key_set


def _on_battle_loaded(*_a, **_k):
    global _running, _key_was, _key_lock_active, _auto_until, _auto_dist
    global _last_lock_on, _key_hold, _hint_until, _hint_hide_token, _last_shown
    global _hint_shown_battle, _hint_scheduled, _hint_retry_t0
    _key_was = False
    _key_hold = False
    _key_lock_active = False
    _auto_until = 0.0
    _auto_dist = 0.0
    _last_lock_on = None
    _last_shown = None
    _hint_shown_battle = False
    _hint_scheduled = False
    _hint_retry_t0 = 0.0
    _hint_hide_token += 1
    _hint_until = 0.0
    _LOCK['on'] = False
    _LOCK['dist'] = 0.0
    _LOCK['last'] = 0.0
    _resolve_keys()
    _bind_ih()
    _ensure_patch(BigWorld.player())
    _hud_create()
    _hint_layer_create()
    _hook_period()
    _running = True
    BigWorld.callback(0.5, _tick)
    _schedule_battle_hint()
    _info('v%s armed (keys=%s ids=%s auto=%ss patched=%s hint=%s)' % (
        _VERSION, LOCK_KEY_NAMES, _lock_keys, AUTO_TIMEOUT_S, _patch_alive(),
        _HINT_REASON))


def _on_battle_destroy(*_a, **_k):
    global _running, _hint_until, _hint_hide_token, _hint_shown_battle
    global _hint_scheduled, _hint_retry_t0
    _running = False
    _hint_shown_battle = False
    _hint_scheduled = False
    _hint_retry_t0 = 0.0
    _hint_hide_token += 1
    _hint_until = 0.0
    _unbind_ih()
    _hud_destroy()
    _unpatch()


def _subscribe():
    try:
        from PlayerEvents import g_playerEvents
        g_playerEvents.onAvatarReady += _on_battle_loaded
        g_playerEvents.onAvatarBecomeNonPlayer += _on_battle_destroy
        _info('subscribed to player events')
        return True
    except Exception as ex:
        _info('subscribe failed: %s' % ex)
        return False


def init():
    global _initialized
    if _initialized:
        return
    _initialized = True
    _info('v%s loaded (wormuZZ; по мотивам BalCalcMod)' % _VERSION)
    _ensure_patch()
    if not _subscribe():
        for t in (2.0, 5.0, 10.0):
            BigWorld.callback(t, _subscribe)


def fini():
    global _running
    _running = False
    _hud_destroy()
    _unpatch()
    _info('unloaded')
