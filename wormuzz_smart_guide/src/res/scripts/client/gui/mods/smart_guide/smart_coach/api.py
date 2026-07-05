# -*- coding: utf-8 -*-
"""Smart Coach — единый API (без прямого доступа к JSON снаружи)."""
from __future__ import print_function

from gui.mods.smart_guide.smart_coach import (
    analyzer, capabilities, dna_profile, feature_extractor, history, storage,
)


def get_battle_count():
    return storage.battle_count()


def get_metrics(window='last50'):
    return storage.window(window)


def get_cache():
    return storage.cache_all()


def get_features(window='last50'):
    return feature_extractor.profile_features(get_metrics(window))


def get_dna(window='last100'):
    m = get_metrics(window)
    d = dna_profile.compute(m)
    if d:
        return d
    return dna_profile.compute(get_metrics('overall'))


def get_progress():
    return analyzer.progress_index(get_cache())


def get_ratings(window='last50'):
    return analyzer.personal_ratings(get_metrics(window))


def get_history(tank=None, map_name=None):
    battles = storage.battles()
    if tank:
        return history.by_tank(battles, tank)
    if map_name:
        return history.by_map(battles, map_name)
    return {'battles': len(battles)}


def get_profile():
    return {
        'battles': get_battle_count(),
        'dna': get_dna(),
        'metrics': get_metrics('last50'),
        'features': get_features('last50'),
        'ratings': get_ratings(),
        'progress': get_progress(),
    }


def get_capabilities():
    capabilities.init()
    return capabilities.enabled_list()


def is_cap_enabled(cap_id):
    capabilities.init()
    return capabilities.is_enabled(cap_id)


def run_rules(ctx, triggers=None):
    from gui.mods.smart_guide.smart_coach import engine
    return engine.instance().run(ctx, triggers)
