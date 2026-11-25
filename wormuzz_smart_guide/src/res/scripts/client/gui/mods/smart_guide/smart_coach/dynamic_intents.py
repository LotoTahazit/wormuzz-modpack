# -*- coding: utf-8 -*-
"""Smart Coach — dynamic tactical intents (Phase 4)."""
from __future__ import print_function

from gui.mods.smart_guide import common
from gui.mods.smart_guide.smart_coach.situation_snapshot import (
    ev_value, is_unknown, is_usable, support_available)

# intent → (priority, cooldown_sec, min_phase, requires_square)
_INTENT_META = {
    'break_away': (0, 40, 'mid', False),
    'hold_cap': (0, 25, 'mid', False),  # свой захват их базы — не срывай с круга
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
    'unseen_reposition': (4, 45, 'mid', True),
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
_CLASS_ALLOWED = dict((k, v | frozenset(('break_away', 'hold_cap'))) for k, v in _CLASS_ALLOWED.items())
for _c in ('td', 'ht', 'mt', 'lt'):  # САУ — свой «смени позицию после залпа»
    _CLASS_ALLOWED[_c] = _CLASS_ALLOWED[_c] | frozenset(('unseen_reposition',))

_FORBIDDEN_BY_CLASS = {
    'td': (u'дай свет', u'посвети', u'подсвети', u'разведай', u'активный свет', u'иди светить'),
    'ht': (u'дай свет', u'посвети', u'красн', u'кэмп на базе', u'пт-снайпер'),
    'mt': (u'кемпи с дистанции', u'дальний куст', u'дай свет'),
    'lt': (u'танкуй', u'держи угол корпусом', u'прими размен', u'hull down'),
    'spg': (u'танкуй', u'дай свет', u'разведай', u'контрбатар', u'тебя ищут'),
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
    return ev_value(snap, 'enemy_base_capturing') is True


def _base_threat(snap):
    if snap.get('base_threat'):
        return True
    return ev_value(snap, 'enemy_base_capturing') is True


def _ally_capturing(snap):
    """Мы крутим их базу (не нашу под угрозой)."""
    if snap.get('ally_base_capturing') or ev_value(snap, 'ally_base_capturing') is True:
        return True
    pts = ev_value(snap, 'ally_capture_points')
    if pts is None:
        pts = snap.get('ally_capture_points')
    try:
        return int(pts or 0) > 0
    except (TypeError, ValueError):
        return False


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
    if is_usable(snap, 'nearest_ally_m') and int(ev_value(snap, 'nearest_ally_m')) <= _ALONE_M.get(cls, 0):
        return False  # разрыв в норме роли (ЛТ впереди, ПТ на второй линии, САУ сзади)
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


# «Один» = ближайший союзник дальше нормы роли: ЛТ светит впереди, ПТ на второй линии, САУ всегда сзади.
_ALONE_M = {'ht': 150, 'mt': 200, 'lt': 250, 'td': 300, 'spg': 450}
_ALONE_FROM_S = 90   # после разъезда на старте (фаза mid)
_ALONE_SEEN_S = 60   # враг был на фланге не дольше стольких секунд назад
_BREACH_FROM_S = 120
_BREACH_AWAY_M = 350  # я дальше этого от своей базы — «вернись»


def _num(snap, field):
    v = ev_value(snap, field)
    return int(v) if v is not None else None


def flank_odds(snap):
    """→ (врагов на моём фланге, нас: я + союзники рядом) или (None, None)."""
    foes = max(_num(snap, 'enemies_flank') or 0, _num(snap, 'enemies_near') or 0)
    near = [n for n in (_num(snap, 'allies_near_radius'), _num(snap, 'allies_supporting_line'))
            if n is not None]
    if not near or not (is_usable(snap, 'enemies_flank') or is_usable(snap, 'enemies_near')):
        return None, None
    return foes, 1 + max(near)


_UNSEEN_MIN_S = 8    # засвет уже точно спал
_UNSEEN_MAX_S = 60   # и ещё не поздно: враги помнят, где ты был
_UNSEEN_NEAR_M = 70  # стоишь там же, где видели, — там и ждут


def _unseen_peek(snap, cls, hp, t):
    """Пропал из засвета, стоишь там же, где видели, враги рядом — выезжать с другой стороны."""
    if cls not in ('ht', 'mt', 'td', 'lt') or t < _ALONE_FROM_S or hp <= 30:
        return False
    if ev_value(snap, 'lit') is True:
        return False
    if not (is_usable(snap, 'unseen_s') and is_usable(snap, 'seen_dist_m')):
        return False
    us, sd = _num(snap, 'unseen_s'), _num(snap, 'seen_dist_m')
    if us is None or sd is None or not _UNSEEN_MIN_S <= us <= _UNSEEN_MAX_S or sd > _UNSEEN_NEAR_M:
        return False
    seen = _num(snap, 'enemy_flank_seen_s')
    return (_num(snap, 'enemies_flank') or 0) > 0 or (seen is not None and seen <= 60)


def _base_breach(snap):
    """Другой фланг прорван: у нашей базы врагов 2+ и больше, чем своих, а я далеко — назад на защиту."""
    if not (is_usable(snap, 'enemies_near_base') and is_usable(snap, 'my_base_m')):
        return False
    t = int(snap.get('battle_time') or snap.get('battle_elapsed') or 0)
    foes = _num(snap, 'enemies_near_base') or 0
    ours = _num(snap, 'allies_near_base') or 0
    return (t >= _BREACH_FROM_S and foes >= 2 and foes > ours
            and (_num(snap, 'my_base_m') or 0) > _BREACH_AWAY_M)


def _break_away_reason(snap, phase):
    """Все классы: однозначно «уходи» — отрыв от своих больше нормы роли (с 90 с), на фланге вас меньше
    или в конце врагов больше на 2+.

    ТТ/СТ/ПТ — свои ушли, а враги на фланге (≤400 м) или были тут ≤60 с назад: откат к своим, пока не поздно;
    ЛТ — только враг вплотную (светить впереди одному — норма); САУ — только при потере засвета (team_spot == 0)."""
    cls = _norm_cls(snap)
    allies = ev_value(snap, 'allies_alive_total')
    enemies = ev_value(snap, 'enemy_alive_total')
    if allies == 1 or enemies == 0:
        return ''  # последний в команде (клатч-совет) или врагов нет — бежать не от кого
    t = int(snap.get('battle_time') or snap.get('battle_elapsed') or 0)
    gap = ev_value(snap, 'nearest_ally_m') if is_usable(snap, 'nearest_ally_m') else None
    seen = ev_value(snap, 'enemy_flank_seen_s') if is_usable(snap, 'enemy_flank_seen_s') else None
    if _audit() and gap is not None and int(gap) > _ALONE_M.get(cls, 9999):
        common.log_info('[SmartCoach][break_away] cls=%s t=%s gap=%s seen=%s' % (cls, t, gap, seen))
    # фланг прорван: своих с этой стороны нет, враги тут были <= 90 с назад — едут дальше, даже без засвета
    if gap is not None and seen is not None and t >= _ALONE_FROM_S \
            and int(gap) > max(350, _ALONE_M.get(cls, 350)) and int(seen) <= 90:
        return 'flank_broken'
    # на фланге вас меньше (врагов 2+ и больше, чем вас со мной) — откат к своим, даже не один
    foes, ours = flank_odds(snap)
    if cls != 'spg' and t >= _ALONE_FROM_S and foes is not None and foes >= 2 and foes > ours:
        return 'flank_outnumbered'
    if enemies is not None and allies is not None and int(enemies) * 2 <= int(allies):
        return ''  # команда давит вдвое — свои ушли добивать, отрыв сзади норма
    if gap is not None and t >= _ALONE_FROM_S and int(gap) > _ALONE_M.get(cls, 9999):
        near = int(ev_value(snap, 'enemies_near') or 0)
        if cls in ('td', 'ht', 'mt'):
            # остался на фланге один: враги идут сюда (≤400 м) или были тут только что
            near = near or int(ev_value(snap, 'enemies_flank') or 0) or (
                seen is not None and int(seen) <= _ALONE_SEEN_S)
        if cls != 'spg' and not near:
            pass  # врагов на фланге нет (ЛТ — вплотную): «уходи» не нужно
        elif cls == 'spg' and not (
                is_usable(snap, 'team_spot') and int(ev_value(snap, 'team_spot') or 0) == 0):
            pass
        else:
            return 'alone_flank'
    # перевес — только в конце боя и не при захвате нашей базы (там «сбей захват»)
    if (phase == 'endgame' or t >= 480) and not _base_threat(snap) \
            and allies is not None and enemies is not None \
            and int(enemies or 0) >= int(allies or 0) + 2:
        return 'outnumbered'
    return ''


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

    # Свой захват их базы: не «уходи» / ротация / середина карты — стой в круге.
    # Защита своей базы (враг крутит нас) важнее — ниже.
    if _ally_capturing(snap) and not _base_threat(snap):
        if hp <= 25 or (hp <= 38 and ev_value(snap, 'lit') is True):
            return 'survival_low_hp', 'low_hp'
        return 'hold_cap', 'ally_capturing'

    br = _break_away_reason(snap, phase)
    if br:
        return 'break_away', br

    if hp <= 25 or (hp <= 38 and ev_value(snap, 'lit') is True):
        return 'survival_low_hp', 'low_hp'

    # захват нашей базы важнее «долго стоишь» (hold_corner / rotate_flank)
    if _base_threat(snap) or _cap_pressure(snap):
        if cls in ('ht', 'mt', 'lt', 'td'):
            if _base_threat(snap):
                return 'defend_base', 'base_threat'
            return 'reset_cap', 'cap_pressure'
    # другой фланг прорван: враги у нашей базы ещё до захвата — возвращайся защищать
    if cls in ('ht', 'mt', 'lt', 'td') and _base_breach(snap):
        return 'defend_base', 'flank_broken_base'
    # пропал из засвета: враги ждут тебя там, где видели, — выезжай с другой стороны
    t = int(snap.get('battle_time') or snap.get('battle_elapsed') or 0)
    if _unseen_peek(snap, cls, hp, t):
        return 'unseen_reposition', 'lost_spotting'

    stale = int(ev_value(snap, 'stale_seconds') or snap.get('stale_seconds') or 0)
    dmg = int(ev_value(snap, 'damage_done') or ev_value(snap, 'damage_dealt') or 0)
    # «стоишь без урона»: только если урон правда известен и есть по кому стрелять (враги в засвете) —
    # иначе стоять и ждать нормально (команда давит / враги далеко)
    targets = int(ev_value(snap, 'team_spot') or 0) > 0
    dmg_known = is_usable(snap, 'damage_done')
    if cls == 'ht' and stale >= 18 and dmg < 80 and hp > 40 and dmg_known and targets:
        if ev_value(snap, 'lit') is not True:
            return 'hold_corner', 'stale_position'
    if cls == 'mt' and stale >= 18 and dmg < 80 and hp > 35 and dmg_known and targets:
        if ev_value(snap, 'lit') is not True:
            return 'rotate_flank', 'stale_no_impact'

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

    if intent == 'break_away':
        foes, ours = flank_odds(snap)
        second = {
            'flank_broken': u'Враги едут сюда, даже без засвета.',
            'alone_flank': u'Свои ушли — один бой не вытянешь.',
            'flank_outnumbered': (u'Врагов тут %d, вас %d — размен не в вашу пользу.' % (foes, ours)
                                  if foes is not None else u'Размен не в вашу пользу.'),
        }.get(reason, u'Рви дистанцию, не принимай бой.')
        return [
            {'alone_flank': u'Ты один на фланге — откатывайся к своим!',
             'flank_outnumbered': u'На фланге вас меньше — откатывайся к своим!',
             'flank_broken': u'Фланг прорван — уходи!'}.get(reason, u'Врагов больше — уходи!'),
            second,
            (u'Уходи на %s — точка на миникарте.' % sq) if sq else u'Уходи к союзникам.',
        ]
    if intent == 'unseen_reposition':
        seen_sq = snap.get('seen_square') or u''
        return [(u'Ты пропал из засвета \u2014 тебя ждут на %s.' % seen_sq) if seen_sq
                else u'Ты пропал из засвета \u2014 тебя ждут там, где видели.',
                u'Не выезжай на старое место.',
                u'Выезжай с другой стороны.']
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
    if intent == 'hold_cap':
        pts = int(ev_value(snap, 'ally_capture_points') or snap.get('ally_capture_points') or 0)
        mid = (u'Уже %d — не бросай круг ради середины карты.' % pts) if pts > 0 \
            else u'Не бросай круг ради середины карты.'
        return [
            u'Идёт захват их базы — оставайся в круге.',
            mid,
            u'Размен и отъезд с круга сейчас вредят таймеру.',
        ]
    tgt = snap.get('cap_target')
    knock = (u'Сбивай с %s \u2014 он на базе дольше всех.' % tgt) if tgt else u'Сбрось захват.'
    if intent == 'reset_cap':
        if sq:
            return [u'База под угрозой.', knock, u'Иди на %s.' % sq]
        return [u'База под угрозой.', knock, u'Вернись к базе.']
    if intent == 'defend_base' and reason == 'flank_broken_base':
        foes = _num(snap, 'enemies_near_base') or 0
        return [u'Другой фланг прорван — возвращайся на защиту базы!',
                u'У нашей базы врагов: %d, своих там меньше.' % foes,
                (u'Держи %s.' % sq) if sq else u'Встань в укрытие у базы.']
    if intent == 'defend_base':
        second = knock if tgt else u'Не отдавай квадрат.'
        if sq:
            return [u'Защити базу.', second, u'Держи %s.' % sq]
        return [u'Защити базу.', second, u'Играй от укрытия.']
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
