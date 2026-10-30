# -*- coding: utf-8 -*-
"""Smart Coach — Advice Arbiter: выбор лучшего совета из допустимых кандидатов."""
from __future__ import print_function

from gui.mods.smart_guide import common

# arbiter tiers (меньше = важнее)
_TIER_SURVIVAL = 1
_TIER_CONFIRMED = 2
_TIER_TACTICAL = 3
_TIER_OPPORTUNITY = 4
_TIER_POSITIONAL = 5
_TIER_ROLE = 6
_TIER_DAMAGE = 7

_INTENT_TIER = {
    'survival': _TIER_SURVIVAL,
    'survival_low_hp': _TIER_SURVIVAL,
    'break_away': _TIER_SURVIVAL,
    'confirmed_danger': _TIER_CONFIRMED,
    'tactical_plan': _TIER_TACTICAL,
    'tactical_emergency': _TIER_TACTICAL,
    'flank_warning': _TIER_TACTICAL,
    'fallback_now': _TIER_TACTICAL,
    'rotate_flank': _TIER_TACTICAL,
    'reset_cap': _TIER_TACTICAL,
    'defend_base': _TIER_TACTICAL,
    'no_shot_reposition': _TIER_POSITIONAL,
    'unseen_reposition': _TIER_TACTICAL,
    'endgame_survive': _TIER_SURVIVAL,
    'stop_push': _TIER_TACTICAL,
    'hold_corner': _TIER_TACTICAL,
    'hold_fireline': _TIER_ROLE,
    'opportunity': _TIER_OPPORTUNITY,
    'support_fire': _TIER_OPPORTUNITY,
    'positional_risk': _TIER_POSITIONAL,
    'spg_counterbattery_risk': _TIER_POSITIONAL,
    'relocate': _TIER_POSITIONAL,
    'role_hint': _TIER_ROLE,
    'damage_goal': _TIER_DAMAGE,
}

_VALID_ACTIONS = frozenset((
    'reposition', 'retreat', 'hold_angle', 'hold_sector', 'support_ally', 'take_shot',
    'stop_peeking', 'relocate_spg', 'preserve_hp', 'change_flank',
    'use_cover', 'wait_reload', 'play_second_line',
))

_ACTION_NORM = {
    'reposition': 'reposition',
    'reposition_for_shot': 'reposition',
    'rotate_flank': 'change_flank',
    'cover_retreat': 'retreat',
    'unspot_retreat': 'retreat',
    'fall_back': 'retreat',
    'regroup': 'change_flank',
    'hold_angle': 'hold_angle',
    'take_angle': 'hold_angle',
    'fire_on_spot': 'take_shot',
    'preserve_gun': 'preserve_hp',
    'play_role': 'play_second_line',
    'listen': 'play_second_line',
    'adjust': None,
    'confirm_ui': None,
}

_VAGUE_PHRASES = (
    u'играй лучше', u'будь аккуратнее', u'думай о позиции',
    u'смотри внимательнее', u'играй умнее',
)

_PROBLEM_SEVERITY = {
    'low_hp': 5, 'low_hp_alone': 5, 'battle_low_hp': 5,
    'blind_damage': 4, 'battle_blind_dmg': 4, 'no_support': 4,
    'battle_lit': 4, 'high_risk': 4, 'spotted_exposed': 4,
    'alone_on_flank': 3, 'battle_alone': 3, 'alone_push': 3,
    'heavy_alone': 3, 'battle_tactic_heavy_alone': 3,
    'battle_team_spot': 2, 'early_aggression': 2,
    'stale_position': 2, 'battle_stale': 2, 'idle_too_long': 2,
    'battle_no_dmg': 1,
}

_PROBLEM_CD = 55.0
_INTENT_CD = 35.0
_TEXT_CD = 90.0
_TEXT_CD_TACTICAL = 38.0
_MARKER_CD = 16.0
# Один смысл из разных источников: «уходи к своим» (break_away / fallback_now) и
# «ты один на фланге» (правило alone_flank, tactical_emergency) — второй следом не нужен.
_MEANING_CD = 40.0
_MIN_SCORE_NORMAL = 180
_MIN_SCORE_ROLE = 240
_MIN_SCORE_SURVIVAL = 120

