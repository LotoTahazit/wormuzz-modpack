# -*- coding: utf-8 -*-
"""Smart Coach — dynamic tactical intents (Phase 4)."""
from __future__ import print_function

from gui.mods.smart_guide import common
from gui.mods.smart_guide.smart_coach.situation_snapshot import (
    ev_value, is_unknown, is_usable, support_available)

# intent → (priority, cooldown_sec, min_phase, requires_square)
_INTENT_META = {
    'survival_low_hp': (1, 45, 'opening', False),
    'reset_cap': (2, 50, 'mid', True),
    'defend_base': (2, 50, 'mid', True),
    'fallback_now': (3, 55, 'opening', True),
    'no_shot_reposition': (4, 50, 'mid', False),
    'endgame_survive': (5, 45, 'late', False),
    'rotate_flank': (6, 60, 'mid', True),
    'support_push': (7, 55, 'mid', False),
    'hold_fireline': (8, 70, 'mid', False),
    'stop_push': (3, 45, 'mid', False),
    'hold_corner': (7, 60, 'mid', False),
}

_CLASS_ALLOWED = {
    'td': frozenset((
        'hold_fireline', 'fallback_now', 'no_shot_reposition',
        'play_from_allied_spot', 'defend_base', 'reset_cap', 'endgame_survive',
        'survival_low_hp', 'stop_push')),
    'ht': frozenset((
        'hold_corner', 'stop_push', 'support_push', 'fallback_now',
        'reset_cap', 'defend_base', 'survival_low_hp', 'endgame_survive')),
    'mt': frozenset((
        'rotate_flank', 'support_push', 'fallback_now', 'reset_cap',
        'defend_base', 'survival_low_hp', 'endgame_survive', 'no_shot_reposition')),
    'lt': frozenset((
        'endgame_survive', 'survival_low_hp', 'fallback_now', 'reset_cap',
        'defend_base', 'no_shot_reposition')),
    'spg': frozenset((
        'no_shot_reposition', 'fallback_now', 'support_push',
        'survival_low_hp', 'endgame_survive', 'reset_cap', 'defend_base')),
}

_FORBIDDEN_BY_CLASS = {
    'td': (u'дай свет', u'посвети', u'разведай', u'активный свет', u'иди светить'),
    'ht': (u'дай свет', u'посвети', u'красн', u'кэмп на базе', u'пт-снайпер'),
    'mt': (u'кемпи с дистанции', u'дальний куст', u'дай свет'),
    'lt': (u'танкуй', u'держи угол корпусом', u'прими размен', u'hull down'),
    'spg': (u'танкуй', u'дай свet', u'разведай', u'контрбатар', u'тебя ищут'),
}

_LAST_INTENT = {}
_LAST_INTENT_T = 0.0


def _audit():
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        return sc_cfg.battle_advice_audit()
    except Exception:
        return False


def log_dynamic(intent, reason, snap, square=None, fallback=None, priority=None):
    if not _audit():
        return
    phase = snap.get('battle_phase') or '?'
    common.log_info(
        '[SmartCoach][dynamic] intent=%s reason=%s phase=%s square=%s fallback=%s priority=%s' % (
            intent or '-', reason or '-', phase,
            square or '-', fallback or '-', priority or '-'))


def _norm_cls(snap):
    try:
        from gui.mods.smart_guide.tactical_map_planner import resolve_vehicle_class
        return resolve_vehicle_class(snap)[0]
    except Exception:
        pass
    cls = (snap.get('vehicle_class') or snap.get('class') or '').lower()
    if cls in ('at-spg', 'at_spg'):
        return 'td'
    return cls or 'unknown'


