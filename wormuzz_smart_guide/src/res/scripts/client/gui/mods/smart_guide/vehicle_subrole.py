# -*- coding: utf-8 -*-
"""Smart Coach — подроль ПТ/AT-SPG (sniper / assault / support / ambush / brawler)."""
from __future__ import print_function

from gui.mods.smart_guide import common

_TD_CLASSES = frozenset(('td', 'at-spg', 'at_spg', 'AT-SPG'))
_SCOUT_LIKE_WHITELIST = frozenset((
    # явный whitelist редких разведывательных ПТ (internal name)
))


def _num(profile, key, default=50):
    if not profile or not isinstance(profile, dict):
        return default
    try:
        return int(profile.get(key, default))
    except Exception:
        return default


def _is_td_class(vehicle_class):
    c = (vehicle_class or '').lower()
    if c in ('td', 'at-spg', 'at_spg'):
        return True
    return vehicle_class in _TD_CLASSES


def _scout_like_allowed(vehicle_class, profile, vehicle_name):
    if not _is_td_class(vehicle_class):
        return False, []
    armor = _num(profile, 'armor')
    mobility = _num(profile, 'mobility')
    vision = _num(profile, 'vision')
    reasons = []
    if vehicle_name and vehicle_name in _SCOUT_LIKE_WHITELIST:
        reasons.append('whitelist')
        return True, reasons
    if vision < 70 or mobility < 70 or armor >= 40:
        return False, reasons
    reasons.extend(('vision_high', 'mobility_high', 'armor_low'))
    return True, reasons


def detect_vehicle_subrole(vehicle_class, role_profile, vehicle_name=None, ctx=None):
    """
    Возвращает (subrole, confidence, reasons).
    Для не-ПТ: ('', 0, []).
    """
    if not _is_td_class(vehicle_class):
        return '', 0, []

    profile = role_profile if isinstance(role_profile, dict) else {}
    armor = _num(profile, 'armor')
    mobility = _num(profile, 'mobility')
    vision = _num(profile, 'vision')
    sniper = _num(profile, 'sniper')
    push = _num(profile, 'push')
    legacy_role = profile.get('role') or ''

    scout_ok, scout_bits = _scout_like_allowed(vehicle_class, profile, vehicle_name)
    if scout_ok:
        conf = 78 + min(12, max(0, vision - 70) // 2)
        if 'whitelist' in scout_bits:
            conf = min(95, conf + 10)
        return 'td_scout_like', conf, scout_bits

    if isinstance(legacy_role, basestring) and legacy_role.startswith('td_'):
        if legacy_role in (
                'td_assault', 'td_sniper', 'td_support', 'td_ambush',
                'td_brawler', 'td_scout_like'):
            return legacy_role, 74, ['role_string']

    reasons = []

    if armor >= 55 and sniper < 45:
        reasons = ['armor_high', 'sniper_low']
        if mobility < 50:
            reasons.append('mobility_low')
        return 'td_brawler', 80, reasons

    if armor >= 55 or push >= 55:
        reasons = []
        if armor >= 55:
            reasons.append('armor_high')
        if push >= 55:
            reasons.append('push_high')
        if sniper >= 70:
            reasons.append('sniper_high')
        return 'td_assault', 82, reasons

    if sniper >= 70 and armor < 55 and push < 55:
        reasons = ['sniper_high']
        if armor < 45:
            reasons.append('armor_low')
        if push < 45:
            reasons.append('push_mid')
        return 'td_sniper', 84, reasons

    if sniper >= 65 and armor < 45 and mobility >= 45 and vision >= 50:
        return 'td_ambush', 76, ['sniper_high', 'armor_low', 'mobility_ok', 'vision_ok']

    if 40 <= armor <= 60 and 45 <= sniper <= 70 and 40 <= mobility <= 65:
        return 'td_support', 68, ['balanced_stats']

    if legacy_role == 'td_assault' and (armor >= 48 or push >= 42):
        return 'td_assault', 72, ['legacy_td_assault']

    if sniper >= 60:
        return 'td_sniper', 64, ['sniper_mid']

    return 'td_support', 60, ['fallback_support']


def log_subrole(snap, subrole, confidence, reasons):
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        if not sc_cfg.battle_advice_audit():
            return
    except Exception:
        return
    cls = (snap.get('vehicle_class') or 'td').lower()
    if cls == 'at-spg':
        cls = 'td'
    role_s = snap.get('role') or '-'
    if isinstance(role_s, dict):
        role_s = role_s.get('role') or '-'
    rs = ','.join(reasons) if reasons else '-'
    tag = ''
    try:
        from gui.mods.smart_guide.smart_coach import advice_trace
        tag = advice_trace.trace_tag() or ''
    except Exception:
        tid = snap.get('_trace_id')
        if tid:
            tag = 'trace=%s ' % tid
    common.log_info(
        '[SmartCoach][subrole] %scls=%s role=%s subrole=%s conf=%d reasons=%s' % (
            tag, cls, role_s, subrole, int(confidence), rs))


def sanity_run_subrole_tests():
    """(missed, label) — missed=True если тест провален."""
    tests = []

    sub, conf, _ = detect_vehicle_subrole('td', {
        'sniper': 82, 'armor': 50, 'push': 45, 'mobility': 42, 'vision': 50,
        'role': 'td_assault',
    }, 'china:Ch38_WZ113G_FT')
    tests.append((sub in ('td_sniper', 'td_assault'), 'wz113g_not_scout'))

    sub, _, _ = detect_vehicle_subrole('td', {
        'sniper': 75, 'armor': 40, 'push': 40, 'mobility': 50, 'vision': 50,
    })
    tests.append((sub == 'td_sniper', 'pure_sniper'))

    sub, _, _ = detect_vehicle_subrole('td', {
        'sniper': 30, 'armor': 60, 'push': 50, 'mobility': 40, 'vision': 45,
    })
    tests.append((sub == 'td_brawler', 'brawler_detect'))

    sub, conf, _ = detect_vehicle_subrole('AT-SPG', {
        'sniper': 40, 'armor': 30, 'push': 35, 'mobility': 75, 'vision': 72,
    }, 'test:ScoutTD', ctx=None)
    tests.append((sub == 'td_scout_like' and conf >= 78, 'scout_like_gate'))

    sub, _, _ = detect_vehicle_subrole('mt', {'sniper': 50}, None)
    tests.append((sub == '', 'non_td_empty'))

    return tests
