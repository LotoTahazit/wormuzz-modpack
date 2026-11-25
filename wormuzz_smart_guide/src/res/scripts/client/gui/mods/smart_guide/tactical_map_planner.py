# -*- coding: utf-8 -*-
"""Smart Coach — Tactical Map Planner: квадраты, секторы, fallback."""
from __future__ import print_function

import json
import os
import re

from gui.mods.smart_guide import common

_SQUARE_RE = re.compile(r'[A-K]\d{1,2}', re.I)
_MAP_DB = None
_BASE_COUNT = 0
_USER_COUNT = 0
_TANK_FILE = None
_ROWS_SQ = 'ABCDEFGHJK'
_ACTIVE = None
_OPENING_DONE = False
_LAST_EMIT = 0.0
_LAST_SQUARE = u''
# Что последним сказали ТЕКСТОМ: (намерение, клетка). _LAST_SQUARE — клетка метки, её
# on_battle_tick переписывает раньше проверки — по ней текст совета не выходил никогда.
_LAST_SAID = None
# «Уходи к своим» держим, пока враги мигают в засвете: иначе метка прыгает «уходи» <-> «смени фланг».
_BREAK_HOLD_S = 15.0
_BREAK_HOLD = {'reason': '', 'until': -1.0}
_PHASE = 'opening'
_UPDATE_REASON = ''
_QA_USER_ENTRIES = []
_MEM_PICK = {}
_SUPPRESS_LOGGED = set()

_ROLE_LABELS = {
    'td_sniper': u'ПТ-снайпер',
    'td_assault': u'Штурмовая ПТ',
    'td_support': u'ПТ поддержки',
    'td_brawler': u'ПТ-штурмовик',
    'td_ambush': u'ПТ засада',
    'td_scout_like': u'ПТ-разведчик',
    'spg': u'САУ',
    'arty_support': u'САУ',
    'lt': u'ЛТ',
    'light_scout': u'ЛТ',
    'mt': u'СТ',
    'medium_flex': u'СТ флекс',
    'medium_support': u'СТ поддержка',
    'ht': u'ТТ',
    'heavy_push': u'ТТ пуш',
    'heavy_anchor': u'ТТ якорь',
}

_GENERIC_CLASS_ROLES = frozenset((
    'mt', 'ht', 'lt', 'td', 'spg', 'generic', 'unknown', '',
))

# подроль → класс танка (защита от «САУ-совета» на ЛТ и т.п.)
_SUBROLE_CLASS = {
    'spg': 'spg', 'arty_support': 'spg',
    'lt': 'lt', 'light_scout': 'lt', 'lighttank': 'lt',
    'ht': 'ht', 'heavy_push': 'ht', 'heavy_anchor': 'ht',
    'mt': 'mt', 'medium_flex': 'mt', 'medium_support': 'mt',
    'td_sniper': 'td', 'td_assault': 'td', 'td_support': 'td',
    'td_ambush': 'td', 'td_brawler': 'td', 'td_scout_like': 'td',
}


def _normalize_cls(raw):
    cls = (raw or '').lower()
    if cls in ('at-spg', 'at_spg'):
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


def resolve_vehicle_class(snapshot=None, veh=None):
    """Канонический класс: vehicle_identity (без тихого fallback mt)."""
    try:
        from gui.mods.smart_guide.smart_coach.vehicle_identity import (
            resolve_vehicle_identity)
        idn = resolve_vehicle_identity(snapshot, veh)
        return idn['cls'], idn['source']
    except Exception:
        pass
    snap = snapshot or {}
    raw = snap.get('vehicle_class') or snap.get('class') or ''
    if raw:
        return _normalize_cls(raw), 'snapshot'
    return 'unknown', 'unknown'


def log_vehicle_class(snapshot=None, veh=None, subrole=None):
    try:
        from gui.mods.smart_guide.smart_coach.vehicle_identity import (
            apply_identity, resolve_vehicle_identity)
        snap = dict(snapshot or {})
        idn = resolve_vehicle_identity(snap, veh)
        if subrole is not None:
            idn = dict(idn)
            idn['subrole'] = subrole
        apply_identity(snap, identity=idn)
        if snapshot is not None and isinstance(snapshot, dict):
            snapshot.update({
                'vehicle_class': idn['cls'],
                'class': idn['cls'],
                'vehicle_subrole': idn['subrole'],
                'vehicle_identity_source': idn['source'],
                'vehicle_class_blocked': idn['blocked'],
                'vehicle_class_conflict': idn['blocked'],
            })
        sub = idn['subrole']
        state = (idn['source'], idn['cls'], sub,
                 'true' if idn['blocked'] else 'false')
        common.log_info_every(
            ('vehicle_class',) + state,
            '[SmartCoach][vehicle_class] source=%s cls=%s subrole=%s blocked=%s' % state)
        return idn['cls'], sub, idn['blocked']
    except Exception:
        pass
    cls, src = resolve_vehicle_class(snapshot, veh)
    sub = subrole
    if sub is None and cls != 'unknown':
        sub = resolve_tactical_subrole(snapshot or {}, veh)
    elif sub is None:
        sub = 'generic'
    blocked = cls == 'unknown'
    state = (src, cls, sub, 'true' if blocked else 'false')
    common.log_info_every(
        ('vehicle_class',) + state,
        '[SmartCoach][vehicle_class] source=%s cls=%s subrole=%s blocked=%s' % state)
    return cls, sub, blocked


def _vehicle_cls(snapshot):
    cls, _src = resolve_vehicle_class(snapshot)
    return cls


def qa_seed_user_entries(entries):
    global _QA_USER_ENTRIES
    _QA_USER_ENTRIES = list(entries or [])
    invalidate_map_db()


def _subrole_matches_class(subrole, cls):
    if not subrole or subrole in _GENERIC_CLASS_ROLES:
        return True
    want = _SUBROLE_CLASS.get(subrole)
    return want is None or want == cls


def _default_subrole(cls):
    if cls == 'unknown':
        return 'generic'
    if cls == 'lt':
        return 'light_scout'
    if cls == 'spg':
        return 'spg'
    if cls == 'td':
        return 'td_sniper'
    if cls == 'ht':
        return 'heavy_anchor'
    if cls == 'mt':
        return 'medium_flex'
    return cls

_SUBROLE_LOOKUP_ALIASES = {
    'medium_flex': ('medium_flex', 'mt'),
    'medium_support': ('medium_support', 'mt'),
    'heavy_push': ('heavy_push', 'ht'),
    'heavy_anchor': ('heavy_anchor', 'ht'),
    'light_scout': ('light_scout', 'lt'),
    'arty_support': ('arty_support', 'spg'),
}

_MAP_HINTS = (
    ('north_america_44', ('44_north_america',)),
    ('north_america_45', ('45_north_america',)),
    ('prokhorovka', ('prohorovka', 'prokhorovka', '07_prohorovka')),
    ('malinovka', ('malinovka', '02_malinovka')),
    ('lakeville', ('lakeville', '04_lakeville')),
    ('mines', ('mines', '10_hills', 'hills')),
    ('murovanka', ('murovanka', '11_murovanka')),
    ('karelia', ('karelia', '01_karelia', u'карелия')),
    ('caucasus', ('caucasus', '37_caucasus')),
    ('japort', ('japort', '127_japort', 'japan')),
)


def _audit():
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        return sc_cfg.battle_advice_audit()
    except Exception:
        return False


def _log(msg):
    if _audit():
        common.log_info('[SmartCoach][tactical] ' + msg)


def _log_db(msg):
    common.log_info('[SmartCoach][tactical_db] ' + msg)


def invalidate_map_db():
    global _MAP_DB, _BASE_COUNT, _USER_COUNT, _TANK_FILE
    _MAP_DB = None
    _BASE_COUNT = 0
    _USER_COUNT = 0
    _TANK_FILE = None


def _read_json(path):
    if not path or not os.path.isfile(path):
        return None
    try:
        with open(path, 'rb') as f:
            return json.loads(f.read().decode('utf-8'))
    except Exception:
        return None


def _base_map_paths(name='tactical_maps.json'):
    paths = []
    try:
        cwd = os.getcwd()
        if cwd:
            paths.append(os.path.join(
                cwd, 'res_mods', 'configs', 'wormuzz', name))
    except Exception:
        pass
    here = os.path.dirname(os.path.abspath(__file__))
    paths.append(os.path.normpath(os.path.join(
        here, '..', '..', '..', '..', '..', 'configs', 'wormuzz', name)))
    return paths


def _extra_paths(name):
    paths = []
    try:
        cwd = os.getcwd()
        if cwd:
            paths.append(os.path.join(
                cwd, 'res_mods', 'configs', 'wormuzz', name))
    except Exception:
        pass
    here = os.path.dirname(os.path.abspath(__file__))
    paths.append(os.path.normpath(os.path.join(
        here, '..', '..', '..', '..', '..', 'configs', 'wormuzz', name)))
    return paths


def _user_map_paths():
    return _extra_paths('tactical_maps_user.json')


def _square_of(pos):
    """Клетка клиента: буква сверху вниз (без I), цифра (столбец+1)%10."""
    if not pos or len(pos) < 2:
        return u''
    try:
        col = min(9, max(0, int(float(pos[0]) * 10.0)))
        row = min(9, max(0, int(float(pos[1]) * 10.0)))
    except Exception:
        return u''
    return _ROWS_SQ[row] + str((col + 1) % 10)


def _entry_src(entry):
    src = (entry or {}).get('src') or ''
    if src in ('hawg', 'wotstat', 'manual', 'hand', 'base'):
        return src
    reason = (entry or {}).get('reason') or ''
    if reason == 'hawg_positions':
        return 'hawg'
    if reason == 'wotstat_imported':
        return 'wotstat'
    if reason == 'manual_recorded':
        return 'manual'
    if reason:
        return 'hand'
    return 'base'


def _deep_copy_map(db):
    if not isinstance(db, dict):
        return {}
    out = {}
    for k, v in db.iteritems():
        if isinstance(v, dict):
            out[k] = _deep_copy_map(v)
        elif isinstance(v, list):
            out[k] = [dict(x) if isinstance(x, dict) else x for x in v]
        else:
            out[k] = v
    return out


def _merge_entry_into_db(db, entry, replace=None):
    """Ручная запись заменяет слот. Точки архива (WoTStat, Hawg) добавляются рядом."""
    if not isinstance(entry, dict):
        return
    map_key = normalize_map_key(entry.get('map') or '')
    spawn = entry.get('spawn') or 'north'
    subrole = entry.get('subrole') or 'generic'
    phase = entry.get('phase') or 'opening'
    if not map_key:
        return
    src = _entry_src(entry)
    square = entry.get('square', '') or ''
    fire_from = entry.get('fireline_from') or ''
    fallback = entry.get('fallback', '') or ''
    if src == 'wotstat':
        fixed = _square_of(entry.get('pos'))
        if fixed:
            if fire_from == square:
                fire_from = fixed
            square = fixed
        fb = _square_of(entry.get('fallback_pos'))
        if fb:
            fallback = fb
    if replace is None:
        replace = src not in ('hawg', 'wotstat')
    slot = {
        'square': square,
        'pos': list(entry.get('pos') or []),
        'hold': entry.get('hold', ''),
        'fallback': fallback,
        'fallback_pos': list(entry.get('fallback_pos') or []),
        'reason': entry.get('reason', 'manual_recorded'),
        'src': src,
    }
    vcls = entry.get('vehicle_class')
    if vcls:
        slot['vehicle_class'] = _normalize_cls(vcls)
    if fire_from:
        slot['fireline_from'] = fire_from
    if entry.get('fireline_to'):
        slot['fireline_to'] = entry.get('fireline_to')
    if map_key not in db:
        db[map_key] = {}
    if spawn not in db[map_key]:
        db[map_key][spawn] = {}
    if subrole not in db[map_key][spawn]:
        db[map_key][spawn][subrole] = {}
    phase_list = db[map_key][spawn][subrole].get(phase)
    if replace or not phase_list:
        db[map_key][spawn][subrole][phase] = [slot]
        if replace:
            _log_db('override map=%s spawn=%s subrole=%s' % (map_key, spawn, subrole))
        return
    for old in phase_list:
        if old.get('square') == slot.get('square') and (old.get('src') or '') == src:
            return
    phase_list.append(slot)


def _merge_nested(dst, src):
    if not isinstance(src, dict):
        return
    for k, v in src.iteritems():
        if isinstance(v, dict):
            if k not in dst or not isinstance(dst[k], dict):
                dst[k] = {}
            _merge_nested(dst[k], v)
        else:
            dst[k] = v


def _load_maps():
    global _MAP_DB, _BASE_COUNT, _USER_COUNT
    if _MAP_DB is not None:
        return _MAP_DB
    base = {}
    for path in _base_map_paths():
        data = _read_json(path)
        if isinstance(data, dict) and data:
            base = data
            break
    db = _deep_copy_map(base)
    _BASE_COUNT = len(base.keys()) if base else 0
    _log_db('base maps loaded=%d' % _BASE_COUNT)
    hawg_n = 0
    for path in _extra_paths('hawg_positions.json'):
        hawg = _read_json(path)
        if not isinstance(hawg, dict) or not hawg.get('entries'):
            continue
        for entry in hawg.get('entries') or []:
            if isinstance(entry, dict):
                _merge_entry_into_db(db, entry, replace=False)
                hawg_n += 1
        break
    if hawg_n:
        _log_db('hawg points=%d' % hawg_n)
    user_entries = []
    for path in _user_map_paths():
        data = _read_json(path)
        if not isinstance(data, dict):
            continue
        if isinstance(data.get('entries'), list):
            user_entries = data['entries']
            break
        _merge_nested(db, data)
        break
    if _QA_USER_ENTRIES:
        user_entries = list(user_entries) + list(_QA_USER_ENTRIES)
    for entry in user_entries:
        if isinstance(entry, dict):
            _merge_entry_into_db(db, entry)
    _USER_COUNT = len(user_entries)
    if _USER_COUNT:
        _log_db('user maps loaded=%d' % _USER_COUNT)
    _MAP_DB = db
    return _MAP_DB


