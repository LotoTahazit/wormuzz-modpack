# -*- coding: utf-8 -*-
"""Smart Coach — платформа (API + EventBus + Capabilities)."""
from __future__ import print_function

from gui.mods.smart_guide import common
from gui.mods.smart_guide.smart_coach import (
    achievements, advice, api, battle_events, capabilities, coach_runtime, event_bus,
    rule_registry, rules_engine, settings, storage,
)

_inited = False

# Публичный фасад для внешних модулей
get_profile = api.get_profile
get_dna = api.get_dna
get_history = api.get_history
get_metrics = api.get_metrics
get_features = api.get_features
get_capabilities = api.get_capabilities
get_cache = api.get_cache
get_progress = api.get_progress
get_ratings = api.get_ratings
is_cap_enabled = api.is_cap_enabled
run_rules = api.run_rules


def _narrative(record, data):
    if not is_cap_enabled('postBattleAnalysis'):
        return u''
    if not settings.enabled() or not settings.postbattle_analysis():
        return u''
    return rules_engine.post_battle_narrative(data.get('battles', []), record)


def _on_battle_saved(record=None, data=None, **kw):
    if data and record:
        common.info('coach2: battle #%d saved' % len(data.get('battles', [])))


def init():
    global _inited
    if _inited:
        common.info('[SmartCoach] coach init skipped (already booted)')
        return
    _inited = True
    capabilities.init()
    if not common.cfg('coach') and not common.cfg('hints'):
        return
    battle_events.init()
    coach_runtime.hook()
    achievements.hook()
    event_bus.subscribe('battle.saved', _on_battle_saved)
    settings.load()
    rule_registry.get_rules()
    advice.log_templates_loaded()
    if not settings.hard_stabilize():
        advice.run_smoke_log()
    _maybe_startup_message()
    if common.guard_once('coach_platform_log'):
        common.log_info('[SmartCoach] version %s' % common.VERSION)
        common.info('[SmartCoach] v%s legacy random hints default OFF' % common.VERSION)
        common.info('[SmartCoach] coach2: platform %s Tactical Advisor' % common.VERSION)


def _maybe_startup_message():
    if not settings.debug_rules() or not settings.show_startup_message():
        return
    try:
        from gui.mods.smart_guide.smart_coach import ui_delivery
        ui_delivery.queue_startup(
            u'Личный тренер v%s активен' % common.VERSION)
    except Exception:
        pass


def fini():
    battle_events.fini()


def process_battle_end(results_blob=None, win=None):
    if not is_cap_enabled('postBattleAnalysis'):
        return u''
    if not settings.enabled() or not settings.postbattle_analysis():
        return u''
    record = battle_events.on_battle_end(results_blob, win)
    if record is None:
        return u''
    data = storage.append_battle(record)
    event_bus.publish('battle.saved', record=record, data=data)
    return _narrative(record, data)


def style_summary():
    dna = get_dna('last50')
    if not dna:
        return []
    return sorted(dna.iteritems(), key=lambda x: -x[1])[:3]
