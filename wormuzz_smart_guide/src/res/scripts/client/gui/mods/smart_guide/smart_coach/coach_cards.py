# -*- coding: utf-8 -*-
"""Smart Coach — структурированные тренерские карточки (battle)."""
from __future__ import print_function

# rule_id / problem_id -> (line1, line2, line3, reason, action)
_CARDS = {
    'battle_no_dmg': (
        u'Ты долго без урона.',
        u'Позиция сейчас не даёт влияния.',
        u'Сместись на ближайший прострел или сыграй от союзника.',
        'damage_done_0', 'reposition'),
    'idle_too_long': (
        u'Ты долго без урона.',
        u'Позиция сейчас не даёт влияния.',
        u'Сместись на ближайший прострел или сыграй от союзника.',
        'damage_done_0', 'reposition'),
    'battle_stale': (
        u'Ты стоишь без влияния.',
        u'Бой движется, а позиция уже не работает.',
        u'Смени угол или поддержи активный фланг.',
        'stale_position', 'rotate_flank'),
    'stale_position': (
        u'Ты стоишь без влияния.',
        u'Бой движется, а позиция уже не работает.',
        u'Смени угол или поддержи активный фланг.',
        'stale_position', 'rotate_flank'),
    'battle_blind_dmg': (
        u'Получаешь урон без ответа.',
        u'Ты светишься или стоишь под прострелом.',
        u'Откатись за твёрдое укрытие и смени линию.',
        'blind_damage', 'cover_retreat'),
    'blind_damage': (
        u'Получаешь урон без ответа.',
        u'Ты светишься или стоишь под прострелом.',
        u'Откатись за твёрдое укрытие и смени линию.',
        'blind_damage', 'cover_retreat'),
    'no_support': (
        u'Получаешь урон без ответа.',
        u'Ты светишься или стоишь под прострелом.',
        u'Откатись за твёрдое укрытие и смени линию.',
        'blind_damage', 'cover_retreat'),
    'battle_low_hp': (
        u'HP почти нет.',
        u'Теперь твоя ценность — не размен, а сохранение орудия.',
        u'Играй вторым номером и добирай чужие цели.',
        'low_hp', 'preserve_gun'),
    'low_hp': (
        u'HP почти нет.',
        u'Теперь твоя ценность — не размен, а сохранение орудия.',
        u'Играй вторым номером и добирай чужие цели.',
        'low_hp', 'preserve_gun'),
    'battle_tactic_heavy_alone': (
        u'Ты тяжёлый танк без поддержки.',
        u'В одиночку тебя разберут через фокус.',
        u'Не продавливай. Держи угол и жди союзный ствол.',
        'heavy_solo', 'hold_angle'),
    'heavy_alone': (
        u'Ты тяжёлый танк без поддержки.',
        u'В одиночку тебя разберут через фокус.',
        u'Не продавливай. Держи угол и жди союзный ствол.',
        'heavy_solo', 'hold_angle'),
    'low_hp_alone': (
        u'Мало HP и мало поддержки.',
        u'Сейчас размен против тебя невыгоден.',
        u'Откатись к союзникам, не держи линию один.',
        'low_hp_solo', 'fall_back'),
    'battle_alone': (
        u'Ты на линии без союзников.',
        u'Фокус врага быстро снимет тебя с боя.',
        u'Сожми позицию или отойди к стае.',
        'alone_flank', 'regroup'),
    'alone_on_flank': (
        u'Ты на линии без союзников.',
        u'Фокус врага быстро снимет тебя с боя.',
        u'Сожми позицию или отойди к стае.',
        'alone_flank', 'regroup'),
    'battle_lit': (
        u'Тебя светят.',
        u'Не стой на месте — уход за укрытие.',
        u'Один выстрел максимум, потом откат.',
        'spotted_exposed', 'unspot_retreat'),
    'battle_team_spot': (
        u'Союзники дали свет.',
        u'Работай по их подсвету — не выезжай первым.',
        u'Поддержи огнём с укрытия.',
        'team_vision', 'use_team_spot'),
    'ht_tac_go': (
        u'Ты на тяжёлом направлении.',
        u'Займи угол от башни или борта, не выкатывай в пустоту.',
        u'Держи позицию и контролируй прострел.',
        'ht_lane', 'take_angle'),
    'mt_tac_go': (
        u'Ты на направлении СТ.',
        u'Держи вторую линию или фланг, играй от рельефа.',
        u'Не разменивай ХП в лоб — береги прочность.',
        'mt_lane', 'flex_position'),
    'lt_tac_go': (
        u'Ты на лёгком танке.',
        u'Дай первичный просвет и живи — не лезь под фокус.',
        u'Живой ЛТ в середине и конце боя решит исход.',
        'lt_scout', 'spot_lane'),
    'td_tac_go': (
        u'Ты на позиции ПТ.',
        u'Контролируй прострел и прикрывай разъезд союзников.',
        u'Откатывайся после выстрела за укрытие.',
        'td_sniper', 'hold_fireline'),
    'battle_tactic_start': (
        u'План на бой готов.',
        u'Смотри на расклад и свою роль в строю.',
        u'Действуй по роли, не гонись за уроном в первые минуты.',
        'tactic_open', 'play_role'),
    'coach_greeting': (
        u'Напарник на связи.',
        u'Буду подсказывать по ситуации в бою.',
        u'Слушай короткие советы и держи позицию с пользой.',
        'greeting', 'listen'),
    'default': (
        u'Ситуация требует внимания.',
        u'Текущая позиция не даёт преимущества.',
        u'Смени угол, сыграй от союзника или отойди в укрытие.',
        'generic', 'adjust'),
}

