# -*- coding: utf-8 -*-
"""Smart Coach — Tactical Advisor: советы по роли и сетапу."""
from __future__ import print_function

from gui.mods.smart_guide import common
from gui.mods.smart_guide.smart_coach.tactics.lineup_analyzer import analyze_lineups
from gui.mods.smart_guide.smart_coach.tactics.tank_roles import (
    get_vehicle_role,
    vehicle_info_from_entity,
    vehicle_info_from_type,
)


def _tlog(msg):
    common.log_info('[SmartCoach][tactics] ' + msg)


def log_player_role(role_dict):
    role = (role_dict or {}).get('role', 'unknown')
    _tlog('player_role=%s' % role)


def log_lineup(lineup):
    if not lineup:
        return
    _tlog('lineup risk=%s enemy_faster=%s enemy_more_armor=%s our_vision_weaker=%s' % (
        lineup.get('risk', '?'),
        'true' if lineup.get('enemy_faster') else 'false',
        'true' if lineup.get('enemy_more_armor') else 'false',
        'true' if lineup.get('our_vision_weaker') else 'false',
    ))


def _vehicle_type_from_arena_info(info):
    if not info:
        return None
    try:
        from items import vehicles
        raw = info.get('vehicleType')
        if raw is None:
            return None
        return vehicles.getVehicleType(raw)
    except Exception:
        return None


def collect_lineups(p, player_veh):
    """Союзники и враги из arena.vehicles (видимый клиенту состав)."""
    our = []
    enemy = []
    if p is None:
        return our, enemy
    try:
        arena = p.arena
        my_team = p.team
    except Exception:
        return our, enemy
    if arena is None:
        return our, enemy
    try:
        vehicles_map = arena.vehicles
    except Exception:
        return our, enemy
    try:
        for _vid, info in vehicles_map.iteritems():
            vt = _vehicle_type_from_arena_info(info)
            vi = vehicle_info_from_type(vt)
            if vi is None:
                continue
            if info.get('team') == my_team:
                our.append(vi)
            else:
                enemy.append(vi)
    except Exception:
        pass
    if player_veh is not None and not our:
        vi = vehicle_info_from_entity(player_veh)
        if vi:
            our.append(vi)
    return our, enemy


def build_prebattle_advice(player_role, lineup, map_info=None):
    """Короткий совет в начале боя или None."""
    role = (player_role or {}).get('role', 'unknown')
    lu = lineup or {}
    if role == 'unknown':
        return None
    if role == 'heavy_anchor' and lu.get('enemy_faster'):
        return (u'У врага быстрее сетап. Твой танк полезнее как якорь: '
                u'держи узкое направление и не уезжай один на открытый фланг.')
    if role == 'heavy_push' and lu.get('enemy_more_armor'):
        return (u'У врага больше брони. Тяжу лучше пушить с союзниками, '
                u'а не ловить размен один на один.')
    if role == 'light_scout' and lu.get('our_vision_weaker'):
        return (u'У нашей команды слабее свет. Твоя ранняя информация важнее урона — '
                u'дай безопасный засвет и сохрани HP.')
    if role == 'td_sniper' and lu.get('enemy_more_lights'):
        return (u'У врага сильный свет. На ПТ не стреляй первым из очевидного куста '
                u'без пути отхода.')
    if role == 'medium_flex' and lu.get('enemy_more_armor'):
        return (u'У врага больше брони. Не играй в лоб — ищи фланг, размены по КД и добор.')
    if role == 'medium_support' and lu.get('risk') == 'flank_pressure':
        return (u'Враг может давить фланг. СТ полезнее держать линию с тиммейтами и '
                u'поддерживать огнём, чем уезжать далеко.')
    if role == 'td_assault' and lu.get('our_more_armor'):
        return (u'У нас бронированнее сетап. ПТ-штурмовик может играть второй волной, '
                u'но только с прикрытием.')
    if role == 'arty_support' and lu.get('enemy_faster'):
        return (u'Враг мобильнее — арта уязвима к свету. Меняй позицию после залпа.')
    if lu.get('risk') == 'balanced':
        if role in ('medium_flex', 'medium_support'):
            return (u'Сетапы ровные. СТ полезнее гибко менять сектор и ловить слабые цели.')
        if role == 'heavy_anchor':
            return (u'Сетапы ровные. Тяжу лучше держать направление и не уезжать без причины.')
    if map_info:
        pass
    return None


def build_early_advice(player_role, snap):
    """Совет на ~60 с, если игрок явно не по роли. (hint_id, text) или None."""
    role = (player_role or {}).get('role', 'unknown')
    if not snap or role == 'unknown':
        return None
    elapsed = snap.get('battle_elapsed', 0)
    if elapsed < 55 or elapsed > 75:
        return None
    allies = snap.get('allies_near', -1)
    if allies < 0:
        allies = snap.get('allies_nearby', -1)
    alone = snap.get('alone', False)
    spotted = int(snap.get('spotted_targets', -1))
    spot_assist = int(snap.get('spot_assist', -1))
    dmg_recv = int(snap.get('damage_received', -1))
    dmg_dealt = int(snap.get('damage_dealt', 0))
    if role == 'heavy_anchor':
        if allies < 0:
            return None
        if alone or allies == 0:
            return ('battle_tactic_heavy_alone',
                    u'Ты без поддержки. Для тяжёлого танка это высокий риск — '
                    u'лучше играть ближе к союзникам.')
        return None
    if role == 'light_scout':
        if spotted < 0 or spot_assist < 0:
            return None
        vision_ok = spotted > 0 or spot_assist >= 80
        if not vision_ok and dmg_dealt < 120:
            return ('battle_tactic_lt_vision',
                    u'Пока мало информации по врагу. На ЛТ важнее безопасный свет, '
                    u'чем ранний размен.')
        return None
    if role == 'td_sniper':
        if dmg_recv < 0 or allies < 0:
            return None
        frontline = alone and snap.get('lit', False)
        early_hit = dmg_recv >= 180 and elapsed < 70
        if frontline or early_hit:
            return ('battle_tactic_td_front',
                    u'Для ПТ рискованная дистанция. Сохрани прочность и играй от второй линии.')
        return None
    return None
