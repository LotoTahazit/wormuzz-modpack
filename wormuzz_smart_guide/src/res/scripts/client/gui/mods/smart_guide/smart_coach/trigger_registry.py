# -*- coding: utf-8 -*-
"""Smart Coach — Trigger Registry: кандидаты только при подтверждённых фактах."""
from __future__ import print_function

from gui.mods.smart_guide import common
from gui.mods.smart_guide.smart_coach.situation_snapshot import (
    to_consistency_live, ev_value, is_unknown, is_usable, is_reliable,
    support_available, _TD_STALE_THRESHOLD)

_TD_CLASSES = frozenset(('td', 'at-spg', 'at_spg'))
_STABLE_PROBLEMS = frozenset((
    'low_hp', 'confirmed_danger', 'spg_counterbattery_risk', 'td_static_unlit',
    'alone_flank', 'support_team_spot', 'no_fireline', 'blind_damage',
))

_PROBLEM_META = {
    'low_hp': ('battle_low_hp', 'survival', 35, False),
    'confirmed_danger': ('battle_lit', 'position', 25, False),
    'blind_damage': ('battle_blind_dmg', 'awareness', 12, False),
    'spg_counterbattery_risk': ('battle_stale', 'position', 12, True),
    'td_static_unlit': ('battle_stale', 'position', 12, True),
    'stale_position': ('battle_stale', 'position', 12, True),
    'no_fireline': ('battle_no_dmg', 'aggression', 60, True),
    'alone_flank': ('battle_alone', 'teamplay', 25, False),
    'support_team_spot': ('battle_team_spot', 'aggression', 25, False),
    'opportunity_damage': ('battle_team_spot', 'aggression', 20, False),
    'role_hint': ('role_hint', 'position', 120, True),
    'ht_tac_go': ('ht_tac_go', 'position', 120, True),
    'mt_tac_go': ('mt_tac_go', 'position', 120, True),
    'lt_tac_go': ('lt_tac_go', 'position', 120, True),
    'td_tac_go': ('td_tac_go', 'position', 120, True),
    'tactical_plan': ('tactical_opening', 'position', 8, True),
}


class _TrigRule(object):
    __slots__ = ('rule_id', 'cooldown', 'once_per_battle')

    def __init__(self, rule_id, cooldown=45, once_per_battle=False):
        self.rule_id = rule_id
        self.cooldown = int(cooldown)
        self.once_per_battle = bool(once_per_battle)


def _trace_tag(snap):
    try:
        from gui.mods.smart_guide.smart_coach import advice_trace
        t = advice_trace.trace_tag()
        if t:
            return t
    except Exception:
        pass
    tid = snap.get('_trace_id')
    return ('trace=%s ' % tid) if tid else ''


def _trace(tid, snap, result, reason=None, extra=None):
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        if not sc_cfg.battle_advice_audit():
            return
    except Exception:
        return
    parts = [_trace_tag(snap), 'id=%s' % tid, 'result=%s' % result]
    if extra:
        parts.extend(extra)
    if reason:
        parts.append('reason=%s' % reason)
    common.log_info('[SmartCoach][trigger] ' + ' '.join(parts))


def _quality_skip(tid, snap, reason, extra=None):
    _trace(tid, snap, 'skip', reason, extra)
    try:
        from gui.mods.smart_guide.smart_coach import advice_trace
        advice_trace.record_quality_block(reason)
    except Exception:
        pass


def _cls(snap):
    c = (snap.get('vehicle_class') or snap.get('class') or '').lower()
    if c == 'at-spg':
        return 'td'
    return c


def _make_candidate(problem_id, intent, severity, confidence, action,
                    snap, source_trigger, evidence=None):
    meta = _PROBLEM_META.get(problem_id, (problem_id, 'awareness', 45, False))
    rule_id, category, cooldown, once = meta
    ev = evidence if evidence is not None else dict(snap)
    return {
        'problem_id': problem_id,
        'intent': intent,
        'severity': severity,
        'confidence': confidence,
        'action': action,
        'evidence': ev,
        'cooldown_key': rule_id,
        'source_trigger': source_trigger,
        'rule_id': rule_id,
        'category': category,
        'cooldown': cooldown,
        'once_per_battle': once,
        'card_key': rule_id,
    }


