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
_SETTINGS_VERSION = 14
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


# Взаимоисключающее — одним списком (окно не умеет гасить зависимые пункты):
# подсказки: выкл / только метки / спокойно / обычно / активно; совет по танку: выкл / по запросу / сам.
HINTS_MODES = (u'Выключены', u'Только метки на миникарте, без текста', u'Спокойно — только важное',
               u'Обычно', u'Активно — чаще и подробнее')
TANK_MODES = (u'Выключен', u'Только по запросу', u'Сам при смене танка')


def hints_mode(cfg):
    if not bool(cfg.get('battle_hints', True)):
        return 0
    if bool(cfg.get('battle_minimap_only', False)):
        return 1
    try:
        return 2 + _STYLE_KEYS.index(cfg.get('battle_advice_style', 'normal'))
    except ValueError:
        return 3


def tank_mode(cfg):
    if not bool(cfg.get('tank_advice', True)):
        return 0
    return 2 if bool(cfg.get('auto_tank_advice', True)) else 1


def _ui_values():
    # Сырые значения JSON, не геттеры: updateModSettings вызывает onSettingsChanged —
    # любое «вычисленное» False записалось бы в файл навсегда.
    cfg = settings.load()
    vals = dict((k, bool(cfg.get(k, settings._DEFAULT[k]))) for k in (
        'postbattle_analysis', 'learn_from_battles'))
    vals['coach_enabled'] = bool(cfg.get('enabled', True))
    # template['enabled'] есть → ModsSettingsAPI читает settings['enabled'], без ключа KeyError ломает всё окно
    vals['enabled'] = True
    vals['battle_hints_mode'] = hints_mode(cfg)
    vals['tank_advice_mode'] = tank_mode(cfg)
    return vals


def _build_template(templates):
    settings.load()
    vals = _ui_values()
    body = [
        templates.createCheckbox(
            u'Личный тренер включён', 'coach_enabled', vals['coach_enabled']),
        templates.createDropdown(
            u'Подсказки в бою', 'battle_hints_mode', list(HINTS_MODES), vals['battle_hints_mode']),
        # одна галка: разбор боя и его показ в ангаре (раньше ещё «Окно разбора после боя»)
        templates.createCheckbox(
            u'Разбор после боя', 'postbattle_analysis', vals['postbattle_analysis']),
        templates.createDropdown(
            u'Совет по танку в ангаре', 'tank_advice_mode', list(TANK_MODES), vals['tank_advice_mode']),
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


def _template_components(tpl):
    comps = []
    for col in ('column1', 'column2'):
        for comp in (tpl or {}).get(col) or []:
            if isinstance(comp, dict) and 'varName' in comp:
                comps.append(comp)
    return comps


def _fill_missing_values(state):
    """Нет значения под varName шаблона → generateSettingsData() падает KeyError, и пустым
    становится всё окно «Настройка модификаций», у всех модов. Недостающее — значением из шаблона."""
    templates = state.get('templates')
    bag = state.get('settings')
    if not isinstance(templates, dict) or not isinstance(bag, dict):
        return []
    fixed = []
    for link, tpl in templates.items():
        if not isinstance(tpl, dict):
            continue
        vals = bag.get(link)
        if not isinstance(vals, dict):
            vals = bag[link] = {}
        added = []
        if 'enabled' in tpl and 'enabled' not in vals:
            vals['enabled'] = tpl['enabled']
            added.append('enabled')
        for comp in _template_components(tpl):
            if comp['varName'] not in vals:
                vals[comp['varName']] = comp.get('value')
                added.append(comp['varName'])
        if added:
            fixed.append('%s: %s' % (link, ', '.join(str(n) for n in added)))
    return fixed


def _sync_own_state(api, tpl):
    """Своё место в окне — всегда по своему шаблону и своему JSON. ModsSettingsAPI оставляет
    сохранённые шаблон и значения, если наш шаблон не новее (поверх поставили старую сборку,
    а потом новую): шаблон от одной версии, значения от другой — и окно падает целиком."""
    state = getattr(api, 'state', None)
    if not isinstance(state, dict):
        return False
    templates = state.get('templates')
    bag = state.get('settings')
    if not isinstance(templates, dict) or not isinstance(bag, dict):
        return False
    vals = _ui_values()
    if templates.get(_MOD_LINKAGE) == tpl and bag.get(_MOD_LINKAGE) == vals:
        return False
    templates[_MOD_LINKAGE] = tpl
    bag[_MOD_LINKAGE] = vals
    if hasattr(api, 'saveState'):
        api.saveState()
    _log('state synced with own template v%d' % _SETTINGS_VERSION)
    return True


def _repair_settings_state(api):
    """Битые linkage-ключи tuple и недостающие значения ломают generateSettingsData()."""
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
        fixed = _fill_missing_values(state)
        if (removed or fixed) and hasattr(api, 'saveState'):
            api.saveState()
        if removed:
            _log('repaired state, removed keys: %s' % ', '.join(removed))
        if fixed:
            _log('repaired state, added missing values: %s' % '; '.join(fixed))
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
        _sync_own_state(g_modsSettingsApi, tpl)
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