_RULE_ALIAS = {
    'battle_no_dmg': 'battle_no_dmg',
    'battle_stale': 'battle_stale',
    'battle_blind_dmg': 'battle_blind_dmg',
    'battle_low_hp': 'battle_low_hp',
    'battle_alone': 'battle_alone',
    'battle_lit': 'battle_lit',
    'battle_team_spot': 'battle_team_spot',
    'battle_tactic_start': 'battle_tactic_start',
    'battle_tactic_heavy_alone': 'battle_tactic_heavy_alone',
    'ht_tac_go': 'ht_tac_go',
    'mt_tac_go': 'mt_tac_go',
    'lt_tac_go': 'lt_tac_go',
    'td_tac_go': 'td_tac_go',
    'idle_too_long': 'battle_no_dmg',
    'stale_position': 'battle_stale',
    'blind_damage': 'battle_blind_dmg',
    'no_support': 'battle_blind_dmg',
    'low_hp': 'battle_low_hp',
    'low_hp_alone': 'low_hp_alone',
    'alone_on_flank': 'battle_alone',
    'heavy_alone': 'battle_tactic_heavy_alone',
}

# card_key -> (intent, action) — metadata для audit/evidence
_CARD_INTENT = {
    'battle_no_dmg': ('damage_goal', 'reposition_for_shot'),
    'idle_too_long': ('damage_goal', 'reposition_for_shot'),
    'battle_stale': ('positional_risk', 'reposition_for_shot'),
    'stale_position': ('positional_risk', 'reposition_for_shot'),
    'battle_blind_dmg': ('confirmed_danger', 'cover_retreat'),
    'blind_damage': ('confirmed_danger', 'cover_retreat'),
    'no_support': ('confirmed_danger', 'cover_retreat'),
    'battle_low_hp': ('survival', 'preserve_gun'),
    'low_hp': ('survival', 'preserve_gun'),
    'low_hp_alone': ('survival', 'fall_back'),
    'battle_alone': ('flank_warning', 'regroup'),
    'alone_on_flank': ('flank_warning', 'regroup'),
    'battle_lit': ('confirmed_danger', 'unspot_retreat'),
    'battle_team_spot': ('support_fire', 'use_team_spot'),
    'battle_tactic_heavy_alone': ('flank_warning', 'hold_angle'),
    'heavy_alone': ('flank_warning', 'hold_angle'),
    'ht_tac_go': ('role_hint', 'take_angle'),
    'mt_tac_go': ('role_hint', 'flex_position'),
    'lt_tac_go': ('role_hint', 'spot_lane'),
    'td_tac_go': ('role_hint', 'hold_fireline'),
    'battle_tactic_start': ('role_hint', 'play_role'),
    'default': ('role_hint', 'adjust'),
}


