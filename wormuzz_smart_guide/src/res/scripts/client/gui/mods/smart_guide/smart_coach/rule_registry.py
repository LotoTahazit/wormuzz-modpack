# -*- coding: utf-8 -*-
"""Smart Coach — реестр правил (категории, фазы, триггеры)."""
from __future__ import print_function

from gui.mods.smart_guide.smart_coach.rule_context import PHASE_BATTLE, PHASE_POST
from gui.mods.smart_guide.smart_coach.rule_result import Problem


class RuleDef(object):
    __slots__ = (
        'rule_id', 'category', 'phases', 'triggers', 'fn',
        'cooldown', 'once_per_battle', 'priority', 'candidate_sec', 'enabled',
    )

    def __init__(self, rule_id, category, phases, fn, triggers=None,
                 cooldown=180, once_per_battle=False, priority=50, candidate_sec=0,
                 enabled=True):
        self.rule_id = rule_id
        self.category = category
        self.phases = phases
        self.fn = fn
        self.triggers = frozenset(triggers or ())
        self.cooldown = cooldown
        self.once_per_battle = once_per_battle
        self.priority = priority
        self.candidate_sec = candidate_sec
        self.enabled = bool(enabled)


# --- battle ---
def _b_low_hp(ctx):
    if ctx.phase != PHASE_BATTLE or not ctx.live.get('low_hp'):
        return None
    return Problem('low_hp_exposure', 88, [u'HP %d%%' % ctx.live.get('hp_pct', 0)])


def _b_alone(ctx):
    if ctx.phase != PHASE_BATTLE or not ctx.live.get('alone'):
        return None
    return Problem('alone_push', 84, [u'Нет союзников рядом в засвете'])


def _b_blind_dmg(ctx):
    if ctx.phase != PHASE_BATTLE or not ctx.live.get('damage_pulse'):
        return None
    if ctx.live.get('lit'):
        return None
    if int(ctx.live.get('damage_received', 0) or 0) <= 0:
        return None
    return Problem('blind_damage', 80, [u'Получили урон вне засвета'])


def _b_spotted(ctx):
    if ctx.phase != PHASE_BATTLE or not ctx.live.get('lit'):
        return None
    if ctx.live.get('hp_pct', 100) > 60:
        return Problem('spotted_exposed', 72, [u'Засветили врага'])
    return None


def _b_stale(ctx):
    if ctx.phase != PHASE_BATTLE or not ctx.live.get('stale'):
        return None
    return Problem('stale_position', 70, [u'Долго без сдвига'])


def _b_reload(ctx):
    if ctx.phase != PHASE_BATTLE or not ctx.live.get('lit'):
        return None
    if not ctx.live.get('reload_done'):
        return None
    return Problem('reload_exposed', 76, [u'Дозарядились в свете'])


def _b_lit_active(ctx):
    if ctx.phase != PHASE_BATTLE or not ctx.live.get('lit'):
        return None
    hp = ctx.live.get('hp_pct', 100)
    conf = 82 if hp < 55 else 74
    return Problem('high_risk', conf, [u'Вас светят — играйте от укрытия'])


def _b_unlit(ctx):
    if ctx.phase != PHASE_BATTLE or not ctx.live.get('just_unlit'):
        return None
    return Problem('no_support', 78, [u'Погасли — уходите с линии'])


def _b_team_spot(ctx):
    if ctx.phase != PHASE_BATTLE:
        return None
    if ctx.live.get('lit') or ctx.live.get('spotted_enemies', 0) <= 0:
        return None
    n = ctx.live.get('spotted_enemies', 0)
    return Problem('early_aggression', 70, [u'Команда видит %d — поддержите огнём' % n])


def _b_no_dmg(ctx):
    if ctx.phase != PHASE_BATTLE:
        return None
    elapsed = ctx.live.get('battle_elapsed', 0)
    if elapsed < 60 or ctx.live.get('damage_dealt', 0) >= 150:
        return None
    if ctx.live.get('class') == 'spg':
        return None
    return Problem('idle_too_long', 68, [u'Долго без урона — смените сектор'])


# Счётчики для кросс-батальной блокировки фазовых подсказок (сбрасываются при пожаре)
_phase_early_fired = [0]   # battle_count когда последний раз сработало
_phase_mid_fired = [0]
_PHASE_COOLDOWN_BATTLES = 3  # не чаще 1 раза в N боёв


def _phase_battle_count():
    try:
        from gui.mods.smart_guide.smart_coach import storage
        return storage.battle_count()
    except Exception:
        return 0


def _phase_skip_throttle():
    """True если не нужно обновлять кросс-батальный счётчик (dry_run или test_mode)."""
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        return sc_cfg.dry_run() or sc_cfg.battle_hint_test_mode()
    except Exception:
        return False


