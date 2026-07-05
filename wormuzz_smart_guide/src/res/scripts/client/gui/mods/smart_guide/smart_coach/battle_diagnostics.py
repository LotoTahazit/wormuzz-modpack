# -*- coding: utf-8 -*-
"""Smart Coach — heartbeat / no-advice diagnostics (battle_advice_audit)."""
from __future__ import print_function

from gui.mods.smart_guide import common

_battle_t0 = 0.0
_last_hb = 0.0
_last_shown_at = 0.0
_last_shown_id = ''
_last_silent_at = 0.0
_last_cycle = {
    'raw': 0,
    'allowed': 0,
    'arb': 0,
    'selected': 0,
    'reason': 'idle',
    'top_reason': '',
    'last_id': '',
}


def reset_battle():
    global _battle_t0, _last_hb, _last_shown_at, _last_shown_id, _last_silent_at
    _battle_t0 = 0.0
    _last_hb = 0.0
    _last_shown_at = 0.0
    _last_shown_id = ''
    _last_silent_at = 0.0
    _last_cycle.update({
        'raw': 0, 'allowed': 0, 'arb': 0, 'selected': 0,
        'reason': 'idle', 'top_reason': '', 'last_id': '',
    })


def record_shown(rule_id, now):
    global _last_shown_at, _last_shown_id, _last_silent_at
    _last_shown_at = now
    _last_shown_id = rule_id or '?'
    _last_silent_at = 0.0
    _last_cycle['last_id'] = _last_shown_id
    _last_cycle['selected'] = 1


def record_cycle(raw_n, allowed_n, arb_n, selected_n, reason, top_reason='', last_id=''):
    global _last_cycle
    _last_cycle = {
        'raw': int(raw_n or 0),
        'allowed': int(allowed_n or 0),
        'arb': int(arb_n or 0),
        'selected': int(selected_n or 0),
        'reason': reason or 'idle',
        'top_reason': top_reason or '',
        'last_id': last_id or _last_cycle.get('last_id', ''),
    }


def _audit_on():
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        return sc_cfg.battle_advice_audit()
    except Exception:
        return False


def _subrole_of(snap):
    sub = snap.get('vehicle_subrole') or ''
    if not sub:
        r = snap.get('role') or ''
        if isinstance(r, basestring) and r.startswith('td_'):
            sub = r
    return sub or '-'


def heartbeat(now, snap):
    if not _audit_on():
        return
    global _battle_t0, _last_hb, _last_silent_at
    if _battle_t0 <= 0:
        _battle_t0 = now
    if now - _last_hb < 30.0:
        return
    _last_hb = now
    t = int(max(0, now - _battle_t0))
    c = _last_cycle
    since = int(now - _last_shown_at) if _last_shown_at > 0 else -1
    hp = snap.get('hp_percent', snap.get('hp_pct', '?'))
    dmg = snap.get('damage_dealt', 0)
    lit = 'true' if snap.get('lit') else 'false'
    role = snap.get('role') or snap.get('class') or '?'
    subrole = _subrole_of(snap)
    reason = c.get('reason', 'idle')
    extra = ''
    if reason in ('all_blocked', 'consistency') and c.get('top_reason'):
        extra = ' top_reason=%s' % c['top_reason']
    elif reason in ('cooldown', 'min_gap', 'arbiter_none') and c.get('last_id'):
        extra = ' last_id=%s' % c['last_id']
    common.log_info(
        '[SmartCoach][heartbeat] t=%d candidates=%d selected=%d last_shown=%ss ago '
        'reason=%s%s hp=%s dmg=%s lit=%s role=%s subrole=%s' % (
            t, c.get('raw', 0), c.get('selected', 0),
            since if since >= 0 else '?', reason, extra,
            hp, dmg, lit, role, subrole))
    silent_for = since if since >= 0 else int(now - _battle_t0)
    if silent_for >= 90 and (not _last_silent_at or now - _last_silent_at >= 90):
        _last_silent_at = now
        silent_reason = reason
        if c.get('raw', 0) <= 0:
            silent_reason = 'no_candidates'
        elif c.get('arb', 0) <= 0 and c.get('allowed', 0) > 0:
            silent_reason = 'all_blocked'
        elif c.get('selected', 0) <= 0 and c.get('arb', 0) > 0:
            silent_reason = c.get('top_reason') or 'arbiter_cooldown'
        common.log_info(
            '[SmartCoach][silent] no_advice_for=%d reason=%s' % (
                silent_for, silent_reason))


def sanity_run_heartbeat_tests():
    tests = []
    reset_battle()
    tests.append((_audit_on(), 'audit_off_default'))
    record_cycle(0, 0, 0, 0, 'no_candidates')
    tests.append((_last_cycle.get('reason') != 'no_candidates', 'record_cycle'))
    return tests
