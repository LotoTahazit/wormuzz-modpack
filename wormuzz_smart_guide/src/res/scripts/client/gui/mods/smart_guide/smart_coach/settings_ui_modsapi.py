# -*- coding: utf-8 -*-
"""Smart Coach — только ModsSettingsAPI («Настройка модификаций»).

Своей кнопки в «Списке модификаций» (ModsListAPI) нет: она открывала то же
окно и дублировала общий мод настроек.
"""
from __future__ import print_function

import BigWorld

from gui.mods.smart_guide import common
from gui.mods.smart_guide.smart_coach import settings
from gui.mods.smart_guide.smart_coach import settings_bridge

_MOD_LINKAGE = 'wormuzz.smart_guide'
_DISPLAY_NAME = u'wormuZZ · Личный тренер'
_SETTINGS_VERSION = 13
_GOLD = '#FFD966'
_STYLE_KEYS = ('quiet', 'normal', 'active')
_MEMORY_TOOLTIP = (
    u'{HEADER}Учиться на моих боях{/HEADER}{BODY}Тренер запоминает, куда вы встали на старте '
    u'(карта, сторона, танк) и чем кончился бой, и советует стартовую клетку, которая лучше '
    u'работает именно у вас: «по вашему опыту: E5 — 4 боя, 3 победы». Память своя у каждого '
    u'игрока, в папке игры. Выключено — не запоминает и не советует по памяти. Кнопка «Сбросить '
    u'память тренера» очищает её (копия остаётся в smart_coach_memory.bak.json).{/BODY}')
_registered = False
_attempts = 0
_MAX_ATTEMPTS = 8


def _log(msg):
    common.log_info('[SmartCoach][settings-ui] ' + msg)


def _gold_html(text):
    return u'<font color="%s">%s</font>' % (_GOLD, text)


def _style_index():
    st = settings.battle_advice_style()
    try:
        return _STYLE_KEYS.index(st)
    except ValueError:
        return 1


def _ui_values():
    # Сырые значения JSON, не геттеры: updateModSettings вызывает onSettingsChanged —
    # любое «вычисленное» False записалось бы в файл навсегда.
    cfg = settings.load()
    vals = dict((k, bool(cfg.get(k, settings._DEFAULT[k]))) for k in (
        'battle_hints', 'postbattle_analysis', 'tank_advice', 'auto_tank_advice',
        'battle_minimap_only', 'learn_from_battles'))
    vals['coach_enabled'] = bool(cfg.get('enabled', True))
    # template['enabled'] есть → ModsSettingsAPI читает settings['enabled'], без ключа KeyError ломает всё окно
    vals['enabled'] = True
    vals['battle_advice_style'] = _style_index()
    return vals


def _build_template(templates):
    settings.load()
    vals = _ui_values()
    body = [
        templates.createCheckbox(
            u'Личный тренер включён', 'coach_enabled', vals['coach_enabled']),
        templates.createCheckbox(
            u'Подсказки в бою', 'battle_hints', vals['battle_hints']),
        # стиль и тихий режим — настройки самих подсказок: сразу под ними (окно не умеет их прятать)
        templates.createDropdown(
            u'Стиль подсказок в бою', 'battle_advice_style',
            [u'Спокойно', u'Обычно', u'Активно'], vals['battle_advice_style']),
        templates.createCheckbox(
            u'Тихий режим в бою: без текста, только метки «куда ехать» на миникарте',
            'battle_minimap_only', vals['battle_minimap_only']),
        # одна галка: разбор боя и его показ в ангаре (раньше ещё «Окно разбора после боя»)
        templates.createCheckbox(
            u'Разбор после боя', 'postbattle_analysis', vals['postbattle_analysis']),
        templates.createCheckbox(
            u'Совет по выбранному танку', 'tank_advice', vals['tank_advice']),
        templates.createCheckbox(
            u'Авто-совет при смене танка', 'auto_tank_advice', vals['auto_tank_advice']),
        templates.createCheckbox(
            u'Учиться на моих боях', 'learn_from_battles', vals['learn_from_battles'],
            tooltip=_MEMORY_TOOLTIP,
            button=templates.createButton(width=200, height=22, text=u'Сбросить память тренера')),
    ]
    col1 = [
        templates.createLabel(_gold_html(u'<b>wormuZZ</b> · Личный тренер v%s' % common.VERSION)),
        templates.createEmpty(8),
    ] + body
    return {
        'modDisplayName': _DISPLAY_NAME,
        'settingsVersion': _SETTINGS_VERSION,
        'enabled': True,
        'column1': col1,
        'column2': [],
    }


def _on_button_clicked(linkage, var_name, value=None):
    link = linkage[0] if isinstance(linkage, (tuple, list)) else linkage
    if link != _MOD_LINKAGE or var_name != 'learn_from_battles':
        return
    _log('memory reset from UI')
    settings_bridge.reset_memory()


def _repair_settings_state(api):
    """Удалить битые linkage-ключи tuple — ломают generateSettingsData()."""
    try:
        state = getattr(api, 'state', None)
        if not isinstance(state, dict):
            return
        removed = []
        for bag_name in ('templates', 'settings', 'storage'):
            bag = state.get(bag_name)
            if not isinstance(bag, dict):
                continue
            for key in bag.keys():
                if isinstance(key, basestring):
                    continue
                try:
                    del bag[key]
                    removed.append(repr(key))
                except Exception:
                    pass
        if removed and hasattr(api, 'saveState'):
            api.saveState()
            _log('repaired state, removed keys: %s' % ', '.join(removed))
    except Exception as ex:
        _log('state repair failed: %s' % ex)


def _on_settings_changed(linkage, ui_settings):
    link = linkage[0] if isinstance(linkage, (tuple, list)) else linkage
    if link != _MOD_LINKAGE:
        return
    _log('settings applied from UI')
    settings_bridge.apply_ui_settings(ui_settings or {})


def _try_register():
    global _registered, _attempts
    if _registered:
        _log('registration skipped already registered')
        return True
    _attempts += 1
    try:
        from gui.modsSettingsApi import g_modsSettingsApi, templates
    except Exception:
        if _attempts >= _MAX_ATTEMPTS:
            _log('ModsSettingsAPI unavailable, JSON settings only')
        return False
    try:
        _repair_settings_state(g_modsSettingsApi)
        tpl = _build_template(templates)
        saved = g_modsSettingsApi.getModSettings(_MOD_LINKAGE, tpl)
        if saved:
            g_modsSettingsApi.registerCallback(_MOD_LINKAGE, _on_settings_changed, _on_button_clicked)
            g_modsSettingsApi.updateModSettings(_MOD_LINKAGE, _ui_values())
        else:
            g_modsSettingsApi.setModTemplate(
                _MOD_LINKAGE, tpl, _on_settings_changed, _on_button_clicked)
        _registered = True
        _log('registered in ModsSettingsAPI')
        return True
    except Exception as ex:
        _log('register failed: %s' % ex)
        return False


def _retry_register():
    if _registered:
        return
    if _try_register():
        return
    if _attempts < _MAX_ATTEMPTS:
        try:
            BigWorld.callback(2.0, _retry_register)
        except Exception:
            pass


def init():
    if not common.guard_once('settings_ui_register',
                             '[SmartCoach][settings-ui] registration skipped already registered'):
        return
    if not _try_register():
        try:
            BigWorld.callback(1.5, _retry_register)
        except Exception:
            pass


def fini():
    pass
