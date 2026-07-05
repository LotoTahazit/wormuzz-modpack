# -*- coding: utf-8 -*-
"""Smart Coach — матрица допустимых action по классу/подроли ПТ."""
from __future__ import print_function

from gui.mods.smart_guide import common

_TD_CLASSES = frozenset(('td', 'at-spg', 'at_spg'))

_SCOUT_ACTIONS = frozenset((
    'give_light', 'scout', 'active_spot', 'take_forward_bush_as_scout',
    'spot', 'forward_scout',
))

_TD_BASE_ALLOWED = frozenset((
    'hold_fireline', 'change_fire_sector', 'reposition_for_shot', 'reposition',
    'support_ally', 'support_fire', 'use_team_spot', 'play_second_line',
    'relocate_if_lit', 'relocate', 'preserve_hp', 'retreat', 'preserve_gun',
    'take_shot', 'fire_on_spot', 'cover_retreat', 'unspot_retreat',
    'rotate_flank', 'hold_angle', 'regroup', 'adjust', 'take_angle',
))

_PUSH_TD_SUBROLES = frozenset(('td_assault', 'td_brawler'))

_ACTION_ALIASES = {
    'take_shot': 'use_team_spot',
    'fire_on_spot': 'use_team_spot',
    'reposition': 'reposition_for_shot',
}


def _td_cls(cls):
    c = (cls or '').lower()
    return c in _TD_CLASSES or c == 'at-spg'


def _norm(action):
    if not action:
        return ''
    a = action.strip().lower()
    return _ACTION_ALIASES.get(a, a)


def _subrole(snap):
    if not snap:
        return ''
    sr = snap.get('vehicle_subrole')
    if sr:
        return sr
    live = snap.get('role')
    if isinstance(live, dict):
        return live.get('subrole') or ''
    return ''


def is_scout_action(action):
    return _norm(action) in _SCOUT_ACTIONS


def action_allowed(action, vehicle_class, subrole):
    """(ok, reason, replacement_action)"""
    action = _norm(action)
    if not _td_cls(vehicle_class):
        return True, 'ok', action
    if subrole == 'td_scout_like' and action in _SCOUT_ACTIONS:
        return True, 'ok', action
    if action in _SCOUT_ACTIONS:
        return False, 'td_no_scout_action', 'use_team_spot'
    if action == 'push_with_allies' and subrole not in _PUSH_TD_SUBROLES:
        return False, 'td_no_push_first', 'play_second_line'
    if action and action not in _TD_BASE_ALLOWED and action not in _SCOUT_ACTIONS:
        return True, 'ok', action
    return True, 'ok', action


def resolve_action(action, snap):
    """
  (final_action, blocked, block_reason, downgraded).
  При team_spot>0 downgrade scout -> support_fire.
    """
    cls = (snap.get('cls') or snap.get('vehicle_class') or 'mt').lower()
    subrole = _subrole(snap) or 'td_support'
    if not _td_cls(cls):
        return _norm(action), False, '', False

    if subrole != 'td_scout_like':
        team = int(snap.get('team_spot', 0) or 0)
        norm = _norm(action)
        if norm in _SCOUT_ACTIONS:
            if team > 0:
                return 'support_fire', False, '', True
            return '', True, 'td_no_scout_action', False

    ok, reason, repl = action_allowed(action, cls, subrole)
    if not ok:
        if reason == 'td_no_scout_action':
            team = int(snap.get('team_spot', 0) or 0)
            if team > 0:
                return 'support_fire', False, '', True
            return '', True, reason, False
        if reason == 'td_no_push_first':
            return 'play_second_line', False, '', True
        return '', True, reason, False
    return repl or _norm(action), False, '', False


def log_action_block(rule_id, snap, action, reason):
    subrole = _subrole(snap) or 'td_support'
    common.log_info(
        '[SmartCoach][consistency] blocked id=%s reason=%s subrole=%s action=%s' % (
            rule_id or '?', reason, subrole, action or '?'))


def log_action_downgrade(action, new_action, reason):
    common.log_info(
        '[SmartCoach][consistency] downgraded action=%s to=%s reason=%s' % (
            action or '?', new_action or '?', reason))


def sanity_run_permission_tests():
    import sys
    ac = sys.modules.get('gui.mods.smart_guide.smart_coach.advice_consistency')
    if ac is None:
        from gui.mods.smart_guide.smart_coach import advice_consistency as ac

    tests = []
    snap_sniper = ac._snap_from_live({
        'class': 'td', 'vehicle_subrole': 'td_sniper', 'team_spot': 0,
    }, 'td')
    act, blocked, reason, _ = resolve_action('give_light', snap_sniper)
    tests.append((blocked and reason == 'td_no_scout_action',
                  'sniper_no_give_light'))

    snap_assault = ac._snap_from_live({
        'class': 'td', 'vehicle_subrole': 'td_assault', 'team_spot': 0,
    }, 'td')
    _, blocked, reason, _ = resolve_action('scout', snap_assault)
    tests.append((blocked, 'assault_no_scout'))

    snap_team = ac._snap_from_live({
        'class': 'td', 'vehicle_subrole': 'td_sniper', 'team_spot': 2,
        'spotted_enemies': 2,
    }, 'td')
    act, blocked, _, down = resolve_action('give_light', snap_team)
    tests.append((not blocked and down and act == 'support_fire',
                  'team_spot_downgrade_support'))

    snap_nfl = ac._snap_from_live({
        'class': 'td', 'vehicle_subrole': 'td_sniper', 'stale_seconds': 30,
        'lit': False, 'team_spot': 0,
    }, 'td')
    act, blocked, _, _ = resolve_action('reposition_for_shot', snap_nfl)
    tests.append((not blocked and act == 'reposition_for_shot',
                  'sniper_reposition_ok'))

    snap_brawler = ac._snap_from_live({
        'class': 'td', 'vehicle_subrole': 'td_brawler', 'team_spot': 0,
    }, 'td')
    _, blocked, reason, _ = resolve_action('hold_fireline', snap_brawler)
    tests.append((not blocked, 'brawler_hold_fireline'))

    act, blocked, reason, down = resolve_action('push_with_allies', snap_sniper)
    tests.append((not blocked and down and act == 'play_second_line',
                  'sniper_no_push_first'))

    snap_scout = ac._snap_from_live({
        'class': 'td', 'vehicle_subrole': 'td_scout_like', 'team_spot': 0,
    }, 'td')
    ok, _, _ = action_allowed('scout', 'td', 'td_scout_like')
    tests.append((ok, 'scout_like_allows_scout'))

    text = ac.td_subrole_battle_text(
        'battle_team_spot', snap_team, 'support_fire')
    tests.append((u'свету союзников' in text.lower(),
                  'team_spot_td_text'))

    text2 = ac.td_subrole_battle_text(
        'battle_stale', snap_nfl, 'reposition_for_shot')
    tests.append((u'сектор' in text2.lower(),
                  'no_fireline_sector_text'))

    return tests