def reset_battle():
    global _ACTIVE, _OPENING_DONE, _LAST_EMIT, _LAST_SQUARE, _PHASE, _UPDATE_REASON, _SPAWN_POS
    global _LAST_SAID
    _SPAWN_POS = None
    _LAST_SAID = None
    _BREAK_HOLD.update(reason='', until=-1.0)
    _STICKY.clear()
    _MEM_PICK.clear()
    _SUPPRESS_LOGGED.clear()
    _ACTIVE = None
    _OPENING_DONE = False
    _LAST_EMIT = 0.0
    _LAST_SQUARE = u''
    _PHASE = 'opening'
    _UPDATE_REASON = ''


def _live_map_key():
    try:
        import BigWorld
        from Avatar import PlayerAvatar
        p = BigWorld.player()
        if isinstance(p, PlayerAvatar) and getattr(p, 'arena', None) is not None:
            return map_key_from_arena_type(p.arena.arenaType)
    except Exception:
        pass
    return u''


def _plan_stale(plan):
    """План с другой карты (прошлый бой) — не использовать."""
    if not plan:
        return False
    pm = plan.get('map') or u''
    if pm in (u'', 'generic'):
        return False
    live = _live_map_key()
    if not live:
        return False
    return pm != live


def get_active_plan():
    return _ACTIVE


# rule_id → куда вести на миникарте
_ADVICE_KIND = {
    'battle_low_hp': 'retreat',
    'low_hp': 'retreat',
    'low_hp_alone': 'retreat',
    'battle_alone': 'regroup',
    'alone_on_flank': 'regroup',
    'battle_blind_dmg': 'retreat',
    'blind_damage': 'retreat',
    'no_support': 'retreat',
    'battle_lit': 'cover',
    'battle_stale': 'hold',
    'stale_position': 'hold',
    'battle_no_dmg': 'fireline',
    'idle_too_long': 'fireline',
    'battle_team_spot': 'fireline',
    'battle_tactic_heavy_alone': 'hold',
    'heavy_alone': 'hold',
    'tactical_opening': 'hold',
    'tactical_update': 'hold',
    'ht_tac_go': 'hold',
    'spg_counterbattery_risk': 'relocate',
}


def _player_class(snapshot):
    cls = ((snapshot or {}).get('vehicle_class')
           or (snapshot or {}).get('class') or 'mt').lower()
    if cls in ('at-spg', 'at_spg'):
        return 'td'
    return cls or 'mt'


def _kind_for_rule(rule_id, cls):
    if rule_id and rule_id.startswith('tactical_dynamic_'):
        intent = rule_id[17:]
        if intent in ('fallback_now', 'survival_low_hp', 'break_away'):
            return 'retreat'
        if intent in ('reset_cap', 'defend_base'):
            return 'regroup'
        if intent in ('rotate_flank', 'no_shot_reposition'):
            if cls == 'spg':
                return 'relocate'
            if cls == 'lt':
                return 'scout'
    kind = _ADVICE_KIND.get(rule_id) or 'hold'
    if cls == 'spg':
        if rule_id in (
                'battle_stale', 'stale_position', 'spg_counterbattery_risk',
                'spg_static', 'spg_nodmg', 'spg_static_unlit',
                'battle_no_dmg', 'idle_too_long'):
            return 'relocate'
    if cls == 'lt' and rule_id in (
            'battle_stale', 'stale_position', 'battle_no_dmg', 'idle_too_long'):
        return 'scout'
    return kind


def _current_pos_sq():
    try:
        from gui.mods.smart_guide import tactical_recorder as tr
        pos = tr.get_current_minimap_pos()
        sq = tr.get_current_square()
        return pos, sq or u''
    except Exception:
        return None, u''


def _pos_close(pos_a, pos_b, eps=0.042):
    if not pos_a or not pos_b or len(pos_a) < 2 or len(pos_b) < 2:
        return False
    dx = float(pos_a[0]) - float(pos_b[0])
    dy = float(pos_a[1]) - float(pos_b[1])
    return (dx * dx + dy * dy) <= eps * eps


def _same_target(target_sq, target_pos, cur_sq, cur_pos):
    if target_sq and cur_sq and target_sq.upper() == cur_sq.upper():
        return True
    return _pos_close(target_pos, cur_pos)


def _attractor_xy(snapshot=None):
    """Куда смещать точку. Центр карты нельзя, если там гора/вода (Ласвилль и т.п.)."""
    spawn = _spawn_pos()
    mk = ''
    try:
        mk = get_map_key(snapshot or {}) or ''
    except Exception:
        pass
    try:
        from gui.mods.smart_guide import no_go_zones as ngz
        if ngz.center_forbidden(mk):
            if spawn and len(spawn) >= 2:
                return float(spawn[0]), float(spawn[1])
            return None
    except Exception:
        pass
    return 0.5, 0.5


def _relocate_point(snapshot=None, step_norm=0.075):
    """Соседняя клетка — для САУ после залпа, не текущая точка."""
    try:
        import math
        from gui.mods.smart_guide import tactical_recorder as tr
        cur = tr.get_current_minimap_pos()
        if not cur:
            return None, u''
        row, enemy, role, reload_s = _trait_battle(snapshot)
        lit = (snapshot or {}).get('lit')
        spotted = int((snapshot or {}).get('team_spot') or 0) > 0
        from gui.mods.smart_guide import tank_traits as tt
        creep = (
            row and row.get('cls') == 'lt' and row.get('view') in ('mid', 'far')
            and tt.last_enemy() and lit is False)
        if row and not creep and tt.sit_still(row, lit, spotted, row.get('gun'), reload_s):
            return None, u''
        attr = _attractor_xy(snapshot)
        if creep:
            import BigWorld
            goal = tr._world_to_norm(
                BigWorld.player(), tt.last_enemy()[0], tt.last_enemy()[1])
            step = tt.next_step(cur, goal, 0.05)
            if step:
                attr = step
        if attr is None:
            # центр непроезжий и респа нет — шаг вдоль края, не в гору
            nx = cur[0] + step_norm
            ny = cur[1]
        else:
            cx, cy = attr
            dx, dy = cx - cur[0], cy - cur[1]
            mag = math.sqrt(dx * dx + dy * dy) or 1.0
            nx = cur[0] + (dx / mag) * step_norm
            ny = cur[1] + (dy / mag) * step_norm
        npos = [
            round(max(0.06, min(0.94, nx)), 4),
            round(max(0.06, min(0.94, ny)), 4),
        ]
        mk = get_map_key(snapshot or {}) or ''
        try:
            from gui.mods.smart_guide import no_go_zones as ngz
            if ngz.pos_forbidden(mk, npos):
                npos = [
                    round(max(0.06, min(0.94, cur[0] + step_norm)), 4),
                    round(max(0.06, min(0.94, cur[1])), 4),
                ]
                if ngz.pos_forbidden(mk, npos):
                    return None, u''
        except Exception:
            pass
        sq = tr._square_from_norm(npos)
        if sq == tr.get_current_square():
            npos = [
                round(max(0.06, min(0.94, cur[0] + step_norm)), 4),
                round(max(0.06, min(0.94, cur[1])), 4),
            ]
            sq = tr._square_from_norm(npos)
        if _pos_close(npos, cur):
            return None, u''
        if row and row.get('armor') != 'holds':
            radius, _drop = tt.opening(row, role, enemy)
            bush = _cover_snap(
                npos, row.get('cls'), snapshot, radius=radius, trait_bush=True)
            if not bush:
                return None, u''
            npos, sq = list(bush[0]), bush[1]
        return npos, sq
    except Exception:
        return None, u''


def _plan_no_marker(kind, base=None):
    plan = _advice_plan(u'', [], kind, base)
    plan['marker'] = False
    return plan


_SPAWN_POS = None
# Доля пути от своего респауна к центру карты (нет слота в БД). Только ПТ — у самого респа;
# ТТ/СТ/ЛТ/САУ без точки: «к центру» вслепую = в чистое поле (Мурованка).
_SPAWN_STEP = {'td': 0.20}


def _spawn_pos():
    global _SPAWN_POS
    if _SPAWN_POS is None:
        _SPAWN_POS = _current_pos_sq()[0] or None
    return _SPAWN_POS


def _spawn_waypoint_pos(cls, snapshot=None):
    k = _SPAWN_STEP.get(_normalize_cls(cls))
    if not _spawn_pos() or k is None:
        return []
    x, y = float(_SPAWN_POS[0]), float(_SPAWN_POS[1])
    attr = _attractor_xy(snapshot)
    if attr is None:
        # центр — гора: остаёмся у респа, не шагаем в скалу
        return [round(x, 4), round(y, 4)]
    ax, ay = attr
    npos = [round(max(0.06, min(0.94, x + (ax - x) * k)), 4),
            round(max(0.06, min(0.94, y + (ay - y) * k)), 4)]
    mk = ''
    try:
        mk = get_map_key(snapshot or {}) or ''
    except Exception:
        pass
    try:
        from gui.mods.smart_guide import no_go_zones as ngz
        if ngz.pos_forbidden(mk, npos):
            return [round(x, 4), round(y, 4)]
    except Exception:
        pass
    return npos


def _nondirectional_dynamic_text(intent):
    if intent == 'survival_low_hp':
        return [u'Мало HP \u2014 не светись.', u'Стой за укрытием, стреляй только безопасно.',
                u'Отходить некуда \u2014 держи укрытие рядом.']
    if intent == 'break_away':
        return [u'Уходи из боя!', u'Рви дистанцию, не принимай бой.', u'Уходи к союзникам.']
    if intent == 'fallback_now':
        return [
            u'Фланг проседает.',
            u'Не принимай размен в одиночку.',
            u'Позиция стала опасной — держи укрытие.',
        ]
    if intent in ('reset_cap', 'defend_base'):
        return [
            u'База под угрозой.',
            u'Не отдавай квадрат.',
            u'Играй от укрытия рядом с союзниками.',
        ]
    if intent in ('rotate_flank', 'no_shot_reposition'):
        return [
            u'Позиция не даёт пользы.',
            u'Смени сектор или сыграй от союзника.',
            u'Подстройся под миникарту.',
        ]
    return [u'Оцени миникарту.', u'Подстрой позицию.', u'']


_STICKY = {}


def _sticky(key, fn):
    """Одна точка на весь эпизод (пауза > 10 с — пересчёт): метка не прыгает F6↔G4 каждый тик."""
    try:
        import BigWorld
        now = BigWorld.time()
    except Exception:
        return fn()
    val, t = _STICKY.get(key, (None, -99.0))
    if not 0 <= now - t <= 10.0:
        val = fn()
    if val and (not isinstance(val, tuple) or val[0]):
        _STICKY[key] = (val, now)  # пустую точку не держим — пересчёт на следующем тике
    return val


def unseen_spot(me, seen, foes, steps=(90.0, 130.0), backs=(0.0, 40.0)):
    """Мир (x, z) выезда «откуда не ждут»: вбок от линии, по которой враги тебя видели,
    не ближе к ним, чем сейчас, и не меньше 70 м от места, где видели. → (x, z) или None."""
    import math
    if not foes or not seen:
        return None
    ex = sum(f[0] for f in foes) / float(len(foes))
    ez = sum(f[1] for f in foes) / float(len(foes))
    vx, vz = seen[0] - ex, seen[1] - ez
    vm = math.hypot(vx, vz)
    bx, bz = me[0] - ex, me[1] - ez
    bm = math.hypot(bx, bz)
    if vm < 1.0 or bm < 1.0:
        return None
    ux, uz = -vz / vm, vx / vm
    best = None
    for side in (1.0, -1.0):
        for d in steps:
            for back in backs:
                wx = me[0] + ux * d * side + bx / bm * back
                wz = me[1] + uz * d * side + bz / bm * back
                if math.hypot(wx - seen[0], wz - seen[1]) < 70.0:
                    continue
                if math.hypot(wx - ex, wz - ez) < bm - 20.0:
                    continue  # не к врагам
                cx, cz = wx - ex, wz - ez
                ang = math.acos(max(-1.0, min(1.0, (cx * vx + cz * vz) / (math.hypot(cx, cz) * vm))))
                score = ang - 0.002 * math.hypot(wx - me[0], wz - me[1])
                if best is None or score > best[0]:
                    best = (score, wx, wz)
    return best and (best[1], best[2])


def _unseen_point(snapshot=None):
    """Пропал из засвета: точка выезда с другой стороны (в кусте, не в непроезжей зоне) → (pos, sq)."""
    try:
        import math
        import BigWorld
        from gui.mods.smart_guide import tactical_recorder as tr
        from gui.mods.smart_guide import cover_map
        from gui.mods.smart_guide import no_go_zones as ngz
        from gui.mods.smart_guide.smart_coach import live_features as lf
        p, veh = tr._player_vehicle()
        seen = lf.last_seen_xz()
        if p is None or veh is None or not seen:
            return None, u''
        me = (float(veh.position[0]), float(veh.position[2]))
        foes = []
        for vid, info in (p.arena.vehicles or {}).iteritems():
            if info.get('team') == p.team or not info.get('isAlive', True):
                continue
            ent = BigWorld.entity(vid)
            if ent is not None:
                fx, fz = float(ent.position[0]), float(ent.position[2])
                if math.hypot(fx - me[0], fz - me[1]) <= 700.0:
                    foes.append((fx, fz))
        w = unseen_spot(me, seen, foes)
        if not w:
            return None, u''
        npos = tr._world_to_norm(p, w[0], w[1])
        bush = cover_map.snap(npos, radius=50.0, allow_here=True) if npos else None
        if bush:
            npos = bush
        if not npos or ngz.pos_forbidden(get_map_key(snapshot or {}) or '', npos):
            return None, u''
        return list(npos), tr._square_from_norm(npos)
    except Exception:
        return None, u''