_hist = {
    'last_any': 0.0,
    'problem': {},
    'intent': {},
    'text': {},
    'text_times': {},
    'low_hp_sig': None,
    'problem_count': {},
    'problem_square': {},
    'marker_times': {},
    'meaning': {},
}


def _audit():
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        return sc_cfg.battle_advice_audit()
    except Exception:
        return False


def _min_gap():
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        return float(sc_cfg.battle_coachbox_min_gap())
    except Exception:
        return 2.0


def reset_battle():
    _hist['last_any'] = 0.0
    _hist['problem'] = {}
    _hist['intent'] = {}
    _hist['text'] = {}
    _hist['text_times'] = {}
    _hist['low_hp_sig'] = None
    _hist['problem_count'] = {}
    _hist['problem_square'] = {}
    _hist['marker_times'] = {}
    _hist['meaning'] = {}
    try:
        from gui.mods.smart_guide.smart_coach import coach_cards
        coach_cards.reset_battle()
    except Exception:
        pass


def _square_from_cand(cand):
    ev = cand.get('evidence') or {}
    sq = ev.get('target_square') or ev.get('tactical_square') or ''
    if sq:
        return unicode(sq).upper()
    import re
    m = re.search(r'[A-K]\d{1,2}', cand.get('text') or '', re.I)
    return m.group(0).upper() if m else ''


def _text_key(cand):
    pid = cand.get('problem_id') or cand.get('rule_id') or ''
    sq = _square_from_cand(cand)
    if pid and sq:
        return pid + u':' + sq
    return cand.get('text') or pid or u''


def arbiter_tier(intent):
    return _INTENT_TIER.get(intent or 'role_hint', _TIER_ROLE)


def normalize_action(action):
    if not action:
        return None
    a = action.strip().lower()
    if a in _VALID_ACTIONS:
        return a
    return _ACTION_NORM.get(a)


