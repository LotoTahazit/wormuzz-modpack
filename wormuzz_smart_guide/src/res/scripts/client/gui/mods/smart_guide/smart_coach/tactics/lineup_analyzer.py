# -*- coding: utf-8 -*-
"""Smart Coach — сравнение сетапов команд."""
from __future__ import print_function

from gui.mods.smart_guide.smart_coach.tactics.tank_roles import get_vehicle_role


def _count_role(vehicles, tag):
    n = 0
    for v in vehicles or []:
        ct = v.get('classTag') or v.get('class') or ''
        if ct == tag:
            n += 1
        elif tag == 'lightTank' and ct == 'wheeledVehicle':
            n += 1
    return n


def _team_scores(vehicles):
    armor = mobility = vision = 0.0
    n = 0
    for v in vehicles or []:
        r = get_vehicle_role(v)
        armor += r.get('armor', 0)
        mobility += r.get('mobility', 0)
        vision += r.get('vision', 0)
        n += 1
    if n <= 0:
        return 0.0, 0.0, 0.0
    return armor / n, mobility / n, vision / n


def _pick_risk(lu, enemy_faster, enemy_more_armor, enemy_more_lights, our_vision_weaker):
    if enemy_more_lights and lu.get('our_light_count', 0) <= 1:
        return 'vision_loss'
    if enemy_faster and lu.get('enemy_td_count', 0) >= lu.get('our_td_count', 0) + 1:
        return 'flank_pressure'
    if enemy_more_armor and lu.get('our_heavy_count', 0) < lu.get('enemy_heavy_count', 0):
        return 'heavy_push'
    if lu.get('our_td_count', 0) >= 2 and lu.get('enemy_medium_count', 0) >= 3:
        return 'td_crossfire'
    if enemy_faster:
        return 'flank_pressure'
    if enemy_more_armor:
        return 'heavy_push'
    if our_vision_weaker:
        return 'vision_loss'
    return 'balanced'


def analyze_lineups(our_vehicles, enemy_vehicles):
    """Сравнение составов — только публичные данные арены."""
    our = {
        'our_heavy_count': _count_role(our_vehicles, 'heavyTank'),
        'our_medium_count': _count_role(our_vehicles, 'mediumTank'),
        'our_light_count': _count_role(our_vehicles, 'lightTank'),
        'our_td_count': _count_role(our_vehicles, 'AT-SPG'),
        'our_arty_count': _count_role(our_vehicles, 'SPG'),
    }
    enemy = {
        'enemy_heavy_count': _count_role(enemy_vehicles, 'heavyTank'),
        'enemy_medium_count': _count_role(enemy_vehicles, 'mediumTank'),
        'enemy_light_count': _count_role(enemy_vehicles, 'lightTank'),
        'enemy_td_count': _count_role(enemy_vehicles, 'AT-SPG'),
        'enemy_arty_count': _count_role(enemy_vehicles, 'SPG'),
    }
    our_armor, our_mob, our_vis = _team_scores(our_vehicles)
    en_armor, en_mob, en_vis = _team_scores(enemy_vehicles)
    our['our_mobility_score'] = our_mob
    our['our_armor_score'] = our_armor
    our['our_vision_score'] = our_vis
    enemy['enemy_mobility_score'] = en_mob
    enemy['enemy_armor_score'] = en_armor
    enemy['enemy_vision_score'] = en_vis
    enemy_faster = en_mob > our_mob * 1.08 if our_mob > 0 else en_mob > 50
    our_faster = our_mob > en_mob * 1.08 if en_mob > 0 else our_mob > 50
    enemy_more_armor = en_armor > our_armor * 1.1 if our_armor > 0 else en_armor > 55
    our_more_armor = our_armor > en_armor * 1.1 if en_armor > 0 else our_armor > 55
    enemy_more_lights = enemy['enemy_light_count'] > our['our_light_count']
    our_vision_weaker = our_vis < en_vis * 0.9 if en_vis > 0 else our_vis < 45
    out = {}
    out.update(our)
    out.update(enemy)
    out['enemy_faster'] = enemy_faster
    out['our_faster'] = our_faster
    out['enemy_more_armor'] = enemy_more_armor
    out['our_more_armor'] = our_more_armor
    out['enemy_more_lights'] = enemy_more_lights
    out['our_vision_weaker'] = our_vision_weaker
    out['risk'] = _pick_risk(out, enemy_faster, enemy_more_armor, enemy_more_lights, our_vision_weaker)
    return out