def intent_allowed(intent, snap):
    try:
        from gui.mods.smart_guide.smart_coach.vehicle_identity import (
            class_advice_blocked)
        if class_advice_blocked(snap):
            return False, 'vehicle_class_conflict'
    except Exception:
        pass
    cls = _norm_cls(snap)
    if cls == 'unknown':
        return False, 'class_unknown'
    allowed = _CLASS_ALLOWED.get(cls, frozenset())
    if intent not in allowed:
        return False, 'class_%s' % cls
    sub = snap.get('vehicle_subrole') or ''
    if cls == 'td' and intent in ('active scout', 'give light'):
        return False, 'td_no_scout'
    if cls == 'spg' and intent == 'no_shot_reposition':
        fired = ev_value(snap, 'fired_recently')
        if is_usable(snap, 'fired_recently') and fired is not True:
            if snap.get('dynamic_intent') == 'spg_relocate':
                pass
            elif intent == 'no_shot_reposition' and snap.get('no_shot_reason') == 'static_after_shot':
                pass
    return True, ''


def _hp(snap):
    hp = ev_value(snap, 'hp_percent')
    if hp is None:
        hp = snap.get('hp_ratio')
    return int(hp or 100)


def _phase_rank(phase):
    return {'opening': 0, 'mid': 1, 'late': 2, 'endgame': 3}.get(phase, 1)


def _cap_pressure(snap):
    if snap.get('cap_pressure'):
        return True
    if ev_value(snap, 'enemy_base_capturing') is True:
        return True
    if ev_value(snap, 'base_capture_active') is True:
        pts = ev_value(snap, 'ally_capture_points')
        if pts is not None and int(pts or 0) > 0:
            return True
    return False


def _base_threat(snap):
    if snap.get('base_threat'):
        return True
    return ev_value(snap, 'enemy_base_capturing') is True


def _no_useful_shot(snap):
    if snap.get('useful_shot_available') is False:
        return True, snap.get('no_shot_reason') or 'no_angle'
    hfl = ev_value(snap, 'has_fireline')
    if is_usable(snap, 'has_fireline') and hfl is False:
        stale = int(ev_value(snap, 'stale_seconds') or snap.get('stale_seconds') or 0)
        if stale >= 18:
            return True, 'blocked_lane'
    fired = ev_value(snap, 'fired_recently')
    dmg = int(ev_value(snap, 'damage_done') or 0)
    t = int(snap.get('battle_time') or snap.get('battle_elapsed') or 0)
    if t > 50 and dmg < 80 and is_usable(snap, 'has_fireline') and hfl is False:
        return True, 'too_passive'
    if is_usable(snap, 'fired_recently') and fired is not True and t > 40 and dmg < 50:
        return True, 'no_target'
    return False, ''


def _flank_collapsing(snap):
    sa = snap.get('support_available')
    if sa is None:
        sa = support_available(snap)
    fs = snap.get('flank_status')
    cls = _norm_cls(snap)
    if fs == 'collapsing':
        return True
    if cls == 'ht' and sa is False:
        return False
    if sa is False:
        return True
    if snap.get('is_alone_flank') and sa is not False:
        if is_usable(snap, 'enemies_near') and ev_value(snap, 'enemies_near'):
            return True
    lit = ev_value(snap, 'lit')
    if lit is True and _hp(snap) < 35 and sa is False:
        return True
    return False


def _isolation_unknown(snap):
    sa = snap.get('support_available')
    if sa is None:
        an = ev_value(snap, 'allies_near')
        if is_unknown(snap, 'allies_near') and is_unknown(snap, 'allies_near_radius'):
            return True
    return False


