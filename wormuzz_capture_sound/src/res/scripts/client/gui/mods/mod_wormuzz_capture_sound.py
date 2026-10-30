# -*- coding: utf-8 -*-
"""wormuZZ: звук захвата базы с выбором в «Настройка модификаций».

Клиент при старте захвата берёт имя звука из глобалов team_bases_ctrl (_BASE_CAPTURE_SOUND_NAME_ALLY —
захватывают нашу базу, _ENEMY — мы захватываем) и крутит его, пока захват идёт. Мод подменяет эти глобалы.
Таймер / сердцебиение / тишина — события-псевдонимы wormuzz_capture_*: XVM soundMapping (EXPROMT sounds.xc)
отправляет их в звуки банка XVM (installer/_build_capture_chimes.py). «Сирена» — исходное имя клиента.
"""
import BigWorld

LINKAGE = 'wormuzz.capture_sound'
VERSION = '1.0.0'
_PREFIX = '[wormuzz.capture_sound] '
_CHOICES = (  # (подпись, событие); None = сирена клиента
    (u'Таймер', 'wormuzz_capture_timer'),
    (u'Сердцебиение', 'wormuzz_capture_heartbeat'),
    (u'Сирена (как в игре)', None),
    (u'Без звука', 'wormuzz_capture_off'),
)
_SLOTS = (('ours', '_BASE_CAPTURE_SOUND_NAME_ALLY'), ('enemy', '_BASE_CAPTURE_SOUND_NAME_ENEMY'))
DEFAULTS = {'enabled': True, 'ours': 0, 'enemy': 3}
_settings = dict(DEFAULTS)
_vanilla = {}
_registered = False
_attempts = 0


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
    _log('ours=%s enemy=%s' % tuple(getattr(tbc, a, '?') for _, a in _SLOTS))


def _template(templates):
    names = [c[0] for c in _CHOICES]
    return {
        'modDisplayName': u'wormuZZ · Звук захвата базы',
        'settingsVersion': 1,
        'enabled': bool(_settings.get('enabled', True)),
        'column1': [
            templates.createDropdown(u'Захватывают нашу базу', 'ours', names, _settings['ours']),
            templates.createDropdown(u'Мы захватываем базу врага', 'enemy', names, _settings['enemy']),
        ],
        'column2': [
            templates.createLabel(u'Таймер и сердцебиение повторяются, пока идёт захват. '
                                  u'«Сирена» — звук самой игры.'),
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
    except Exception:
        pass