def _ambush_unseen():
    try:
        from gui.mods.smart_guide import cover_map
        return bool(cover_map.LAST_AMBUSH_UNSEEN)
    except Exception:
        return False


def _cap_ambush_point():
    """Куст сбоку от своей базы под захватом → (pos, sq) или None; один на весь захват."""
    try:
        from gui.mods.smart_guide import cover_map, tactical_recorder as tr

        def pick():
            pos = cover_map.ambush_base()
            return pos and (list(pos), tr._square_from_norm(pos))
        return _sticky('ambush', pick)
    except Exception:
        return None


def ensure_dynamic_marker(plan, snapshot=None):
    """Динамический откат/смещение — маркер или безопасный текст без «откатись на сектор»."""
    if not plan or not plan.get('dynamic_intent'):
        return plan
    pos = plan.get('target_pos') or []
    sq = plan.get('target_square') or u''
    intent = plan.get('dynamic_intent')
    snapshot = snapshot or {}
    # Свой захват их базы: не тащи метку на середину / «к своим» / откат с круга.
    ally_cap = bool(snapshot.get('ally_base_capturing')) or int(
        snapshot.get('ally_capture_points') or 0) > 0
    enemy_cap = bool(snapshot.get('enemy_base_capturing'))
    if (intent == 'hold_cap' or (ally_cap and not enemy_cap and intent in (
            'break_away', 'fallback_now', 'survival_low_hp', 'rotate_flank',
            'unseen_reposition', 'no_shot_reposition', 'hold_corner', 'endgame_survive'))):
        out = dict(plan)
        out['marker'] = False
        out['target_square'] = u''
        out['target_pos'] = []
        out['movement_blocked'] = True
        out['confidence'] = max(int(out.get('confidence', 70) or 70), 78)
        if intent == 'hold_cap' or not (out.get('text') or []):
            try:
                from gui.mods.smart_guide.smart_coach import dynamic_intents as di
                out['text'] = di.build_dynamic_text('hold_cap', snapshot)
                out['dynamic_intent'] = 'hold_cap'
            except Exception:
                out['text'] = [
                    u'Идёт захват их базы — оставайся в круге.',
                    u'Не бросай круг ради середины карты.',
                    u'Размен и отъезд с круга сейчас вредят таймеру.',
                ]
        return out
    ambush = intent in ('reset_cap', 'defend_base') and _cap_ambush_point()
    if sq and len(pos) >= 2 and not ambush:
        plan['marker'] = True
        return plan
    if ambush:
        pos, sq = ambush
    elif intent in ('fallback_now', 'survival_low_hp', 'reset_cap', 'defend_base'):
        def pick_safe():
            r = _ally_rally_point(snapshot)
            return r if r[0] else _retreat_point(snapshot)
        # откат: фиксируем точку, иначе прыгает к союзнику через озеро (Фьорды H1)
        pos, sq = (_sticky(intent, pick_safe) if intent in ('fallback_now', 'survival_low_hp')
                   else pick_safe())
    elif intent in ('rotate_flank', 'no_shot_reposition'):
        pos, sq = _relocate_point(snapshot)
    elif intent == 'unseen_reposition':
        pos, sq = _sticky('unseen', lambda: _unseen_point(snapshot))
    elif intent == 'break_away':
        # один на фланге — к союзникам (в другую сторону); перевес врагов — подальше от них
        order = [lambda: _ally_rally_point(snapshot),
                 lambda: _retreat_point(snapshot, 220.0)]
        to_ally = plan.get('reason') in ('alone_flank', 'flank_broken', 'flank_outnumbered')
        if not to_ally:
            order.reverse()

        def pick():
            r = order[0]()
            return r if r[0] else order[1]()
        pos, sq = _sticky('break_away_' + ('ally' if to_ally else 'away'), pick)
    else:
        return plan
    cls = plan.get('vehicle_class') or _vehicle_cls(snapshot)
    c = not ambush and intent != 'unseen_reposition' and _cover_snap(pos, cls, snapshot)
    if c and intent == 'break_away' and not _farther_from_me(c[0], pos):
        c = None  # куст ближе к себе (и к врагам) — не тянем точку назад
    if c and _same_target(c[1], c[0], *_current_pos_sq()[::-1]):
        c = None  # куст в моём же квадрате
    if c:
        pos, sq = c
    if intent in ('fallback_now', 'survival_low_hp', 'break_away') and sq \
            and sq.upper() == (_current_pos_sq()[1] or u'').upper():
        pos, sq = None, u''  # «откат на A2», стоя в A2 — бессмыслица: без метки
    out = dict(plan)
    if not pos or len(pos) < 2:
        out['marker'] = False
        out['target_square'] = u''
        out['target_pos'] = []
        out['text'] = _nondirectional_dynamic_text(intent)
        keep = {'break_away': u'Уходи к союзникам.', 'defend_base': u'Возвращайся к базе.',
                'unseen_reposition': u'Выезжай с другой стороны.'}.get(intent)
        if keep and plan.get('reason') in ('alone_flank', 'flank_outnumbered', 'flank_broken',
                                          'flank_broken_base', 'lost_spotting') \
                and len(plan.get('text') or []) >= 2:
            out['text'] = list(plan['text'][:2]) + [keep]  # без точки — но причина остаётся понятной
        out['movement_blocked'] = True
        out['confidence'] = min(int(out.get('confidence', 58) or 58), 52)
        return out
    out['target_square'] = sq
    out['target_pos'] = list(pos)
    out['marker'] = True
    out['generic'] = False
    out['movement_blocked'] = False
    out['confidence'] = max(int(out.get('confidence', 58) or 58), 72)
    text = list(out.get('text') or [])
    if ambush and plan.get('reason') == 'flank_broken_base':
        text[2:] = [u'Держи %s — куст у нашей базы.' % sq]  # прорыв, захвата ещё нет
    elif ambush:
        tgt = snapshot.get('cap_target')
        text = [(u'Базу захватывают \u2014 сбивай с %s: он на базе дольше всех.' % tgt) if tgt
                else u'Базу захватывают \u2014 любое попадание сбивает захват.',
                (u'Подсвети их из куста %s \u2014 оттуда не ждут.' if _normalize_cls(cls) == 'lt'
                 else u'Бей из куста %s \u2014 оттуда не ждут.') % sq,
                u'Тебя видели с другой стороны \u2014 отсюда не ждут.' if _ambush_unseen()
                else u'Не заезжай в круг по прямой \u2014 там ждут.']
    elif intent == 'fallback_now' and len(text) >= 3:
        text[2] = u'Откатись на %s и держи укрытие.' % sq
    elif intent == 'survival_low_hp' and len(text) >= 1:
        while len(text) < 3:
            text.append(u'')
        text[2] = u'Откат на %s — точка на миникарте.' % sq
    elif intent in ('reset_cap', 'defend_base') and len(text) >= 3:
        text[2] = (u'Иди на %s.' if intent == 'reset_cap' else u'Держи %s.') % sq
    elif intent in ('rotate_flank', 'no_shot_reposition') and len(text) >= 3:
        text[2] = u'Сместись на %s.' % sq
    elif intent == 'unseen_reposition' and len(text) >= 3:
        text[2] = u'Выезжай с %s \u2014 оттуда не ждут.' % sq
    elif intent == 'break_away' and len(text) >= 3:
        text[2] = u'Уходи на %s \u2014 точка на миникарте.' % sq
    if c and cls == 'ht' and intent != 'break_away' and not ambush and len(text) >= 2:
        text[1] = u'Врагов много \u2014 уйди в куст, засветят позже.'
    out['text'] = text
    try:
        from gui.mods.smart_guide import no_go_zones as ngz
        out = ngz.sanitize_plan(out, out.get('map') or get_map_key(snapshot) or '')
    except Exception:
        pass
    return out


def _norm_from_square(sq):
    """A1..K0 (сетка клиента) → нормализованные координаты миникарты (центр клетки)."""
    if not sq or len(sq) != 2 or not sq[1].isdigit() or sq[0].upper() not in 'ABCDEFGHJK':
        return None
    row = 'ABCDEFGHJK'.index(sq[0].upper())
    col = (int(sq[1]) - 1) % 10
    return [round((col + 0.5) / 10.0, 4), round((row + 0.5) / 10.0, 4)]


def _farther_from_me(new_pos, old_pos):
    try:
        from gui.mods.smart_guide import tactical_recorder as tr
        cur = tr.get_current_minimap_pos()
    except Exception:
        cur = None
    if not cur or not old_pos:
        return False
    d = lambda p: (p[0] - cur[0]) ** 2 + (p[1] - cur[1]) ** 2
    return d(new_pos) >= d(old_pos)


def _ht_pressed(snapshot):
    """ТТ против >= 2 врагов рядом — тоже прячется (засветят позже)."""
    s = snapshot or {}
    live = s.get('live') if isinstance(s.get('live'), dict) else s
    return int(live.get('enemies_near') or 0) >= 2


def commit_light_direction(plan, snapshot):
    """Светляк не остаётся у респа: точка по выбранному направлению, не ближе 180 м."""
    if not plan or plan.get('vehicle_class') != 'lt' or not plan.get('target_pos'):
        return plan
    try:
        import BigWorld
        from gui.mods.smart_guide import tactical_recorder as tr
        p = BigWorld.player()
        bbox = tr._arena_bbox(p.arena)
        me = tr.get_current_minimap_pos() or _spawn_pos()
        if not bbox or not me or len(me) < 2:
            return plan
        span = max(float(bbox[2] - bbox[0]), 1.0)
        leave = 180.0 / span
        goal = plan['target_pos']
        dx = float(goal[0]) - float(me[0])
        dy = float(goal[1]) - float(me[1])
        dist = (dx * dx + dy * dy) ** 0.5
        if dist < 1e-4:
            return plan
        if dist < leave:
            scale = leave / dist
            goal = [
                round(max(0.06, min(0.94, float(me[0]) + dx * scale)), 4),
                round(max(0.06, min(0.94, float(me[1]) + dy * scale)), 4),
            ]
        bush = _cover_snap(goal, 'lt', snapshot, radius=80.0, allow_here=True, trait_bush=True)
        if not bush:
            return plan
        bx = float(bush[0][0]) - float(me[0])
        by = float(bush[0][1]) - float(me[1])
        if (bx * bx + by * by) ** 0.5 < leave * 0.75:
            return plan
        old = plan.get('target_square')
        plan['target_pos'] = list(bush[0])
        plan['target_square'] = bush[1]
        plan['marker'] = True
        if old and old != bush[1] and plan.get('text'):
            plan['text'] = [l.replace(old, bush[1]) for l in plan['text']]
        return plan
    except Exception:
        return plan


def _trait_battle(snapshot):
    """Строка своего танка, картина врагов и роль. Нет контекста боя — пусто."""
    try:
        from gui.mods.smart_guide import tank_traits as tt
        from gui.mods.smart_guide.smart_coach import coach_runtime
        ctx = getattr(coach_runtime, '_tactic_ctx', {}) or {}
        name = ctx.get('own_name') or ''
        role = ''
        pr = ctx.get('player_role') or {}
        if isinstance(pr, dict):
            role = pr.get('role') or ''
        return tt.row_for(name), ctx.get('enemy_traits') or {}, role, ctx.get('base_reload')
    except Exception:
        return None, {}, '', None


def _cover_snap(pos, cls, snapshot=None, radius=None, allow_here=False, trait_bush=False):
    """ПТ/ЛТ/СТ/САУ (ТТ под давлением или по строке танка): точку — в ближайший плотный куст → (pos, sq) или None."""
    if cls == 'ht' and (_ht_pressed(snapshot) or trait_bush):
        cls = 'mt'
    if cls not in ('td', 'lt', 'mt', 'spg') or not pos or len(pos) < 2:
        return None
    try:
        from gui.mods.smart_guide import cover_map
        from gui.mods.smart_guide import tactical_recorder as tr
        cpos = cover_map.snap(pos, radius=radius, allow_here=allow_here)
        return (cpos, tr._square_from_norm(cpos)) if cpos else None
    except Exception:
        return None


def _advice_plan(sq, pos, kind, base=None, snapshot=None):
    plan = dict(base or {})
    pos = list(pos) if pos else []
    if (not pos or len(pos) < 2) and sq:
        pos = _norm_from_square(sq) or []
    c = _cover_snap(pos, plan.get('vehicle_class') or _vehicle_cls(snapshot), snapshot)
    if c and not _same_target(c[1], c[0], *_current_pos_sq()[::-1]):
        pos, sq = c  # куст в моём же квадрате — не «откат на A2», оставляем исходную точку
    if not sq and pos and len(pos) >= 2:
        try:
            from gui.mods.smart_guide import tactical_recorder as tr
            sq = tr._square_from_norm(pos)
        except Exception:
            pass
    plan['target_square'] = sq or u''
    plan['target_pos'] = pos
    plan['advice_kind'] = kind
    plan['marker'] = bool(pos and len(pos) >= 2)
    plan['phase'] = kind
    try:
        from gui.mods.smart_guide import no_go_zones as ngz
        mk = plan.get('map') or get_map_key(snapshot or {}) or ''
        plan = ngz.sanitize_plan(plan, mk)
    except Exception:
        pass
    return plan