def _severity(problem_id, rule_id, res):
    pid = problem_id or rule_id or ''
    if pid in _PROBLEM_SEVERITY:
        return _PROBLEM_SEVERITY[pid]
    try:
        p = int(getattr(res, 'priority', 50) or 50)
        return max(1, min(5, p // 20))
    except Exception:
        return 2


def _urgency(evidence):
    u = 0
    hp = int(evidence.get('hp', 100) or 100)
    if hp <= 25:
        u += 40
    elif hp <= 38:
        u += 25
    if evidence.get('lit'):
        u += 30
    if evidence.get('recent_damage_taken'):
        u += 35
    if evidence.get('solo') or evidence.get('allies_near', 1) == 0:
        u += 20
    if evidence.get('enemies_near', 0) >= 2:
        u += 15
    return min(50, u)


def _evidence_bonus(evidence):
    b = 0
    if evidence.get('lit'):
        b += 20
    if evidence.get('recent_damage_taken'):
        b += 25
    if int(evidence.get('hp', 100) or 100) <= 38:
        b += 30
    if int(evidence.get('enemies_near', 0) or 0) >= 1:
        b += 15
    if evidence.get('no_fireline'):
        b += 10
    if (evidence.get('cls') == 'spg'
            and int(evidence.get('shots_same_pos', 0) or 0) >= 2):
        b += 10
    return b


def _repeat_penalty(cand, now):
    p = 0
    pid = cand.get('problem_id') or cand.get('rule_id')
    intent = cand.get('intent')
    text = cand.get('text') or ''
    if pid and (now - _hist['problem'].get(pid, 0)) < _PROBLEM_CD:
        p += 80
    n = int(_hist['problem_count'].get(pid, 0) or 0)
    if n >= 2:
        p += 40 * n
    if intent and (now - _hist['intent'].get(intent, 0)) < _INTENT_CD:
        p += 35
    if text and _hist['text'].get('last') == text:
        p += 120
    if text and (now - _hist['text_times'].get(text, 0)) < _TEXT_CD:
        p += 100
    return p


def compute_score(cand, now):
    ev = cand.get('evidence') or {}
    sev = int(cand.get('severity', 2) or 2)
    conf = int(cand.get('confidence', 0) or 0)
    urg = _urgency(ev)
    base = sev * 100 + conf * 10 + urg + _evidence_bonus(ev)
    if cand.get('intent') == 'tactical_plan':
        base += 200
        if ev.get('tactical_phase') == 'opening':
            base += 100
    return base - _repeat_penalty(cand, now)


def min_score_for(intent):
    if intent == 'survival':
        return _MIN_SCORE_SURVIVAL
    if intent == 'tactical_plan':
        return 90
    if intent in ('role_hint', 'damage_goal'):
        return _MIN_SCORE_ROLE
    return _MIN_SCORE_NORMAL


def check_text_quality(cand):
    """(ok, reason, norm_action)"""
    text = (cand.get('text') or '').strip()
    intent = cand.get('intent') or 'role_hint'
    action = normalize_action(cand.get('action'))
    rule_id = cand.get('rule_id') or cand.get('problem_id') or '?'

    if not text or len(text) < 8:
        log_quality(False, 'empty_text', cand)
        return False, 'empty_text', action
    if intent == 'tactical_plan':
        import re
        ev = cand.get('evidence') or {}
        if not ev.get('generic') and not re.search(r'[A-K]\d', text, re.I):
            log_quality(False, 'tactical_no_square', cand)
            return False, 'tactical_no_square', action
        if not action:
            action = 'hold_angle'
        if action in _VALID_ACTIONS:
            log_quality(True, 'ok', cand)
            return True, 'ok', action
    low = text.lower()
    for v in _VAGUE_PHRASES:
        if v in low:
            log_quality(False, 'vague_phrase', cand)
            return False, 'vague_phrase', action
    if not action or action not in _VALID_ACTIONS:
        log_quality(False, 'no_concrete_action', cand)
        return False, 'no_concrete_action', action
    log_quality(True, 'ok', cand)
    return True, 'ok', action


def _block_stale(cand):
    ev = cand.get('evidence') or {}
    pid = cand.get('problem_id') or ''
    if pid not in ('stale_position', 'battle_stale', 'idle_too_long'):
        return False, None
    if ev.get('has_fireline') and ev.get('fired_recently'):
        if int(ev.get('dmg_done', 0) or 0) > 0:
            return True, 'active_with_fireline'
    return False, None


def _block_spg_relocate(cand):
    ev = cand.get('evidence') or {}
    action = normalize_action(cand.get('action'))
    intent = cand.get('intent')
    if ev.get('cls') != 'spg':
        return False, None
    if action == 'relocate_spg' or intent == 'spg_counterbattery_risk':
        if not ev.get('fired_recently'):
            return True, 'spg_no_shot'
        if int(ev.get('shots_same_pos', 0) or 0) < 2:
            return True, 'spg_no_repeat_pos'
    return False, None


def _meaning(cand):
    if cand.get('intent') in ('break_away', 'fallback_now') or cand.get('problem_id') == 'alone_flank':
        return 'fall_back'
    return None


def _cooldown_left(cand, now, tier):
    pid = cand.get('problem_id') or cand.get('rule_id')
    intent = cand.get('intent')
    ev = cand.get('evidence') or {}
    text = cand.get('text') or ''

    gap = _min_gap()
    if _hist['last_any'] > 0 and (now - _hist['last_any']) < gap:
        if tier > _TIER_SURVIVAL:
            return gap - (now - _hist['last_any']), 'min_gap'

    fam = _meaning(cand)
    if fam and _hist['meaning'].get(fam, 0) > 0:
        left = _MEANING_CD - (now - _hist['meaning'][fam])
        if left > 0:
            return left, 'same_meaning'

    # тот же совет; новый квадрат — можно повторить раньше
    key = _text_key(cand)
    if key:
        cd = _TEXT_CD
        if tier <= _TIER_TACTICAL:
            cd = _TEXT_CD_TACTICAL
        sq = _square_from_cand(cand)
        if sq and sq != _hist.get('problem_square', {}).get(pid or ''):
            cd = min(cd, _MARKER_CD)
        left = cd - (now - _hist['text_times'].get(key, 0))
        if left > 0:
            return left, 'text_cooldown'

    # survival: только смена «полосы» HP / факта урона / одиночества, не каждый % HP
    if pid and tier == _TIER_SURVIVAL and pid in (
            'low_hp', 'battle_low_hp', 'low_hp_alone'):
        left = _PROBLEM_CD - (now - _hist['problem'].get(pid, 0))
        if left > 0:
            hp = int(ev.get('hp', 100) or 100)
            sig = (hp // 20, bool(ev.get('recent_damage_taken')),
                   int(ev.get('allies_near', 0) or 0) == 0)
            if sig == _hist.get('low_hp_sig'):
                return left, 'problem_cooldown'
            # та же проблема уже 2+ раза — не долбим, пока не сменится ситуация сильнее
            if int(_hist['problem_count'].get(pid, 0) or 0) >= 2 and hp > 15:
                return left, 'problem_repeat'

    bypass = tier <= _TIER_CONFIRMED
    if pid and not bypass:
        left = _PROBLEM_CD - (now - _hist['problem'].get(pid, 0))
        if left > 0:
            return left, 'problem_cooldown'

    if intent and tier > _TIER_CONFIRMED:
        left = _INTENT_CD - (now - _hist['intent'].get(intent, 0))
        if left > 0:
            return left, 'intent_cooldown'
    return 0, None


def log_arbiter(msg):
    try:
        from gui.mods.smart_guide.smart_coach import advice_trace
        tag = advice_trace.trace_tag()
    except Exception:
        tag = ''
    common.log_info('[SmartCoach][arbiter] ' + tag + msg)


def log_quality(ok, reason, cand):
    if not _audit():
        return
    try:
        from gui.mods.smart_guide.smart_coach import advice_trace
        tag = advice_trace.trace_tag()
    except Exception:
        tag = ''
    common.log_info(
        '[SmartCoach][quality] %sok=%s reason=%s id=%s' % (
            tag, 'true' if ok else 'false', reason,
            cand.get('rule_id') or cand.get('problem_id') or '?'))


def build_candidate(rd, res, ctx):
    from gui.mods.smart_guide.smart_coach import advice_consistency, coach_cards
    snap = advice_consistency.snapshot(ctx)
    rule_id = res.rule_id or (rd.rule_id if rd else None)
    problem_id = res.problem or rule_id
    intent = snap.get('_intent') or advice_consistency.resolve_intent(
        problem_id, rule_id, snap)
    action = snap.get('_action')
    card_id = None
    try:
        card = coach_cards.build(rule_id, problem_id, ctx)
        action = action or card.get('action_meta') or card.get('action')
        card_id = card.get('card_id')
        if not snap.get('_intent'):
            intent = card.get('intent') or intent
    except Exception:
        pass
    if intent == 'flank_warning':
        intent = 'tactical_emergency'
    tier = arbiter_tier(intent)
    norm = normalize_action(action)
    return {
        'problem_id': problem_id,
        'rule_id': rule_id,
        'intent': intent,
        'tier': tier,
        'confidence': res.confidence,
        'severity': _severity(problem_id, rule_id, res),
        'evidence': dict(snap),
        'card': card_id,
        'action': norm or action,
        'cooldown_key': rule_id or problem_id,
        'class': snap.get('cls') or (ctx.tank_class if ctx else 'mt'),
        'timestamp': ctx.time if ctx else 0,
        'text': res.message,
        'score': 0,
        '_res': res,
        '_rd': rd,
    }


def make_context(ctx):
    return {
        'now': ctx.time if ctx else 0,
        'live': ctx.live if ctx else {},
    }


def choose_best_advice(candidates, context):
    """Возвращает (candidate_dict или None, reason)."""
    if not candidates:
        return None, 'no_candidates'
    now = float((context or {}).get('now', 0) or 0)
    viable = []
    skipped = []

    for cand in candidates:
        cid = cand.get('rule_id') or cand.get('problem_id') or '?'
        blocked, breason = _block_stale(cand)
        if blocked:
            skipped.append((cand, 'stale_blocked:%s' % breason))
            log_arbiter('skipped id=%s reason=%s' % (cid, breason))
            continue
        blocked, breason = _block_spg_relocate(cand)
        if blocked:
            skipped.append((cand, breason))
            log_arbiter('skipped id=%s reason=%s' % (cid, breason))
            continue
        qok, qreason, norm_action = check_text_quality(cand)
        if not qok:
            skipped.append((cand, 'quality:%s' % qreason))
            if _audit():
                log_arbiter('skipped id=%s reason=quality_%s' % (cid, qreason))
            continue
        cand['action'] = norm_action or cand.get('action')
        cand['score'] = compute_score(cand, now)
        viable.append(cand)

    if not viable:
        return None, 'all_filtered'

    viable.sort(key=lambda c: (c.get('tier', 9), -c.get('score', 0)))
    best = None
    best_reason = 'top_score'

    for cand in viable:
        cid = cand.get('rule_id') or cand.get('problem_id') or '?'
        tier = cand.get('tier', 9)
        left, cd_reason = _cooldown_left(cand, now, tier)
        if left > 0:
            skipped.append((cand, 'cooldown'))
            log_arbiter('skipped id=%s reason=cooldown left=%.1f kind=%s' % (
                cid, left, cd_reason or '?'))
            continue
        ms = min_score_for(cand.get('intent'))
        if cand.get('score', 0) < ms:
            skipped.append((cand, 'low_score'))
            log_arbiter('skipped id=%s reason=low_score score=%d min=%d' % (
                cid, cand.get('score', 0), ms))
            continue
        if best is not None:
            log_arbiter(
                'skipped id=%s reason=lower_priority selected=%s score=%d' % (
                    cid, best.get('rule_id') or best.get('problem_id'),
                    best.get('score', 0)))
        best = cand
        best_reason = 'survival_over_positional' if tier == _TIER_SURVIVAL else 'selected'
        break

    for cand in viable:
        if best and cand is not best:
            oid = cand.get('rule_id') or cand.get('problem_id') or '?'
            if cand.get('tier', 9) > best.get('tier', 9):
                log_arbiter(
                    'skipped id=%s reason=lower_priority selected=%s score=%d' % (
                        oid, best.get('rule_id') or best.get('problem_id'),
                        best.get('score', 0)))

    if best is None:
        return None, 'cooldown_or_low_score'

    sel_id = best.get('rule_id') or best.get('problem_id') or '?'
    if _audit():
        log_arbiter('candidates=%d selected=%s score=%d reason=%s' % (
            len(candidates), sel_id, best.get('score', 0), best_reason))
    else:
        log_arbiter('selected id=%s intent=%s score=%d reason=%s' % (
            sel_id, best.get('intent'), best.get('score', 0), best_reason))

    return best, best_reason


def record_shown(cand, now=None):
    if not cand:
        return
    try:
        import BigWorld
        t = now if now is not None else BigWorld.time()
    except Exception:
        t = cand.get('timestamp', 0) or 0
    pid = cand.get('problem_id') or cand.get('rule_id')
    intent = cand.get('intent')
    text = cand.get('text') or ''
    ev = cand.get('evidence') or {}
    _hist['last_any'] = t
    if pid:
        _hist['problem'][pid] = t
        _hist['problem_count'][pid] = int(_hist['problem_count'].get(pid, 0) or 0) + 1
    if intent:
        _hist['intent'][intent] = t
    fam = _meaning(cand)
    if fam:
        _hist['meaning'][fam] = t
    key = _text_key(cand)
    if key:
        _hist['text']['last'] = cand.get('text') or key
        _hist['text_times'][key] = t
    sq = _square_from_cand(cand)
    if pid and sq:
        _hist['problem_square'][pid] = sq
        _hist['marker_times'][pid] = t
    if pid in ('low_hp', 'battle_low_hp', 'low_hp_alone'):
        hp = int(ev.get('hp', 100) or 100)
        _hist['low_hp_sig'] = (
            hp // 20, bool(ev.get('recent_damage_taken')),
            int(ev.get('allies_near', 0) or 0) == 0)


# --- sanity API ---
def _cand(pid, intent, conf, sev, ev, text, action, rule_id=None):
    tier = arbiter_tier(intent)
    return {
        'problem_id': pid, 'rule_id': rule_id or pid, 'intent': intent,
        'tier': tier, 'confidence': conf, 'severity': sev, 'evidence': ev,
        'text': text, 'action': action, 'cooldown_key': pid,
        'class': ev.get('cls', 'mt'), 'timestamp': 100.0, 'score': 0,
    }


def sanity_run_arbiter_tests():
    """(missed, label) — missed=True если тест провален."""
    tests = []
    reset_battle()

    ev_low = {'hp': 22, 'lit': False, 'recent_damage_taken': False,
              'cls': 'td', 'allies_near': 1, 'enemies_near': 2,
              'no_fireline': True, 'dmg_done': 0}
    ev_stale = {'hp': 80, 'lit': False, 'stale_sec': 30, 'cls': 'td',
                'no_fireline': True, 'fired_recently': False, 'dmg_done': 0}
    c_low = _cand('battle_low_hp', 'survival', 85, 5, ev_low,
                  u'HP почти нет.\nСохрани орудие.\nИграй вторым номером.',
                  'preserve_hp')
    c_stale = _cand('battle_stale', 'positional_risk', 70, 2, ev_stale,
                    u'Позиция стала предсказуемой.\nСмени сектор.\nСмени куст.',
                    'reposition')
    sel, _ = choose_best_advice([c_stale, c_low], {'now': 100.0})
    tests.append((not sel or sel.get('problem_id') != 'battle_low_hp',
                  'survival_beats_stale'))

    reset_battle()
    ev_lit = {'hp': 70, 'lit': True, 'recent_damage_taken': True,
              'cls': 'mt', 'allies_near': 2}
    c_lit = _cand('battle_lit', 'confirmed_danger', 80, 4, ev_lit,
                  u'Тебя светят.\nУход за укрытие.\nОдин выстрел и откат.',
                  'retreat')
    c_role = _cand('ht_tac_go', 'role_hint', 75, 1, ev_lit,
                   u'Ты на тяжёлом.\nЗанимай угол.\nТанкуй корпусом.',
                   'hold_angle')
    sel, _ = choose_best_advice([c_role, c_lit], {'now': 100.0})
    tests.append((not sel or sel.get('intent') != 'confirmed_danger',
                  'confirmed_beats_role_hint'))

    reset_battle()
    ev_spg = {'cls': 'spg', 'fired_recently': False, 'shots_same_pos': 0,
              'stale_sec': 40, 'no_fireline': True, 'enemy_spg_alive': True}
    c_spg_reloc = _cand('battle_stale', 'spg_counterbattery_risk', 70, 2, ev_spg,
                        u'Точка предсказуема.\nСнизь риск.\nСмени клетку.',
                        'relocate_spg')
    sel, _ = choose_best_advice([c_spg_reloc], {'now': 100.0})
    tests.append((sel is not None, 'spg_relocate_blocked'))

    reset_battle()
    ev_active = {'hp': 90, 'has_fireline': True, 'fired_recently': True,
                 'dmg_done': 200, 'cls': 'mt', 'no_fireline': False}
    c_stale2 = _cand('battle_stale', 'positional_risk', 70, 2, ev_active,
                     u'Позиция предсказуема.\nСмени сектор.\nСмени куст.',
                     'reposition')
    sel, _ = choose_best_advice([c_stale2], {'now': 100.0})
    tests.append((sel is not None, 'stale_active_fireline_blocked'))

    reset_battle()
    c_role2 = _cand('ht_tac_go', 'role_hint', 60, 1,
                    {'hp': 90, 'cls': 'ht', 'allies_near': 2},
                    u'Ты на тяжёлом.\nЗанимай угол.\nТанкуй корпусом.',
                    'hold_angle')
    choose_best_advice([c_role2], {'now': 100.0})
    record_shown(c_role2, 100.0)
    sel, _ = choose_best_advice([c_role2], {'now': 110.0})
    tests.append((sel is not None, 'role_hint_cooldown'))

    reset_battle()
    c_weak = _cand('battle_no_dmg', 'damage_goal', 10, 1,
                   {'hp': 90, 'cls': 'mt', 'no_fireline': True},
                   u'Мало влияния.\nСмени сектор.\nСыграй от союзника.',
                   'reposition')
    sel, _ = choose_best_advice([c_weak], {'now': 100.0})
    tests.append((sel is not None, 'low_score_blocked'))

    reset_battle()
    c_a = _cand('battle_stale', 'positional_risk', 80, 2,
                {'hp': 80, 'cls': 'td', 'no_fireline': True},
                u'Позиция А.\nСмени сектор.\nСмени куст.', 'reposition')
    choose_best_advice([c_a], {'now': 100.0})
    record_shown(c_a, 100.0)
    c_b = dict(c_a)
    c_b['text'] = u'Позиция А.\nСмени сектор.\nСмени куст.'
    sel, _ = choose_best_advice([c_b], {'now': 130.0})
    if sel:
        tests.append((sel.get('score', 999) >= 180, 'same_text_penalty'))
    else:
        tests.append((False, 'same_text_penalty'))

    reset_battle()
    ev_open = {'hp': 90, 'lit': False, 'cls': 'td', 'tactical_phase': 'opening'}
    c_tac = _cand('tactical_opening', 'tactical_plan', 78, 4, ev_open,
                  u'ПТ-снайпер: займи E5.\nДержи прострел E5->F6.\nОткат D6.',
                  'hold_angle')
    c_rhint = _cand('ht_tac_go', 'role_hint', 58, 1, ev_open,
                    u'Ты на ПТ.\nДержи вторую линию.\nНе светись.',
                    'play_second_line')
    sel, _ = choose_best_advice([c_rhint, c_tac], {'now': 100.0})
    tests.append((not sel or sel.get('intent') != 'tactical_plan',
                  'tactical_beats_role_hint'))

    reset_battle()
    ev_danger = {'hp': 18, 'lit': True, 'recent_damage_taken': True, 'cls': 'td'}
    c_surv = _cand('battle_low_hp', 'survival', 88, 5, ev_danger,
                   u'HP критично.\nСохрани танк.\nИграй от куста.', 'preserve_hp')
    sel, _ = choose_best_advice([c_tac, c_surv], {'now': 100.0})
    tests.append((not sel or sel.get('intent') != 'survival',
                  'survival_beats_tactical'))

    # «уходи к своим» сказано — «ты один на фланге» через 3 с не дублируем (было в бою 30.10)
    reset_battle()
    ev_alone = {'hp': 100, 'lit': False, 'cls': 'mt', 'allies_near': 0, 'enemies_near': 1}
    c_away = _cand('tactical_dynamic', 'break_away', 80, 5, ev_alone,
                   u'Ты один на фланге — откатывайся к своим!\nЕзжай на D4.\nНе стой один.',
                   'reposition', rule_id='tactical_dynamic_break_away')
    c_alone = _cand('alone_flank', 'tactical_emergency', 85, 5, ev_alone,
                    u'Ты один на фланге.\nУходи к своим на D4.\nОдин против всех не стой.',
                    'reposition', rule_id='battle_alone')
    sel, _ = choose_best_advice([c_alone], {'now': 100.0})
    tests.append((sel is None, 'alone_flank_selectable'))
    reset_battle()
    record_shown(c_away, 100.0)
    sel, _ = choose_best_advice([c_alone], {'now': 103.0})
    tests.append((sel is not None, 'same_meaning_alone_after_break_away'))
    sel, _ = choose_best_advice([c_alone], {'now': 100.0 + _MEANING_CD + 1})
    tests.append((sel is None, 'same_meaning_expires'))
    reset_battle()
    record_shown(c_alone, 100.0)
    sel, _ = choose_best_advice([c_away], {'now': 105.0})
    tests.append((sel is not None, 'same_meaning_break_away_after_alone'))
    reset_battle()

    return tests
