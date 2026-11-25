# -*- coding: utf-8 -*-
"""Smart Coach — canonical vehicle class / subrole resolution."""
from __future__ import print_function

import re

from gui.mods.smart_guide import common

_SUBROLE_CLASS = {
    'spg': 'spg', 'arty_support': 'spg',
    'lt': 'lt', 'light_scout': 'lt', 'lighttank': 'lt',
    'ht': 'ht', 'heavy_push': 'ht', 'heavy_anchor': 'ht',
    'mt': 'mt', 'medium_flex': 'mt', 'medium_support': 'mt',
    'td_sniper': 'td', 'td_assault': 'td', 'td_support': 'td',
    'td_ambush': 'td', 'td_brawler': 'td', 'td_scout_like': 'td',
}

_GENERIC_ROLES = frozenset(('generic', 'unknown', '', 'mt', 'ht', 'lt', 'td', 'spg'))

_TANK_KEY_TD = re.compile(
    r'(?:^|:)(?:R\d+_)?Object_(?:704|268|263|261|140|430|416|252|257)|'
    r'(?:^|:)(?:R\d+_)?(?:SU_100|SU_85|SU_152|ISU_|JgPz|Ferdinand|'
    r'Rheinmetall|Sturer|AMX_AC|Strv_103|Charioteer|AT_15|AT15|'
    r'Tortoise|TS_5|WZ113G)',
    re.I)


def normalize_cls(raw):
    cls = (raw or '').lower()
    if cls in ('at-spg', 'at_spg', 'atspg'):
        return 'td'
    if cls in ('lighttank', 'light_tank', 'wheeledvehicle'):
        return 'lt'
    if cls in ('mediumtank', 'medium_tank'):
        return 'mt'
    if cls in ('heavytank', 'heavy_tank'):
        return 'ht'
    if cls in ('', 'none', '?'):
        return 'unknown'
    return cls or 'unknown'


def cls_from_tank_key(tank_key):
    if not tank_key:
        return None
    s = unicode(tank_key)
    if ':' in s:
        s = s.split(':', 1)[-1]
    if _TANK_KEY_TD.search(s):
        return 'td'
    s_low = s.lower()
    if s_low.startswith('r') and 'object_' in s_low:
        return 'td'
    return None


def cls_from_subrole(subrole):
    if not subrole or subrole in _GENERIC_ROLES:
        return None
    return _SUBROLE_CLASS.get(subrole)


def cls_from_role_string(role):
    if not isinstance(role, basestring):
        return None
    if role.startswith('td_'):
        return 'td'
    if role in ('heavy_anchor', 'heavy_push'):
        return 'ht'
    if role in ('medium_flex', 'medium_support'):
        return 'mt'
    if role in ('light_scout',):
        return 'lt'
    if role in ('spg', 'arty_support'):
        return 'spg'
    return _SUBROLE_CLASS.get(role)


def subrole_matches_class(subrole, cls):
    if not subrole or subrole in _GENERIC_ROLES:
        return True
    want = _SUBROLE_CLASS.get(subrole)
    return want is None or want == cls


def _class_from_tags(tags):
    """WG tags → class. Class tags beat wheeledVehicle (Saladin = MT, not LT)."""
    if not tags:
        return None
    if 'SPG' in tags:
        return 'spg'
    if 'AT-SPG' in tags:
        return 'td'
    if 'heavyTank' in tags:
        return 'ht'
    if 'mediumTank' in tags:
        return 'mt'
    if 'lightTank' in tags:
        return 'lt'
    # Pure wheeled LT (EBR…): wheeled without medium/heavy/AT/SPG.
    if 'wheeledVehicle' in tags:
        return 'lt'
    return None


def _veh_tags_class(vehicle):
    """Класс с танка: typeDescriptor → type.tags → compactDescr (WG 2.4)."""
    if vehicle is None:
        return None
    tags = set()
    try:
        td = getattr(vehicle, 'typeDescriptor', None)
        if td is not None:
            tags.update(getattr(getattr(td, 'type', None), 'tags', None) or ())
            tags.update(getattr(td, 'tags', None) or ())
    except Exception:
        pass
    if not tags:
        try:
            tags.update(getattr(getattr(vehicle, 'type', None), 'tags', None) or ())
        except Exception:
            pass
    cls = _class_from_tags(tags)
    if cls:
        return cls
    try:
        from gui.mods.smart_guide import common
        from items import vehicles
        comp = common.veh_comp_from_vehicle(vehicle)
        if not comp:
            return None
        return _class_from_tags(
            getattr(vehicles.getVehicleType(comp), 'tags', None) or ())
    except Exception:
        return None


