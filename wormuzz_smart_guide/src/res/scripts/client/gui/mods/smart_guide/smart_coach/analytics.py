# -*- coding: utf-8 -*-
"""Smart Coach — аналитика за 20 боёв (milestone digest)."""
from __future__ import print_function

# Метки и фокус-задания для каждого problem_id
_PROBLEM_LABELS = {
    'battle_low_hp':    u'рано теряешь HP',
    'battle_no_dmg':    u'долго не реализуешь урон',
    'battle_stale':     u'стоишь без влияния на карту',
    'battle_blind_dmg': u'получаешь урон без видимого ответа',
    'heavy_alone':      u'играешь тяжем без поддержки',
    'battle_alone':     u'действуешь в одиночку без союзников рядом',
}

_PROBLEM_FOCUS = {
    'battle_low_hp':    u'первые 2 мин — занять позицию, не атаковать.',
    'battle_no_dmg':    u'найти угол прострела без размена в лоб.',
    'battle_stale':     u'читать миникарту каждые 30 сек и менять направление.',
    'battle_blind_dmg': u'менять позицию после каждого попадания.',
    'heavy_alone':      u'двигаться за союзниками, не уходить в соло-прорыв.',
    'battle_alone':     u'держаться в радиусе 150м от ближайшего союзника.',
}


def _avg(blist, key):
    if not blist:
        return 0.0
    return sum(int(b.get(key, 0) or 0) for b in blist) / float(len(blist))


def _survival_rate(blist):
    if not blist:
        return 0.0
    return sum(1 for b in blist if b.get('alive')) * 100.0 / len(blist)


def _early_death_count(blist):
    count = 0
    try:
        from gui.mods.smart_guide.smart_coach.death_timing import is_early_death_battle
        for b in blist:
            if is_early_death_battle(b):
                count += 1
        return count
    except Exception:
        pass
    for b in blist:
        if b.get('alive', True):
            continue
        surv = int(b.get('survival', b.get('battleTime', 999)) or 0)
        if surv < 180:
            count += 1
    return count


def _win_rate(blist):
    if not blist:
        return 0.0
    return sum(1 for b in blist if b.get('won')) * 100.0 / len(blist)


def _infer_main_problem(digest):
    """Инферирует основную проблему из метрик. Возвращает problem_id или None."""
    avg20 = digest.get('avg_damage_20', 0)
    avg5 = digest.get('avg_damage_last5', 0)
    avg15 = digest.get('avg_damage_prev15', 0)
    surv = digest.get('survival_rate', 0.0)
    early = digest.get('early_deaths', 0)
    # По убывающей критичности
    if early >= 7:          # 35%+ боёв — ранняя гибель
        return 'battle_low_hp'
    if avg20 < 300:         # очень мало урона
        return 'battle_no_dmg'
    if surv < 20.0:         # выживаемость <20%
        return 'battle_low_hp'
    if early >= 5:          # 25%+ ранних смертей
        return 'battle_low_hp'
    if avg20 < 500:         # ниже среднего урона
        return 'battle_no_dmg'
    if avg5 > 0 and avg15 > 0 and avg5 < avg15 * 0.80:  # просадка последние 5
        return 'battle_no_dmg'
    return None


def is_milestone(battle_count):
    """True каждые 20 боёв начиная с 20-го."""
    return battle_count > 0 and battle_count % 20 == 0


def compute_digest(battles):
    """Метрики по последним 20 боям. Возвращает dict или None."""
    if not battles or len(battles) < 20:
        return None
    last20 = battles[-20:]
    last5 = battles[-5:]
    prev15 = battles[-20:-5]
    digest = {
        'battles_count': 20,
        'avg_damage_20': int(_avg(last20, 'damage')),
        'avg_damage_last5': int(_avg(last5, 'damage')),
        'avg_damage_prev15': int(_avg(prev15, 'damage')),
        'survival_rate': round(_survival_rate(last20), 1),
        'early_deaths': _early_death_count(last20),
        'win_rate': round(_win_rate(last20), 1),
        'avg_assist': int(_avg(last20, 'assist')),
    }
    digest['most_common_problem_id'] = _infer_main_problem(digest) or u''
    return digest


def _plural(n, one, few, many):
    n = abs(int(n))
    mod10, mod100 = n % 10, n % 100
    if mod10 == 1 and mod100 != 11:
        return one
    if 2 <= mod10 <= 4 and not (12 <= mod100 <= 14):
        return few
    return many


def build_digest_text(digest, battle_count=0):
    """Форматирует постбоевой текст разбора 20 боёв с problem_id-based выводом."""
    if not digest:
        return u''
    avg20 = digest.get('avg_damage_20', 0)
    avg5 = digest.get('avg_damage_last5', 0)
    avg15 = digest.get('avg_damage_prev15', 0)
    surv = digest.get('survival_rate', 0.0)
    early = digest.get('early_deaths', 0)
    wr = digest.get('win_rate', 0.0)
    total = int(battle_count) if battle_count else 20
    problem_id = digest.get('most_common_problem_id', u'') or _infer_main_problem(digest) or u''

    lines = []
    lines.append(u'Smart Coach: %d %s' % (
        total, _plural(total, u'бой', u'боя', u'боёв')))
    lines.append(u'')

    # урон — тренд последние 5 vs предыдущие 15
    if avg5 > 0 and avg15 > 0:
        if avg5 >= avg15 * 1.12:
            trend = u'растёт'
        elif avg5 <= avg15 * 0.88:
            trend = u'снижается'
        else:
            trend = u'стабильный'
        lines.append(u'Урон: среднее %d за 20, %d за последние 5 (%s).' % (avg20, avg5, trend))
    elif avg20 > 0:
        lines.append(u'Средний урон: %d.' % avg20)

    # выживаемость
    lines.append(u'Выживаемость: %.0f%%. Ранних смертей: %d из 20.' % (surv, early))

    # WR
    lines.append(u'WR за период: %.0f%%.' % wr)

    lines.append(u'')

    # главная проблема — из problem_id, конкретная тренерская формулировка
    if problem_id and problem_id in _PROBLEM_LABELS:
        label = _PROBLEM_LABELS[problem_id]
        focus = _PROBLEM_FOCUS.get(problem_id, u'продолжай в том же духе.')
        lines.append(u'Главная проблема: %s.' % label)
        lines.append(u'Фокус на 5 боёв: %s' % focus)
    else:
        lines.append(u'Общая динамика: положительная. Продолжай в том же духе.')

    return u'\n'.join(lines)