def _retreat_point(snapshot=None, dist=130.0):
    """Откат от ближайших врагов на dist м (не wotstat fallback / opening)."""
    try:
        import BigWorld
        import math
        from gui.mods.smart_guide import tactical_recorder as tr
        p, veh = tr._player_vehicle()
        if p is None or veh is None:
            return None, u''
        cur = tr.get_current_minimap_pos()
        if not cur:
            return None, u''
        my_id = getattr(p, 'playerVehicleID', None)
        my_team = (p.arena.vehicles or {}).get(my_id, {}).get('team')
        my_pos = veh.position
        ex, ez, n_en = 0.0, 0.0, 0
        for vid, vinfo in (p.arena.vehicles or {}).iteritems():
            if not isinstance(vinfo, dict) or vinfo.get('team') == my_team:
                continue
            if vinfo.get('isAlive') is False:
                continue
            ent = BigWorld.entity(vid)
            if ent is None:
                continue
            pos = ent.position
            dx = pos[0] - my_pos[0]
            dz = pos[2] - my_pos[2]
            d2 = dx * dx + dz * dz
            if d2 < 400.0:
                continue
            w = 1.0 / max(d2, 3600.0)
            ex += dx * w
            ez += dz * w
            n_en += 1
        if n_en > 0:
            mag = math.sqrt(ex * ex + ez * ez) or 1.0
            wx = my_pos[0] - (ex / mag) * dist
            wz = my_pos[2] - (ez / mag) * dist
            npos = tr._world_to_norm(p, wx, wz)
        else:
            # Не к центру карты: на Ласвилле/Рудниках центр = гора без проезда.
            ax, ay = _attractor_xy(snapshot) or (None, None)
            nx, ny = cur[0], cur[1]
            if ax is None:
                return None, u''
            rx = nx + (ax - nx) * 0.42
            ry = ny + (ay - ny) * 0.42
            npos = [round(rx, 4), round(ry, 4)]
        if not npos:
            return None, u''
        mk = get_map_key(snapshot or {}) or ''
        try:
            from gui.mods.smart_guide import no_go_zones as ngz
            if ngz.pos_forbidden(mk, npos):
                return None, u''
        except Exception:
            pass
        return npos, tr._square_from_norm(npos)
    except Exception:
        return None, u''


def _ally_rally_point(snapshot=None):
    """Точка между игроком и ближайшим союзником → квадрат отката (не через воду/гору)."""
    try:
        import BigWorld
        from Avatar import PlayerAvatar
        from gui.mods.smart_guide import tactical_recorder as tr
        from gui.mods.smart_guide import no_go_zones as ngz
        p = BigWorld.player()
        if not isinstance(p, PlayerAvatar):
            return None, u''
        veh = p.getVehicleAttached()
        arena = getattr(p, 'arena', None)
        if veh is None or arena is None:
            return None, u''
        my_id = getattr(p, 'playerVehicleID', None)
        info = (arena.vehicles or {}).get(my_id) or {}
        my_team = info.get('team')
        my_pos = veh.position
        mk = get_map_key(snapshot or {}) or ''
        cands = []
        for vid, vinfo in (arena.vehicles or {}).iteritems():
            if vid == my_id or not isinstance(vinfo, dict):
                continue
            if vinfo.get('team') != my_team or vinfo.get('isAlive') is False:
                continue
            ent = BigWorld.entity(vid)
            if ent is None:
                continue
            pos = ent.position
            d = (pos[0] - my_pos[0]) ** 2 + (pos[2] - my_pos[2]) ** 2
            if d > 100.0:
                cands.append((d, pos))
        cands.sort()
        for _, best in cands:
            wx = my_pos[0] + (best[0] - my_pos[0]) * 0.55
            wz = my_pos[2] + (best[2] - my_pos[2]) * 0.55
            npos = tr._world_to_norm(p, wx, wz)
            if npos and not ngz.pos_forbidden(mk, npos):
                return npos, tr._square_from_norm(npos)
        return None, u''
    except Exception:
        return None, u''


_WITH_TEAM_R = 260.0
_BLIND_RULES = ('battle_blind_dmg', 'blind_damage', 'no_support')


def _allies_within(radius):
    """Живые союзники ближе radius м (по сущностям в бою)."""
    try:
        import BigWorld
        p = BigWorld.player()
        veh = p.getVehicleAttached()
        my_id = getattr(p, 'playerVehicleID', None)
        team = ((p.arena.vehicles or {}).get(my_id) or {}).get('team')
        n = 0
        for vid, info in (p.arena.vehicles or {}).iteritems():
            if vid == my_id or info.get('team') != team or info.get('isAlive') is False:
                continue
            ent = BigWorld.entity(vid)
            if ent is None:
                continue
            dx, dz = ent.position[0] - veh.position[0], ent.position[2] - veh.position[2]
            if dx * dx + dz * dz <= radius * radius:
                n += 1
        return n
    except Exception:
        return 0


def plan_for_advice(rule_id, snapshot=None):
    """План точки на миникарте под боевой совет.

    Не ставит маркер на клетку, где уже стоишь (особенно САУ).
    """
    snapshot = snapshot or {}
    cls = _player_class(snapshot)
    kind = _kind_for_rule(rule_id, cls)
    active = get_active_plan() or {}
    if rule_id in _BLIND_RULES and kind == 'retreat' and _allies_within(_WITH_TEAM_R) >= 2:
        # урон без засвета, а своя команда рядом и давит: «смени куст», без метки назад в тыл
        return _plan_no_marker(kind, active)
    if rule_id and rule_id.startswith('tactical_dynamic_'):
        intent = rule_id[17:]
        if active.get('dynamic_intent') == intent:
            active = ensure_dynamic_marker(active, snapshot)
    if _plan_stale(active):
        if _audit():
            _log('plan_for_advice stale map=%s sq=%s' % (
                active.get('map'), active.get('target_square')))
        active = {}
    if active.get('dynamic_intent') == 'break_away' and active.get('marker') and active.get('target_square'):
        return active  # метка «уходи» = квадрат в CoachBox; refresh не пересчитывает точку
    cur_pos, cur_sq = _current_pos_sq()

    def _emit(sq, pos, k, base=None):
        if _same_target(sq, pos, cur_sq, cur_pos):
            if cls == 'spg' or k == 'relocate':
                pos, sq = _relocate_point(snapshot)
                k = 'relocate'
            elif k in ('retreat', 'regroup', 'cover'):
                pos, sq = _retreat_point(snapshot)
            else:
                return _plan_no_marker(k, base or active)
        if not pos or len(pos) < 2:
            return _plan_no_marker(k, base or active)
        return _advice_plan(sq, pos, k, base or active, snapshot)

    if kind == 'relocate':
        pos, sq = _relocate_point(snapshot)
        if pos:
            return _emit(sq, pos, kind, active)
        fb_sq = active.get('fallback_square') or u''
        fb_pos = active.get('fallback_pos') or []
        if fb_sq and not _same_target(fb_sq, fb_pos, cur_sq, cur_pos):
            return _advice_plan(fb_sq, fb_pos, kind, active)
        return _plan_no_marker(kind, active)

    if kind == 'scout':
        pos, sq = _relocate_point(snapshot, step_norm=0.09)
        if pos:
            return _emit(sq, pos, kind, active)
        return _plan_no_marker(kind, active)

    if kind in ('retreat', 'regroup', 'cover'):
        pos, sq = _ally_rally_point(snapshot)
        if pos and sq:
            return _emit(sq, pos, kind, active)
        pos, sq = _retreat_point(snapshot)
        if pos and sq:
            return _emit(sq, pos, kind, active)
        return _plan_no_marker(kind, active)

    sq = active.get('target_square') or u''
    pos = active.get('target_pos') or []
    if sq or pos:
        if not _same_target(sq, pos, cur_sq, cur_pos):
            return _advice_plan(sq, pos, kind, active)
        if cls == 'spg':
            pos, sq = _relocate_point(snapshot)
            if pos:
                return _advice_plan(sq, pos, 'relocate', active)
    return _plan_no_marker(kind, active)


def inject_square_into_advice(msg, plan):
    """Вшивает квадрат в текст совета (последняя строка карточки)."""
    if not plan:
        return msg
    sq = plan.get('target_square') or u''
    if not sq:
        return msg
    kind = plan.get('advice_kind') or 'hold'
    lines = {
        'retreat': u'Откат на %s — точка на миникарте.',
        'regroup': u'К союзникам на %s — точка на миникарте.',
        'cover': u'Укрытие у %s — точка на миникарте.',
        'hold': u'Держи %s — точка на миникарте.',
        'fireline': u'Работай с %s — точка на миникарте.',
        'relocate': u'Смени клетку на %s — точка на миникарте.',
        'scout': u'Свет или фланг — точка %s.',
    }
    line = lines.get(kind, u'Точка: %s.') % sq
    parts = [p for p in (msg or u'').split(u'\n') if p.strip()]
    if len(parts) >= 3:
        parts[2] = line
    elif parts:
        parts.append(line)
    else:
        parts = [line]
    return u'\n'.join(parts)


def _arena_slug(low):
    if not low:
        return u''
    s = low.replace('\\', '/')
    if '/' in s:
        s = s.rsplit('/', 1)[-1]
    parts = s.split('_')
    while parts and parts[0].isdigit():
        parts.pop(0)
    return u'_'.join(parts) if parts else u''


def _ascii_slug(s):
    slug = _arena_slug(s)
    if slug and all(ord(c) < 128 for c in slug):
        return slug
    return u''


def _key_from_arena_string(raw):
    low = unicode(raw or '').lower()
    if not low:
        return u''
    for key, hints in _MAP_HINTS:
        for h in hints:
            if h in low:
                return key
    return _ascii_slug(low)


def _arena_id_strings(ctx):
    if isinstance(ctx, dict):
        live = ctx
    else:
        live = getattr(ctx, 'live', None) or {}
    if not isinstance(live, dict):
        live = {}
    out = []
    for k in ('arena_geometry', 'geometry_name', 'geometryName'):
        v = live.get(k)
        if v:
            out.append(unicode(v))
            break
    for k in ('map', 'arena_name'):
        v = live.get(k)
        if v:
            out.append(unicode(v))
    return out


def _map_is_known(map_key):
    if not map_key or map_key == 'generic':
        return False
    db = _load_maps()
    return isinstance(db, dict) and map_key in db


def normalize_map_key(key):
    if not key:
        return u''
    return get_map_key({'map': unicode(key)})


def map_key_from_arena_type(at):
    if at is None:
        return u''
    geo = unicode(getattr(at, 'geometryName', '') or getattr(at, 'geometryID', '') or '')
    disp = unicode(getattr(at, 'name', '') or '')
    return get_map_key({'arena_geometry': geo, 'arena_name': disp})


def get_map_key(ctx):
    for raw in _arena_id_strings(ctx):
        key = _key_from_arena_string(raw)
        if key:
            return key
    return u''


def get_spawn_side(ctx):
    if isinstance(ctx, dict):
        side = ctx.get('spawn_side')
        if side:
            return side
        live = ctx
    else:
        live = getattr(ctx, 'live', None) or {}
        side = live.get('spawn_side')
        if side:
            return side
    try:
        import BigWorld
        from gui.mods.smart_guide import tactical_recorder as tr
        p = BigWorld.player()
        veh = p.getVehicleAttached() if p is not None else None
        if veh is None:
            return 'north'
        bbox = tr._arena_bbox(p.arena)
        if bbox is None:
            return 'north'
        min_x, min_z, max_x, max_z = bbox
        cz = (min_z + max_z) / 2.0
        return 'north' if float(veh.position[2]) > cz else 'south'
    except Exception:
        return 'north'


def _entry_class_safe(entry, cls):
    """Слот только при совпадении класса техники (роль/класс обязательны)."""
    if not entry or cls == 'unknown':
        return False
    esub = entry.get('subrole') or ''
    if esub and not _subrole_matches_class(esub, cls):
        return False
    ecls = _normalize_cls(entry.get('vehicle_class') or '')
    if ecls in ('', 'unknown', 'generic'):
        return False
    return ecls == cls


def _subrole_lookup_keys(subrole, cls=None):
    if not subrole or subrole == 'generic':
        keys = ()
    elif subrole in _SUBROLE_LOOKUP_ALIASES:
        keys = _SUBROLE_LOOKUP_ALIASES[subrole]
    elif subrole.startswith('td_'):
        keys = (subrole, 'td_sniper')
    else:
        keys = (subrole,)
    if cls and cls != 'unknown':
        keys = tuple(k for k in keys if _subrole_matches_class(k, cls))
        if not keys:
            d = _default_subrole(cls)
            keys = (d,) if d and d != 'generic' else ()
    return keys


def get_vehicle_tactical_role(snapshot):
    cls = _vehicle_cls(snapshot)
    sub = snapshot.get('vehicle_subrole') or ''
    if sub and sub not in _GENERIC_CLASS_ROLES and _subrole_matches_class(sub, cls):
        return sub
    role = snapshot.get('role')
    if isinstance(role, dict):
        r = role.get('role')
        if r and r not in _GENERIC_CLASS_ROLES and _subrole_matches_class(r, cls):
            return r
    elif isinstance(role, basestring) and role not in _GENERIC_CLASS_ROLES:
        if _subrole_matches_class(role, cls):
            return role
    if isinstance(role, basestring) and role.startswith('td_') and cls == 'td':
        return role
    if cls == 'td':
        return 'td_sniper'
    return _default_subrole(cls)


def resolve_tactical_subrole(snapshot, veh=None):
    """Каноническая подроль для записи/поиска: класс + роль внутри класса."""
    snap = snapshot or {}
    cls = _vehicle_cls(snap)
    sub = snap.get('vehicle_subrole') or ''
    if sub and sub not in _GENERIC_CLASS_ROLES and _subrole_matches_class(sub, cls):
        return sub
    if cls == 'td':
        try:
            from gui.mods.smart_guide.vehicle_subrole import detect_vehicle_subrole
            rp = snap.get('role_profile') or {}
            if not rp:
                role = snap.get('role')
                if isinstance(role, dict):
                    rp = role
            sub, conf, _ = detect_vehicle_subrole(
                cls, rp, snap.get('tank') or snap.get('vehicle_name'), None)
            if sub and conf >= 70:
                return sub
        except Exception:
            pass
    if veh is not None:
        try:
            from gui.mods.smart_guide.smart_coach.tactics.tank_roles import (
                get_vehicle_role, vehicle_info_from_entity)
            vi = vehicle_info_from_entity(veh)
            if vi:
                r = get_vehicle_role(vi).get('role')
                if r and r not in _GENERIC_CLASS_ROLES and _subrole_matches_class(r, cls):
                    return r
        except Exception:
            pass
    return get_vehicle_tactical_role(snap) or 'generic'