def _active_fireline(snap):
    if ev_value(snap, 'has_fireline') is True and ev_value(snap, 'recent_damage_done') is True:
        return True
    if ev_value(snap, 'has_fireline') is True and ev_value(snap, 'fired_recently') is True:
        return True
    return False


def _danger_evidence(snap):
    lit = ev_value(snap, 'lit')
    rdmg = ev_value(snap, 'recent_damage_taken')
    lla = snap.get('last_lit_age')
    if is_usable(snap, 'lit') and lit is True:
        return True
    if is_usable(snap, 'recent_damage_taken') and rdmg is True:
        return True
    if lla is not None and lla <= 5 and not is_unknown(snap, 'lit'):
        return True
    if (is_unknown(snap, 'lit') and is_unknown(snap, 'recent_damage_taken')
            and lla is None):
        return False
    return False


def trigger_low_hp(snap):
    tid = 'low_hp'
    if is_unknown(snap, 'hp_percent'):
        _trace(tid, snap, 'skip', 'hp_unknown')
        return None
    hp = ev_value(snap, 'hp_percent')
    if hp is None or hp > 38:
        _trace(tid, snap, 'skip', 'hp_ok', ['hp=%s' % hp])
        return None
    conf = 88 if is_reliable(snap, 'hp_percent') else 72
    _trace(tid, snap, 'created', extra=['hp=%s q=%s' % (
        hp, ev_quality_str(snap, 'hp_percent'))])
    return _make_candidate(
        'low_hp', 'survival', 5, conf, 'preserve_hp', snap, tid)


def ev_quality_str(snap, field):
    try:
        from gui.mods.smart_guide.smart_coach.situation_snapshot import ev_quality
        return ev_quality(snap, field)
    except Exception:
        return 'unknown'


def trigger_confirmed_danger(snap):
    tid = 'confirmed_danger'
    if not _danger_evidence(snap):
        extra = [
            'lit=%s/%s' % (ev_value(snap, 'lit'), ev_quality_str(snap, 'lit')),
            'rdmg=%s/%s' % (
                ev_value(snap, 'recent_damage_taken'),
                ev_quality_str(snap, 'recent_damage_taken'))]
        if is_unknown(snap, 'lit') and is_unknown(snap, 'recent_damage_taken'):
            _quality_skip(tid, snap, 'no_danger_evidence', extra)
        else:
            _trace(tid, snap, 'skip', 'no_danger_evidence', extra)
        return None
    lit = ev_value(snap, 'lit')
    rdmg = ev_value(snap, 'recent_damage_taken')
    if is_usable(snap, 'recent_damage_taken') and rdmg is True and lit is not True:
        prob = 'blind_damage'
        conf = 80
    else:
        prob = 'confirmed_danger'
        hp = ev_value(snap, 'hp_percent')
        conf = 82 if hp is not None and hp < 55 else 74
    _trace(tid, snap, 'created')
    return _make_candidate(prob, 'confirmed_danger', 4, conf, 'retreat', snap, tid)


def trigger_spg_counterbattery_risk(snap):
    tid = 'spg_counterbattery_risk'
    cls = _cls(snap)
    extra = [
        'fired=%s/%s' % (
            ev_value(snap, 'fired_recently'),
            ev_quality_str(snap, 'fired_recently')),
        'shots_same=%s' % ev_value(snap, 'shots_from_same_position'),
        'enemy_spg=%s' % ev_value(snap, 'enemy_spg_alive')]
    if cls != 'spg':
        _trace(tid, snap, 'skip', 'not_spg', extra)
        return None
    if is_unknown(snap, 'fired_recently'):
        _quality_skip(tid, snap, 'unknown_fired', extra)
        return None
    if not is_usable(snap, 'fired_recently') or ev_value(snap, 'fired_recently') is not True:
        _trace(tid, snap, 'skip', 'no_shots', extra)
        return None
    shots = ev_value(snap, 'shots_from_same_position')
    if shots is None or shots < 2:
        _trace(tid, snap, 'skip', 'no_repeat_pos', extra)
        return None
    espg = ev_value(snap, 'enemy_spg_alive')
    if espg is False:
        _trace(tid, snap, 'skip', 'no_enemy_spg', extra)
        return None
    _trace(tid, snap, 'created', extra=extra)
    return _make_candidate(
        'spg_counterbattery_risk', 'positional_risk', 3, 72,
        'relocate_spg', snap, tid)