def select_dynamic_intent(snapshot, active_plan=None):
    """Return (intent_id, reason) or (None, '') — evidence-based, no phrase logic."""
    snap = snapshot or {}
    phase = snap.get('battle_phase') or 'mid'
    cls = _norm_cls(snap)
    hp = _hp(snap)

    if _isolation_unknown(snap):
        pass  # never emit alone/isolation from unknown allies

    if hp <= 25 or (hp <= 38 and ev_value(snap, 'lit') is True):
        return 'survival_low_hp', 'low_hp'

    stale = int(ev_value(snap, 'stale_seconds') or snap.get('stale_seconds') or 0)
    dmg = int(ev_value(snap, 'damage_done') or ev_value(snap, 'damage_dealt') or 0)
    if cls == 'ht' and stale >= 18 and dmg < 80 and hp > 40:
        if ev_value(snap, 'lit') is not True:
            return 'hold_corner', 'stale_position'
    if cls == 'mt' and stale >= 18 and dmg < 80 and hp > 35:
        if ev_value(snap, 'lit') is not True:
            return 'rotate_flank', 'stale_no_impact'

    if _base_threat(snap) or _cap_pressure(snap):
        if cls in ('ht', 'mt', 'lt', 'td'):
            if _base_threat(snap):
                return 'defend_base', 'base_threat'
            return 'reset_cap', 'cap_pressure'

    if cls == 'ht' and support_available(snap) is False:
        if is_usable(snap, 'enemies_near') and ev_value(snap, 'enemies_near'):
            if hp < 55:
                return 'stop_push', 'no_support'

    if cls == 'spg':
        fired = ev_value(snap, 'fired_recently')
        shots = int(ev_value(snap, 'shots_from_same_position') or 0)
        if is_usable(snap, 'fired_recently') and fired is True and shots >= 2:
            snap['no_shot_reason'] = 'static_after_shot'
            return 'no_shot_reposition', 'static_after_shot'

    if _flank_collapsing(snap):
        return 'fallback_now', 'flank_collapsing'

    no_shot, ns_reason = _no_useful_shot(snap)
    if no_shot and cls in ('td', 'mt', 'spg', 'lt'):
        if cls == 'spg':
            fired = ev_value(snap, 'fired_recently')
            shots = int(ev_value(snap, 'shots_from_same_position') or 0)
            if is_usable(snap, 'fired_recently') and fired and shots >= 2:
                snap['dynamic_intent'] = 'spg_relocate'
                return 'no_shot_reposition', 'static_after_shot'
            if not is_usable(snap, 'fired_recently') or fired is not True:
                return None, ''
        return 'no_shot_reposition', ns_reason

    if phase in ('late', 'endgame'):
        allies = ev_value(snap, 'allies_alive_total')
        enemies = ev_value(snap, 'enemy_alive_total')
        if (allies is not None and int(allies or 0) <= 3) or phase == 'endgame':
            return 'endgame_survive', 'endgame'

    if cls == 'mt' and phase in ('mid', 'late'):
        ts = int(ev_value(snap, 'team_spot') or 0)
        en = int(ev_value(snap, 'enemies_near') or 0)
        if ts >= 2 and en <= 1 and int(ev_value(snap, 'damage_done') or 0) >= 120:
            return 'rotate_flank', 'flank_won'

    if cls == 'td' and phase not in ('opening',) and not _flank_collapsing(snap):
        if hp > 40 and not _base_threat(snap) and not _cap_pressure(snap):
            return 'hold_fireline', 'maintain_line'

    return None, ''


