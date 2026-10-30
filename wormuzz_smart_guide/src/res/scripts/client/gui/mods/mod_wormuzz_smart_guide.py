# -*- coding: utf-8 -*-
"""wormuzz.smart_guide — умный гид (WG / Lesta): coach + hints + personal build."""
from __future__ import print_function

from gui.mods.smart_guide import common
from gui.mods.smart_guide import battle_coach, battle_hints, personal_build, settings_ui
from gui.mods.smart_guide import smart_coach, tactical_recorder
from gui.mods.smart_guide.smart_coach import coach_memory


def init():
    if not common.guard_once('smart_coach_boot', '[SmartCoach] init skipped already booted'):
        return
    common.load_cfg()
    common.info('[SmartCoach] v%s boot client=%s' % (common.VERSION, common.client_label()))
    settings_ui.init()
    battle_coach.init()
    smart_coach.init()
    battle_hints.init()
    personal_build.init()
    tactical_recorder.init()
    coach_memory.init()


def fini():
    battle_coach.fini()
    smart_coach.fini()
    battle_hints.fini()
    personal_build.fini()
    tactical_recorder.fini()
    coach_memory.fini()
    settings_ui.fini()
    common.info('unloaded')