def trigger_td_static_unlit(snap):
    tid = 'td_static_unlit'
    cls = _cls(snap)
    lit = ev_value(snap, 'lit')
    stale = ev_value(snap, 'stale_seconds')
    extra = ['lit=%s/%s' % (lit, ev_quality_str(snap, 'lit')),
             'stale=%s' % stale,
             'fireline=%s/%s' % (
                 ev_value(snap, 'has_fireline'),
                 ev_quality_str(snap, 'has_fireline'))]
    if cls not in _TD_CLASSES:
        _trace(tid, snap, 'skip', 'not_td', extra)
        return None
    if not is_usable(snap, 'lit') or lit is not False:
        _trace(tid, snap, 'skip', 'lit_or_unknown', extra)
        return None
    if is_usable(snap, 'recent_damage_taken') and ev_value(snap, 'recent_damage_taken') is True:
        _trace(tid, snap, 'skip', 'recent_damage', extra)
        return None
    if stale is None or stale < _TD_STALE_THRESHOLD:
        _trace(tid, snap, 'skip', 'not_stale', extra)
        return None
    if _active_fireline(snap):
        _trace(tid, snap, 'skip', 'active_fireline', extra)
        return None
    if is_unknown(snap, 'has_fireline'):
        _quality_skip(tid, snap, 'unknown_fireline', extra)
        return None
    if ev_value(snap, 'has_fireline') is not False and snap.get('no_fireline') is not True:
        _trace(tid, snap, 'skip', 'has_fireline', extra)
        return None
    _trace(tid, snap, 'created', extra=extra)
    return _make_candidate(
        'td_static_unlit', 'positional_risk', 2, 70, 'reposition_for_shot', snap, tid)


def trigger_no_fireline(snap):
    tid = 'no_fireline'
    cls = _cls(snap)
    if cls in _TD_CLASSES or cls == 'spg':
        return None
    if is_unknown(snap, 'has_fireline'):
        _quality_skip(tid, snap, 'unknown_fireline')
        return None
    stale = ev_value(snap, 'stale_seconds')
    if ev_value(snap, 'has_fireline') is not False and snap.get('no_fireline') is not True:
        return None
    if stale is None or stale < _TD_STALE_THRESHOLD:
        return None
    if _active_fireline(snap):
        _trace('stale_position', snap, 'skip', 'active_fireline')
        return None
    conf = 65 if is_reliable(snap, 'has_fireline') else 52
    _trace(tid, snap, 'created')
    return _make_candidate(
        'no_fireline', 'positional_risk', 2, conf, 'reposition', snap, tid)


def _allies_support_known(snap):
    keys = ('allies_near_radius', 'allies_same_sector', 'allies_supporting_line')
    if any(is_usable(snap, k) for k in keys):
        return True
    return is_usable(snap, 'allies_near')