# --- phase hints (DNA-filtered, once_per_battle + cross-battle throttle) ---
def _b_phase_early(ctx):
    """Тактика раннего этапа — только для агрессивных/рискованных игроков.

    Не чаще _PHASE_COOLDOWN_BATTLES боёв; в dry_run/test_mode счётчик не обновляется.
    """
    if ctx.phase != PHASE_BATTLE:
        return None
    elapsed = ctx.live.get('battle_elapsed', 0)
    if elapsed < 12 or elapsed > 55:
        return None
    dna = ctx.dna or {}
    risk = int(dna.get('risk', 0))
    agg = int(dna.get('aggression', 0))
    caut = int(dna.get('caution', 0))
    if risk < 58 and agg < 62:
        return None
    if caut > 65:  # Игрок уже достаточно осторожен
        return None
    cur_bc = _phase_battle_count()
    if cur_bc - _phase_early_fired[0] < _PHASE_COOLDOWN_BATTLES:
        return None
    if not _phase_skip_throttle():
        _phase_early_fired[0] = cur_bc
    return Problem('early_aggression', 68, [u'Ранний этап — осторожнее'])


def _b_phase_mid(ctx):
    """Подсказка в середине боя — только при затяжном простое и низкой мобильности.

    Не чаще _PHASE_COOLDOWN_BATTLES боёв; в dry_run/test_mode счётчик не обновляется.
    """
    if ctx.phase != PHASE_BATTLE:
        return None
    elapsed = ctx.live.get('battle_elapsed', 0)
    if elapsed < 80 or elapsed > 130:
        return None
    if ctx.live.get('damage_dealt', 0) > 300:
        return None
    dna = ctx.dna or {}
    mob = int(dna.get('mobility', 50))
    if mob > 65:  # Мобильный игрок
        return None
    cur_bc = _phase_battle_count()
    if cur_bc - _phase_mid_fired[0] < _PHASE_COOLDOWN_BATTLES:
        return None
    if not _phase_skip_throttle():
        _phase_mid_fired[0] = cur_bc
    return Problem('idle_too_long', 62, [u'Середина боя — смените позицию'])


# --- LT (разведчик) ---
def _b_lt_no_spot(ctx):
    """ЛТ: 90 сек без урона — напоминание о роли разведчика."""
    if ctx.phase != PHASE_BATTLE:
        return None
    if ctx.live.get('class') != 'lt':
        return None
    elapsed = ctx.live.get('battle_elapsed', 0)
    if elapsed < 90 or ctx.live.get('damage_dealt', 0) > 0:
        return None
    return Problem('idle_too_long', 66, [u'ЛТ: нет урона — дайте свет команде'])


def _b_lt_alone_lit(ctx):
    """ЛТ один в засвете — усиленное предупреждение."""
    if ctx.phase != PHASE_BATTLE:
        return None
    if ctx.live.get('class') != 'lt':
        return None
    if not ctx.live.get('alone') or not ctx.live.get('lit'):
        return None
    hp = ctx.live.get('hp_pct', 100)
    conf = 88 if hp < 50 else 80
    return Problem('low_hp_alone', conf, [u'ЛТ один в засвете — сбрось контакт'])


def _p_lt_low_assist(ctx):
    """После боя: ЛТ с низким ассистом."""
    if ctx.phase != PHASE_POST:
        return None
    if ctx.tank_class != 'lt':
        return None
    ast = (ctx.metrics or {}).get('avg_assist', 0)
    if ast >= 350:
        return None
    return Problem('idle_too_long', 70, [u'ЛТ: ассист ~%d — работайте разведчиком' % int(ast)], 60)


# --- postbattle ---
def _p_early(ctx):
    if ctx.phase != PHASE_POST or not ctx.features.get('early_death_trend'):
        return None
    rate = ctx.metrics.get('early_death_rate', 0)
    return Problem('early_death_trend', min(96, 55 + int(rate * 1.8)),
                   [u'Ранние смерти %.0f%%' % rate], 87)


def _p_low_dmg(ctx):
    if ctx.phase != PHASE_POST or not ctx.features.get('low_damage'):
        return None
    return Problem('low_damage_trend', 75,
                   [u'Средний урон ~%d' % int(ctx.metrics.get('avg_damage', 0))], 62)


def _p_flank(ctx):
    if ctx.phase != PHASE_POST:
        return None
    if not (ctx.features.get('camping') and not ctx.features.get('changed_flank')):
        return None
    return Problem('no_flank_change', 68, [u'Мало дистанции/смен сектора'], 48)


def _p_acc(ctx):
    if ctx.phase != PHASE_POST or not ctx.features.get('low_accuracy'):
        return None
    acc = ctx.metrics.get('accuracy', 0)
    return Problem('low_accuracy_trend', min(85, 40 + int(60 - acc)),
                   [u'Точность ~%d%%' % int(acc)], 31)


