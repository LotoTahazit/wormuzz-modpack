# -*- coding: utf-8 -*-
"""Smart Coach — мета-правила (не повторять бесполезные советы)."""
from __future__ import print_function

import time

from gui.mods.smart_guide.smart_coach import api, storage
from gui.mods.smart_guide.smart_coach.rule_result import RuleResult

_LOG_MAX = 80
_REPEAT_LIMIT = 14
_WINDOW = 20


def _log():
    return storage.load().get('adviceLog', [])


def record(results):
    ids = [r.rule_id for r in results if r.rule_id and r.visible()]
    if not ids:
        return
    data = storage.load()
    log = data.setdefault('adviceLog', [])
    log.append({'ts': int(time.time()), 'ids': ids})
    data['adviceLog'] = log[-_LOG_MAX:]
    storage.save(data)


def _count_rule(rule_id, n=_WINDOW):
    c = 0
    for entry in reversed(_log()[-n:]):
        if rule_id in entry.get('ids', ()):
            c += 1
    return c


def _metric_improved(rule_id):
    """Игрок слушал совет? Грубая проверка по тренду метрик."""
    prog = api.get_progress()
    if rule_id in ('post_early', 'early_death', 'early_death_trend'):
        return prog.get('survival', 0) > 5
    if rule_id in ('post_low_dmg', 'low_damage', 'low_damage_trend'):
        return prog.get('damage', 0) > 5
    if rule_id in ('post_acc', 'low_accuracy', 'low_accuracy_trend'):
        return prog.get('accuracy', 0) > 3
    return False


def apply(results):
    out = []
    for r in results:
        if not r.visible():
            continue
        rid = r.rule_id
        if not rid:
            out.append(r)
            continue
        cnt = _count_rule(rid)
        if cnt >= _REPEAT_LIMIT and not _metric_improved(rid):
            alt = RuleResult(
                u'Вы часто получаете совет «%s», но метрики не меняются — '
                u'попробуйте другой подход или смените класс техники.' % r.message[:40],
                72,
                reasons=[u'Совет повторялся %d раз за %d боёв' % (cnt, _WINDOW)],
                score=r.score,
                rule_id='meta_%s' % rid,
            )
            if alt.visible():
                out.append(alt)
            continue
        if cnt >= 8 and not _metric_improved(rid):
            boosted = RuleResult(
                r.message,
                min(99, r.confidence + 8),
                list(r.reasons) + [u'Повторяющаяся зона роста (%d×)' % cnt],
                r.score,
                rule_id=rid,
            )
            out.append(boosted)
        else:
            out.append(r)
    return out