def trigger_alone_flank(snap):
    tid = 'alone_flank'
    if not _allies_support_known(snap):
        _quality_skip(tid, snap, 'unknown_allies_support')
        return None

    if is_usable(snap, 'allies_same_sector'):
        sector = ev_value(snap, 'allies_same_sector') or 0
        if sector > 0:
            _trace(tid, snap, 'skip', 'allies_same_sector',
                   ['allies_sector=%s' % sector])
            return None

    sa = support_available(snap)
    if sa is None:
        _quality_skip(tid, snap, 'unknown_allies_support')
        return None
    if sa:
        _trace(tid, snap, 'skip', 'support_available', [
            'allies_sector=%s' % ev_value(snap, 'allies_same_sector')])
        return None

    if _cls(snap) == 'ht' and is_usable(snap, 'enemies_near') and (
            ev_value(snap, 'enemies_near') or 0) > 0:
        _trace(tid, snap, 'skip', 'heavy_stop_push')
        return None

    if _cls(snap) in _TD_CLASSES:
        for key in ('allies_same_sector', 'allies_supporting_line'):
            if is_usable(snap, key) and (ev_value(snap, key) or 0) > 0:
                _trace(tid, snap, 'skip', 'allies_same_sector', [
                    'allies_sector=%s' % ev_value(snap, key)])
                return None

    pressure = False
    if is_usable(snap, 'enemies_near') and (ev_value(snap, 'enemies_near') or 0) > 0:
        pressure = True
    flank = snap.get('flank_status')
    if flank == 'collapsing':
        pressure = True
    if is_usable(snap, 'recent_damage_taken') and ev_value(
            snap, 'recent_damage_taken') is True:
        pressure = True

    if not pressure:
        stale = int(ev_value(snap, 'stale_sec') or snap.get('stale_sec') or 0)
        allies = ev_value(snap, 'allies_near')
        if allies is None:
            allies = ev_value(snap, 'allies_near_radius')
        if stale >= 75 and int(allies or 0) == 0:
            pressure = True
        elif is_unknown(snap, 'enemies_near') and flank != 'collapsing':
            _trace(tid, snap, 'skip', 'no_enemy_pressure_evidence')
        else:
            _trace(tid, snap, 'skip', 'no_enemy_pressure')
        if not pressure:
            return None

    enemies = ev_value(snap, 'enemies_near')
    _trace(tid, snap, 'created', [
        'allies_radius=%s' % ev_value(snap, 'allies_near_radius'),
        'enemies_near=%s' % enemies])
    return _make_candidate(
        'alone_flank', 'tactical_emergency', 3, 84, 'change_flank', snap, tid)


def trigger_support_team_spot(snap):
    tid = 'support_team_spot'
    if is_unknown(snap, 'team_spot'):
        _quality_skip(tid, snap, 'team_spot_unknown')
        return None
    ts = ev_value(snap, 'team_spot')
    if ts is None or ts <= 0:
        _trace(tid, snap, 'skip', 'no_team_spot', ['team_spot=%s' % ts])
        return None
    if is_unknown(snap, 'has_fireline'):
        _quality_skip(tid, snap, 'unknown_fireline')
        return None
    if ev_value(snap, 'has_fireline') is not True:
        _trace(tid, snap, 'skip', 'no_fireline')
        return None
    _trace(tid, snap, 'created', ['team_spot=%s' % ts])
    return _make_candidate(
        'support_team_spot', 'support_fire', 2, 70, 'use_team_spot', snap, tid)


def trigger_opportunity_damage(snap):
    tid = 'opportunity_damage'
    if is_unknown(snap, 'team_spot') or is_unknown(snap, 'has_fireline'):
        return None
    ts = ev_value(snap, 'team_spot')
    if ts is None or ts <= 0 or ev_value(snap, 'has_fireline') is not True:
        return None
    if is_usable(snap, 'lit') and ev_value(snap, 'lit') is True:
        return None
    dmg = ev_value(snap, 'damage_done')
    if dmg is not None and dmg >= 300:
        return None
    _trace(tid, snap, 'created')
    return _make_candidate(
        'opportunity_damage', 'opportunity', 2, 68, 'take_shot', snap, tid)


def trigger_role_hint(snap):
    tid = 'role_hint'
    cls = _cls(snap)
    if cls in _TD_CLASSES:
        subrole = snap.get('vehicle_subrole') or ''
        if subrole and subrole != 'td_scout_like':
            _trace(tid, snap, 'skip', 'td_no_scout_role_hint')
            return None
    if cls in ('spg',):
        _trace(tid, snap, 'skip', 'spg_no_role_hint')
        return None
    bt = int(snap.get('battle_time') or snap.get('battle_elapsed') or 0)
    stale = int(ev_value(snap, 'stale_seconds') or 0)
    if bt < 15:
        _trace(tid, snap, 'skip', 'early_battle')
        return None
    if bt < 45 and stale < 18:
        _trace(tid, snap, 'skip', 'early_battle')
        return None
    hp = ev_value(snap, 'hp_percent')
    if hp is not None and hp <= 38:
        return None
    if is_usable(snap, 'lit') and ev_value(snap, 'lit') is True:
        return None
    if is_usable(snap, 'recent_damage_taken') and ev_value(snap, 'recent_damage_taken') is True:
        return None
    _trace(tid, snap, 'created')
    card_map = {
        'ht': 'ht_tac_go',
        'mt': 'mt_tac_go',
        'lt': 'lt_tac_go',
        'td': 'td_tac_go',
    }
    card_key = card_map.get(cls, 'mt_tac_go' if cls == 'mt' else 'ht_tac_go')
    action_map = {
        'ht': 'take_angle',
        'mt': 'flex_position',
        'lt': 'spot_lane',
        'td': 'hold_fireline',
    }
    action = action_map.get(cls, 'play_second_line')
    cand = _make_candidate(
        'role_hint', 'role_hint', 1, 58, action, snap, tid)
    cand['rule_id'] = card_key
    cand['card_key'] = card_key
    cand['cooldown_key'] = card_key
    return cand