def _p_progress(ctx):
    if ctx.phase != PHASE_POST:
        return None
    prog = ctx.progress
    if not prog or not any(abs(v) >= 8 for v in prog.values()):
        return None
    parts = []
    for key, label in (
        ('damage', u'урон'), ('survival', u'выживаемость'),
        ('accuracy', u'точность'), ('assist', u'ассист'),
    ):
        v = prog.get(key)
        if v is not None and abs(v) >= 5:
            parts.append(u'%s %+d%%' % (label, int(v)))
    if not parts:
        return None
    net = sum(float(prog.get(k, 0) or 0) for k in (
        'damage', 'survival', 'accuracy', 'assist'))
    if net >= 8:
        return Problem('progress_up', 92, parts, 75)
    if net <= -8:
        return Problem('progress_down', 92, parts, 75)
    return None


def _p_context(ctx):
    if ctx.phase != PHASE_POST:
        return None
    from gui.mods.smart_guide.smart_coach import context_advisor
    return context_advisor.problem_for(ctx)


_BUILTIN = (
    RuleDef('battle_low_hp', 'survival', (PHASE_BATTLE,), _b_low_hp,
            triggers=('hp_low', 'lit_active'), cooldown=35, priority=90),
    RuleDef('battle_alone', 'teamplay', (PHASE_BATTLE,), _b_alone,
            triggers=('alone', 'lit_active'), cooldown=25, priority=88),
    RuleDef('battle_blind_dmg', 'awareness', (PHASE_BATTLE,), _b_blind_dmg,
            triggers=('damage_taken',), cooldown=12, priority=85),
    RuleDef('battle_spotted', 'position', (PHASE_BATTLE,), _b_spotted,
            triggers=('spotted',), cooldown=18, priority=70),
    RuleDef('battle_lit', 'position', (PHASE_BATTLE,), _b_lit_active,
            triggers=('lit_active', 'pulse'), cooldown=25, priority=78),
    RuleDef('battle_unlit', 'position', (PHASE_BATTLE,), _b_unlit,
            triggers=('unlit',), cooldown=18, priority=76),
    RuleDef('battle_team_spot', 'aggression', (PHASE_BATTLE,), _b_team_spot,
            triggers=('team_has_spot', 'enemies_seen', 'pulse'), cooldown=25, priority=72),
    RuleDef('battle_no_dmg', 'aggression', (PHASE_BATTLE,), _b_no_dmg,
            triggers=('pulse',), cooldown=60, once_per_battle=True, priority=64),
    RuleDef('battle_stale', 'position', (PHASE_BATTLE,), _b_stale,
            triggers=('stale', 'pulse'), cooldown=12, priority=65, once_per_battle=True),
    RuleDef('battle_reload', 'reload', (PHASE_BATTLE,), _b_reload,
            triggers=('reload_done',), cooldown=10, priority=74),
    RuleDef('post_early', 'survival', (PHASE_POST,), _p_early,
            triggers=('battle_end',), cooldown=0, priority=87),
    RuleDef('post_low_dmg', 'aggression', (PHASE_POST,), _p_low_dmg,
            triggers=('battle_end',), cooldown=0, priority=62),
    RuleDef('post_flank', 'position', (PHASE_POST,), _p_flank,
            triggers=('battle_end',), cooldown=0, priority=48),
    RuleDef('post_acc', 'awareness', (PHASE_POST,), _p_acc,
            triggers=('battle_end',), cooldown=0, priority=31),
    RuleDef('post_progress', 'support', (PHASE_POST,), _p_progress,
            triggers=('battle_end',), cooldown=0, priority=75),
    RuleDef('post_context', 'aggression', (PHASE_POST,), _p_context,
            triggers=('battle_end',), cooldown=0, priority=80),
    # Фазовые подсказки (DNA-filtered, однократно)
    RuleDef('battle_phase_early', 'aggression', (PHASE_BATTLE,), _b_phase_early,
            triggers=('pulse',), cooldown=120, once_per_battle=True, priority=60),
    RuleDef('battle_phase_mid', 'position', (PHASE_BATTLE,), _b_phase_mid,
            triggers=('pulse',), cooldown=90, once_per_battle=True, priority=58),
    # LT-специфичные правила
    RuleDef('battle_lt_no_spot', 'aggression', (PHASE_BATTLE,), _b_lt_no_spot,
            triggers=('pulse',), cooldown=45, once_per_battle=True, priority=64),
    RuleDef('battle_lt_alone', 'survival', (PHASE_BATTLE,), _b_lt_alone_lit,
            triggers=('alone', 'spotted', 'lit_active'), cooldown=8, priority=86),
    RuleDef('post_lt_assist', 'aggression', (PHASE_POST,), _p_lt_low_assist,
            triggers=('battle_end',), cooldown=0, priority=55),
)

_RULES = None


def get_rules():
    global _RULES
    if _RULES is None:
        rules = list(_BUILTIN)
        from gui.mods.smart_guide.smart_coach import rules_loader
        rules_loader.apply_external(rules)
        _RULES = rules
    return _RULES


# совместимость
RULES = _BUILTIN
