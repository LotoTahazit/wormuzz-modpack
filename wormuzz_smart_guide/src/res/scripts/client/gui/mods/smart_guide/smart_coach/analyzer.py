# -*- coding: utf-8 -*-
"""Smart Coach 2.0 — метрики из сырых боёв (без хранения процентов)."""
from __future__ import print_function


def _avg(battles, key):
    if not battles:
        return 0.0
    return sum(b.get(key, 0) for b in battles) / float(len(battles))


def _rate(battles, pred):
    if not battles:
        return 0.0
    return sum(1 for b in battles if pred(b)) * 100.0 / len(battles)


def _early(b):
    if b.get('alive', True):
        return False
    try:
        from gui.mods.smart_guide.smart_coach.death_timing import is_early_death_battle
        return is_early_death_battle(b)
    except Exception:
        surv = int(b.get('survival', b.get('battleTime', 999)) or 0)
        return surv < 180


def compute_metrics(battles, window=None):
    if not battles:
        return {}
    w = battles[-window:] if window else battles
    if not w:
        return {}
    shots = sum(int(b.get('shots', 0) or 0) for b in w)
    pens = sum(int(b.get('pens', 0) or 0) for b in w)
    times = [max(1, int(b.get('battleTime', 1) or 1)) for b in w]
    dmg = [int(b.get('damage', 0) or 0) for b in w]
    dpm = [dmg[i] * 60.0 / times[i] for i in xrange(len(w))]
    return {
        'battles': len(w),
        'accuracy': pens * 100.0 / max(shots, 1),
        'penetration': pens * 100.0 / max(shots, 1),
        'avg_damage': _avg(w, 'damage'),
        'avg_assist': _avg(w, 'assist'),
        'avg_lifetime': _avg(w, 'survival'),
        'early_death_rate': _rate(w, _early),
        'dpm': sum(dpm) / len(dpm) if dpm else 0.0,
        'survival_rate': _rate(w, lambda b: b.get('alive')),
        'avg_distance': _avg(w, 'distance'),
        'avg_spotted': _avg(w, 'spotted'),
        'avg_blocked': _avg(w, 'blocked'),
        'avg_received': _avg(w, 'received'),
        'win_rate': _rate(w, lambda b: b.get('won')),
        'idle_rate': _rate(w, lambda b: int(b.get('idleSec', 0) or 0) > 45),
    }


def progress_index(cache):
    old = cache.get('last100', {})
    new = cache.get('last50', {})
    if old.get('battles', 0) < 50 or new.get('battles', 0) < 20:
        return {}
    out = {}
    for key, label in (
        ('avg_damage', 'damage'),
        ('survival_rate', 'survival'),
        ('accuracy', 'accuracy'),
        ('avg_assist', 'assist'),
    ):
        o, n = old.get(key, 0), new.get(key, 0)
        if o:
            out[label] = (n - o) * 100.0 / o
        elif n:
            out[label] = 100.0
        else:
            out[label] = 0.0
    return out


def personal_ratings(metrics):
    if not metrics:
        return {}
    dmg_norm = min(100, metrics.get('avg_damage', 0) / 12.0)
    surv = min(100, metrics.get('survival_rate', 0))
    acc = min(100, metrics.get('accuracy', 0))
    team = min(100, (metrics.get('avg_assist', 0) / 8.0) + metrics.get('avg_spotted', 0) * 8)
    stab = max(0, 100 - metrics.get('early_death_rate', 0) - metrics.get('idle_rate', 0) * 0.4)
    tact = min(100, dmg_norm * 0.35 + surv * 0.25 + acc * 0.2 + team * 0.2)
    return {
        'tactics': int(tact),
        'survival': int(surv),
        'accuracy': int(acc),
        'teamplay': int(team),
        'stability': int(stab),
    }