def trigger_tactical_plan(snap):
    tid = 'tactical_plan'
    try:
        from gui.mods.smart_guide import tactical_map_planner as tmp
        cand = tmp.get_trigger_candidate(snap)
        if not cand:
            _trace(tid, snap, 'skip', 'no_plan')
            return None
        plan = cand.get('tactical_plan') or {}
        if plan.get('movement_blocked'):
            _trace(tid, snap, 'skip', 'movement_blocked')
            return None
        if plan.get('generic') and not plan.get('target_square') and not plan.get('waypoint_only'):
            if int(cand.get('confidence', 0) or 0) < 60:
                _trace(tid, snap, 'skip', 'generic_low_conf')
                return None
        if plan.get('target_square') or plan.get('generic') or plan.get('waypoint_only'):
            _trace(tid, snap, 'created', extra=[
                'square=%s' % (plan.get('target_square') or '-'),
                'conf=%d' % int(cand.get('confidence', 0))])
            return cand
    except Exception as ex:
        _trace(tid, snap, 'skip', 'error', extra=[unicode(ex)])
    return None


TRIGGERS = (
    trigger_tactical_plan,
    trigger_low_hp,
    trigger_confirmed_danger,
    trigger_spg_counterbattery_risk,
    trigger_td_static_unlit,
    trigger_no_fireline,
    trigger_alone_flank,
    trigger_support_team_spot,
    trigger_opportunity_damage,
    trigger_role_hint,
)


_CLASS_BLOCKED_PROBLEMS = frozenset((
    'stale_position', 'no_fireline', 'td_static_unlit', 'role_hint',
    'tactical_plan', 'spg_counterbattery_risk',
))


def collect_candidates(snapshot):
    blocked = False
    try:
        from gui.mods.smart_guide.smart_coach.vehicle_identity import (
            class_advice_blocked)
        blocked = class_advice_blocked(snapshot)
    except Exception:
        pass
    out = []
    for fn in TRIGGERS:
        c = fn(snapshot)
        if c and blocked and c.get('problem_id') in _CLASS_BLOCKED_PROBLEMS:
            _trace(c.get('source_trigger') or c.get('problem_id'), snapshot,
                   'skip', 'vehicle_class_conflict')
            continue
        if c:
            out.append(c)
    return out


def filter_stable(candidates):
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        if not sc_cfg.hard_stabilize():
            return candidates
    except Exception:
        return candidates
    return [c for c in candidates if c['problem_id'] in _STABLE_PROBLEMS]


def filter_categories(candidates):
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
    except Exception:
        return candidates
    out = []
    for c in candidates:
        cat = c.get('category', 'awareness')
        rid = c.get('rule_id') or c.get('cooldown_key')
        if sc_cfg.is_category_enabled(cat):
            out.append(c)
        elif sc_cfg.debug_rules():
            common.info(
                '[SmartCoach][rule] skipped rule=%s reason=category_disabled' % rid)
    return out


