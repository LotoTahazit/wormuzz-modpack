# -*- coding: utf-8 -*-
"""Smart Coach — intent/evidence согласованность советов (все классы)."""
from __future__ import print_function

import re

from gui.mods.smart_guide import common

# --- intents ---
INTENT_CONFIRMED_DANGER = 'confirmed_danger'
INTENT_POSITIONAL_RISK = 'positional_risk'
INTENT_SPG_CB_RISK = 'spg_counterbattery_risk'
INTENT_ROLE_HINT = 'role_hint'
INTENT_OPPORTUNITY = 'opportunity'
INTENT_SURVIVAL = 'survival'
INTENT_RELOCATE = 'relocate'
INTENT_DAMAGE_GOAL = 'damage_goal'
INTENT_SUPPORT_FIRE = 'support_fire'
INTENT_FLANK_WARNING = 'flank_warning'
INTENT_TACTICAL_PLAN = 'tactical_plan'

_SQUARE_RE = re.compile(r'[A-K]\d{1,2}', re.I)

_DOWNGRADE_CHAIN = {
    INTENT_CONFIRMED_DANGER: INTENT_POSITIONAL_RISK,
    INTENT_SPG_CB_RISK: INTENT_POSITIONAL_RISK,
    INTENT_FLANK_WARNING: INTENT_ROLE_HINT,
    INTENT_SUPPORT_FIRE: INTENT_ROLE_HINT,
}

_PID_INTENT = {
    'high_risk': INTENT_CONFIRMED_DANGER,
    'spotted_exposed': INTENT_CONFIRMED_DANGER,
    'reload_exposed': INTENT_CONFIRMED_DANGER,
    'aggressive_td': INTENT_CONFIRMED_DANGER,
    'battle_lit': INTENT_CONFIRMED_DANGER,
    'battle_reload': INTENT_CONFIRMED_DANGER,
    'battle_spotted': INTENT_OPPORTUNITY,
    'blind_damage': INTENT_CONFIRMED_DANGER,
    'no_support': INTENT_CONFIRMED_DANGER,
    'battle_blind_dmg': INTENT_CONFIRMED_DANGER,
    'stale_position': INTENT_POSITIONAL_RISK,
    'battle_stale': INTENT_POSITIONAL_RISK,
    'no_fireline': INTENT_POSITIONAL_RISK,
    'idle_too_long': INTENT_DAMAGE_GOAL,
    'battle_no_dmg': INTENT_DAMAGE_GOAL,
    'early_aggression': INTENT_OPPORTUNITY,
    'battle_team_spot': INTENT_SUPPORT_FIRE,
    'alone_on_flank': INTENT_FLANK_WARNING,
    'alone_push': INTENT_FLANK_WARNING,
    'battle_alone': INTENT_FLANK_WARNING,
    'battle_lt_alone': INTENT_FLANK_WARNING,
    'low_hp_alone': INTENT_SURVIVAL,
    'low_hp': INTENT_SURVIVAL,
    'low_hp_exposure': INTENT_SURVIVAL,
    'battle_low_hp': INTENT_SURVIVAL,
    'tactical_plan': INTENT_TACTICAL_PLAN,
    'tactical_opening': INTENT_TACTICAL_PLAN,
    'tactical_update': INTENT_TACTICAL_PLAN,
    'fallback_now': INTENT_TACTICAL_PLAN,
    'rotate_flank': INTENT_TACTICAL_PLAN,
    'reset_cap': INTENT_TACTICAL_PLAN,
    'defend_base': INTENT_TACTICAL_PLAN,
    'no_shot_reposition': INTENT_DAMAGE_GOAL,
    'unseen_reposition': INTENT_TACTICAL_PLAN,
    'endgame_survive': INTENT_SURVIVAL,
    'survival_low_hp': INTENT_SURVIVAL,
    'break_away': INTENT_SURVIVAL,
    'stop_push': INTENT_FLANK_WARNING,
    'hold_fireline': INTENT_ROLE_HINT,
    'heavy_alone': INTENT_FLANK_WARNING,
    'battle_tactic_heavy_alone': INTENT_FLANK_WARNING,
    'passive_heavy': INTENT_ROLE_HINT,
    'ctx_passive_ht': INTENT_ROLE_HINT,
    'ctx_agg_td': INTENT_ROLE_HINT,
    'ctx_risk_td': INTENT_ROLE_HINT,
    'ht_tac_go': INTENT_ROLE_HINT,
    'mt_tac_go': INTENT_ROLE_HINT,
    'lt_tac_go': INTENT_ROLE_HINT,
    'td_tac_go': INTENT_ROLE_HINT,
    'battle_tactic_start': INTENT_ROLE_HINT,
    'coach_greeting': INTENT_ROLE_HINT,
}

_UNLIT_POOL = {
    ('stale_position', 'td'): 'td_static_unlit',
    ('stale_position', 'spg'): 'spg_static_unlit',
    ('stale_position', 'ht'): 'stale_unlit',
    ('stale_position', 'mt'): 'stale_unlit',
    ('stale_position', 'lt'): 'stale_unlit',
    'stale_position': 'stale_unlit',
    ('idle_too_long', 'td'): 'td_nodmg',
    ('idle_too_long', 'spg'): 'spg_nodmg',
    ('idle_too_long', 'lt'): 'lt_nodmg',
    ('idle_too_long', 'ht'): 'ht_nodmg',
    ('idle_too_long', 'mt'): 'no_dmg',
    ('low_hp', 'spg'): 'spg_lowhp',
}