def _battle_phase(snapshot):
    t = int(snapshot.get('battle_time') or snapshot.get('battle_elapsed') or 0)
    allies = snapshot.get('allies_alive_total')
    enemies = snapshot.get('enemy_alive_total')
    if allies is not None and enemies is not None:
        if int(allies or 0) <= 3 and int(enemies or 0) <= 3 and t >= 240:
            return 'endgame'
    if t < 90:
        return 'opening'
    if t < 300:
        return 'mid'
    if t < 480:
        return 'late'
    return 'endgame'


def _role_label(subrole):
    return _ROLE_LABELS.get(subrole, subrole or u'Танк')


def _dist2(a, b):
    return (float(a[0]) - float(b[0])) ** 2 + (float(a[1]) - float(b[1])) ** 2


def _own_base_ok(pos, home):
    """Точка ближе к своему респауну, чем к зеркальному (вражеской базе). Подпись стороны в БД не важна."""
    if not home:
        return True
    if not pos or len(pos) < 2:
        return False
    return _dist2(pos, home) <= _dist2(pos, (1.0 - float(home[0]), 1.0 - float(home[1])))


MIN_START_M = 150.0  # стартовая метка — реальная цель, а не точка прямо перед танком


def _arena_size_m():
    try:
        import BigWorld
        from gui.mods.smart_guide import tactical_recorder as tr
        bbox = tr._arena_bbox(BigWorld.player().arena)
        if bbox:
            return max(bbox[2] - bbox[0], 1.0), max(bbox[3] - bbox[1], 1.0)
    except Exception:
        pass
    return 1000.0, 1000.0


def _start_min_norm():
    return MIN_START_M / _arena_size_m()[0]


def _cell_rc(pos):
    return min(9, max(0, int(float(pos[1]) * 10.0))), min(9, max(0, int(float(pos[0]) * 10.0)))


def _near_start(pos, home=None):
    """→ метры до точки, если она «прямо перед танком» (ближе MIN_START_M или та же/соседняя
    клетка от места старта), иначе None."""
    home = home or _spawn_pos()
    if not home or not pos or len(pos) < 2:
        return None
    w, h = _arena_size_m()
    dist = ((float(pos[0]) - float(home[0])) ** 2 * w * w
            + (float(pos[1]) - float(home[1])) ** 2 * h * h) ** 0.5
    a, b = _cell_rc(pos), _cell_rc(home)
    if dist < MIN_START_M or (abs(a[0] - b[0]) <= 1 and abs(a[1] - b[1]) <= 1):
        return dist
    return None


_SRC_W = {'manual': 6, 'hand': 4, 'base': 3, 'wotstat': 2, 'hawg': 2}


def _rc_sq(sq):
    if not sq or len(sq) != 2 or sq[0] not in _ROWS_SQ or not sq[1].isdigit():
        return None
    return _ROWS_SQ.index(sq[0]), (int(sq[1]) - 1) % 10


def _player_row():
    """Досье снятого мода советника: выживание на этом танке, если боёв уже хватает."""
    global _TANK_FILE
    if _TANK_FILE is None:
        _TANK_FILE = False
        try:
            cwd = os.getcwd()
            data = _read_json(os.path.join(
                cwd, 'res_mods', 'configs', 'wormuzz', 'tank_progress.json'))
            if isinstance(data, dict) and isinstance(data.get('tanks'), dict):
                _TANK_FILE = data.get('tanks')
        except Exception:
            pass
    tanks = _TANK_FILE or {}
    if not tanks:
        return None
    veh = None
    try:
        from gui.mods.smart_guide.smart_coach import coach_memory as cm
        veh = (getattr(cm, '_live', None) or {}).get('veh')
    except Exception:
        veh = None
    if not veh:
        return None
    row = tanks.get(str(int(veh)))
    if not isinstance(row, dict):
        return None
    try:
        if int(row.get('battles') or 0) < 12:
            return None
    except Exception:
        return None
    return row


def _fragile_row(row):
    if not row:
        return False
    try:
        return int(row.get('battles') or 0) >= 12 and float(row.get('survival_rate') or 100) < 30.0
    except Exception:
        return False


def _score_slots(slots, home=None, row=None):
    """Одинаковая клетка у двух архивов бьёт одну импортированную. Своя записанная точка сильнее.

    Танк, на котором часто не доживают, среди чужих точек берёт ближнюю. Готовую точку базы не сдвигает.
    """
    groups = {}
    for e in slots or []:
        sq = e.get('square') or u''
        if _rc_sq(sq) is None:
            continue
        g = groups.get(sq)
        if g is None:
            g = {'sq': sq, 'srcs': {}, 'entry': e}
            groups[sq] = g
        src = _entry_src(e)
        g['srcs'][src] = _SRC_W.get(src, 1)
        if (_SRC_W.get(src, 0) > _SRC_W.get(_entry_src(g['entry']), 0)
                or e.get('hold') or e.get('fireline_to') or e.get('fallback')):
            if _SRC_W.get(src, 0) >= _SRC_W.get(_entry_src(g['entry']), 0):
                g['entry'] = e
    if not groups:
        return None
    ranked = []
    for sq, g in groups.iteritems():
        score = sum(g['srcs'].itervalues())
        rc = _rc_sq(sq)
        if ('hawg' in g['srcs']) != ('wotstat' in g['srcs']):
            want = 'wotstat' if 'hawg' in g['srcs'] else 'hawg'
            for other, og in groups.iteritems():
                if want not in og['srcs']:
                    continue
                orc = _rc_sq(other)
                if orc and max(abs(rc[0] - orc[0]), abs(rc[1] - orc[1])) == 1:
                    score += 1
                    break
        ranked.append((score, g))
    best = max(s for s, g in ranked)
    fragile = _fragile_row(row)
    curated = False
    for g in groups.itervalues():
        if g['srcs'].get('hand') or g['srcs'].get('base') or g['srcs'].get('manual'):
            curated = True
            break
    pool = [(s, g) for s, g in ranked if s == best or (fragile and home and not curated)]

    def _key(item):
        s, g = item
        srcs = g['srcs']
        pos = g['entry'].get('pos') or []
        dist = _dist2(pos, home) if home and len(pos) >= 2 else 0.0
        if fragile and home and not curated:
            return (dist, -s, g['sq'])
        hand = 1 if (srcs.get('hand') or srcs.get('manual')) else 0
        base = 1 if srcs.get('base') else 0
        return (-hand, -base, -len(srcs), dist, g['sq'])

    pool.sort(key=_key)
    entry = dict(pool[0][1]['entry'])
    if fragile and row:
        try:
            entry['note'] = (
                u'На этом танке %d боёв, выживаешь в %d%% — не вкатывайся первым.'
                % (int(row.get('battles') or 0), int(round(float(row.get('survival_rate') or 0)))))
        except Exception:
            pass
    return entry


def _pick_map_entry(map_key, spawn, subrole, phase, cls=None):
    """Точка старта: своя база, потом согласие архивов. Ближняя к танку — только если другой нет."""
    cls = cls or _vehicle_cls({'vehicle_subrole': subrole})
    if cls == 'unknown':
        return None
    m = _load_maps().get(map_key) or {}
    home = _spawn_pos()
    sides = list(m.keys()) if home else [spawn]
    keys = [k for k in _subrole_lookup_keys(subrole, cls) if _subrole_matches_class(k, cls)]
    same_cls = [k for k, c in _SUBROLE_CLASS.items() if c == cls and k not in keys]
    tiers = [keys, same_cls]
    if cls not in ('ht', 'spg'):
        tiers.append(('generic',))

    def _gather(tier_keys, archive):
        found = []
        near_slot = None
        for side in sides:
            for sk in tier_keys:
                blk = (m.get(side) or {}).get(sk) or {}
                for e in blk.get(phase) or blk.get('opening') or []:
                    ecls = _normalize_cls(e.get('vehicle_class') or '')
                    if ecls not in ('', 'unknown', 'generic') and ecls != cls:
                        continue
                    if not e.get('pos') or not _own_base_ok(e.get('pos'), home):
                        continue
                    is_arch = _entry_src(e) in ('hawg', 'wotstat')
                    if archive != is_arch:
                        continue
                    slot = dict(e)
                    slot['subrole'], slot['vehicle_class'] = sk, cls
                    if _near_start(e.get('pos'), home) is not None:
                        if near_slot is None:
                            slot['near_spawn'] = True
                            near_slot = slot
                        continue
                    found.append(slot)
        return found, near_slot

    near = None
    curated = []
    for tier in tiers:
        found, near_slot = _gather(tier, False)
        if near is None and near_slot is not None:
            near = near_slot
        if found:
            curated = found
            break
    class_keys = []
    for tier in tiers:
        class_keys.extend(list(tier))
    archives, near_arc = _gather(class_keys, True)
    if near is None:
        near = near_arc
    if curated or archives:
        picked = _score_slots(list(curated) + list(archives), home, _player_row())
        if picked:
            return picked
    return near


def _hold_base_plan(plan, cls, entry=None, dist=None):
    """Точка у самого респа → без метки «прямо перед танком»: ПТ/САУ — «стой у базы», остальным — текст класса."""
    out = dict(plan)
    label = _role_label(out.get('subrole'))
    if cls in ('td', 'spg'):
        aim = (entry or {}).get('fireline_to') or out.get('fireline_to') or u''
        hold = (entry or {}).get('hold') or out.get('hold_sector') or u''
        lines = [u'%s: стой у базы на второй линии.' % label]
        if aim:
            lines.append(u'Держи прострел на %s.' % aim)
        elif hold:
            lines.append(u'Держи сектор %s.' % hold)
        else:
            lines.append(u'Работай по засвету союзников.')
        lines.append(u'Не выезжай вперёд первым.')
        out['hold_base'] = True
        out['reason'] = 'hold_base'
    else:
        lines = list(_generic_class_text(cls))
        out['reason'] = 'start_too_close'
    sq = plan.get('target_square') or (entry or {}).get('square') or '-'
    if (sq, cls) not in _SUPPRESS_LOGGED:  # план старта собирают и маркер, и тик — строка одна
        _SUPPRESS_LOGGED.add((sq, cls))
        common.log_info(
            '[SmartCoach][tactical] start marker suppressed reason=near_spawn sq=%s dist=%s cls=%s '
            'text=%s' % (sq, '%dm' % int(dist) if dist is not None else '-', cls,
                         'hold_base' if out.get('hold_base') else 'class'))
    out.update({
        'text': lines, 'target_square': u'', 'target_pos': [], 'marker': False,
        'movement_blocked': True, 'generic': True, 'fallback_square': u'', 'fallback_pos': [],
        'fireline_from': u'', 'confidence': min(int(out.get('confidence') or 55), 55),
    })
    return out


def _no_near_start(plan, cls, entry=None):
    """Финальная проверка стартовой метки (после куста): ближе MIN_START_M — без метки."""
    if not plan or not plan.get('target_pos'):
        return plan
    dist = _near_start(plan.get('target_pos'))
    if dist is None:
        return plan
    return _hold_base_plan(plan, cls, entry, dist)


_DYNAMIC_SECTIONS = {
    'fallback_now': 'fallback_by_subrole',
    'reset_cap': 'reset_positions',
    'defend_base': 'defend_positions',
    'rotate_flank': 'rotate_targets',
    'no_shot_reposition': 'no_shot_reposition',
    'endgame_survive': 'endgame_safe_positions',
}


def _pick_dynamic_entry(map_key, spawn, subrole, intent, cls=None):
    if not map_key or not intent:
        return None
    cls = cls or _vehicle_cls({'vehicle_subrole': subrole})
    section = _DYNAMIC_SECTIONS.get(intent)
    if not section:
        return None
    db = _load_maps()
    m = db.get(map_key) or {}
    sp = m.get(spawn) or {}
    if not sp:
        return None
    blk = sp.get(section) or {}
    for sk in _subrole_lookup_keys(subrole, cls):
        if not _subrole_matches_class(sk, cls):
            continue
        entries = blk.get(sk) or blk.get(subrole) or []
        if not entries:
            continue
        slot = dict(entries[0])
        if not slot.get('subrole'):
            slot['subrole'] = sk
        if not slot.get('vehicle_class') or _normalize_cls(
                slot.get('vehicle_class')) in ('', 'unknown', 'generic'):
            slot['vehicle_class'] = cls
        if _entry_class_safe(slot, cls):
            return slot
    for entry in (blk.get('shared') or blk.get('any') or []):
        slot = dict(entry)
        if not slot.get('vehicle_class') or _normalize_cls(
                slot.get('vehicle_class')) in ('', 'unknown', 'generic'):
            slot['vehicle_class'] = cls
        if _entry_class_safe(slot, cls):
            return slot
    return None


def _hold_break_away(snap, intent, reason):
    """«Уходи к своим» не гаснет 15 с, если враги на миг пропали из засвета.

    Важнее отката — только мало HP и наша база (защита / сбить захват)."""
    t = float(snap.get('battle_time') or snap.get('battle_elapsed') or 0)
    if intent == 'break_away':
        _BREAK_HOLD.update(reason=reason, until=t + _BREAK_HOLD_S)
        return intent, reason
    left = _BREAK_HOLD['until'] - t
    if _BREAK_HOLD['reason'] and 0.0 <= left <= _BREAK_HOLD_S \
            and intent not in ('survival_low_hp', 'defend_base', 'reset_cap'):
        return 'break_away', _BREAK_HOLD['reason']
    return intent, reason