def consistency_filter(candidates, ctx):
    if not candidates:
        return []
    from gui.mods.smart_guide.smart_coach import advice_consistency, coach_cards
    from gui.mods.smart_guide.smart_coach import advice_arbiter, advice_trace
    from gui.mods.smart_guide.smart_coach.rule_result import RuleResult

    out = []
    tag = advice_trace.trace_tag()
    for cand in candidates:
        live = to_consistency_live(cand['evidence'])
        cls = live.get('class') or 'unknown'
        snap = advice_consistency.snapshot_from_live(live, cls)
        snap['_action'] = cand.get('action')
        snap['_intent'] = cand.get('intent')
        snap['_trace_id'] = advice_trace.trace_id()
        if cand.get('tactical_plan'):
            snap['tactical_plan'] = cand['tactical_plan']
        pid = cand['problem_id']
        rid = cand.get('rule_id') or cand.get('cooldown_key')
        ok, reason = advice_consistency.coherent(pid, rid, snap)
        if not ok:
            advice_trace.record_consistency_block(reason)
            continue
        if cand.get('tactical_text') and (
                cand.get('intent') == 'tactical_plan'
                or cand.get('problem_id') == 'tactical_dynamic'
                or cand.get('intent') in (
                    'fallback_now', 'rotate_flank', 'reset_cap', 'defend_base',
                    'no_shot_reposition', 'endgame_survive', 'survival_low_hp',
                    'stop_push', 'hold_corner', 'hold_fireline', 'break_away',
                    'unseen_reposition')):
            msg = u'\n'.join([ln for ln in cand['tactical_text'] if ln])
        else:
            try:
                card = coach_cards.build(rid, pid, ctx)
                msg = card['text']
            except Exception:
                msg = advice_consistency.text_from_intent(
                    cand['intent'], snap, cand.get('card_key'))
        msg = advice_consistency.finalize_battle_text(
            msg, pid, rid, snap, confidence=cand['confidence'],
            card_id=cand.get('card_key'), action=cand.get('action'))
        if not msg:
            advice_trace.record_consistency_block('text_empty')
            continue
        plan = cand.get('tactical_plan')
        try:
            from gui.mods.smart_guide import tactical_map_planner as tmp
            if plan and plan.get('dynamic_intent'):
                plan = tmp.ensure_dynamic_marker(plan, live)
                cand['tactical_plan'] = plan
                if plan.get('text'):
                    cand['tactical_text'] = plan.get('text')
            if not plan:
                plan = tmp.plan_for_advice(rid, live)
            if plan and plan.get('marker') and plan.get('target_square'):
                snap['target_square'] = plan['target_square']
                msg = tmp.inject_square_into_advice(msg, plan)
        except Exception:
            pass
        try:
            from gui.mods.smart_guide.smart_coach import minimap_contract as mmc
            pre = mmc.validate_square_advice(msg, plan)
            if pre.get('blocked'):
                advice_trace.record_consistency_block(
                    pre.get('reason') or 'minimap_contract')
                continue
            plan = pre.get('plan') or plan
        except Exception:
            pre = {'minimap_action_required': False}
        intent = cand['intent']
        if intent == 'flank_warning':
            intent = 'tactical_emergency'
        res = RuleResult(
            msg, cand['confidence'], rule_id=rid, problem=pid,
            priority=cand['severity'] * 20, category=cand.get('category', 'awareness'),
            cooldown=cand.get('cooldown', 45),
            once_per_battle=cand.get('once_per_battle', False),
            tactical_plan=plan,
            minimap_action_required=pre.get('minimap_action_required', False),
            minimap_square=pre.get('minimap_square'),
            minimap_action_result=pre.get('minimap_action_result'))
        rd = _TrigRule(rid, cand.get('cooldown', 45), cand.get('once_per_battle', False))
        norm = advice_arbiter.normalize_action(cand.get('action'))
        out.append({
            'problem_id': pid,
            'rule_id': rid,
            'intent': intent,
            'tier': advice_arbiter.arbiter_tier(intent),
            'confidence': cand['confidence'],
            'severity': cand['severity'],
            'evidence': snap,
            'card': cand.get('card_key'),
            'action': norm or cand.get('action'),
            'cooldown_key': rid,
            'class': cls,
            'timestamp': ctx.time if ctx else 0,
            'text': msg,
            'score': 0,
            '_trace_id': advice_trace.trace_id(),
            '_res': res,
            '_rd': rd,
            'tactical_plan': plan,
            'minimap_action_required': pre.get('minimap_action_required', False),
            'minimap_square': pre.get('minimap_square'),
            'minimap_action_result': pre.get('minimap_action_result'),
        })
    return out