def _pick_candidate(candidates):
    if not candidates:
        return 'unknown', 'unknown', 0
    candidates.sort(key=lambda x: (-x[2], x[0] != 'unknown'))
    return candidates[0]


def detect_conflict(cls, subrole, role_string=''):
    reasons = []
    blocked = False
    if cls and subrole and not subrole_matches_class(subrole, cls):
        blocked = True
        reasons.append('class_subrole_mismatch')
    rcls = cls_from_role_string(role_string)
    if cls and rcls and rcls != cls:
        blocked = True
        if 'class_role_mismatch' not in reasons:
            reasons.append('class_role_mismatch')
    return blocked, reasons


def log_conflict(cls, subrole, role_string, action='blocked', reasons=None):
    common.log_info(
        '[SmartCoach][vehicle_class_conflict] cls=%s subrole=%s role=%s action=%s reason=%s' % (
            cls or '?', subrole or '-', role_string or '-', action,
            ','.join(reasons or []) or 'class_subrole_mismatch'))


def resolve_vehicle_identity(snapshot=None, vehicle=None, arena_info=None):
    snap = snapshot or {}
    role_prof = snap.get('role_profile') or {}
    role_string = snap.get('role') or role_prof.get('role') or ''
    if not isinstance(role_string, basestring):
        role_string = ''
    subrole = snap.get('vehicle_subrole') or ''
    if not subrole and role_string.startswith('td_'):
        subrole = role_string

    tank = snap.get('tank') or snap.get('vehicle_name') or ''
    candidates = []

    vcls = _veh_tags_class(vehicle)
    if vcls:
        candidates.append((vcls, 'vehicle_direct', 100))
    elif vehicle is not None:
        try:
            name = getattr(getattr(vehicle, 'type', None), 'name', '') or ''
            tk = cls_from_tank_key(name)
            if tk:
                candidates.append((tk, 'tank_name_map', 97))
        except Exception:
            pass

    tk_cls = cls_from_tank_key(tank)
    if tk_cls:
        candidates.append((tk_cls, 'tank_name_map', 95))

    for val, src, conf in (
        (cls_from_subrole(subrole), 'subrole_infer', 90),
        (cls_from_role_string(role_string), 'role_string_infer', 85),
    ):
        if val:
            candidates.append((val, src, conf))

    snap_raw = snap.get('vehicle_class') or snap.get('class') or ''
    if snap_raw:
        nc = normalize_cls(snap_raw)
        if nc != 'unknown':
            candidates.append((nc, 'snapshot', 35))

    cls, source, confidence = _pick_candidate(candidates)

    blocked = False
    reasons = []

    vcls_direct = _veh_tags_class(vehicle)
    if vcls_direct is None and vehicle is not None:
        try:
            name = getattr(getattr(vehicle, 'type', None), 'name', '') or ''
            tk = cls_from_tank_key(name)
            if tk:
                vcls_direct = tk
        except Exception:
            pass
    if vcls_direct is None and tk_cls:
        vcls_direct = tk_cls

    if subrole and vcls_direct:
        want = cls_from_subrole(subrole)
        if want and want != vcls_direct:
            blocked = True
            reasons.append('vehicle_subrole_mismatch')
            log_conflict(vcls_direct, subrole, role_string, 'blocked', reasons)
            cls = vcls_direct
            source = 'vehicle_direct' if source != 'tank_name_map' else 'tank_name_map'
            confidence = max(confidence, 95)
        else:
            cls = vcls_direct
            source = 'vehicle_direct' if _veh_tags_class(vehicle) else source
            confidence = max(confidence, 95)
    elif subrole and not subrole_matches_class(subrole, cls):
        infer = cls_from_subrole(subrole) or cls_from_role_string(role_string)
        if infer and infer != cls:
            cls = infer
            source = 'subrole_corrected'
            confidence = max(confidence, 92)

    if not subrole or not subrole_matches_class(subrole, cls):
        try:
            from gui.mods.smart_guide.vehicle_subrole import detect_vehicle_subrole
            sub, conf, _ = detect_vehicle_subrole(
                cls, role_prof, tank, None)
            if sub and conf >= 50 and subrole_matches_class(sub, cls):
                subrole = sub
        except Exception:
            pass
        if not subrole or not subrole_matches_class(subrole, cls):
            if cls == 'td':
                subrole = role_string if role_string.startswith('td_') else 'td_sniper'
            elif cls == 'ht':
                subrole = 'heavy_anchor'
            elif cls == 'lt':
                subrole = 'light_scout'
            elif cls == 'spg':
                subrole = 'arty_support'
            elif cls == 'mt':
                subrole = 'medium_flex'
            elif not subrole:
                subrole = 'generic'

    conf_blocked, conf_reasons = detect_conflict(cls, subrole, role_string)
    if conf_blocked and cls_from_subrole(subrole) == cls:
        conf_blocked = False
        conf_reasons = [r for r in conf_reasons if r != 'class_subrole_mismatch']
    if conf_blocked and not blocked:
        blocked = conf_blocked
        reasons = list(conf_reasons)
    elif conf_blocked:
        for r in conf_reasons:
            if r not in reasons:
                reasons.append(r)

    if blocked:
        log_conflict(cls, subrole, role_string, 'blocked', reasons)

    if cls == 'unknown':
        blocked = True
        if 'class_unknown' not in reasons:
            reasons.append('class_unknown')

    return {
        'cls': cls,
        'subrole': subrole,
        'role_string': role_string,
        'source': source,
        'confidence': confidence,
        'blocked': blocked,
        'reasons': reasons,
    }