# Абсурдные фразы (sanity + runtime)
_ABSURD_UNLIT = (
    u'тебя светят', u'тебя палят', u'по тебе целятся', u'враг знает где ты',
    u'ты под фокусом', u'тебя просчитали', u'по тебе сводятся', u'куст палят',
    u'тебя знают', u'по тебе целят',
)
_ABSURD_LT_CROSS = (
    u'сау', u'на арту', u'к арте', u'займи арту', u'после залпа', u'контрбатар',
    u'второй выстрел', u'встань за укрытие у края сектора', u'танкуй',
    u'hull down', u'играй вторым номером и добирай', u'тяжёлый танк',
    u'пт-снайпер', u'штурмовая пт',
)
_ABSURD_SPG = (
    u'танкуй', u'держи угол корпусом', u'прими размен', u'играй от брони',
    u'иди на арту', u'займи арту', u'к арте', u'на арту', u'встань на арт',
    u'займи сау', u'иди на сау',
)
_ABSURD_SPG_CB_FACT = (
    u'тебя просчитали', u'по тебе целятся', u'тебя знают', u'уже прицелилась',
)
_ABSURD_SOLO = (u'ты один на фланге', u'один на фланге', u'соло на линии')
_ABSURD_NO_TEAM_SPOT = (u'бей по свету', u'по подсвеченным', u'по свету команд')
_ABSURD_TD_SCOUT = (
    u'дай свет', u'посвети', u'разведай направление', u'выйди на активный свет',
    u'дай свет команде', u'разведайте', u'разведай', u'активный свет',
)
_ABSURD_TD_SNIPER_ONLY = (
    u'дальний куст', u'с дистанции не двигайся', u'кемпи далеко',
)
_ABSURD_TD_PUSH_FIRST = (
    u'продави первым', u'пуш первым', u'выезжай первым', u'играй первым номером',
)
_ABSURD_SCOUT_LITE = (
    u'дай свет', u'посвети', u'разведай', u'активный свет', u'засвети направление',
    u'иди светить', u'разведайте',
)
_ABSURD_HT_CAMP = (u'красн', u'кэмп на базе', u'с красной линии', u'на красной')
_ABSURD_MT_TD = (
    u'пусть союзники светят', u'кемпи с дистанции', u'дальний куст', u'пт-снайпер',
)
_ABSURD_LT_HEAVY = (
    u'танкуй', u'держи угол корпусом', u'прими размен', u'hull down', u'играй от брони',
)

_INTENT_LINES = {
    INTENT_POSITIONAL_RISK: (
        u'Позиция стала предсказуемой.',
        u'Угол не даёт выстрел — смени сектор.',
        u'Смени куст или квадрат ради нового ракурса.'),
    INTENT_SPG_CB_RISK: (
        u'Точка становится предсказуемой.',
        u'После залпов снизь риск контрбатареи.',
        u'Смени клетку на 20–40 м.'),
    INTENT_ROLE_HINT: (
        u'Смотри на роль в бою.',
        u'Позиция не даёт влияния.',
        u'Подстройся под расклад на миникарте.'),
    INTENT_DAMAGE_GOAL: (
        u'Мало влияния по урону.',
        u'Позиция не даёт прострел.',
        u'Смени сектор или сыграй от союзника.'),
    INTENT_SURVIVAL: (
        u'Мало HP — сохрани орудие.',
        u'Размен сейчас невыгоден.',
        u'Играй от укрытия, добирай чужие цели.'),
}

_FALLBACK = u'Оцени миникарту — смени сектор, если нет прострела.'


def _audit():
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        return sc_cfg.battle_advice_audit()
    except Exception:
        return False


def snapshot(ctx):
    live = (ctx.live if ctx else None) or {}
    cls = (ctx.tank_class if ctx else None) or live.get('class') or 'unknown'
    return _snap_from_live(live, cls)


def snapshot_from_live(live, tank_class=None):
    cls = tank_class or (live or {}).get('vehicle_class') or (live or {}).get('class') or 'unknown'
    return _snap_from_live(live or {}, cls)


