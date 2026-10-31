# -*- coding: utf-8 -*-
"""Smart Coach — мост настроек: меню ↔ JSON ↔ runtime."""
from __future__ import print_function

from gui.mods.smart_guide import common
from gui.mods.smart_guide.smart_coach import settings

_STYLE_KEYS = ('quiet', 'normal', 'active')
_STYLE_VOICE = {'quiet': 0, 'normal': 1, 'active': 2}

_HINT_INTENSITY = 2


def _sync_common():
    cfg = settings._get()
    en = bool(cfg.get('enabled', True))
    hints_on = en and bool(cfg.get('battle_hints', True))
    common._CFG['hints'] = hints_on
    common._CFG['coach'] = en and bool(cfg.get('postbattle_analysis', True))
    common._CFG['personal'] = en and bool(cfg.get('tank_advice', True))
    common._CFG['personal_auto'] = en and bool(cfg.get('auto_tank_advice', True))
    common._CFG['hints_intensity'] = _HINT_INTENSITY if hints_on else 1
    common.save_cfg()


def _log_change(key, value):
    common.log_info('[SmartCoach][settings] changed key=%s value=%s' % (key, value))


def reload_runtime():
    settings.load()
    _sync_common()
    common.log_info('[SmartCoach][settings] reloaded')


def save():
    if settings.save():
        common.log_info('[SmartCoach][settings] saved')
        reload_runtime()
        return True
    return False


def set_bool(key, value):
    if key not in settings._DEFAULT:
        return False
    cfg = settings._get()
    val = bool(value)
    cfg[key] = val
    if key == 'battle_hint_local':
        cfg['battle_hint_chat'] = val
    _log_change(key, val)
    return save()


def toggle(key):
    if key not in settings._DEFAULT:
        return None
    cfg = settings._get()
    cur = bool(cfg.get(key, False))
    cfg[key] = not cur
    _log_change(key, cfg[key])
    save()
    return cfg[key]


def set_enabled(on):
    return set_bool('enabled', on)


def toggle_enabled():
    return toggle('enabled')


def set_battle_hints(on):
    ok = set_bool('battle_hints', on)
    _sync_common()
    return ok


def toggle_battle_hints():
    v = toggle('battle_hints')
    _sync_common()
    return v


def set_postbattle(on):
    ok = set_bool('postbattle_analysis', on)
    _sync_common()
    return ok


def toggle_postbattle():
    v = toggle('postbattle_analysis')
    _sync_common()
    return v


def set_tank_advice(on):
    ok = set_bool('tank_advice', on)
    _sync_common()
    return ok


def toggle_tank_advice():
    v = toggle('tank_advice')
    _sync_common()
    return v


def set_auto_tank_advice(on):
    ok = set_bool('auto_tank_advice', on)
    _sync_common()
    return ok


def toggle_auto_tank_advice():
    v = toggle('auto_tank_advice')
    _sync_common()
    return v


def notify(text):
    line = u'Личный тренер: %s' % text
    ok, err = common.show_user_message(line)
    if not ok:
        common.log_info(line)
    return ok


_NOTIFY_LABELS = {
    'enabled': (u'Включён', lambda v: u'да' if v else u'нет'),
    'battle_hints': (u'Подсказки в бою', lambda v: u'включены' if v else u'выключены'),
    'postbattle_analysis': (u'Разбор после боя', lambda v: u'включён' if v else u'выключен'),
    'tank_advice': (u'Совет по танку', lambda v: u'включён' if v else u'выключен'),
    'auto_tank_advice': (u'Авто-совет', lambda v: u'включён' if v else u'выключен'),
    'battle_minimap_only': (u'Тихий режим', lambda v: u'в бою без текста, метки на миникарте' if v else u'выключен'),
    'learn_from_battles': (u'Учиться на моих боях', lambda v: u'включено' if v else u'выключено'),
    'battle_advice_style': (u'Стиль подсказок', lambda v: {
        'quiet': u'спокойно', 'normal': u'обычно', 'active': u'активно'}.get(v, v)),
}


def _notify_key(key, value):
    spec = _NOTIFY_LABELS.get(key)
    if spec is None:
        notify(u'настройки сохранены')
        return
    title, fmt = spec
    notify(u'%s — %s' % (title, fmt(value)))


