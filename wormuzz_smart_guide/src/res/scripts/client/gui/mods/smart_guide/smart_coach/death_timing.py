# -*- coding: utf-8 -*-
"""Smart Coach — классификация момента смерти в postbattle."""
from __future__ import print_function

from gui.mods.smart_guide import common


def _survived(br):
    if 'survived' in br:
        return bool(br.get('survived'))
    if 'alive' in br:
        return bool(br.get('alive'))
    return True


def attach_to_br(br, results_root=None):
    """Дополняет br полями длительности/смерти из итогов и live-сессии."""
    if br is None:
        return br
    if results_root is not None and not br.get('battle_duration_sec'):
        try:
            dur = common._find_in_results(results_root, (
                'duration', 'battleLength', 'battleDuration', 'battleTime'))
            if dur is not None:
                br['battle_duration_sec'] = int(dur)
        except Exception:
            pass
    try:
        from gui.mods.smart_guide.smart_coach import statistics
        sess = statistics.active()
        if sess is not None:
            if sess.death_time is not None:
                br['player_death_time_sec'] = int(sess.death_time)
            bt = int(max(0, __import__('time').time() - sess.started))
            if bt > br.get('battle_duration_sec', 0):
                br['battle_duration_sec'] = bt
    except Exception:
        pass
    dur = int(br.get('battle_duration_sec') or br.get('battleTime') or 0)
    death_t = int(br.get('player_death_time_sec') or br.get('survival') or 0)
    if dur > 0:
        br['battle_duration_sec'] = dur
        br['battleTime'] = dur
    if not _survived(br) and death_t > 0:
        br['player_death_time_sec'] = death_t
        br['survival'] = death_t
    elif _survived(br) and dur > 0:
        br['survival'] = dur
    return br


def classify(br):
    br = br or {}
    survived = _survived(br)
    dur = int(br.get('battle_duration_sec') or br.get('battleTime') or 0)
    death_t = int(br.get('player_death_time_sec') or 0)
    if not death_t and not survived:
        death_t = int(br.get('survival') or 0)
    team_alive_after = br.get('team_alive_after_player_death')
    if team_alive_after is not None:
        try:
            team_alive_after = int(team_alive_after)
        except Exception:
            team_alive_after = None
    death_order = br.get('team_death_order')
    if death_order is not None:
        try:
            death_order = int(death_order)
        except Exception:
            death_order = None
    alive_percent = None
    timing_known = False
    if survived:
        return {
            'death_label': 'survived',
            'timing_known': True,
            'alive_percent': 1.0,
            'team_alive_after': team_alive_after,
            'survived': True,
        }
    if dur > 0 and death_t > 0:
        timing_known = True
        alive_percent = death_t / float(dur)
    if not timing_known:
        return {
            'death_label': 'unknown',
            'timing_known': False,
            'alive_percent': None,
            'team_alive_after': team_alive_after,
            'survived': False,
        }
    label = 'mid_late_death'
    if alive_percent >= 0.80:
        label = 'late_death'
    elif team_alive_after is not None and team_alive_after <= 2:
        label = 'late_death'
    elif death_order is not None and death_order >= 13:
        label = 'late_death'
    elif alive_percent < 0.45:
        label = 'early_death'
    elif death_order is not None and death_order <= 5:
        label = 'early_death'
    elif alive_percent >= 0.55:
        label = 'mid_late_death'
    return {
        'death_label': label,
        'timing_known': True,
        'alive_percent': alive_percent,
        'team_alive_after': team_alive_after,
        'survived': False,
    }


def is_early_death_battle(battle):
    info = classify({
        'survived': battle.get('alive', True),
        'alive': battle.get('alive', True),
        'battle_duration_sec': battle.get('battle_duration_sec') or battle.get('battleTime'),
        'player_death_time_sec': battle.get('player_death_time_sec') or battle.get('survival'),
        'survival': battle.get('survival'),
        'team_alive_after_player_death': battle.get('team_alive_after_player_death'),
        'team_death_order': battle.get('team_death_order'),
    })
    return info['death_label'] == 'early_death'


def log_postbattle(br):
    info = classify(br)
    br['death_label'] = info['death_label']
    pct = info.get('alive_percent')
    pct_s = '%.2f' % pct if pct is not None else 'na'
    ta = info.get('team_alive_after')
    ta_s = str(ta) if ta is not None else 'na'
    common.log_info(
        '[SmartCoach][postbattle] death_label=%s alive_percent=%s team_alive_after=%s survived=%s' % (
            info['death_label'], pct_s, ta_s,
            'true' if info.get('survived') else 'false'))
    return info
