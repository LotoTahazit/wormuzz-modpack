# -*- coding: utf-8 -*-
"""Smart Coach 2.0 — ДНК игрока (8 независимых шкал)."""
from __future__ import print_function

_LABELS = {
    'aggression': u'Агрессия',
    'caution': u'Осторожность',
    'teamplay': u'Командность',
    'mobility': u'Мобильность',
    'patience': u'Терпение',
    'accuracy': u'Меткость',
    'risk': u'Риск',
    'stability': u'Стабильность',
}


def _clamp(v):
    return max(0, min(100, int(v)))


def compute(metrics):
    if not metrics or metrics.get('battles', 0) < 10:
        return {}
    dmg = metrics.get('avg_damage', 0)
    acc = metrics.get('accuracy', 0)
    surv = metrics.get('survival_rate', 0)
    dist = metrics.get('avg_distance', 0)
    spot = metrics.get('avg_spotted', 0)
    ast = metrics.get('avg_assist', 0)
    recv = metrics.get('avg_received', 0)
    early = metrics.get('early_death_rate', 0)
    idle = metrics.get('idle_rate', 0)
    dpm = metrics.get('dpm', 0)
    return {
        'aggression': _clamp(dpm / 14.0 + recv / 30.0),
        'caution': _clamp(surv * 0.85 - early * 0.9 + 10),
        'teamplay': _clamp(ast / 10.0 + spot * 15.0),
        'mobility': _clamp(dist / 16.0),
        'patience': _clamp(70 - idle * 1.2 - early * 0.4),
        'accuracy': _clamp(acc),
        'risk': _clamp(recv / 22.0 + early * 0.7 + dpm / 25.0),
        'stability': _clamp(100 - early - idle * 0.5),
    }


def format_bars(dna, title=None):
    # ASCII only — SystemMessages/Scaleform не рисуют █/░
    lines = [title or u'ДНК игрока:']
    for key, label in _LABELS.iteritems():
        pct = dna.get(key, 0)
        bars = min(10, max(0, pct / 10))
        lines.append(u'%s [%s] %d%%' % (
            label, u'#' * bars + u'.' * (10 - bars), pct))
    return lines


def advice(dna):
    if not dna:
        return None
    mob = dna.get('mobility', 0)
    risk = dna.get('risk', 0)
    caut = dna.get('caution', 0)
    acc = dna.get('accuracy', 0)
    if mob >= 75 and risk >= 70 and caut < 45:
        return (u'Вы очень мобильны, но часто принимаете высокий риск. '
                u'Снизьте агрессию на 10–15% — выживаемость, вероятно, вырастет.')
    if acc >= 72 and dna.get('aggression', 0) < 40:
        return u'Сильная меткость при осторожной игре — попробуйте чаще давить вторую линию.'
    if dna.get('teamplay', 0) >= 65 and dna.get('aggression', 0) < 35:
        return u'Командный профиль: чаще играйте от света союзников, не соло-пуш.'
    return None


def tank_mismatch(dna, tank_class):
    if not dna or not tank_class:
        return None
    top = max(dna.iteritems(), key=lambda x: x[1])[0]
    if top == 'accuracy' and dna.get('mobility', 0) < 40 and tank_class in ('ht',):
        return u'Профиль «меткость + низкая мобильность» — тяж второй линии раскроет ДНК лучше.'
    if top == 'mobility' and tank_class in ('ht', 'spg'):
        return u'Высокая мобильность на этом классе не раскрывается — ЛТ/СТ ближе к ДНК.'
    if top == 'aggression' and tank_class == 'td':
        return u'Высокая агрессия на ПТ — держите куст, ДНК тянет вперёд слишком рано.'
    return None
