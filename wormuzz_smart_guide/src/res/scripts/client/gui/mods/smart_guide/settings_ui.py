# -*- coding: utf-8 -*-
"""Smart Coach — инициализация настроек (ModsList / ModsSettingsAPI)."""
from __future__ import print_function

from gui.mods.smart_guide.smart_coach import settings_bridge

_inited = False


def init():
    global _inited
    if _inited:
        return
    _inited = True
    try:
        settings_bridge.init_sync()
        from gui.mods.smart_guide.smart_coach import settings_ui_modsapi
        settings_ui_modsapi.init()
    except Exception as ex:
        from gui.mods.smart_guide import common
        common.log_info('settings init: %s' % ex)


def fini():
    pass