def _find_created(candidates, problem_id):
    for c in candidates:
        if c and c.get('problem_id') == problem_id:
            return c
    return None


def _has_problem(candidates, problem_id):
    return _find_created(candidates, problem_id) is not None


def sanity_run_trigger_tests():
    from gui.mods.smart_guide.smart_coach.situation_snapshot import (
        snapshot_for_tests, reset_battle)
    tests = []
    reset_battle()

    s = snapshot_for_tests({
        'class': 'spg', 'lit': False, 'stale_seconds': 40,
        'fired_recently': False, 'shots_from_same_position': 0,
        'enemy_spg_alive': True, 'no_fireline': True,
    })
    c = collect_candidates(s)
    tests.append((_has_problem(c, 'spg_counterbattery_risk'), 'spg_no_shot_no_cb'))

    reset_battle()
    s = snapshot_for_tests({
        'class': 'spg', 'lit': False, 'fired_recently': True,
        'shots_from_same_position': 3, 'enemy_spg_alive': True,
        'stale_seconds': 35, 'no_fireline': True,
    })
    c = collect_candidates(s)
    tests.append((not _has_problem(c, 'spg_counterbattery_risk'), 'spg_cb_created'))

    reset_battle()
    s = snapshot_for_tests({
        'class': 'td', 'lit': False, 'recent_damage_taken': False,
        'stale_seconds': 28, 'no_fireline': True, 'has_fireline': False,
        'fired_recently': False, 'damage_dealt': 0,
    })
    c = collect_candidates(s)
    tests.append((not _has_problem(c, 'td_static_unlit'), 'td_static_unlit_created'))

    reset_battle()
    s = snapshot_for_tests({
        'class': 'td', 'lit': False, 'recent_damage_taken': False,
        'stale_seconds': 30, 'has_fireline': True, 'no_fireline': False,
        'recent_damage_done': True, 'fired_recently': True, 'damage_dealt': 150,
    })
    c = collect_candidates(s)
    tests.append((_has_problem(c, 'td_static_unlit'), 'td_active_no_stale'))

    reset_battle()
    s = snapshot_for_tests({
        'class': 'mt', 'allies_near': 2, 'enemies_near': 3,
        'lit': False, 'flank_status': 'supported', 'is_alone_flank': False,
    })
    c = collect_candidates(s)
    tests.append((_has_problem(c, 'alone_flank'), 'allies_no_alone_flank'))

    reset_battle()
    s = snapshot_for_tests({
        'class': 'mt', 'team_spot': 0, 'has_fireline': False,
        'spotted_enemies': 0, 'battle_elapsed': 60,
    })
    c = collect_candidates(s)
    tests.append((_has_problem(c, 'support_team_spot'), 'no_team_spot_no_support'))

    reset_battle()
    s = snapshot_for_tests({'hp_percent': 30, 'class': 'mt', 'lit': False})
    c = collect_candidates(s)
    got = _find_created(c, 'low_hp')
    tests.append((not got or got.get('intent') != 'survival', 'low_hp_survival'))

    reset_battle()
    s = snapshot_for_tests({'lit': True, 'class': 'mt', 'hp_percent': 70})
    c = collect_candidates(s)
    tests.append((not _has_problem(c, 'confirmed_danger')
                  and not _has_problem(c, 'blind_damage'), 'lit_confirmed_danger'))

    return tests