_HINTS_LABELS = (u'Выключены', u'Только метки на миникарте, без текста', u'Спокойно — только важное',
                 u'Обычно', u'Активно — чаще и подробнее')
_TANK_LABELS = (u'Выключен', u'Только по запросу', u'Сам при смене танка')


def apply_ui_settings(ui, notify_user=True):
    """Словарь varName из ModsSettingsAPI → smart_coach_settings.json."""
    if not ui or not isinstance(ui, dict):
        return False
    # 'enabled' в ModsSettingsAPI = тумблер мода в шапке, не наша галочка.
    ui = dict(ui)
    ui.pop('enabled', None)
    if 'coach_enabled' in ui:
        ui['enabled'] = ui.pop('coach_enabled')
    # списки окна → те же ключи файла (подсказки: выкл / только метки / спокойно / обычно / активно)
    ui_modes = {}
    if 'battle_hints_mode' in ui:
        try:
            mode = max(0, min(4, int(ui.pop('battle_hints_mode'))))
        except Exception:
            mode = 3
        ui['battle_hints'] = mode > 0
        ui['battle_minimap_only'] = mode == 1
        if mode >= 2:
            ui['battle_advice_style'] = mode - 2
        ui_modes['battle_hints_mode'] = mode
    if 'tank_advice_mode' in ui:
        try:
            mode = max(0, min(2, int(ui.pop('tank_advice_mode'))))
        except Exception:
            mode = 2
        ui['tank_advice'] = mode > 0
        ui['auto_tank_advice'] = mode == 2
        ui_modes['tank_advice_mode'] = mode
    cfg = settings._get()
    changed = []
    bool_keys = (
        'enabled', 'battle_hints', 'postbattle_analysis', 'tank_advice',
        'auto_tank_advice', 'battle_minimap_only', 'learn_from_battles',
    )
    for key in bool_keys:
        if key not in ui:
            continue
        val = bool(ui[key])
        if bool(cfg.get(key, settings._DEFAULT.get(key, False))) != val:
            cfg[key] = val
            if key == 'battle_hint_local':
                cfg['battle_hint_chat'] = val
            _log_change(key, val)
            changed.append(key)
    if 'battle_advice_style' in ui:
        try:
            idx = int(ui['battle_advice_style'])
        except Exception:
            idx = 1
        idx = max(0, min(len(_STYLE_KEYS) - 1, idx))
        new_style = _STYLE_KEYS[idx]
        old_style = cfg.get('battle_advice_style', 'normal')
        if new_style != old_style:
            cfg['battle_advice_style'] = new_style
            cfg['battle_voice'] = _STYLE_VOICE.get(new_style, 1)
            common.log_info('[SmartCoach][settings] style changed %s -> %s' % (
                old_style, new_style))
            changed.append('battle_advice_style')
    if not changed:
        return False
    ok = save()
    if ok and notify_user:
        hints_keys = ('battle_hints', 'battle_minimap_only', 'battle_advice_style')
        tank_keys = ('tank_advice', 'auto_tank_advice')
        if any(k in hints_keys for k in changed) and 'battle_hints_mode' in ui_modes:
            notify(u'Подсказки в бою — %s' % _HINTS_LABELS[ui_modes['battle_hints_mode']].lower())
        elif any(k in tank_keys for k in changed) and 'tank_advice_mode' in ui_modes:
            notify(u'Совет по танку в ангаре — %s' % _TANK_LABELS[ui_modes['tank_advice_mode']].lower())
        else:
            _notify_key(changed[-1], cfg.get(changed[-1]))
    return ok


def reset_memory():
    """Кнопка «Сбросить память тренера»: копия в smart_coach_memory.bak.json."""
    try:
        from gui.mods.smart_guide.smart_coach import coach_memory
        n = coach_memory.reset()
    except Exception as ex:
        common.log_info('[SmartCoach][settings] memory reset failed: %s' % ex)
        n = -1
    if n < 0:
        notify(u'не удалось сбросить память тренера')
    elif n == 0:
        notify(u'память тренера уже пуста')
    else:
        notify(u'память тренера сброшена (%d боёв), копия — smart_coach_memory.bak.json' % n)
    return n


def init_sync():
    reload_runtime()