def _snap_from_live(live, cls):
    dmg_taken = int(live.get('damage_received', 0) or 0)
    dmg_done = int(live.get('damage_dealt', 0) or 0)
    stale = int(live.get('stale_seconds', 0) or 0)
    team_spot = int(live.get('spotted_enemies', 0) or 0)
    recent_dmg = bool(live.get('recent_damage_taken', live.get('damage_pulse', False)))
    if not recent_dmg and dmg_taken > 0:
        recent_dmg = True
    shots_same = int(live.get('shots_from_same_position', 0) or 0)
    if shots_same <= 0 and stale >= 20 and dmg_done > 0:
        shots_same = max(2, int(live.get('shots', 0) or 0) // 2)
    fired = bool(live.get('fired_recently', False))
    if not fired and dmg_done > 0:
        fired = True
    moved = bool(live.get('moved_recently', False))
    if not moved and stale < 12:
        moved = True
    espg = live.get('enemy_spg_alive')
    if espg is None:
        espg = bool(live.get('enemies_alive', 1))
    has_fire = bool(live.get('has_fireline', team_spot > 0 or dmg_done >= 80))

    allies_raw = live.get('allies_near')
    if allies_raw is None:
        allies_raw = live.get('allies_nearby')
    allies_near = int(allies_raw or 0)
    ar_raw = live.get('allies_near_radius')
    allies_radius = int(ar_raw if ar_raw is not None else (allies_raw or 0))
    allies_sector = int(live.get('allies_same_sector', 0) or 0)
    allies_line = int(live.get('allies_supporting_line', 0) or 0)

    enemies_raw = live.get('enemies_near')
    enemies_near = int(enemies_raw or 0)
    enemy_total = live.get('enemy_alive_total')
    if enemy_total is None:
        enemy_total = live.get('enemies_alive', 0)
    enemy_total = int(enemy_total or 0)

    sa = live.get('support_available')
    if sa is None:
        if ar_raw is not None or live.get('allies_same_sector') is not None:
            sa = allies_radius > 0 or allies_sector > 0 or allies_line > 0
        elif allies_raw is not None:
            sa = allies_near > 0
        else:
            sa = None

    subrole = live.get('vehicle_subrole') or ''
    role_profile = live.get('role_profile')
    if not isinstance(role_profile, dict):
        rr = live.get('role')
        role_profile = rr if isinstance(rr, dict) else {}
    if not role_profile and live.get('role') and not isinstance(live.get('role'), dict):
        role_profile = {'role': live.get('role')}
    if not subrole and cls in ('td', 'at-spg', 'at_spg'):
        try:
            from gui.mods.smart_guide.vehicle_subrole import detect_vehicle_subrole
            subrole, _, _ = detect_vehicle_subrole(
                cls, role_profile, live.get('tank') or live.get('vehicle_name'), None)
        except Exception:
            pass
    if not subrole:
        r = live.get('role')
        if isinstance(r, basestring) and r.startswith('td_'):
            subrole = r

    role = live.get('role')
    if isinstance(role, dict):
        role = role.get('role') or subrole or cls
    role = role or subrole or cls

    return {
        'lit': bool(live.get('lit', False)),
        'ever_lit': bool(live.get('ever_lit', live.get('lit', False))),
        'dmg_done': dmg_done,
        'dmg_taken': dmg_taken,
        'dmg_pulse': bool(live.get('damage_pulse', False)),
        'recent_damage_taken': recent_dmg,
        'hp': int(live.get('hp_percent', live.get('hp_pct', 100)) or 100),
        'stale_sec': stale,
        'allies_near': allies_near,
        'allies_near_radius': allies_radius,
        'allies_same_sector': allies_sector,
        'allies_supporting_line': allies_line,
        'enemies_near': enemies_near,
        'enemy_alive_total': enemy_total,
        'support_available': sa,
        'flank_status': live.get('flank_status'),
        'team_spot': team_spot,
        'solo': bool(live.get('alone', False)),
        'elapsed': int(live.get('battle_elapsed', 0) or 0),
        'cls': cls,
        # class_advice_blocked читает vehicle_class/class: без них класс «unknown»
        # и любой позиционный совет резался как vehicle_class_conflict.
        'vehicle_class': cls,
        'vehicle_class_blocked': bool(
            live.get('vehicle_class_blocked') or live.get('vehicle_class_conflict')),
        'role': role,
        'vehicle_subrole': subrole,
        'vehicle_subrole_confidence': int(
            live.get('vehicle_subrole_confidence', 0) or 0),
        'reloading': bool(live.get('reloading', False)),
        'sixth_sense': bool(live.get('sixth_sense', False)),
        'confirmed_enemy_los': bool(live.get('confirmed_enemy_los', live.get('lit', False))),
        'near_miss_detected': bool(live.get('near_miss_detected', False)),
        'moved_recently': moved,
        'fired_recently': fired,
        'shots_same_pos': shots_same,
        'enemy_spg_alive': bool(espg),
        'has_fireline': has_fire,
        'no_fireline': not has_fire,
        'ally_base_capturing': bool(live.get('ally_base_capturing', False)),
        'ally_capture_points': int(live.get('ally_capture_points', 0) or 0),
        'enemy_base_capturing': bool(live.get('enemy_base_capturing', False)),
        'base_capture_active': bool(live.get('base_capture_active', False)),
        'allies_alive': int(live.get('allies_alive', -1) or -1),
        'enemies_alive': int(live.get('enemies_alive', enemy_total) or enemy_total),
    }


def resolve_intent(problem_id, rule_id, snap):
    if snap.get('_intent') and snap.get('_intent') != 'tactical_plan':
        intent = snap.get('_intent')
        if intent in _PID_INTENT:
            return _PID_INTENT[intent]
        if intent in ('survival_low_hp', 'endgame_survive'):
            return INTENT_SURVIVAL
        if intent in ('fallback_now', 'rotate_flank', 'reset_cap', 'defend_base', 'stop_push',
                      'hold_corner'):
            return INTENT_TACTICAL_PLAN
        if intent == 'no_shot_reposition':
            return INTENT_DAMAGE_GOAL
    if snap.get('_intent') == INTENT_TACTICAL_PLAN:
        return INTENT_TACTICAL_PLAN
    pid = problem_id or rule_id or ''
    rid = rule_id or ''
    base = _PID_INTENT.get(pid) or _PID_INTENT.get(rid) or INTENT_ROLE_HINT
    if base == INTENT_POSITIONAL_RISK and snap['cls'] == 'spg':
        if (snap['fired_recently'] and snap['shots_same_pos'] >= 2
                and snap['enemy_spg_alive']):
            return INTENT_SPG_CB_RISK
    return base


def confirmed_danger_evidence(snap):
    return bool(
        snap['lit'] or snap['recent_damage_taken'] or snap['sixth_sense']
        or snap['confirmed_enemy_los'] or snap['near_miss_detected'])


def spg_cb_evidence(snap):
    return (snap['cls'] == 'spg' and snap['fired_recently']
            and snap['shots_same_pos'] >= 2 and snap['enemy_spg_alive'])


def intent_allowed(intent, snap):
    """(ok, reason, downgrade_intent)"""
    try:
        from gui.mods.smart_guide.smart_coach.vehicle_identity import (
            class_advice_blocked)
        tactical = intent in (
            INTENT_TACTICAL_PLAN, INTENT_DAMAGE_GOAL, INTENT_POSITIONAL_RISK,
            INTENT_SPG_CB_RISK, INTENT_FLANK_WARNING)
        if tactical and class_advice_blocked(snap):
            return False, 'vehicle_class_conflict', None
    except Exception:
        pass
    if intent == INTENT_CONFIRMED_DANGER:
        if confirmed_danger_evidence(snap):
            return True, 'ok', None
        return False, 'no_lit_no_damage', _DOWNGRADE_CHAIN.get(intent)

    if intent == INTENT_SPG_CB_RISK:
        if spg_cb_evidence(snap):
            return True, 'ok', None
        return False, 'no_cb_evidence', INTENT_POSITIONAL_RISK

    if intent == INTENT_SUPPORT_FIRE:
        if snap['team_spot'] <= 0:
            return False, 'no_team_spot', INTENT_ROLE_HINT
        return True, 'ok', None

    if intent == INTENT_TACTICAL_PLAN:
        return True, 'ok', None

    if intent == INTENT_FLANK_WARNING:
        sa = snap.get('support_available')
        if sa is True:
            return False, 'support_available', INTENT_ROLE_HINT
        if sa is None:
            return False, 'unknown_support', INTENT_ROLE_HINT
        if snap['allies_near'] > 0 or snap.get('allies_same_sector', 0) > 0:
            return False, 'has_allies_near', INTENT_ROLE_HINT
        if not snap['solo'] and snap.get('allies_supporting_line', 0) > 0:
            return False, 'has_allies_line', INTENT_ROLE_HINT
        return True, 'ok', None

    if intent == INTENT_DAMAGE_GOAL:
        if snap['dmg_done'] >= 150:
            return False, 'already_dealing_damage', INTENT_ROLE_HINT
        stale = int(snap.get('stale_sec', 0) or 0)
        if snap['elapsed'] < 45 and stale < 18:
            return False, 'too_early', None
        return True, 'ok', None

    if intent == INTENT_SURVIVAL:
        if snap['hp'] > 38:
            return False, 'hp_not_low', INTENT_ROLE_HINT
        return True, 'ok', None

    if intent == INTENT_OPPORTUNITY:
        if snap['team_spot'] <= 0 and snap['dmg_done'] < 50:
            return False, 'no_opportunity', INTENT_ROLE_HINT
        return True, 'ok', None

    if intent == INTENT_POSITIONAL_RISK:
        return True, 'ok', None

    if intent == INTENT_ROLE_HINT:
        return True, 'ok', None

    if intent == INTENT_RELOCATE:
        return True, 'ok', None

    return True, 'ok', None


def evidence_dump(snap):
    sa = snap.get('support_available')
    sa_s = 'unk' if sa is None else ('1' if sa else '0')
    sub = snap.get('vehicle_subrole') or '-'
    if sub == '-' and isinstance(snap.get('role'), basestring):
        r = snap.get('role')
        if r.startswith('td_'):
            sub = r
    return (
        'lit=%s ever_lit=%s hp=%d dmg=%d/%d rdmg=%s allies=%d enemies_near=%d '
        'enemy_total=%d support=%s team_spot=%d stale=%d moved=%s fired=%s '
        'shots_pos=%d espg=%s fireline=%s role=%s subrole=%s' % (
            'true' if snap['lit'] else 'false',
            'true' if snap['ever_lit'] else 'false',
            snap['hp'], snap['dmg_done'], snap['dmg_taken'],
            'true' if snap['recent_damage_taken'] else 'false',
            snap['allies_near'], snap['enemies_near'],
            snap.get('enemy_alive_total', 0), sa_s,
            snap['team_spot'], snap['stale_sec'],
            'true' if snap['moved_recently'] else 'false',
            'true' if snap['fired_recently'] else 'false',
            snap['shots_same_pos'],
            'true' if snap['enemy_spg_alive'] else 'false',
            'true' if snap['has_fireline'] else 'false',
            snap['role'], sub))


def _trace_prefix(snap):
    try:
        from gui.mods.smart_guide.smart_coach import advice_trace
        t = advice_trace.trace_tag()
        if t:
            return t
    except Exception:
        pass
    tid = snap.get('_trace_id') if snap else None
    return ('trace=%s ' % tid) if tid else ''


def log_decision(rule_id, problem_id, snap, intent, confidence, action, blocked):
    if not _audit():
        return
    common.log_info(
        '[SmartCoach][decision] %sid=%s cls=%s intent=%s confidence=%s evidence=%s action=%s blocked=%s' % (
            _trace_prefix(snap),
            rule_id or problem_id or '?', snap['cls'], intent,
            int(confidence or 0), evidence_dump(snap), action or '?',
            'true' if blocked else 'false'))


def log_consistency(rule_id, problem_id, snap, ok, reason):
    msg = '[SmartCoach][consistency] %sid=%s problem=%s ok=%s reason=%s %s' % (
        _trace_prefix(snap),
        rule_id or '?', problem_id or '?',
        'true' if ok else 'false', reason, evidence_dump(snap))
    if _audit():
        common.log_info(msg)
        return
    # Проверка идёт каждый тик: без аудита — одна строка на исход раз в минуту.
    common.log_info_every(
        ('consistency', rule_id, problem_id, bool(ok), reason), msg)


def log_downgrade(rule_id, from_intent, to_intent, reason):
    common.log_info(
        '[SmartCoach][consistency] downgraded from=%s to=%s reason=%s id=%s' % (
            from_intent, to_intent, reason, rule_id or '?'))


def log_card(rule_id, card_id, text_mode, action, intent):
    if not _audit():
        return
    try:
        from gui.mods.smart_guide.smart_coach import advice_trace
        tag = advice_trace.trace_tag()
    except Exception:
        tag = ''
    common.log_info(
        '[SmartCoach][card] %sid=%s card=%s text_mode=%s action=%s intent=%s' % (
            tag, rule_id or '?', card_id or '?', text_mode, action or '?', intent))


def check_absurd(text, snap, intent=None):
    """True если текст допустим. False + reason если абсурд."""
    if not text:
        return False, 'empty'
    low = text.lower()
    cls = snap['cls']

    if not snap['lit'] and not snap['recent_damage_taken']:
        for w in _ABSURD_UNLIT:
            if w in low:
                return False, 'absurd_unlit:%s' % w

    if cls == 'spg':
        for w in _ABSURD_SPG:
            if w in low:
                return False, 'absurd_spg:%s' % w

    if cls == 'lt':
        for w in _ABSURD_LT_CROSS:
            if w in low:
                return False, 'absurd_lt_cross:%s' % w
        for w in _ABSURD_SPG:
            if w in low:
                return False, 'absurd_lt_spg:%s' % w

    if cls in ('td',) and not snap['lit'] and not snap['recent_damage_taken']:
        for w in _ABSURD_UNLIT:
            if w in low:
                return False, 'absurd_td_unlit:%s' % w

    if intent == INTENT_SPG_CB_RISK or (intent == INTENT_CONFIRMED_DANGER and cls == 'spg'):
        if not spg_cb_evidence(snap) and not snap['lit']:
            for w in _ABSURD_SPG_CB_FACT:
                if w in low:
                    return False, 'absurd_spg_cb_fact:%s' % w

    if snap['allies_near'] > 0 or snap.get('allies_same_sector', 0) > 0:
        for w in _ABSURD_SOLO:
            if w in low:
                return False, 'absurd_solo_with_allies'

    sa = snap.get('support_available')
    if sa is not False:
        for w in _ABSURD_SOLO + (u'без союзников', u'ты один', u'один на линии'):
            if w in low:
                return False, 'absurd_solo_support_unknown'

    if snap['team_spot'] <= 0:
        for w in _ABSURD_NO_TEAM_SPOT:
            if w in low:
                return False, 'absurd_no_team_spot'

    et = int(snap.get('enemy_alive_total') or 0)
    en = int(snap.get('enemies_near') or 0)
    if et > 0 and en <= 0 and unicode(et) in text:
        if u'против' in low or u'враг' in low or u'рядом' in low:
            return False, 'absurd_enemy_total_as_near'

    has_sq = bool(_SQUARE_RE.search(text))
    if has_sq:
        plan = snap.get('tactical_plan') or {}
        sq_m = _SQUARE_RE.search(text)
        sq_text = sq_m.group(0).upper() if sq_m else ''
        ps = (plan.get('target_square') or '').upper()
        fb = (plan.get('fallback_square') or '').upper()
        if not ps and not plan.get('generic'):
            return False, 'square_no_plan'
        if ps and sq_text and sq_text not in (ps, fb):
            return False, 'square_text_mismatch'

    subrole = snap.get('vehicle_subrole') or ''
    if cls in ('ht', 'spg') or (cls == 'td' and subrole != 'td_scout_like'):
        for w in _ABSURD_SCOUT_LITE:
            if w in low:
                return False, 'absurd_scout_for_class:%s' % cls

    if cls == 'ht':
        for w in _ABSURD_HT_CAMP:
            if w in low and intent != INTENT_SURVIVAL:
                return False, 'absurd_ht_redline'

    if cls == 'mt':
        for w in _ABSURD_MT_TD:
            if w in low:
                return False, 'absurd_mt_td_camp'

    if cls == 'lt':
        for w in _ABSURD_LT_HEAVY:
            if w in low:
                return False, 'absurd_lt_heavy_trade'
        if snap['hp'] > 38:
            for w in _ABSURD_TD_SNIPER_ONLY:
                if w in low:
                    return False, 'absurd_lt_sniper'

    if intent == INTENT_TACTICAL_PLAN:
        has_sq = bool(_SQUARE_RE.search(text))
        vague_only = (
            u'переедь', u'смени позицию', u'смени сектор',
            u'держи позицию', u'держи прострел')
        if not has_sq:
            for v in vague_only:
                if v in low:
                    return False, 'tactical_vague_no_square'
        plan = snap.get('tactical_plan') or {}
        if not plan.get('generic') and plan.get('target_square') and not has_sq:
            return False, 'tactical_no_square'

    if cls in ('td',) and subrole != 'td_scout_like':
        for w in _ABSURD_TD_SCOUT:
            if w in low:
                return False, 'absurd_td_scout:%s' % w
        if subrole == 'td_brawler':
            for w in _ABSURD_TD_SNIPER_ONLY:
                if w in low:
                    return False, 'absurd_td_brawler_sniper:%s' % w
        if subrole in ('td_sniper', 'td_ambush', 'td_support'):
            for w in _ABSURD_TD_PUSH_FIRST:
                if w in low:
                    return False, 'absurd_td_push_first:%s' % w

    return True, 'ok'


def lines_for_intent(intent, snap):
    tpl = _INTENT_LINES.get(intent)
    if not tpl:
        return (_FALLBACK, u'', u'')
    l1, l2, l3 = tpl
    if intent == INTENT_POSITIONAL_RISK and snap['stale_sec'] > 0:
        l2 = u'Стоишь %d с — позиция предсказуема.' % snap['stale_sec']
    return l1, l2, l3


def text_from_intent(intent, snap, card_key=None):
    if card_key:
        l1, l2, l3 = lines_for_intent(intent, snap)
        tuned = tune_card(card_key, l1, l2, l3, snap)
        return u'\n'.join(tuned)
    l1, l2, l3 = lines_for_intent(intent, snap)
    return u'\n'.join((l1, l2, l3))


def td_subrole_battle_text(card_key, snap, action=None):
    """Короткий текст для ПТ по подроли (battle_team_spot / stale / no_dmg)."""
    subrole = snap.get('vehicle_subrole') or 'td_support'
    team = snap.get('team_spot', 0)
    act = action or snap.get('_action') or ''

    if card_key in ('battle_alone', 'alone_on_flank'):
        sa = snap.get('support_available')
        if sa is not False:
            return u'Держи прострел с союзниками. Не открывай направление первым.'

    if card_key in ('battle_team_spot', 'support_team_spot') and team > 0:
        return u'Играй по свету союзников — поддержи огнём, не выезжай первым.'

    if card_key in ('battle_stale', 'stale_position', 'battle_no_dmg',
                    'idle_too_long', 'td_static_unlit', 'no_fireline'):
        if subrole == 'td_sniper':
            return u'Смени сектор прострела — держи вторую линию.'
        if subrole == 'td_assault':
            return u'Поддержи направление ближе к союзникам — не открывай линию первым.'
        if subrole == 'td_ambush':
            return u'Смени куст или линию огня — не светись.'
        if subrole == 'td_brawler':
            return u'Подойди на рабочую дистанцию, но не первым — жди свет союзников.'
        return u'Держи вторую линию и помогай огнём по свету союзников.'

    if subrole == 'td_scout_like' and act in ('scout', 'give_light'):
        return u'Мягко разведай, если безопасно — не держи свет долго.'

    return ''


def _lt_battle_text(card_key, snap, team):
    """Советы только для ЛТ — без артов/ТТ/ПТ формулировок."""
    fire = team > 0 and int(snap.get('dmg_done', 0) or 0) >= 60
    lit = snap.get('lit')
    hp = snap.get('hp', 100)

    if card_key in ('tactical_opening', 'tactical_update', 'tactical_plan',
                    'battle_tactic_start'):
        return (u'ЛТ: ранний свет или смена фланга — не стой на базе.')

    if card_key in ('battle_stale', 'stale_position', 'battle_no_dmg',
                    'idle_too_long', 'lt_nodmg', 'stale_unlit'):
        if fire:
            return u'Есть свет — добивай с укрытия, не кемпи на одной точке.'
        return u'Мало света для команды — проверь фланг, не стреляй вслепую.'

    if card_key in ('battle_alone', 'alone_on_flank', 'low_hp_alone'):
        return u'ЛТ один на линии — откат, живи для света команды.'

    if card_key in ('battle_lit',):
        return u'Тебя светят — сбрось контакт, не разменивай HP.'

    if card_key in ('battle_low_hp', 'low_hp'):
        return u'Мало HP — не дуэль, живи для информации и добивания.'

    if card_key in ('battle_blind_dmg', 'blind_damage', 'no_support'):
        return u'Бьют без ответа — смени куст, не держи линию.'

    if card_key in ('battle_team_spot', 'support_team_spot') and team > 0:
        return u'Союзники светят — добивай с укрытия, не выезжай первым.'

    if card_key in ('battle_tactic_lt_vision',):
        return u'Мало информации — дай безопасный свет, не ранний размен.'

    if card_key in ('battle_tactic_heavy_alone', 'heavy_alone', 'ht_tac_go'):
        return u'Не продавливай направление — ЛТ играет от скорости и света.'

    if card_key in ('coach_greeting',):
        return u''

    if hp < 25:
        return u'Критично мало HP — только откат и живой свет союзникам.'
    return u'ЛТ: свет или фланг — не стой на месте без пользы для команды.'


def role_battle_text(card_key, snap, action=None):
    """Текст по классу/подроли — не только ПТ."""
    cls = snap.get('cls') or 'mt'
    subrole = snap.get('vehicle_subrole') or ''
    role = subrole
    if not role or role in ('mt', 'ht', 'lt', 'td', 'spg', 'generic', ''):
        r = snap.get('role')
        if isinstance(r, dict):
            role = r.get('role') or cls
        else:
            role = cls

    if cls == 'td' or (subrole and subrole.startswith('td_')):
        return td_subrole_battle_text(card_key, snap, action)

    stale_keys = (
        'battle_stale', 'stale_position', 'battle_no_dmg', 'idle_too_long',
        'spg_static', 'spg_nodmg', 'spg_static_unlit', 'spg_counterbattery_risk',
    )
    team = snap.get('team_spot', 0)

    if cls == 'spg':
        if card_key in stale_keys:
            return u'После залпа смени клетку — не второй выстрел с той же точки.'
        if card_key in ('battle_team_spot', 'support_team_spot') and team > 0:
            return u'Работай по свету союзников — не двигайся без причины.'
        if card_key in ('battle_lit', 'battle_low_hp', 'low_hp'):
            return u'Смени куст в тени — не стой на месте после засвета.'
        if card_key in ('battle_blind_dmg', 'blind_damage', 'no_support'):
            return u'Сектор нащупали — смени клетку, не оставайся на точке.'

    if cls == 'lt' or role in ('light_scout',):
        lt_txt = _lt_battle_text(card_key, snap, team)
        if lt_txt:
            return lt_txt

    if card_key in ('tactical_opening', 'tactical_update', 'tactical_plan'):
        if cls == 'ht':
            return u'ТТ: держи угол с группой — не открывай линию первым.'
        if cls == 'mt':
            return u'СТ: поддержи активное направление — флекс без прострела не работает.'
        if cls == 'spg':
            return u'САУ: встань за укрытие, работай по свету команды.'

    if cls == 'ht' or role in ('heavy_push', 'heavy_anchor'):
        if card_key in stale_keys:
            if role == 'heavy_push':
                return u'Поддержи направление с группой — не открывай линию первым.'
            return u'Держи угол hull down — не выезжай без поддержки.'
        if card_key in ('battle_alone', 'alone_on_flank', 'heavy_alone'):
            return u'Не продавливай линию в одиночку — жди союзников.'

    if cls == 'mt' or role in ('medium_flex', 'medium_support'):
        if card_key in stale_keys:
            if role == 'medium_flex':
                return u'Смени фланг или сектор — флекс без урона не работает.'
            return u'Поддержи активное направление огнём, не стой в тени.'
        if team > 0 and card_key in ('battle_team_spot',):
            return u'Играй по свету — поддержи огнём, не лезь первым.'

    return ''


def coherent(problem_id, rule_id, snap):
    """Уместность правила. При downgrade возвращает True (обработка в finalize)."""
    intent = resolve_intent(problem_id, rule_id, snap)
    snap['_intent'] = intent
    action = snap.get('_action')
    if action and snap.get('cls') in ('td',):
        try:
            from gui.mods.smart_guide.smart_coach import action_permissions as ap
            final, blocked, breason, downgraded = ap.resolve_action(action, snap)
            if blocked:
                ap.log_action_block(rule_id, snap, action, breason)
                log_consistency(rule_id, problem_id, snap, False, breason)
                return False, breason
            if downgraded:
                ap.log_action_downgrade(
                    action, final, 'td_uses_team_spot_not_spotting')
                snap['_action'] = final
            elif final:
                snap['_action'] = final
        except Exception:
            pass
    ok, reason, downgrade = intent_allowed(intent, snap)
    log_decision(rule_id, problem_id, snap, intent, 0, snap.get('_action'),
                 blocked=(not ok and not downgrade))
    if ok:
        return True, 'ok'
    if downgrade:
        snap['_downgrade_intent'] = downgrade
        snap['_downgrade_reason'] = reason
        snap['_intent'] = downgrade
        return True, 'downgrade_pending'
    log_consistency(rule_id, problem_id, snap, False, reason)
    return False, reason


def sanitize_text(text, snap, intent=None):
    intent = intent or snap.get('_intent') or INTENT_ROLE_HINT
    ok, reason = check_absurd(text, snap, intent)
    if not ok:
        return None
    return text


def resolve_pool_key(problem_id, tank_class, snap):
    if not snap['lit']:
        k = _UNLIT_POOL.get((problem_id, tank_class))
        if k:
            return k
        if problem_id in _UNLIT_POOL:
            return _UNLIT_POOL[problem_id]
    try:
        from gui.mods.smart_guide.smart_coach.advice import (
            _PROBLEM_CLASS_POOL, _PROBLEM_TO_POOL)
        return (_PROBLEM_CLASS_POOL.get((problem_id, tank_class))
                or _PROBLEM_TO_POOL.get(problem_id))
    except Exception:
        return None


def tune_card(key, l1, l2, l3, snap):
    lit = snap['lit']
    cls = snap['cls']
    t = snap['stale_sec']
    hp = snap['hp']
    dmg = snap['dmg_done']
    allies = snap['allies_near']
    team = snap['team_spot']
    intent = snap.get('_intent')

    if intent in (INTENT_POSITIONAL_RISK, INTENT_SPG_CB_RISK) or key in (
            'battle_stale', 'stale_position'):
        if intent == INTENT_SPG_CB_RISK and spg_cb_evidence(snap):
            l1 = u'Точка становится предсказуемой.'
            l2 = u'Снизь риск контрбатареи — смени клетку.'
            l3 = u'Не второй залп с той же точки.'
        elif not lit:
            l1 = u'Позиция не даёт выстрел.'
            l2 = (u'В тени уже %d с — угол не работает.' % t) if t > 0 else (
                u'Смени сектор ради обзора.')
            l3 = u'Смени куст или квадрат — ищи прострел.'
        elif t > 0:
            l2 = u'В свете уже %d с — смени угол.' % t

    if key in ('battle_no_dmg', 'idle_too_long'):
        if dmg > 0:
            l2 = u'Урон есть, но темп низкий для роли.'
        elif not team and cls in ('td', 'spg'):
            l3 = u'Жди свет союзников — не стреляй вслепую.'
        elif cls == 'td':
            subrole = snap.get('vehicle_subrole') or 'td_support'
            if subrole != 'td_scout_like':
                l3 = u'Не открывай направление первым — дождись света.'
            else:
                l3 = u'Мягко разведай, если безопасно.'
        elif cls == 'lt':
            l3 = u'Дай свет команде или смени фланг.'

    if key in ('battle_blind_dmg', 'blind_damage', 'no_support'):
        if snap['recent_damage_taken'] and not lit:
            l1 = u'Попали без засвета.'
            l2 = (u'Сектор нащупали — уйди за укрытие.' if cls == 'ht'
                  else u'Сектор нащупали — смени куст.')
            l3 = u'Не стой на той же точке.'
        elif lit:
            l2 = u'Ты в свете — враг бьёт без ответа.'

    if key == 'battle_lit' and lit:
        l1 = u'Тебя светят.'
        l2 = u'Уход за укрытие — не стой на месте.'
        l3 = u'Один выстрел максимум, потом откат.'

    if key in ('battle_alone', 'alone_on_flank', 'low_hp_alone'):
        sa = snap.get('support_available')
        if cls in ('td',) and sa is not False:
            l1 = u'Держи прострел с союзниками.'
            l2 = u'Не открывай направление первым.'
            l3 = u'Работай с укрытия по линии союзников.'
        elif allies > 0 and not snap['solo']:
            l1 = u'Мало поддержки рядом.'
            l2 = u'Подтянись к союзникам.'
        elif allies == 0 and sa is False:
            l2 = u'Рядом никого в радиусе поддержки.'

    if key in ('battle_low_hp', 'low_hp', 'low_hp_alone'):
        cap_pts = int(snap.get('ally_capture_points', 0) or 0)
        if snap.get('ally_base_capturing') or cap_pts >= 50:
            pts = cap_pts if cap_pts > 0 else 90
            l1 = u'Союзники захватывают базу.'
            l2 = u'Не разменивайся — доживи таймер в круге.'
            l3 = u'На таком HP твоя польза — просто быть в зоне (%d).' % pts
            return l1, l2, l3
        if hp < 20:
            l2 = u'Критично мало HP.'
        if cls == 'spg' and not lit:
            l3 = u'Смени клетку в тени.'
        elif cls == 'td' and not lit:
            l3 = u'Залп и смена куста.'
        elif cls == 'lt':
            l3 = u'Сбрось контакт — живи для света.'
        elif cls == 'ht':
            l3 = u'Hull down, не подставляй корпус.'

    if key in ('battle_team_spot',) and team > 0:
        if cls == 'td':
            alt = td_subrole_battle_text(key, snap)
            if alt:
                return alt, u'', u''
        l1 = u'Союзники дали свет.'
        l2 = u'На миникарте %d целей — работай по их свету.' % team
        l3 = u'Поддержи огнём, не выезжай первым.'

    if key in ('battle_tactic_heavy_alone', 'heavy_alone') and cls != 'ht':
        l1 = u'Мало поддержки рядом.'
        l2 = u'Не продавливай линию в одиночку.'

    return l1, l2, l3


def finalize_battle_text(text, problem_id, rule_id, snap, confidence=0,
                         card_id=None, action=None):
    """Intent/evidence pipeline перед CoachBox."""
    if action:
        snap['_action'] = action
    orig_intent = snap.get('_intent') or resolve_intent(problem_id, rule_id, snap)
    intent = orig_intent
    downgrade_reason = snap.get('_downgrade_reason')

    td_alt = td_subrole_battle_text(
        card_id or rule_id or problem_id, snap, action)
    role_alt = role_battle_text(
        card_id or rule_id or problem_id, snap, action)
    if role_alt:
        text = role_alt
        snap['_text_mode'] = 'role'
    elif td_alt and snap.get('cls') in ('td',):
        text = td_alt
        snap['_text_mode'] = 'td_subrole'
    else:
        snap['_text_mode'] = 'normal'

    if snap.get('_downgrade_intent'):
        log_downgrade(rule_id, orig_intent, snap['_downgrade_intent'],
                      downgrade_reason or 'evidence')
        intent = snap['_downgrade_intent']
        text = text_from_intent(intent, snap, card_id)
        snap['_text_mode'] = 'downgraded'
    elif snap.get('_text_mode') not in ('td_subrole', 'role'):
        snap['_text_mode'] = 'normal'

    clean = sanitize_text(text, snap, intent)
    if clean is None:
        if intent != INTENT_POSITIONAL_RISK:
            log_consistency(rule_id, problem_id, snap, False, 'text_absurd')
            intent = INTENT_POSITIONAL_RISK
            log_downgrade(rule_id, orig_intent, intent, 'text_absurd')
            clean = text_from_intent(intent, snap, card_id)
            snap['_text_mode'] = 'downgraded'
        clean2 = sanitize_text(clean, snap, intent)
        if clean2 is None:
            log_consistency(rule_id, problem_id, snap, False, 'fallback')
            clean = _FALLBACK
        else:
            clean = clean2

    log_decision(rule_id, problem_id, snap, intent, confidence,
                 action or snap.get('_action'), False)
    log_consistency(rule_id, problem_id, snap, True, 'shown')
    log_card(rule_id, card_id, snap.get('_text_mode', 'normal'),
             action, intent)
    snap['_intent'] = intent
    return clean


def sanity_run_td_subrole_tests():
    from gui.mods.smart_guide.vehicle_subrole import sanity_run_subrole_tests
    from gui.mods.smart_guide.smart_coach.action_permissions import (
        sanity_run_permission_tests)

    tests = []
    for missed, label in sanity_run_subrole_tests():
        tests.append((not missed, 'subrole:%s' % label))
    for missed, label in sanity_run_permission_tests():
        tests.append((not missed, 'perm:%s' % label))

    snap = _snap_from_live({
        'class': 'td', 'vehicle_subrole': 'td_sniper', 'team_spot': 0,
        'lit': False,
    }, 'td')
    bad = u'Дай свет команде на фланге.'
    ok, reason = check_absurd(bad, snap, INTENT_ROLE_HINT)
    tests.append((ok, 'absurd_td_give_light_text'))

    push_bad = u'Продави первым направление.'
    ok2, _ = check_absurd(push_bad, snap, INTENT_ROLE_HINT)
    tests.append((ok2, 'absurd_td_push_first_text'))

    snap_role = _snap_from_live({'class': 'td', 'role': 'td_assault'}, 'td')
    tests.append((snap_role.get('vehicle_subrole') != 'td_assault', 'role_string_subrole'))

    cap_snap = {
        'lit': False, 'cls': 'td', 'hp': 28, 'stale_sec': 0,
        'dmg_done': 100, 'allies_near': 2, 'enemies_near': 2,
        'team_spot': 0, 'solo': False, 'recent_damage_taken': False,
        'ally_base_capturing': True, 'ally_capture_points': 90,
        '_intent': 'survival',
    }
    cl1, _, _ = tune_card('battle_low_hp', u'HP', u'bad', u'bad', cap_snap)
    tests.append((u'захват' not in cl1.lower(), 'capture_low_hp_tuned'))

    return tests


# --- sanity API ---
def _class_gate_tests():
    """Позиционный совет не режется «конфликтом класса», если класс известен и совпадает."""
    tests = []
    live = {'class': 'mt', 'vehicle_subrole': 'medium_flex', 'role': 'medium_flex',
            'battle_elapsed': 200, 'stale_seconds': 20}
    snap = snapshot_from_live(live)
    for intent in (INTENT_TACTICAL_PLAN, INTENT_POSITIONAL_RISK, INTENT_DAMAGE_GOAL,
                   INTENT_FLANK_WARNING):
        tests.append((intent_allowed(intent, snap)[1] == 'vehicle_class_conflict',
                      'class_gate_mt_%s' % intent))
    snap = snapshot_from_live(dict(live, vehicle_subrole='heavy_push', role='heavy_push'))
    tests.append((intent_allowed(INTENT_TACTICAL_PLAN, snap)[1] != 'vehicle_class_conflict',
                  'class_gate_real_mismatch_blocked'))
    snap = snapshot_from_live({'class': 'unknown'})
    tests.append((intent_allowed(INTENT_TACTICAL_PLAN, snap)[1] != 'vehicle_class_conflict',
                  'class_gate_unknown_blocked'))
    snap = snapshot_from_live(dict(live, vehicle_class_blocked=True))
    tests.append((intent_allowed(INTENT_TACTICAL_PLAN, snap)[1] != 'vehicle_class_conflict',
                  'class_gate_forced_block'))
    return tests


def sanity_run_absurd_tests():
    """Возвращает список (missed, label). missed=True — абсурд не пойман."""
    tests = _class_gate_tests()

    snap_td_dark = _snap_from_live({
        'lit': False, 'ever_lit': False, 'damage_received': 0,
        'damage_pulse': False, 'class': 'td', 'allies_near': 1,
        'spotted_enemies': 0, 'stale_seconds': 24,
    }, 'td')

    bad_unlit = u'Тебя палят — срочно смени куст.'
    ok, _ = check_absurd(bad_unlit, snap_td_dark, INTENT_CONFIRMED_DANGER)
    tests.append((ok, 'unlit:тебя палят'))

    snap_spg = _snap_from_live({'lit': False, 'class': 'spg'}, 'spg')
    bad_spg = u'Танкуй угол корпусом и прими размен.'
    ok, _ = check_absurd(bad_spg, snap_spg, INTENT_ROLE_HINT)
    tests.append((ok, 'spg:танкуй'))

    bad_spg_art = u'Иди на арту — займи клетку за кустом.'
    ok, _ = check_absurd(bad_spg_art, snap_spg, INTENT_ROLE_HINT)
    tests.append((ok, 'spg:idi_na_artu'))

    spg_txt = role_battle_text('battle_stale', snap_spg)
    tests.append((not (u'залпа' in spg_txt.lower()), 'spg_role_stale_text'))

    snap_lt = _snap_from_live({'lit': False, 'class': 'lt'}, 'lt')
    bad_lt = u'САУ: встань за укрытие — смени клетку после залпа.'
    ok, _ = check_absurd(bad_lt, snap_lt, INTENT_ROLE_HINT)
    tests.append((ok, 'lt:absurd_spg_phrase'))
    lt_txt = role_battle_text('battle_stale', snap_lt)
    tests.append(((u'сау' in lt_txt.lower() or u'залпа' in lt_txt.lower()),
                  'lt_role_stale_clean'))

    bad_td = u'Куст палят, тебя просчитали.'
    ok, _ = check_absurd(bad_td, snap_td_dark, INTENT_POSITIONAL_RISK)
    tests.append((ok, 'td_unlit:просчитали'))

    snap_allies = _snap_from_live({
        'lit': False, 'allies_near': 2, 'alone': False,
    }, 'mt')
    bad_solo = u'Ты один на фланге — откат.'
    ok, _ = check_absurd(bad_solo, snap_allies, INTENT_FLANK_WARNING)
    tests.append((ok, 'allies:solo_flank'))

    snap_nospot = _snap_from_live({'team_spot': 0, 'spotted_enemies': 0}, 'mt')
    bad_spot = u'Бей по свету команды прямо сейчас.'
    ok, _ = check_absurd(bad_spot, snap_nospot, INTENT_SUPPORT_FIRE)
    tests.append((ok, 'nospot:бей_по_свету'))

    ok_intent, reason, down = intent_allowed(INTENT_CONFIRMED_DANGER, snap_td_dark)
    tests.append((ok_intent or down != INTENT_POSITIONAL_RISK,
                  'intent:downgrade_confirmed_danger'))

    soft = text_from_intent(INTENT_POSITIONAL_RISK, snap_td_dark)
    ok, _ = check_absurd(soft, snap_td_dark, INTENT_POSITIONAL_RISK)
    tests.append((not ok, 'positional_risk:soft_ok'))

    return tests