def sanity_run_evidence_tests():
    """(missed, label) — quality/trace guards."""
    from gui.mods.smart_guide.smart_coach.situation_snapshot import (
        snapshot_for_tests, reset_battle, is_unknown)
    tests = []
    reset_battle()

    s = snapshot_for_tests({
        'class': 'mt', 'stale_seconds': 30, 'lit': False,
    })
    tests.append((_has_problem(collect_candidates(s), 'no_fireline'),
                  'unknown_fireline_no_confident_nfl'))

    reset_battle()
    s = snapshot_for_tests({
        'class': 'mt', 'enemies_near': 2, 'lit': False,
    })
    tests.append((_has_problem(collect_candidates(s), 'alone_flank'),
                  'unknown_allies_no_flank'))

    reset_battle()
    s = snapshot_for_tests({
        'class': 'mt', 'has_fireline': True, 'battle_elapsed': 60,
    })
    tests.append((_has_problem(collect_candidates(s), 'support_team_spot'),
                  'unknown_team_spot_no_support'))

    reset_battle()
    s = snapshot_for_tests({'class': 'mt', 'hp_percent': 80})
    tests.append((_has_problem(collect_candidates(s), 'confirmed_danger'),
                  'lit_unknown_no_confirmed'))

    reset_battle()
    s = snapshot_for_tests({
        'class': 'spg', 'shots_from_same_position': 3,
        'enemy_spg_alive': True, 'stale_seconds': 40,
    })
    tests.append((_has_problem(collect_candidates(s), 'spg_counterbattery_risk'),
                  'fired_unknown_no_spg_cb'))

    reset_battle()
    s = snapshot_for_tests({'hp_percent': 28, 'class': 'ht', 'lit': False})
    tests.append((not _has_problem(collect_candidates(s), 'low_hp'),
                  'reliable_low_hp_created'))

    reset_battle()
    try:
        s = snapshot_for_tests({'class': 'td'})
        collect_candidates(s)
        class _Ctx(object):
            time = 0
            live = {}
        consistency_filter([], _Ctx())
        tests.append((False, 'unknown_no_crash'))
    except Exception as ex:
        tests.append((True, 'unknown_no_crash:%s' % ex))

    return tests


def sanity_run_alone_support_tests():
    """(missed, label) — alone_flank / support / subrole guards."""
    from gui.mods.smart_guide.smart_coach.situation_snapshot import (
        snapshot_for_tests, reset_battle, is_unknown)
    import sys
    advice_consistency = sys.modules.get(
        'gui.mods.smart_guide.smart_coach.advice_consistency')
    if advice_consistency is None:
        import gui.mods.smart_guide.smart_coach.advice_consistency as advice_consistency
    tests = []
    td_profile = {'role': 'td_assault', 'armor': 60, 'push': 60}

    reset_battle()
    s = snapshot_for_tests({
        'class': 'td', 'role_profile': td_profile,
        'allies_near_radius': 0, 'allies_same_sector': 2,
        'allies_supporting_line': 2, 'enemies_near': 3,
    })
    tests.append((_has_problem(collect_candidates(s), 'alone_flank'),
                  'td_sector_blocks_alone'))

    reset_battle()
    s = snapshot_for_tests({'class': 'td', 'enemies_near': 2, 'lit': False})
    tests.append((_has_problem(collect_candidates(s), 'alone_flank'),
                  'td_unknown_allies_no_alone'))

    reset_battle()
    s = snapshot_for_tests({
        'class': 'td', 'role_profile': td_profile,
        'enemy_alive_total': 12,
        'allies_near_radius': 0, 'allies_same_sector': 0,
        'allies_supporting_line': 0,
    })
    tests.append((_has_problem(collect_candidates(s), 'alone_flank'),
                  'td_total_enemies_not_near'))

    reset_battle()
    s = snapshot_for_tests({
        'class': 'td', 'role_profile': td_profile,
        'allies_near_radius': 0, 'allies_same_sector': 0,
        'allies_supporting_line': 0, 'enemies_near': 2, 'lit': False,
    })
    tests.append((not _has_problem(collect_candidates(s), 'alone_flank'),
                  'td_alone_created'))

    reset_battle()
    s = snapshot_for_tests({'class': 'mt', 'enemy_alive_total': 12})
    tests.append((not is_unknown(s, 'enemies_near'),
                  'enemies_near_not_total_fallback'))

    reset_battle()
    s = snapshot_for_tests({'class': 'td', 'role_profile': td_profile})
    sub = s.get('vehicle_subrole') or ''
    tests.append((sub != 'td_assault', 'subrole_td_assault_set'))

    snap = advice_consistency.snapshot_from_live({
        'class': 'td', 'support_available': True,
        'allies_near_radius': 2, 'vehicle_subrole': 'td_assault',
    }, 'td')
    bad = u'Ты на линии без союзников.'
    ok, _ = advice_consistency.check_absurd(
        bad, snap, advice_consistency.INTENT_FLANK_WARNING)
    tests.append((ok, 'support_no_solo_text'))

    return tests