def card_intent_meta(card_key):
    return _CARD_INTENT.get(card_key, ('role_hint', 'adjust'))


def summary_ctx(ctx):
    live = ctx.live if ctx else {}
    return {
        'role': live.get('role') or (ctx.tank_class if ctx else None) or 'mt',
        'tank_class': (ctx.tank_class if ctx else None) or live.get('class', 'mt'),
        'battle_time': int(live.get('battle_elapsed', 0) or 0),
        'damage_done': int(live.get('damage_dealt', 0) or 0),
        'damage_taken': int(live.get('damage_received', 0) or 0),
        'damage_pulse': bool(live.get('damage_pulse', False)),
        'team_spot': int(live.get('spotted_enemies', 0) or 0),
        'vehicle_subrole': live.get('vehicle_subrole', '') or '',
        'ever_lit': bool(live.get('ever_lit', live.get('lit', False))),
        'hp_percent': int(live.get('hp_percent', live.get('hp_pct', 100)) or 100),
        'is_spotted': bool(live.get('lit', False)),
        'solo': bool(live.get('alone', False)),
        'stale_seconds': int(live.get('stale_seconds', 0) or 0),
        'allies_near': int(live.get('allies_near', 0) or 0),
        'enemies_near': int(live.get('enemies_alive', 0) or 0),
        'allies_alive': int(live.get('allies_alive', 0) or 0),
        'ally_base_capturing': bool(live.get('ally_base_capturing', False)),
        'ally_capture_points': int(live.get('ally_capture_points', 0) or 0),
        'arena': live.get('arena_name', '') or '',
    }


def _tune_lines(key, l1, l2, l3, c):
    try:
        from gui.mods.smart_guide.smart_coach import advice_consistency
        snap = advice_consistency.snapshot_from_live({
            'lit': c.get('is_spotted', False),
            'ever_lit': c.get('ever_lit', c.get('is_spotted', False)),
            'damage_dealt': c.get('damage_done', 0),
            'damage_received': c.get('damage_taken', 0),
            'damage_pulse': c.get('damage_pulse', False),
            'hp_percent': c.get('hp_percent', 100),
            'stale_seconds': c.get('stale_seconds', 0),
            'allies_near': c.get('allies_near', 0),
            'enemies_alive': c.get('enemies_near', 0),
            'spotted_enemies': c.get('team_spot', 0),
            'alone': c.get('solo', False),
            'battle_elapsed': c.get('battle_time', 0),
            'class': c.get('tank_class', 'mt'),
            'role': c.get('role', c.get('tank_class', 'mt')),
            'vehicle_subrole': c.get('vehicle_subrole', ''),
            'ally_base_capturing': c.get('ally_base_capturing', False),
            'ally_capture_points': c.get('ally_capture_points', 0),
            'allies_alive': c.get('allies_alive', 0),
            'enemies_alive': c.get('enemies_near', 0),
        }, c.get('tank_class', 'mt'))
        intent, _ = card_intent_meta(key)
        snap['_intent'] = intent
        return advice_consistency.tune_card(key, l1, l2, l3, snap)
    except Exception:
        return l1, l2, l3


def reset_battle():
    pass


def build(rule_id, problem_id, ctx):
    rid = rule_id or problem_id or 'default'
    key = _RULE_ALIAS.get(rid, rid)
    if key not in _CARDS:
        key = _RULE_ALIAS.get(problem_id, problem_id)
    tpl = _CARDS.get(key) or _CARDS['default']
    l1, l2, l3, reason, action = tpl
    c = summary_ctx(ctx)
    l1, l2, l3 = _tune_lines(key, l1, l2, l3, c)
    text = u'\n'.join((l1, l2, l3))
    intent, action_meta = card_intent_meta(key)
    return {
        'line1': l1, 'line2': l2, 'line3': l3,
        'text': text, 'reason': reason, 'action': action,
        'card_id': key, 'intent': intent, 'action_meta': action_meta,
    }