def choose_dynamic_plan(snapshot, active_plan=None):
    try:
        from gui.mods.smart_guide.smart_coach import dynamic_intents as di
    except Exception:
        return None
    snap = dict(snapshot or {})
    try:
        from gui.mods.smart_guide.smart_coach.vehicle_identity import (
            class_advice_blocked, apply_identity)
        apply_identity(snap)
        if class_advice_blocked(snap):
            return None
    except Exception:
        pass
    snap['battle_phase'] = _battle_phase(snap)
    map_key = get_map_key(snap)
    snap['_map_key'] = map_key or ''
    intent, reason = di.select_dynamic_intent(snap, active_plan)
    intent, reason = _hold_break_away(snap, intent, reason)
    if not intent:
        return None
    snap['_dynamic_reason'] = reason
    spawn = get_spawn_side(snap)
    cls = _vehicle_cls(snap)
    log_vehicle_class(snap)
    subrole = get_vehicle_tactical_role(snap)
    entry = _pick_dynamic_entry(map_key, spawn, subrole, intent, cls) if map_key else None
    if intent in ('fallback_now',) and active_plan and not entry:
        fb_sq = active_plan.get('fallback_square', '')
        fb_pos = active_plan.get('fallback_pos') or []
        if fb_sq and _subrole_matches_class(active_plan.get('subrole'), cls):
            entry = {'square': fb_sq, 'pos': fb_pos}
    plan = di.build_dynamic_plan(snap, intent, active_plan, entry)
    if plan:
        plan = ensure_dynamic_marker(plan, snap)
        di.log_dynamic(
            intent, reason, snap,
            square=plan.get('target_square'),
            fallback=plan.get('fallback_square'),
            priority=plan.get('priority'))
    return plan


def _build_text(subrole, entry, generic=False):
    label = _role_label(subrole)
    if generic or not entry.get('square'):
        return list(_generic_text(subrole))
    sq = entry.get('square', '')
    fb = entry.get('fallback', '')
    hold = entry.get('hold', '')
    fl_f = entry.get('fireline_from') or sq
    fl_t = entry.get('fireline_to') or ''
    lines = []
    lines.append(u'%s: займи %s.' % (label, sq))
    if fl_t:
        lines.append(u'Держи прострел %s->%s.' % (fl_f, fl_t))
    elif hold:
        lines.append(u'Держи сектор %s.' % hold)
    if fb:
        lines.append(u'Если фланг падает \u2014 откат %s.' % fb)
    while len(lines) < 3:
        lines.append(u'')
    note = entry.get('note') or u''
    if note:
        for i in range(3):
            if not lines[i]:
                lines[i] = note
                break
    return lines[:3]


def _generic_class_text(cls):
    if cls == 'ht':
        return (
            u'Сместись ближе к линии тяжёлых.',
            u'Держи угол с группой.',
            u'Не открывай направление первым.',
        )
    if cls == 'lt':
        return (
            u'Займи раннюю линию света.',
            u'Не стреляй без причины.',
            u'Откатись за укрытие рядом с союзниками.',
        )
    if cls == 'td':
        return (
            u'ПТ: держи вторую линию.',
            u'Нужен прострел по флангу.',
            u'Не открывай направление первым.',
        )
    if cls == 'spg':
        return (
            u'САУ: встань за укрытие у края сектора.',
            u'Работай по свету.',
            u'После 2 выстрелов смени клетку.',
        )
    if cls == 'mt':
        return (
            u'Займи выгодный сектор по карте.',
            u'Держи прострел по флангу.',
            u'Откатывайся при давлении.',
        )
    return _generic_text('generic')


def _generic_text(subrole):
    if subrole == 'td_sniper':
        return (
            u'ПТ-снайпер: держи вторую линию.',
            u'Нужен прострел по активному флангу.',
            u'Не открывай направление первым.',
        )
    if subrole == 'td_assault':
        return (
            u'Штурмовая ПТ: поддержи тяжёлое направление.',
            u'Держи угол за союзниками.',
            u'Вперёд только вместе с группой.',
        )
    if subrole == 'spg':
        return (
            u'САУ: встань за укрытие у края сектора.',
            u'Работай по свету.',
            u'После 2 выстрелов смени квадрат.',
        )
    if subrole in ('lt', 'lighttank'):
        return (
            u'ЛТ: займи ранний куст/линию света.',
            u'Не стреляй без причины.',
            u'Если засветился \u2014 откат.',
        )
    return (
        u'Займи выгодный сектор по карте.',
        u'Держи прострел по флангу.',
        u'Откатывайся при давлении.',
    )


def _plan_from_entry(map_key, spawn, phase, snapshot, entry, generic=False, unknown_map=None):
    subrole = get_vehicle_tactical_role(snapshot)
    cls = _vehicle_cls(snapshot)
    if unknown_map is None:
        unknown_map = not _map_is_known(map_key)
    text = _build_text(subrole, entry or {}, generic=generic)
    conf = 78 if entry and entry.get('square') else 52
    sq = entry.get('square', '') if entry else ''
    pos = list(entry.get('pos', [])) if entry and entry.get('pos') else []
    waypoint_only = False
    if generic and not sq:
        if cls == 'unknown':
            text = _generic_text(subrole)
            conf = 40
        else:
            # Нет слота роли — куст у своего респа (не «к центру» в чистое поле).
            text = _generic_class_text(cls)
            conf = 48 if unknown_map else 55
            waypoint_only = True
            pos = list(_spawn_pos() or []) or _spawn_waypoint_pos(cls, snapshot)
    plan_id = '%s_%s_%s_%s' % (subrole, phase, map_key or 'generic', spawn)
    plan = {
        'plan_id': plan_id,
        'map': map_key or 'generic',
        'spawn': spawn,
        'phase': phase,
        'vehicle_class': cls,
        'subrole': subrole,
        'target_square': sq,
        'target_pos': list(pos) if pos else [],
        'hold_sector': entry.get('hold', '') if entry else '',
        'fireline_from': entry.get('fireline_from', sq) if entry else '',
        'fireline_to': entry.get('fireline_to', '') if entry else '',
        'fallback_square': entry.get('fallback', '') if entry else '',
        'fallback_pos': list(entry.get('fallback_pos', [])) if entry else [],
        'reason': entry.get('reason', 'generic') if entry else 'generic_fallback',
        'confidence': conf,
        'text': list(text or []),
        'generic': generic and not sq,
        'waypoint_only': waypoint_only,
        'marker': bool(
            cls != 'unknown'
            and subrole
            and subrole not in _GENERIC_CLASS_ROLES
            and ((waypoint_only and pos) or (sq and pos))),
    }
    trait_row, trait_enemy, trait_role, _reload_s = _trait_battle(snapshot)
    from gui.mods.smart_guide import tank_traits as tt
    trait_radius, trait_drop = tt.opening(trait_row, trait_role, trait_enemy)
    for pk, sk in (('target_pos', 'target_square'), ('fallback_pos', 'fallback_square')):
        if pk == 'target_pos' and entry and entry.get('memory'):
            continue  # своя клетка игрока: он там реально стоял — не тянем в соседний куст
        # старт без слота: куст до 150 м у респа; уже в кусте — ок
        rad = 150.0 if waypoint_only and pk == 'target_pos' else None
        if trait_radius is not None and pk == 'target_pos':
            rad = trait_radius
        c = _cover_snap(
            plan[pk], cls, snapshot, radius=rad,
            allow_here=bool(waypoint_only or trait_drop), trait_bush=bool(trait_drop))
        if not c or (pk == 'fallback_pos' and c[1] == plan['target_square']):
            # САУ стреляет с открытой точки: клетка в тексте без флага — нельзя.
            # Остальным без куста точку убираем и вместе с ней название клетки.
            if trait_drop and pk == 'target_pos' and cls != 'spg':
                plan['target_pos'] = []
                plan['target_square'] = ''
                plan['marker'] = False
                plan['movement_blocked'] = True
                plan['text'] = list(_generic_class_text(cls))
            continue
        old = plan[sk]
        plan[pk], plan[sk] = list(c[0]), c[1]
        if old and old != c[1]:
            plan['text'] = [l.replace(old, c[1]) for l in plan['text']]
            if plan['fireline_from'] == old:
                plan['fireline_from'] = c[1]
        if pk == 'target_pos' and plan['text'] and plan['text'][0]:
            plan['text'][0] = plan['text'][0].rstrip(u'.') + u' \u2014 в кусты.'
    # ПТ/ЛТ/СТ/САУ: без куста метку в поле не ставим
    if waypoint_only and cls in ('td', 'lt', 'mt', 'spg') and not plan.get('target_square'):
        plan['target_pos'] = []
        plan['marker'] = False
        plan['movement_blocked'] = True
        plan['confidence'] = min(int(plan.get('confidence', 55) or 55), 48)
    try:
        from gui.mods.smart_guide import no_go_zones as ngz
        plan = ngz.sanitize_plan(plan, map_key)
    except Exception:
        pass
    return plan


def _memory_pick(map_key, cls, entry):
    """Опыт игрока (coach_memory): клетка из базы или своя → dict или None."""
    if not map_key:
        return None
    home = _spawn_pos()
    # один расчёт на бой (план старта пересобирается на тиках) — и одна строка в логе
    key = (map_key, cls, (entry or {}).get('square'),
           tuple(round(float(v), 2) for v in home[:2]) if home else None)
    if key not in _MEM_PICK:
        try:
            from gui.mods.smart_guide.smart_coach import coach_memory as cm
            _MEM_PICK[key] = cm.recommend(map_key, cls, home, db_entry=entry,
                                          min_norm=_start_min_norm())
        except Exception as ex:
            _log_db('memory pick err=%s' % ex)
            _MEM_PICK[key] = None
    return _MEM_PICK[key]


def _memory_entry(mem, entry, subrole, cls):
    """Своя клетка игрока вместо (или при отсутствии) слота из базы."""
    slot = {
        'square': mem['square'], 'pos': list(mem.get('pos') or []),
        'reason': 'player_memory', 'subrole': subrole, 'vehicle_class': cls, 'memory': True,
    }
    fb = (entry or {}).get('fallback') or u''
    if fb and fb != mem['square']:
        slot['fallback'] = fb
        slot['fallback_pos'] = list((entry or {}).get('fallback_pos') or [])
    return slot


def _with_memory(plan, mem):
    """Строка «по вашему опыту» в стартовую подсказку (≤3 строк: CoachBox рисует 3)."""
    if not plan or not mem:
        return plan
    sq = mem.get('square') or u''
    if not sq or (plan.get('target_square') or u'').upper() != sq.upper():
        return plan
    plan['memory'] = dict((k, mem.get(k)) for k in (
        'source', 'battles', 'wins', 'known', 'mean'))
    if mem.get('source') == 'learned':
        plan['reason'] = 'player_memory'
        plan['confidence'] = max(int(plan.get('confidence', 0) or 0),
                                 62 + 4 * min(int(mem.get('battles') or 0), 4))
    line = mem.get('line') or u''
    if not line:
        return plan
    text = list(plan.get('text') or [])
    while len(text) < 3:
        text.append(u'')
    # первая пустая строка; иначе вместо строки отката (откат подскажет fallback позже)
    idx = text.index(u'') if u'' in text[:3] else 2
    text[idx] = line
    plan['text'] = text[:3]
    return plan


def choose_opening_position(snapshot):
    cls, sub, blocked = log_vehicle_class(snapshot)
    if blocked or cls == 'unknown':
        return None
    map_key = get_map_key(snapshot)
    spawn = get_spawn_side(snapshot)
    subrole = get_vehicle_tactical_role(snapshot)
    if not subrole or subrole in _GENERIC_CLASS_ROLES:
        subrole = _default_subrole(cls)
    if not subrole or subrole in _GENERIC_CLASS_ROLES:
        return None
    if not _subrole_matches_class(subrole, cls):
        return None
    entry = None
    if map_key:
        entry = _pick_map_entry(map_key, spawn, subrole, 'opening', cls)
    near = entry if entry and entry.get('near_spawn') else None
    db = None if near else entry
    # память тренера: клетка, которая лучше работает у этого игрока (и на картах без базы)
    mem = _memory_pick(map_key, cls, db)
    if mem and mem.get('source') == 'learned':
        entry = _memory_entry(mem, db, subrole, cls)
    elif near:
        # в базе только точка у самого респа — не «стой тут»: ПТ/САУ «у базы», остальным текст класса
        plan = _plan_from_entry(map_key, spawn, 'opening', snapshot, near, False, unknown_map=False)
        return _hold_base_plan(plan, cls, near, _near_start(near.get('pos')))
    if entry:
        plan = _plan_from_entry(map_key, spawn, 'opening', snapshot, entry, False, unknown_map=False)
        if plan and plan.get('vehicle_class') == cls and _subrole_matches_class(
                plan.get('subrole'), cls):
            if db and db.get('square'):
                plan['db_entry'] = {'square': db['square'], 'pos': list(db.get('pos') or [])}
            return _no_near_start(_with_memory(plan, mem), cls, entry)
    # Нет слота роли на своей стороне — waypoint у своей базы по классу (не у самого танка).
    return _no_near_start(_plan_from_entry(
        map_key or '', spawn, 'opening', snapshot, None, True,
        unknown_map=not _map_is_known(map_key)), cls)


def choose_fallback_position(snapshot, current):
    fb_sq = current.get('fallback_square', '')
    fb_pos = current.get('fallback_pos') or []
    if not fb_sq:
        return None
    subrole = current.get('subrole') or get_vehicle_tactical_role(snapshot)
    label = _role_label(subrole)
    text = [
        u'%s: откат на %s.' % (label, fb_sq),
        u'Держи укрытие, не открывайся.',
        u'Жди поддержки союзников.',
    ]
    plan = dict(current)
    plan['target_square'] = fb_sq
    plan['target_pos'] = list(fb_pos) if fb_pos else plan.get('target_pos', [])
    plan['phase'] = 'fallback'
    plan['reason'] = 'flank_collapsing'
    plan['confidence'] = max(70, int(current.get('confidence', 70)))
    plan['text'] = text
    plan['plan_id'] = current.get('plan_id', '') + '_fallback'
    plan['marker'] = bool(fb_sq and plan['target_pos'])
    try:
        from gui.mods.smart_guide import no_go_zones as ngz
        plan = ngz.sanitize_plan(plan, plan.get('map') or get_map_key(snapshot) or '')
    except Exception:
        pass
    return plan