def build_dynamic_text(intent, snap, entry=None, generic=False):
    cls = _norm_cls(snap)
    sub = snap.get('vehicle_subrole') or cls
    sq = (entry or {}).get('square', '') if entry else ''
    fb = (entry or {}).get('fallback', '') if entry else ''
    reason = snap.get('_dynamic_reason') or ''

    if intent == 'survival_low_hp':
        return [
            u'Мало HP — сохрани орудие.',
            u'Размен сейчас невыгоден.',
            u'Играй от укрытия, добирай чужие цели.',
        ]
    if intent == 'fallback_now':
        if sq:
            return [
                u'Фланг проседает.',
                u'Не принимай размен в одиночку.',
                u'Откатись на %s и держи укрытие.' % sq,
            ]
        return [
            u'Фланг проседает.',
            u'Не принимай размен в одиночку.',
            u'Позиция стала опасной — держи укрытие.',
        ]
    if intent == 'no_shot_reposition':
        why = {
            'blocked_lane': u'Прострел закрыт.',
            'too_passive': u'Мало влияния по урону.',
            'no_target': u'Нет цели в секторе.',
            'no_angle': u'Угол не даёт выстрел.',
            'static_after_shot': u'После залпов точка предсказуема.',
        }.get(reason, u'Позиция не даёт выстрел.')
        lines = [why, u'Смени сектор или сыграй от союзника.']
        if sq:
            lines.append(u'Сместись на %s.' % sq)
        else:
            lines.append(u'Подстройся под миникарту.')
        return lines[:3]
    if intent == 'reset_cap':
        if sq:
            return [u'База под угрозой.', u'Сбрось захват.', u'Иди на %s.' % sq]
        return [u'База под угрозой.', u'Сбрось захват.', u'Вернись к базе.']
    if intent == 'defend_base':
        if sq:
            return [u'Защити базу.', u'Не отдавай квадрат.', u'Держи %s.' % sq]
        return [u'Защити базу.', u'Не отдавай квадрат.', u'Играй от укрытия.']
    if intent == 'rotate_flank':
        if sq:
            return [u'Фланг выигран.', u'Не стой без цели.', u'Сместись на %s для перекрёстного огня.' % sq]
        return [u'Фланг выигран.', u'Не стой без цели.', u'Сместись для перекрёстного огня.']
    if intent == 'endgame_survive':
        return [
            u'Конец боя — не разменивай HP.',
            u'Сохрани машину и орудие.',
            u'Свет/сброс важнее лишнего урона.',
        ]
    if intent == 'stop_push':
        return [
            u'Не продавливай один.',
            u'Союзники не готовы к размену.',
            u'Держи угол и жди поддержки.',
        ]
    if intent == 'hold_corner':
        return [
            u'Стоишь без пользы для линии.',
            u'Держи угол hull down с группой.',
            u'Не открывай направление первым.',
        ]
    if intent == 'hold_fireline':
        if sq:
            return [u'Держи прострел.', u'Сектор %s.' % sq, u'Не открывайся первым.']
        return [u'Держи вторую линию.', u'Прострел по флангу.', u'Не открывайся первым.']
    return [u'Оцени миникарту.', u'Подстрой позицию.', u'']


def build_dynamic_plan(snapshot, intent, active_plan=None, map_entry=None):
    """Build tactical plan dict for dynamic intent."""
    snap = snapshot or {}
    ok, _why = intent_allowed(intent, snap)
    if not ok:
        return None
    entry = map_entry or {}
    generic = not bool(entry.get('square'))
    text = build_dynamic_text(intent, snap, entry, generic=generic)
    sq = entry.get('square', '') if entry else ''
    pos = list(entry.get('pos', [])) if entry and entry.get('pos') else []
    if intent == 'fallback_now' and active_plan:
        fb_sq = active_plan.get('fallback_square') or sq
        fb_pos = active_plan.get('fallback_pos') or pos
        if fb_sq:
            sq, pos = fb_sq, list(fb_pos) if fb_pos else pos
    cls = _norm_cls(snap)
    sub = snap.get('vehicle_subrole') or ''
    plan = {
        'plan_id': 'dyn_%s_%s' % (intent, snap.get('battle_phase', 'mid')),
        'map': snap.get('_map_key') or (active_plan or {}).get('map', 'generic'),
        'spawn': snap.get('spawn_side') or (active_plan or {}).get('spawn', ''),
        'phase': snap.get('battle_phase') or 'mid',
        'vehicle_class': cls,
        'subrole': sub,
        'target_square': sq,
        'target_pos': pos,
        'fallback_square': entry.get('fallback', '') if entry else '',
        'fallback_pos': list(entry.get('fallback_pos', [])) if entry else [],
        'reason': snap.get('_dynamic_reason') or intent,
        'confidence': 76 if sq else 58,
        'text': text,
        'generic': generic,
        'marker': bool(sq and pos),
        'dynamic_intent': intent,
        'intent': intent,
    }
    meta = _INTENT_META.get(intent, (9, 60, 'mid', False))
    plan['priority'] = meta[0]
    plan['cooldown'] = meta[1]
    plan['requires_square'] = meta[3]
    return plan


def text_forbidden_for_class(text, cls):
    low = (text or u'').lower()
    for needle in _FORBIDDEN_BY_CLASS.get(cls, ()):
        if needle.lower() in low:
            return True
    return False
