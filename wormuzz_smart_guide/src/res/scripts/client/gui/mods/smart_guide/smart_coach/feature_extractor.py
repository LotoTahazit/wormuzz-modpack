# -*- coding: utf-8 -*-
"""Smart Coach 2.0 — признаки боя и профиля (Rules читают только их)."""
from __future__ import print_function


def _acc(b):
    sh = int(b.get('shots', 0) or 0)
    if sh <= 0:
        return 0.0
    return int(b.get('pens', 0) or 0) * 100.0 / sh


def _early(b):
    if b.get('alive', True):
        return False
    try:
        from gui.mods.smart_guide.smart_coach.death_timing import is_early_death_battle
        return is_early_death_battle(b)
    except Exception:
        surv = int(b.get('survival', b.get('battleTime', 999)) or 0)
        return surv < 180


def _dpm(b):
    t = max(1, int(b.get('battleTime', 1) or 1))
    return int(b.get('damage', 0) or 0) * 60.0 / t


def battle_features(battle):
    """Признаки одного боя из сырых полей."""
    if not battle:
        return {}
    dmg = int(battle.get('damage', 0) or 0)
    dist = int(battle.get('distance', 0) or 0)
    idle = int(battle.get('idleSec', 0) or 0)
    recv = int(battle.get('received', 0) or 0)
    ast = int(battle.get('assist', 0) or 0)
    spot = int(battle.get('spotted', 0) or 0)
    acc = _acc(battle)
    bt = max(1, int(battle.get('battleTime', 1) or 1))
    surv = int(battle.get('survival', bt) or bt)
    return {
        'early_death': _early(battle),
        'high_accuracy': acc >= 72 and int(battle.get('shots', 0) or 0) >= 4,
        'low_accuracy': acc < 48 and int(battle.get('shots', 0) or 0) >= 4,
        'played_aggressive': recv > 700 or _dpm(battle) > 900,
        'camping': dist < 90 and idle > 50,
        'changed_flank': dist >= 220,
        'late_game_alive': battle.get('alive', False) and surv > bt * 0.65,
        'support_role': ast >= 350 or spot >= 2,
        'high_damage': dmg >= 1500,
        'low_damage': dmg < 350 and bt > 300,
        'won': bool(battle.get('won')),
    }


def profile_features(metrics):
    """Признаки профиля из агрегированных метрик (окно last50 и т.д.)."""
    if not metrics:
        return {}
    return {
        'early_death_trend': metrics.get('early_death_rate', 0) > 18,
        'high_accuracy': metrics.get('accuracy', 0) >= 68,
        'low_accuracy': metrics.get('accuracy', 0) < 50,
        'played_aggressive': metrics.get('avg_received', 0) > 650,
        'camping': metrics.get('avg_distance', 0) < 110 and metrics.get('idle_rate', 0) > 15,
        'changed_flank': metrics.get('avg_distance', 0) >= 200,
        'support_role': metrics.get('avg_assist', 0) > 280 or metrics.get('avg_spotted', 0) > 1.2,
        'low_damage': metrics.get('avg_damage', 0) < 500,
        'high_damage': metrics.get('avg_damage', 0) >= 1200,
        'stable': metrics.get('early_death_rate', 0) < 12 and metrics.get('idle_rate', 0) < 15,
    }


def error_features(pf):
    """Топ ошибок для Rules — только из признаков."""
    scores = []
    if pf.get('early_death_trend'):
        scores.append((87, 'early_death'))
    if pf.get('low_damage'):
        scores.append((62, 'low_damage'))
    if pf.get('camping') and not pf.get('changed_flank'):
        scores.append((48, 'no_flank_change'))
    if pf.get('low_accuracy'):
        scores.append((31, 'low_accuracy'))
    if pf.get('camping'):
        scores.append((24, 'idle_camp'))
    scores.sort(key=lambda x: -x[0])
    return scores[:3]
