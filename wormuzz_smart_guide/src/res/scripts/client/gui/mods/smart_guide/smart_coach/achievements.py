# -*- coding: utf-8 -*-
"""Smart Coach 2.0 — обучающие достижения (подписка на EventBus)."""
from __future__ import print_function

from gui.mods.smart_guide import common
from gui.mods.smart_guide.smart_coach import feature_extractor, storage

_HOOKED = False


def _avg_dmg(battles, n=50):
    chunk = battles[-n:]
    if len(chunk) < n:
        return 0
    return sum(b.get('damage', 0) for b in chunk) / float(n)


def _check_streak(battles, pred, need):
    run = 0
    for b in reversed(battles):
        if pred(b):
            run += 1
            if run >= need:
                return True
        else:
            run = 0
    return False


def evaluate(battles):
    unlocked = storage.load().get('achievements', {})
    new = []
    if _check_streak(battles, lambda b: not feature_extractor.battle_features(b).get('early_death'), 20):
        if not unlocked.get('no_early_20'):
            unlocked['no_early_20'] = True
            new.append(u'✓ 20 боёв подряд без ранней смерти')
    if _avg_dmg(battles) >= 1000:
        if not unlocked.get('dmg_1k'):
            unlocked['dmg_1k'] = True
            new.append(u'✓ Средний урон 1000+ (50 боёв)')

    def _acc_ok(b):
        return feature_extractor.battle_features(b).get('high_accuracy')

    if _check_streak(battles, _acc_ok, 15):
        if not unlocked.get('accuracy_streak'):
            unlocked['accuracy_streak'] = True
            new.append(u'✓ 15 боёв подряд с точностью 70%+')
    if new:
        data = storage.load()
        data['achievements'] = unlocked
        storage.save(data)
        for msg in new:
            common.info('coach2 ach: %s' % msg)
    return new


def _on_saved(record=None, data=None, **kw):
    if data:
        evaluate(data.get('battles', []))


def hook():
    global _HOOKED
    if _HOOKED:
        return
    from gui.mods.smart_guide.smart_coach import event_bus
    event_bus.subscribe('battle.saved', _on_saved)
    _HOOKED = True
