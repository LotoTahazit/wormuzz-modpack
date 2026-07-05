# -*- coding: utf-8 -*-
"""Smart Coach — контекстные проблемы (ДНК + танк)."""
from __future__ import print_function

from gui.mods.smart_guide.smart_coach.rule_result import Problem

_CLASS_HINT = {
    'td': {'agg_max': 58},
    'ht': {'agg_min': 38, 'passive_bad': True},
    'lt': {'mob_min': 55, 'passive_bad': True},
    'spg': {'agg_max': 50},
    'mt': {'agg_min': 35, 'agg_max': 75},
}


def problem_for(ctx):
    dna = ctx.dna
    tank_class = ctx.tank_class or (ctx.last_battle or {}).get('class')
    bf = ctx.live or {}
    if not dna or not tank_class:
        return None
    hint = _CLASS_HINT.get(tank_class, _CLASS_HINT['mt'])
    agg = dna.get('aggression', 0)
    caut = dna.get('caution', 0)
    mob = dna.get('mobility', 0)
    risk = dna.get('risk', 0)
    name = (ctx.tank or {}).get('name') or tank_class.upper()

    if hint.get('agg_max') and agg >= hint['agg_max'] + 15:
        reasons = [u'Агрессия ДНК %d%%' % agg]
        if bf.get('early_death'):
            reasons.append(u'Ранняя смерть в бою')
        return Problem('ctx_agg_td', 88 if bf.get('early_death') else 76, reasons, 85)

    if hint.get('passive_bad') and caut >= 72 and agg < 35:
        return Problem('ctx_passive_ht', 82,
                       [u'Осторожность %d%%' % caut, u'Класс %s' % tank_class.upper()], 80)

    if hint.get('mob_min') and mob >= 70 and tank_class in ('ht', 'spg'):
        return Problem('ctx_mob_ht', 74, [u'Мобильность %d%%' % mob], 70)

    if risk >= 78 and tank_class == 'td' and bf.get('played_aggressive'):
        return Problem('ctx_risk_td', 91, [u'Риск %d%%' % risk], 90)
    return None