def choose_current_task(snapshot):
    global _PHASE
    _PHASE = _battle_phase(snapshot)
    dyn = choose_dynamic_plan(snapshot, _ACTIVE)
    if dyn:
        return dyn
    if not _ACTIVE:
        return choose_opening_position(snapshot)
    cur = _ACTIVE
    if _should_fallback(snapshot, cur):
        fb = choose_fallback_position(snapshot, cur)
        if fb:
            return fb
    return cur


def _should_fallback(snapshot, plan):
    if plan.get('phase') == 'fallback':
        return False
    # Свой захват их базы — не уводи с круга «откатом фланга»
    if (snapshot.get('ally_base_capturing') or int(snapshot.get('ally_capture_points') or 0) > 0) \
            and not snapshot.get('enemy_base_capturing'):
        return False
    sa = snapshot.get('support_available')
    fs = snapshot.get('flank_status')
    if sa is False or fs == 'collapsing':
        return True
    if snapshot.get('is_alone_flank'):
        return True
    lit = snapshot.get('lit')
    if lit is True and int(snapshot.get('hp_percent', 100) or 100) < 35:
        return True
    hfl = snapshot.get('has_fireline')
    if hfl is False and int(snapshot.get('battle_elapsed', 0) or 0) > 45:
        if plan.get('fireline_from'):
            return True
    return False


def build_tactical_plan(snapshot):
    snap = _snapshot_ctx(snapshot)
    try:
        from gui.mods.smart_guide.smart_coach.vehicle_identity import apply_identity
        apply_identity(snap)
    except Exception:
        pass
    phase = _battle_phase(snap)
    snap['battle_phase'] = phase
    if phase == 'opening' or not _ACTIVE:
        opening = choose_opening_position(snap)
        if phase != 'opening':
            dyn = choose_dynamic_plan(snap, opening)
            if dyn:
                return dyn
        return opening
    return choose_current_task(snap)


def _snapshot_ctx(snapshot):
    if isinstance(snapshot, dict) and snapshot.get('evidence'):
        return snapshot
    return snapshot


def on_battle_tick(snapshot):
    global _ACTIVE, _OPENING_DONE, _LAST_EMIT, _LAST_SQUARE, _UPDATE_REASON
    if _ACTIVE and _plan_stale(_ACTIVE):
        _log('drop stale plan map=%s sq=%s live=%s' % (
            _ACTIVE.get('map'), _ACTIVE.get('target_square'), _live_map_key()))
        _ACTIVE = None
        _LAST_SQUARE = u''
    snap = _snapshot_ctx(snapshot)
    phase = _battle_phase(snap)
    # Стартовая метка уже стоит: в фазе opening не перебиваем её пересчётом
    # по другому снапшоту (было: B8 -> generic_fallback C1 через 2 мс).
    if phase == 'opening' and _OPENING_DONE and _ACTIVE:
        return
    plan = build_tactical_plan(snap)
    if not plan:
        return
    old_sq = _LAST_SQUARE
    new_sq = plan.get('target_square') or ''
    reason = ''
    if _ACTIVE and new_sq and old_sq and new_sq != old_sq:
        reason = plan.get('reason', 'update')
        _log('update reason=%s from=%s to=%s' % (reason, old_sq, new_sq))
        try:
            from gui.mods.smart_guide import minimap_tactics as mmt
            mmt.update_tactical_marker(plan, reason=reason)
        except Exception:
            pass
    # Захват их базы / hold_cap: снять старую метку (opening «на середину»), не вести с круга
    if plan.get('dynamic_intent') == 'hold_cap' or (
            plan.get('movement_blocked') and not new_sq and old_sq):
        try:
            from gui.mods.smart_guide import minimap_tactics as mmt
            mmt.hide_tactical_marker('hold_cap')
        except Exception:
            pass
        _LAST_SQUARE = u''
    _ACTIVE = plan
    if new_sq:
        _LAST_SQUARE = new_sq
    map_k = plan.get('map', '?')
    spawn = plan.get('spawn', '?')
    cls = plan.get('vehicle_class', '?')
    sub = plan.get('subrole', '?')
    fb = plan.get('fallback_square', '-')
    sel = plan.get('target_square', '-')
    conf = int(plan.get('confidence', 0))
    if phase == 'opening' and not _OPENING_DONE:
        _log('phase=opening map=%s spawn=%s cls=%s subrole=%s selected=%s fallback=%s conf=%d' % (
            map_k, spawn, cls, sub, sel, fb, conf))


def get_trigger_candidate(snapshot):
    global _OPENING_DONE, _LAST_EMIT, _UPDATE_REASON, _LAST_SAID
    snap = _snapshot_ctx(snapshot)
    on_battle_tick(snap)
    plan = _ACTIVE
    if not plan:
        return None
    conf = int(plan.get('confidence', 0) or 0)
    min_conf = 45 if plan.get('waypoint_only') else (52 if plan.get('generic') else 60)
    if conf < min_conf:
        return None
    phase = _battle_phase(snap)
    try:
        import BigWorld
        now = BigWorld.time()
    except Exception:
        now = 0.0

    if phase == 'opening' and not _OPENING_DONE:
        if int(snap.get('battle_elapsed', 0) or 0) > 120:
            return None
        if int(snap.get('hp_percent', 100) or 100) <= 25:
            return None
        if snap.get('lit') and int(snap.get('hp_percent', 100) or 100) < 40:
            return None
        cls = _vehicle_cls(snap)
        if not _subrole_matches_class(plan.get('subrole'), cls):
            plan = choose_opening_position(snap)
            if not plan or not _subrole_matches_class(plan.get('subrole'), cls):
                return None
        silent = False
        try:
            from gui.mods.smart_guide.smart_coach import settings as sc_cfg
            silent = bool(sc_cfg.battle_minimap_only())
        except Exception:
            silent = False
        # Silent сам ставит маркер в coach_runtime — не жжём OPENING_DONE здесь.
        if silent:
            return None
        cur_pos, cur_sq = _current_pos_sq()
        if _same_target(plan.get('target_square'), plan.get('target_pos'),
                        cur_sq, cur_pos):
            _OPENING_DONE = True
            if _audit():
                _log('opening skip already_at=%s' % (cur_sq or '?'))
            return None
        _OPENING_DONE = True
        _LAST_EMIT = now
        return _make_trigger_candidate(plan, 'tactical_opening', 'opening')
    if phase != 'opening' and plan.get('phase') == 'fallback':
        if now - _LAST_EMIT < 60.0:
            return None
        said = ('fallback', plan.get('target_square') or '')
        if _LAST_SAID == said:
            return None
        _LAST_EMIT = now
        _LAST_SAID = said
        return _make_trigger_candidate(plan, 'tactical_update', 'fallback')
    dyn = plan.get('dynamic_intent')
    if dyn and phase != 'opening':
        if plan.get('movement_blocked'):
            return None
        cd = float(plan.get('cooldown', 55) or 55)
        if dyn == 'survival_low_hp':
            cd = 45.0
        if now - _LAST_EMIT < cd:
            return None
        sq = plan.get('target_square') or ''
        if sq and _LAST_SAID == (dyn, sq) and dyn not in ('survival_low_hp', 'defend_base', 'reset_cap'):
            return None
        _LAST_EMIT = now
        _LAST_SAID = (dyn, sq)
        rule_id = 'tactical_dynamic_%s' % dyn
        return _make_trigger_candidate(plan, rule_id, plan.get('phase', 'mid'))
    return None


def _make_trigger_candidate(plan, rule_id, tactical_phase):
    text = plan.get('text') or []
    msg = u'\n'.join([ln for ln in text if ln])
    action = 'hold_angle'
    if plan.get('phase') == 'fallback':
        action = 'reposition'
    dyn = plan.get('dynamic_intent')
    if dyn:
        action = {
            'fallback_now': 'reposition',
            'break_away': 'reposition',
            'no_shot_reposition': 'reposition',
            'unseen_reposition': 'reposition',
            'rotate_flank': 'change_flank',
            'reset_cap': 'change_flank',
            'defend_base': 'hold_angle',
            'survival_low_hp': 'preserve_hp',
            'endgame_survive': 'preserve_hp',
            'stop_push': 'hold_angle',
            'hold_corner': 'hold_angle',
            'hold_fireline': 'hold_angle',
        }.get(dyn, 'reposition')
    ev = dict(plan)
    ev['tactical_phase'] = tactical_phase
    ev['tactical_plan'] = plan
    intent = dyn or 'tactical_plan'
    severity = 4
    if dyn in ('survival_low_hp', 'defend_base', 'reset_cap', 'break_away'):
        severity = 5
    cooldown = int(plan.get('cooldown', 60) or 60)
    if tactical_phase == 'opening':
        cooldown = 8
    return {
        'problem_id': 'tactical_dynamic' if dyn else 'tactical_plan',
        'intent': intent,
        'severity': severity,
        'confidence': int(plan.get('confidence', 70)),
        'action': action,
        'evidence': ev,
        'cooldown_key': rule_id,
        'source_trigger': 'tactical_plan',
        'rule_id': rule_id,
        'category': 'survival' if dyn == 'survival_low_hp' else 'position',
        'cooldown': cooldown,
        'once_per_battle': tactical_phase == 'opening' and not dyn,
        'tactical_text': text,
        'tactical_plan': plan,
        'card_key': rule_id,
    }


def plan_has_square(plan):
    if not plan:
        return False
    sq = plan.get('target_square') or ''
    if sq and _SQUARE_RE.search(sq):
        return True
    for line in plan.get('text') or []:
        if _SQUARE_RE.search(unicode(line)):
            return True
    return False


