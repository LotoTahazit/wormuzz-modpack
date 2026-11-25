# -*- coding: utf-8 -*-
"""Smart Coach — роль танка по classTag и базовым параметрам."""
from __future__ import print_function

_CLASS_TAGS = (
    'heavyTank', 'mediumTank', 'lightTank', 'wheeledVehicle',
    'AT-SPG', 'SPG',
)


def _clamp(n, lo=0, hi=100):
    try:
        v = int(n)
    except Exception:
        v = 0
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


def _class_tag(info):
    tag = info.get('classTag') or info.get('class') or ''
    if tag in _CLASS_TAGS:
        return tag
    # legacy short codes
    short = {'ht': 'heavyTank', 'mt': 'mediumTank', 'lt': 'lightTank',
             'td': 'AT-SPG', 'spg': 'SPG'}
    return short.get(tag, 'mediumTank')


def _scores_from_tag(tag, level, hp, speed, has_turret):
    lvl = max(1, min(11, int(level or 8)))
    hp = int(hp or 1200)
    spd = int(speed or 40)
    armor = _clamp(hp / 22.0 + lvl * 2)
    mobility = _clamp(spd * 1.35 + lvl)
    vision = 48
    sniper = 40
    push = 45
    flex = 50
    if tag in ('lightTank', 'wheeledVehicle'):
        vision = _clamp(72 + spd * 0.35)
        mobility = _clamp(spd * 1.55 + 10)
        flex = _clamp(55 + spd * 0.4)
        armor = _clamp(hp / 18.0)
        sniper = 25
        push = 35
    elif tag == 'heavyTank':
        armor = _clamp(hp / 20.0 + 8)
        push = _clamp(armor * 0.75 + lvl * 2)
        mobility = _clamp(spd * 1.1)
        vision = _clamp(42 + lvl)
        sniper = 30
        flex = _clamp(35 + spd * 0.3)
    elif tag == 'mediumTank':
        flex = _clamp(52 + spd * 0.45)
        mobility = _clamp(spd * 1.3 + 5)
        vision = _clamp(50 + lvl)
        push = _clamp(40 + spd * 0.35)
        sniper = _clamp(38 + lvl)
    elif tag == 'AT-SPG':
        sniper = _clamp(70 + lvl * 2 - spd * 0.2)
        armor = _clamp(hp / 24.0)
        mobility = _clamp(spd * 1.05)
        vision = _clamp(40 + lvl)
        push = _clamp(30 + (0 if has_turret else 15))
        flex = 32
    elif tag == 'SPG':
        sniper = _clamp(55 + lvl)
        vision = _clamp(38 + lvl)
        mobility = _clamp(spd * 0.9)
        armor = _clamp(hp / 28.0)
        push = 20
        flex = 28
    return armor, mobility, vision, sniper, push, flex


def _pick_role(tag, armor, mobility, vision, sniper, push, flex, has_turret):
    if tag == 'SPG':
        return 'arty_support'
    if tag in ('lightTank', 'wheeledVehicle'):
        return 'light_scout'
    if tag == 'heavyTank':
        if push >= 62 and mobility >= 52:
            return 'heavy_push'
        return 'heavy_anchor'
    if tag == 'mediumTank':
        if flex >= 58 or mobility >= 54:
            return 'medium_flex'
        return 'medium_support'
    if tag == 'AT-SPG':
        if push >= 50 or (armor >= 50 and not has_turret):
            return 'td_assault'
        return 'td_sniper'
    return 'unknown'


def get_vehicle_role(vehicle_info):
    """Роль и шкалы 0–100 по доступным данным клиента."""
    info = vehicle_info or {}
    tag = _class_tag(info)
    level = info.get('level', 8)
    hp = info.get('maxHealth', info.get('max_health', 0))
    speed = info.get('speed', info.get('maxSpeed', 0))
    has_turret = info.get('hasTurret', info.get('has_turret', True))
    if has_turret is None:
        has_turret = True
    armor, mobility, vision, sniper, push, flex = _scores_from_tag(
        tag, level, hp, speed, has_turret)
    role = _pick_role(tag, armor, mobility, vision, sniper, push, flex, has_turret)
    return {
        'role': role,
        'armor': armor,
        'mobility': mobility,
        'vision': vision,
        'sniper': sniper,
        'push': push,
        'flex': flex,
    }


def vehicle_info_from_type(vt):
    """Собрать vehicle_info из VehicleType (клиент)."""
    if vt is None:
        return None
    try:
        tags = set(getattr(vt, 'tags', ()) or ())
    except Exception:
        tags = set()
    # Class tags beat wheeledVehicle (Saladin = mediumTank, not wheeled LT).
    tag = 'mediumTank'
    if 'SPG' in tags:
        tag = 'SPG'
    elif 'AT-SPG' in tags:
        tag = 'AT-SPG'
    elif 'heavyTank' in tags:
        tag = 'heavyTank'
    elif 'mediumTank' in tags:
        tag = 'mediumTank'
    elif 'lightTank' in tags:
        tag = 'lightTank'
    elif 'wheeledVehicle' in tags:
        tag = 'wheeledVehicle'
    level = 8
    try:
        level = int(getattr(vt, 'level', 8) or 8)
    except Exception:
        pass
    hp = 0
    try:
        hp = int(getattr(vt, 'maxHealth', 0) or 0)
    except Exception:
        pass
    speed = 40
    try:
        phys = vt.physics
        lim = getattr(phys, 'speedLimits', None) or (0, 0)
        speed = int(max(lim[0], lim[1]))
    except Exception:
        pass
    has_turret = True
    try:
        has_turret = getattr(vt, 'turret', None) is not None
    except Exception:
        pass
    name = ''
    try:
        name = getattr(vt, 'name', '') or ''
    except Exception:
        pass
    return {
        'classTag': tag,
        'level': level,
        'maxHealth': hp,
        'speed': speed,
        'hasTurret': has_turret,
        'name': name,
    }


def vehicle_info_from_entity(veh):
    """Текущий танк игрока."""
    if veh is None:
        return None
    try:
        vt = veh.typeDescriptor
        if vt is not None:
            return vehicle_info_from_type(getattr(vt, 'type', vt))
    except Exception:
        pass
    try:
        from items import vehicles
        comp = veh.intCD
        return vehicle_info_from_type(vehicles.getVehicleType(comp))
    except Exception:
        return None
