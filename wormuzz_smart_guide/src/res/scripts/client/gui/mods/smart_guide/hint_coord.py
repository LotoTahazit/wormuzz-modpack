# -*- coding: utf-8 -*-
"""Координация двух систем подсказок — battle_hints и Smart Coach.

Когда Smart Coach показал подсказку в категории X (засвет, перезарядка,
стаза и т.д.), battle_hints не дублирует эту же категорию в течение N секунд.
"""
from __future__ import print_function

_SUPPRESS_SEC = 5.0

# hint_id (из battle_hints._pick) → тематическая категория
_HINT_TO_CAT = {
    'spot': 'lit', 'td_lit': 'lit', 'ht_lit': 'lit', 'spg_lit': 'lit',
    'unspot': 'unlit', 'td_unlit': 'unlit', 'ht_unlit': 'unlit', 'spg_unlit': 'unlit',
    'reload_spot': 'reload', 'reload_safe': 'reload',
    'ht_reload_fire': 'reload', 'ht_reload_hold': 'reload',
    'td_reload_fire': 'reload', 'td_reload_hold': 'reload',
    'spg_reload_fire': 'reload', 'spg_reload_hold': 'reload',
    'stale': 'stale', 'td_static': 'stale', 'spg_static': 'stale',
    'no_dmg': 'nodmg', 'lt_nodmg': 'nodmg', 'ht_nodmg': 'nodmg',
    'td_nodmg': 'nodmg', 'spg_nodmg': 'nodmg',
    'lowhp': 'lowhp', 'td_lowhp': 'lowhp', 'spg_lowhp': 'lowhp', 'ht_lowhp': 'lowhp',
    'situ_alone': 'alone', 'situ_alone_mt': 'alone', 'situ_alone_lt': 'alone',
    'situ_alone_td': 'alone', 'situ_alone_spg': 'alone', 'ht_alone': 'alone',
    'situ_retreat': 'retreat', 'situ_retreat_mt': 'retreat', 'situ_retreat_lt': 'retreat',
    'situ_retreat_td': 'retreat', 'situ_retreat_spg': 'retreat', 'ht_retreat': 'retreat',
    'situ_blind': 'blind', 'situ_blind_mt': 'blind', 'situ_blind_lt': 'blind',
    'situ_blind_td': 'blind', 'situ_blind_spg': 'blind', 'ht_blind': 'blind',
    'situ_focus': 'focus', 'situ_focus_mt': 'focus', 'situ_focus_lt': 'focus',
    'situ_focus_td': 'focus', 'situ_focus_spg': 'focus', 'ht_focus': 'focus',
    'frag': 'frag', 'td_frag': 'frag', 'ht_frag': 'frag', 'spg_frag': 'frag',
    'win_close': 'end', 'spg_win_close': 'end', 'td_win_close': 'end', 'ht_win_close': 'end',
}

# problem_id / rule_id (Smart Coach) → категория
_COACH_TO_CAT = {
    'high_risk': 'lit',
    'spotted_exposed': 'lit',
    'reload_exposed': 'reload',
    'no_support': 'unlit',
    'stale_position': 'stale',
    'idle_too_long': 'nodmg',
    'low_hp': 'lowhp',
    'low_hp_alone': 'lowhp',
    'alone_on_flank': 'alone',
    'low_hp_exposure': 'lowhp',
    'alone_push': 'alone',
    'blind_damage': 'blind',
    'early_aggression': 'lit',
    'battle_lt_no_spot': 'nodmg',
    'battle_lt_alone': 'alone',
}

_cat_last_t = {}


def _now():
    try:
        import BigWorld
        return BigWorld.time()
    except Exception:
        return 0.0


def _log(msg):
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        if sc_cfg.hard_stabilize():
            return
        if not sc_cfg.debug_rules():
            return
    except Exception:
        return
    try:
        from gui.mods.smart_guide import common
        common.log_info('[SmartCoach][coord] ' + msg)
    except Exception:
        pass


def reset():
    _cat_last_t.clear()


def mark_coach_shown(problem_or_rule_id):
    """Вызывается из coach_runtime._show() после успешного показа подсказки."""
    cat = _COACH_TO_CAT.get(problem_or_rule_id, problem_or_rule_id)
    _cat_last_t[cat] = _now()
    _log('suppress legacy category=%s for %.0fs (problem=%s)' % (
        cat, _SUPPRESS_SEC, problem_or_rule_id))


def is_suppressed(hint_id):
    """Вызывается из battle_hints._urgent() — True если Smart Coach уже показал эту категорию."""
    cat = _HINT_TO_CAT.get(hint_id)
    if cat is None:
        return False
    last_t = _cat_last_t.get(cat, 0.0)
    suppressed = (_now() - last_t) < _SUPPRESS_SEC
    if suppressed:
        _log('blocked legacy hint_id=%s category=%s' % (hint_id, cat))
    return suppressed