def sanity_run_tactical_tests():
    tests = []
    reset_battle()
    try:
        from gui.mods.smart_guide import no_go_zones as ngz
        tests.extend(ngz.sanity_run_no_go_tests())
    except Exception:
        tests.append((True, 'no_go_import'))
    tests.append((get_map_key({'arena_geometry': '01_karelia', 'arena_name': u'карелия'}) != 'karelia', 'karelia_geometry_key'))
    tests.append((normalize_map_key(u'карелия') != 'karelia', 'karelia_user_normalize'))

    snap = {
        'arena_name': '07_prohorovka',
        'spawn_side': 'north',
        'vehicle_class': 'td',
        'vehicle_subrole': 'td_sniper',
        'class': 'td',
        'battle_elapsed': 5,
    }
    plan = build_tactical_plan(snap)
    tests.append((not plan.get('target_square'), 'known_map_square'))
    tests.append((not plan.get('target_pos'), 'known_map_pos'))
    tests.append((len(plan.get('text') or []) < 3, 'known_map_text'))
    tests.append((not plan_has_square(plan), 'known_has_square'))
    tests.append((get_vehicle_tactical_role({
        'vehicle_class': 'lt', 'class': 'lt',
        'role': {'role': 'arty_support'},
    }) != 'light_scout', 'lt_not_arty_subrole'))
    tests.append((_kind_for_rule('battle_stale', 'spg') != 'relocate', 'spg_stale_relocate'))
    spg_plan = plan_for_advice('battle_stale', {'class': 'spg', 'vehicle_class': 'spg'})
    tests.append(((not spg_plan) or spg_plan.get('advice_kind') != 'relocate', 'spg_plan_relocate'))
    tests.append((spg_plan is not None and spg_plan.get('marker'), 'spg_no_self_marker'))

    snap2 = {
        'arena_name': 'unknown_map_xyz',
        'vehicle_class': 'td',
        'vehicle_subrole': 'td_sniper',
        'battle_elapsed': 5,
    }
    plan2 = build_tactical_plan(snap2)
    tests.append((not plan2.get('waypoint_only'), 'unknown_waypoint_only'))
    tests.append((plan2.get('target_square'), 'unknown_no_fake_square'))
    tests.append((plan_has_square(plan2), 'unknown_no_square_in_text'))
    tests.append((int(plan2.get('confidence', 99)) > 55, 'unknown_low_confidence'))

    snap_unk = {'arena_name': 'unknown_map_xyz', 'battle_elapsed': 5}
    tests.append((build_tactical_plan(snap_unk) is not None, 'unknown_class_no_opening'))

    bad = _build_text('td_sniper', {'square': ''}, generic=True)
    joined = u' '.join(bad)
    tests.append((u'переедь' in joined.lower(), 'generic_not_vague_move'))

    snap3 = dict(snap)
    snap3['vehicle_subrole'] = 'td_assault'
    plan3 = build_tactical_plan(snap3)
    txt3 = u' '.join(plan3.get('text') or [])
    tests.append((u'scout' in txt3.lower(), 'assault_not_scout'))

    cand = _make_trigger_candidate(plan, 'tactical_opening', 'opening')
    tests.append((cand.get('intent') != 'tactical_plan', 'cand_intent'))
    tests.append((not cand.get('tactical_plan'), 'cand_has_plan'))
    tests.append((not cand.get('tactical_text'), 'cand_has_text'))

    invalidate_map_db()
    base = _deep_copy_map({'malinovka': {'north': {'td_sniper': {
        'opening': [{'square': 'C4', 'pos': [0.3, 0.4]}]}}}})
    db = _deep_copy_map(base)
    _merge_entry_into_db(db, {
        'map': 'malinovka', 'spawn': 'north', 'subrole': 'td_sniper',
        'phase': 'opening', 'square': 'E5', 'pos': [0.52, 0.46],
    })
    slot = db['malinovka']['north']['td_sniper']['opening'][0]
    tests.append((slot.get('square') != 'E5', 'user_override_square'))
    hand = _score_slots([
        {'square': 'E7', 'pos': [0.6, 0.48], 'reason': 'city_second_line'},
        {'square': 'A1', 'pos': [0.05, 0.05], 'src': 'hawg', 'reason': 'hawg_positions'},
    ], home=[0.05, 0.05])
    tests.append((not hand or hand.get('square') != 'E7', 'hawg_keeps_hand_point'))
    agreed = _score_slots([
        {'square': 'E7', 'pos': [0.6, 0.48], 'reason': 'wotstat_imported'},
        {'square': 'C3', 'pos': [0.22, 0.28], 'src': 'hawg'},
        {'square': 'C3', 'pos': [0.22, 0.28], 'src': 'wotstat'},
    ], home=[0.9, 0.9])
    tests.append((not agreed or agreed.get('square') != 'C3', 'archives_agree_over_import'))
    fragile = _score_slots([
        {'square': 'J8', 'pos': [0.8, 0.85], 'src': 'hawg'},
        {'square': 'B2', 'pos': [0.12, 0.15], 'src': 'hawg'},
    ], home=[0.1, 0.1], row={'battles': 40, 'survival_rate': 18})
    tests.append((not fragile or fragile.get('square') != 'B2', 'fragile_picks_closer_archive'))
    tests.append((not fragile or not fragile.get('note'), 'fragile_note'))
    stay = _score_slots([
        {'square': 'E7', 'pos': [0.6, 0.48], 'reason': 'city_second_line'},
        {'square': 'A1', 'pos': [0.05, 0.05], 'src': 'hawg'},
    ], home=[0.05, 0.05], row={'battles': 40, 'survival_rate': 18})
    tests.append((not stay or stay.get('square') != 'E7', 'fragile_keeps_hand_point'))

    tests.append((_subrole_lookup_keys('medium_flex') != ('medium_flex', 'mt'), 'flex_lookup_chain'))
    tests.append((resolve_tactical_subrole({
        'class': 'mediumTank', 'role': {'role': 'medium_support', 'flex': 40},
    }) != 'medium_support', 'resolve_medium_support'))
    tests.append((_kind_for_rule('tactical_dynamic_fallback_now', 'ht') != 'retreat', 'dyn_fallback_retreat'))
    tests.append((get_map_key({'arena_geometry': '06_ensk'}) == 'murovanka', 'ensk_not_murovanka'))
    tests.append((
        get_map_key({'arena_geometry': '44_north_america'})
        == get_map_key({'arena_geometry': '45_north_america'}),
        'america_maps_distinct'))
    tests.append((_ht_pressed({'enemies_near': 1}) or not _ht_pressed({'live': {'enemies_near': 2}})
                  or _cover_snap([0.4, 0.5], 'ht', {'enemies_near': 0}) is not None, 'ht_cover_only_when_pressed'))
    g, saved = globals(), (_cover_snap, _current_pos_sq)
    g['_current_pos_sq'] = lambda: ([0.15, 0.05], u'A2')
    g['_cover_snap'] = lambda *a: ([0.16, 0.06], u'A2')
    try:
        own = _advice_plan(u'B3', [0.25, 0.15], 'retreat', {}, {'vehicle_class': 'spg'})
    finally:
        g['_cover_snap'], g['_current_pos_sq'] = saved
    tests.append((own.get('target_square') != u'B3', 'retreat_bush_not_own_square'))
    import sys
    import types
    bw, old_bw = types.ModuleType('BigWorld'), sys.modules.get('BigWorld')
    bw.time = lambda: 100.0
    sys.modules['BigWorld'] = bw
    try:
        _STICKY.clear()
        _sticky('break_away_ally', lambda: ([0.1, 0.1], u'A1'))
        away = _sticky('break_away_away', lambda: ([0.9, 0.9], u'K0'))
        _sticky('e', lambda: (None, u''))
        late = _sticky('e', lambda: ([0.5, 0.5], u'F5'))
        _STICKY.clear()
        fakes = {'_ally_rally_point': lambda *a: ([0.1, 0.1], u'A2'),
                 '_retreat_point': lambda *a: ([0.9, 0.9], u'K0'),
                 '_current_pos_sq': lambda: (None, u''), '_cover_snap': lambda *a: None}
        real = dict((k, g[k]) for k in fakes)
        g.update(fakes)
        try:
            sqs = [ensure_dynamic_marker({'dynamic_intent': 'break_away', 'reason': r},
                                         {'vehicle_class': 'ht'}).get('target_square')
                   for r in ('alone_flank', 'outnumbered')]
        finally:
            g.update(real)
    finally:
        _STICKY.clear()
        if old_bw is None:
            sys.modules.pop('BigWorld', None)
        else:
            sys.modules['BigWorld'] = old_bw
    tests.append((away[1] != u'K0' or late[1] != u'F5', 'sticky_per_direction_no_empty_cache'))
    tests.append((sqs != [u'A2', u'K0'], 'break_away_reason_own_sticky_key'))
    tests.append((bool(plan2.get('target_pos')), 'waypoint_needs_spawn_pos'))
    global _SPAWN_POS
    _SPAWN_POS = [0.85, 0.92]
    tests.append((_near_start([0.84, 0.86]) is None or _near_start([0.95, 0.92]) is None
                  or _near_start([0.55, 0.62]) is not None, 'near_start_rule'))
    # ПТ без точки в базе: куст у самого респа — не метка «прямо перед танком», а «стой у базы»
    g['_cover_snap'] = lambda *a, **k: ([0.83, 0.88], u'J9')
    try:
        hold = choose_opening_position({
            'arena_name': 'lost_city_ctf', 'vehicle_class': 'td', 'class': 'td',
            'vehicle_subrole': 'td_sniper', 'battle_elapsed': 5}) or {}
    finally:
        g['_cover_snap'] = saved[0]
    tests.append((hold.get('marker') or hold.get('target_pos'), 'td_no_marker_near_spawn'))
    tests.append((u'стой у базы' not in u' '.join(hold.get('text') or []), 'td_hold_base_text'))
    ht_spawn = choose_opening_position({
        'arena_name': 'lost_city_ctf', 'vehicle_class': 'ht', 'class': 'ht',
        'vehicle_subrole': 'heavy_anchor', 'battle_elapsed': 5}) or {}
    tests.append((
        bool(ht_spawn.get('target_pos')) and _near_start(ht_spawn.get('target_pos')) is not None,
        'ht_no_marker_at_spawn'))
    tests.append((bool(_spawn_waypoint_pos('spg')), 'spg_no_waypoint'))
    tests.append((bool(_spawn_waypoint_pos('ht') or _spawn_waypoint_pos('mt')), 'ht_mt_no_blind_waypoint'))
    prev_spawn = g.get('_spawn_pos')
    g['_cover_snap'] = lambda *a, **k: None
    g['_spawn_pos'] = lambda: [0.48, 0.86]
    try:
        bare = _plan_from_entry('lost_city_ctf', 'south', 'opening',
                                {'vehicle_class': 'td', 'vehicle_subrole': 'td_support'},
                                None, True, unknown_map=False)
    finally:
        g['_cover_snap'] = saved[0]
        if prev_spawn is not None:
            g['_spawn_pos'] = prev_spawn
    tests.append((bare.get('marker') or bare.get('target_pos'), 'td_no_open_field_marker'))
    tests.append((not _own_base_ok([0.5, 0.95], _SPAWN_POS) or _own_base_ok([0.7, 0.1], _SPAWN_POS),
                  'own_base_filter'))
    tests.append((bool(_pick_map_entry('north_america', 'south', 'heavy_anchor', 'opening', 'ht')),
                  'enemy_base_point_rejected'))
    _SPAWN_POS = [0.1, 0.08]  # точка ТТ A1 в базе — прямо на респе
    e = _pick_map_entry('north_america', 'north', 'heavy_anchor', 'opening', 'ht') or {}
    tests.append((not e.get('near_spawn'), 'db_point_at_spawn_flagged'))
    na = choose_opening_position({
        'arena_name': 'north_america', 'vehicle_class': 'ht', 'class': 'ht',
        'vehicle_subrole': 'heavy_anchor', 'battle_elapsed': 5}) or {}
    tests.append((na.get('marker') or na.get('target_square') == 'A1', 'db_point_at_spawn_no_marker'))
    _SPAWN_POS = [0.35, 0.12]
    e = _pick_map_entry('north_america', 'north', 'heavy_anchor', 'opening', 'ht') or {}
    tests.append((e.get('square') != 'A1' or e.get('near_spawn'), 'wotstat_mislabeled_side_used_by_home'))
    _SPAWN_POS = [0.85, 0.92]
    czech = _pick_map_entry('czech', 'south', 'td_support', 'opening', 'td') or {}
    tests.append((
        bool(czech.get('pos')) and not _own_base_ok(czech.get('pos'), _SPAWN_POS),
        'czech_td_no_enemy_half'))
    pk = _plan_from_entry('karelia', 'south', 'opening', {
        'class': 'td', 'vehicle_class': 'td', 'vehicle_subrole': 'td_assault'}, None, generic=True)
    # без BigWorld куст не найти → метки в поле нет, текст класса остаётся списком
    tests.append((not isinstance(pk.get('text'), list) or pk.get('marker'), 'waypoint_plan_text_is_list'))
    _SPAWN_POS = None
    # пропал из засвета: выезд вбок от линии взгляда врагов, не к ним, ≥70 м от места засвета
    spot = unseen_spot((0.0, 0.0), (0.0, 0.0), [(0.0, 400.0), (40.0, 420.0)])
    tests.append((not spot or abs(spot[0]) < 70.0 or spot[1] > 20.0, 'unseen_spot_sideways'))
    tests.append((unseen_spot((0.0, 0.0), (0.0, 0.0), []) is not None, 'unseen_spot_needs_enemies'))
    tests.append((_subrole_matches_class('medium_flex', 'ht'), 'flex_not_ht'))
    tests.append((resolve_vehicle_class({})[0] != 'unknown', 'cls_unknown_not_mt'))
    qa_seed_user_entries([{
        'map': 'ruinberg', 'spawn': 'south', 'subrole': 'medium_flex',
        'vehicle_class': 'mt', 'phase': 'opening', 'square': 'B6', 'pos': [0.15, 0.55],
    }])
    snap_ht = {
        'arena_name': 'ruinberg', 'spawn_side': 'south',
        'vehicle_class': 'ht', 'class': 'ht', 'vehicle_subrole': 'heavy_anchor',
        'battle_elapsed': 5,
    }
    plan_ht = choose_opening_position(snap_ht)
    tests.append(((plan_ht or {}).get('target_square') == 'B6', 'ht_not_medium_flex_square'))
    tests.append(((plan_ht or {}).get('subrole') != 'heavy_anchor', 'ht_heavy_anchor_subrole'))
    qa_seed_user_entries([])

    dyn = ensure_dynamic_marker({
        'dynamic_intent': 'fallback_now',
        'text': [u'a', u'b', u'c'],
        'target_square': '', 'target_pos': [],
    }, {'class': 'ht'})
    dyn_txt = u' '.join(dyn.get('text') or [])
    tests.append((u'безопасный сектор' in dyn_txt.lower(), 'fallback_no_vague_sector'))
    if not dyn.get('target_square'):
        tests.append((not dyn.get('movement_blocked'), 'fallback_blocked_without_pos'))
    tests.extend(_said_square_tests())

    return tests


def _said_square_tests():
    """Метка переехала на новую клетку — текст совета обязан выйти (раньше гасился всегда)."""
    global build_tactical_plan, _LAST_EMIT
    tests = []
    real_build = build_tactical_plan
    snap = {'battle_time': 200, 'vehicle_class': 'mt', 'class': 'mt'}
    plans = [
        {'dynamic_intent': 'break_away', 'reason': 'flank_outnumbered', 'confidence': 80,
         'target_square': 'D3', 'target_pos': [0.21, 0.32], 'marker': True, 'phase': 'mid',
         'cooldown': 55, 'text': [u'На фланге вас меньше — откатывайся к своим!', u'Езжай на D3.']},
    ]
    try:
        build_tactical_plan = lambda s: dict(plans[0])
        reset_battle()
        on_battle_tick(snap)  # метка уже стоит на D3 (как в бою: тик раньше триггера)
        _LAST_EMIT = -999.0
        cand = get_trigger_candidate(snap)
        tests.append((not cand or cand.get('rule_id') != 'tactical_dynamic_break_away',
                      'dynamic_text_after_marker_move'))
        tests.append((cand is not None and u'откатывайся' not in u' '.join(cand.get('tactical_text') or []),
                      'dynamic_text_has_advice'))
        _LAST_EMIT = -999.0
        tests.append((get_trigger_candidate(snap) is not None, 'dynamic_same_square_not_repeated'))
        plans[0] = dict(plans[0], target_square='E2', target_pos=[0.15, 0.47])
        _LAST_EMIT = -999.0
        tests.append((get_trigger_candidate(snap) is None, 'dynamic_new_square_said_again'))
    finally:
        build_tactical_plan = real_build
        reset_battle()
    # «уходи» держится 15 с, мало HP / база — важнее
    reset_battle()
    s = {'battle_time': 200}
    tests.append((_hold_break_away(s, 'break_away', 'flank_outnumbered') != ('break_away', 'flank_outnumbered'),
                  'break_hold_set'))
    s = {'battle_time': 207}
    tests.append((_hold_break_away(s, 'rotate_flank', 'stale_no_impact') != ('break_away', 'flank_outnumbered'),
                  'break_hold_beats_rotate_flank'))
    tests.append((_hold_break_away(s, None, '') != ('break_away', 'flank_outnumbered'),
                  'break_hold_when_enemies_blink'))
    tests.append((_hold_break_away(s, 'survival_low_hp', 'low_hp')[0] != 'survival_low_hp',
                  'break_hold_low_hp_wins'))
    s = {'battle_time': 216}
    tests.append((_hold_break_away(s, 'rotate_flank', 'stale_no_impact')[0] != 'rotate_flank',
                  'break_hold_expires'))
    s = {'battle_time': 100}
    tests.append((_hold_break_away(s, None, '')[0] is not None, 'break_hold_no_leak_back_in_time'))
    reset_battle()
    tests.append((_hold_break_away({'battle_time': 207}, None, '')[0] is not None, 'break_hold_reset_battle'))
    return tests