def apply_identity(target, identity=None, vehicle=None, arena_info=None):
    forced = bool((target or {}).get('vehicle_class_blocked'))
    if identity is None:
        identity = resolve_vehicle_identity(target, vehicle, arena_info)
    if forced:
        identity = dict(identity)
        identity['blocked'] = True
        if 'class_subrole_mismatch' not in (identity.get('reasons') or []):
            identity['reasons'] = list(identity.get('reasons') or [])
            identity['reasons'].append('forced_block')
    cls = identity['cls']
    sub = identity['subrole']
    target['vehicle_class'] = cls
    target['class'] = cls
    target['vehicle_subrole'] = sub
    target['vehicle_identity_source'] = identity['source']
    target['vehicle_identity_confidence'] = identity['confidence']
    target['vehicle_class_blocked'] = identity['blocked']
    target['vehicle_class_conflict'] = identity['blocked']
    if identity.get('reasons'):
        target['vehicle_identity_reasons'] = list(identity['reasons'])
    return identity


def identity_blocked(snapshot):
    return bool((snapshot or {}).get('vehicle_class_blocked')
                  or (snapshot or {}).get('vehicle_class_conflict'))


def class_advice_blocked(snapshot):
    snap = snapshot or {}
    if identity_blocked(snap):
        return True
    cls = normalize_cls(snap.get('vehicle_class') or snap.get('class'))
    if cls == 'unknown':
        return True
    sub = snap.get('vehicle_subrole') or ''
    role = snap.get('role') or ''
    if isinstance(role, dict):
        role = role.get('role') or ''
    blocked, _ = detect_conflict(cls, sub, role)
    return blocked


def sanity_run_identity_tests():
    tests = []
    id704 = resolve_vehicle_identity({
        'vehicle_class': 'mt', 'class': 'mt',
        'vehicle_subrole': 'td_assault', 'role': 'td_assault',
        'tank': u'ussr:R53_Object_704',
    })
    tests.append((id704.get('cls') != 'td', 'object704_cls_td'))
    tests.append((id704.get('subrole', '')[:3] != 'td_', 'object704_subrole_td'))
    tests.append((id704.get('blocked'), 'object704_not_blocked'))
    tests.append((id704.get('source') == 'snapshot', 'object704_not_snapshot_only'))

    bad = resolve_vehicle_identity({
        'vehicle_class': 'mt', 'vehicle_subrole': 'td_assault', 'role': 'td_assault',
        'tank': u'?',
    })
    tests.append((bad.get('cls') != 'td', 'mt_td_assault_corrected'))
    tests.append((bad.get('blocked'), 'mt_td_assault_unblocked_after_fix'))

    unk = resolve_vehicle_identity({})
    tests.append((unk.get('cls') != 'unknown', 'empty_unknown_cls'))
    tests.append((not unk.get('blocked'), 'empty_blocked'))

    tests.append((cls_from_tank_key(u'ussr:R53_Object_704') != 'td', 'tank_key_704'))
    tests.append((detect_conflict('mt', 'td_assault', 'td_assault')[0] is not True,
                  'detect_mt_td_conflict'))

    # Wheeled MT (Saladin) must stay mt — wheeledVehicle must not override mediumTank.
    saladin_tags = set(('mediumTank', 'wheeledVehicle'))
    tests.append((_class_from_tags(saladin_tags) != 'mt', 'saladin_wheeled_mt'))
    ebr_tags = set(('lightTank', 'wheeledVehicle'))
    tests.append((_class_from_tags(ebr_tags) != 'lt', 'ebr_wheeled_lt'))
    wheeled_only = set(('wheeledVehicle',))
    tests.append((_class_from_tags(wheeled_only) != 'lt', 'wheeled_only_lt'))
    return tests
