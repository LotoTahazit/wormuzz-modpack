# -*- coding: utf-8 -*-
"""Smart Coach — ModsList + ModsSettingsAPI."""
from __future__ import print_function

import BigWorld

from gui.mods.smart_guide import common
from gui.mods.smart_guide.smart_coach import settings
from gui.mods.smart_guide.smart_coach import settings_bridge

_MOD_LINKAGE = 'wormuzz.smart_guide'
_MOD_LIST_ID = 'wormuzz.smart_guide'
_MOD_ICON = 'gui/maps/icons/wormuzz/smart_coach_modlist.png'
_DISPLAY_NAME = u'wormuZZ · Личный тренер'
_LIST_NAME = u'Личный тренер (wormuZZ)'
_SETTINGS_VERSION = 10
_GOLD = '#FFD966'
_STYLE_KEYS = ('quiet', 'normal', 'active')
_registered = False
_list_registered = False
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
    # Сырые значения JSON: геттеры глушатся тихим режимом, а updateModSettings
    # вызывает onSettingsChanged — иначе False записался бы в файл навсегда.
    cfg = settings.load()
    vals = dict((k, bool(cfg.get(k, settings._DEFAULT[k]))) for k in (
        'battle_hints', 'postbattle_analysis', 'tank_advice', 'auto_tank_advice',
        'postbattle_popup', 'battle_minimap_only'))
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
        templates.createCheckbox(
            u'Разбор после боя', 'postbattle_analysis', vals['postbattle_analysis']),
        templates.createCheckbox(
            u'Совет по выбранному танку', 'tank_advice', vals['tank_advice']),
        templates.createCheckbox(
            u'Авто-совет при смене танка', 'auto_tank_advice', vals['auto_tank_advice']),
        templates.createCheckbox(
            u'Окно разбора после боя', 'postbattle_popup', vals['postbattle_popup']),
        templates.createCheckbox(
            u'Тихий режим: только метка на миникарте (глушит всё выше)',
            'battle_minimap_only', vals['battle_minimap_only']),
        templates.createDropdown(
            u'Стиль подсказок', 'battle_advice_style',
            [u'Спокойно', u'Обычно', u'Активно'], vals['battle_advice_style']),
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


def _open_settings_window():
    try:
        from gui.modsSettingsApi import g_modsSettingsApi
        from gui.modsSettingsApi.view import loadView
        loadView(g_modsSettingsApi)
    except Exception as ex:
        _log('open settings failed: %s' % ex)


def _register_mods_list():
    global _list_registered
    if _list_registered:
        return True
    try:
        from gui.modsListApi import g_modsListApi
        g_modsListApi.addModification(
            id=_MOD_LIST_ID,
            name=_LIST_NAME,
            description=u'Подсказки в бою, разбор после боя, совет по танку',
            icon=_MOD_ICON,
            enabled=True,
            login=False,
            lobby=True,
            callback=_open_settings_window,
        )
        _list_registered = True
        _log('registered in ModsListAPI')
        return True
    except Exception as ex:
        _log('ModsListAPI failed: %s' % ex)
        return False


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
            g_modsSettingsApi.registerCallback(_MOD_LINKAGE, _on_settings_changed, None)
            g_modsSettingsApi.updateModSettings(_MOD_LINKAGE, _ui_values())
        else:
            g_modsSettingsApi.setModTemplate(
                _MOD_LINKAGE, tpl, _on_settings_changed, None)
        _registered = True
        _log('registered in ModsSettingsAPI')
        _register_mods_list()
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
