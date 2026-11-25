# -*- coding: utf-8 -*-
"""(2) Подсказки в бою — wormuzz.smart_guide (пулы, без повторов в одном бою)."""
from __future__ import print_function

import BigWorld

from gui.mods.smart_guide import common
from gui.mods.smart_guide.hints_phrases import POOLS as _POOLS

_inited = False
_hooked = False
_kill_hooked = False
_last_by_id = {}
_last_any = 0.0
_prev_hp = None
_was_low = False
_was_spotted = False
_was_reloading = False
_battle_id = None
_last_pos = None
_still_since = 0.0
_battle_start = 0.0
_prev_dmg = 0
_prev_frags = 0
_no_dmg_done = False
_dmg_anchor_hp = None
_dmg_hint_n = 0
_tactical_n = 0
_said = set()
_last_text = u''
_last_text_t = 0.0
_chip_accum = 0.0
_tac_once = set()
_blind_n = 0
_dmg_times = []
# Реакции на хорошую игру (фраг / крупный выстрел) голосом напарника
_last_cheer_t = [0.0]
_cheer_frags = [0]
_CHEER_GAP = 8.0      # не чаще, чем раз в N сек — чтобы не задвоить и не спамить
_BIG_HIT_MIN = 400    # «крупный выстрел» — урон за один тик поллинга

_battle_dna = {}
_dna_loaded_for = [None]

_PHASE_DONE = set()

_SITU_LEGACY = {
    ('retreat', 'ht'): 'ht_retreat',
    ('alone', 'ht'): 'ht_alone',
    ('blind', 'ht'): 'ht_blind',
    ('push', 'ht'): 'ht_push_you',
    ('focus', 'ht'): 'ht_focus',
}

_IDLE_BLOCK = frozenset((
    'stale', 'td_static', 'spg_static', 'no_dmg', 'lt_nodmg',
    'spg_nodmg', 'td_nodmg', 'ht_nodmg', 'spg_tac_dark', 'td_tac_dark',
))


def _now():
    try:
        return BigWorld.time()
    except Exception:
        return 0.0


def _poll_gap():
    return 0.45


def _avatar():
    try:
        from Avatar import PlayerAvatar
        p = BigWorld.player()
        return p if isinstance(p, PlayerAvatar) else None
    except Exception:
        return None


def _battle_active(arena):
    """Подсказки только после отсчёта — не в PREBATTLE."""
    if arena is None:
        return False
    return common.hints_combat_active()


def _hints_enabled():
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc
        if sc.hard_stabilize():
            return False
        return sc.enabled() and sc.battle_hints()
    except Exception:
        return common.cfg('hints')


def _battle_runtime_enabled():
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc
        return sc.enabled() and sc.battle_hints()
    except Exception:
        return common.cfg('hints') or common.cfg('coach')


def _veh_tags(veh):
    try:
        return set(veh.typeDescriptor.type.tags)
    except Exception:
        return set()


def _veh_hp(veh):
    hp = float(getattr(veh, 'health', 0) or 0)
    mhp = float(getattr(veh, 'maxHealth', 0) or 0)
    if mhp <= 0:
        try:
            mhp = float(veh.typeDescriptor.maxHealth)
        except Exception:
            mhp = 1.0
    return hp, mhp


def _veh_speed_kmh(veh):
    try:
        vel = veh.velocity
        return (vel.x * vel.x + vel.z * vel.z) ** 0.5 * 3.6
    except Exception:
        pass
    try:
        return abs(float(getattr(veh, 'speed', 0) or 0))
    except Exception:
        return 0.0


def _idle(veh):
    return _veh_speed_kmh(veh) < 2.0


def _lit(veh):
    try:
        return bool(getattr(veh, 'isObservedByEnemy', False))
    except Exception:
        return False


def _team_spotted_enemies(p):
    try:
        arena = p.arena
        my = p.team
        cnt = 0
        for info in arena.vehicles.itervalues():
            if info.get('team') == my or not info.get('isAlive', True):
                continue
            for key in ('isVisible', 'isTeamVision', 'isDirectVision', 'isObservedByTeam'):
                if info.get(key):
                    cnt += 1
                    break
        return cnt
    except Exception:
        return 0


def _phase():
    if not _battle_start:
        return 'mid'
    t = _now() - _battle_start
    if t < 45.0:
        return 'early'
    if t > 160.0:
        return 'late'
    return 'mid'


def _is_spg(veh):
    return 'SPG' in _veh_tags(veh)


def _is_lt(veh):
    t = _veh_tags(veh)
    if 'mediumTank' in t or 'heavyTank' in t or 'AT-SPG' in t or 'SPG' in t:
        return False
    return 'lightTank' in t or 'wheeledVehicle' in t


def _is_td(veh):
    return 'AT-SPG' in _veh_tags(veh)


def _is_ht(veh):
    return 'heavyTank' in _veh_tags(veh)


def _lt_hint_id(hint_id):
    return (hint_id.startswith('lt_') or hint_id.startswith('tac_')
            or hint_id.startswith('situ_')
            or hint_id in ('spot', 'unspot', 'dmg_lt', 'frag', 'dead'))


def _spg_hint_id(hint_id):
    return hint_id == 'dmg_spg' or hint_id.startswith('spg_') or hint_id.startswith('situ_')


def _td_hint_id(hint_id):
    return hint_id == 'dmg_td' or hint_id.startswith('td_') or hint_id.startswith('situ_')


def _ht_hint_id(hint_id):
    return hint_id == 'dmg_ht' or hint_id.startswith('ht_') or hint_id.startswith('situ_')


def _role(tags):
    """Class tags beat wheeledVehicle (Saladin = mt, not lt)."""
    if 'SPG' in tags:
        return 'spg'
    if 'AT-SPG' in tags:
        return 'td'
    if 'heavyTank' in tags:
        return 'ht'
    if 'mediumTank' in tags:
        return 'mt'
    if 'lightTank' in tags:
        return 'lt'
    if 'wheeledVehicle' in tags:
        return 'lt'
    return 'mt'


def _alive_counts(p):
    try:
        arena = p.arena
        my = p.team
        us = them = 0
        for info in arena.vehicles.itervalues():
            if not info.get('isAlive', True):
                continue
            if info.get('team') == my:
                us += 1
            else:
                them += 1
        return us, them
    except Exception:
        return 0, 0


def _nearby_allies(p, veh, radius=120.0):
    try:
        my = p.playerVehicleID
        pos = veh.position
        px, pz = pos.x, pos.z
        n = 0
        for vid, info in p.arena.vehicles.iteritems():
            if vid == my or info.get('team') != p.team or not info.get('isAlive', True):
                continue
            ep = None
            ent = BigWorld.entity(vid)
            if ent is not None:
                ep = ent.position
            else:
                raw = info.get('position')
                if raw is not None:
                    ep = raw
            if ep is None:
                continue
            ex = ep.x if hasattr(ep, 'x') else ep[0]
            ez = ep.z if hasattr(ep, 'z') else ep[2]
            if ((px - ex) ** 2 + (pz - ez) ** 2) ** 0.5 <= radius:
                n += 1
        return n
    except Exception:
        return 2


def _enemies_near(p, veh, radius=450.0):
    """Живые враги в засвете ближе radius: «один на фланге — откат» без них — не совет, а шум
    (команда давит, враги далеко — менять ничего не надо)."""
    try:
        pos = veh.position
        n = 0
        for vid, info in p.arena.vehicles.iteritems():
            if info.get('team') == p.team or not info.get('isAlive', True):
                continue
            ent = BigWorld.entity(vid)
            if ent is None:
                continue
            ep = ent.position
            if ((pos.x - ep.x) ** 2 + (pos.z - ep.z) ** 2) ** 0.5 <= radius:
                n += 1
        return n
    except Exception:
        return 0


def _situ_pool(kind, role):
    key = 'situ_%s_%s' % (kind, role)
    if key in _POOLS:
        return key
    leg = _SITU_LEGACY.get((kind, role))
    if leg:
        return leg
    return 'situ_%s' % kind


def _get_dna():
    global _battle_dna
    if _dna_loaded_for[0] != _battle_id:
        try:
            from gui.mods.smart_guide.smart_coach import api
            _battle_dna = api.get_dna('last50') or {}
            _dna_loaded_for[0] = _battle_id
        except Exception:
            _battle_dna = {}
    return _battle_dna


def _pick(pool_key, hint_id, **kw):
    pool = _POOLS.get(pool_key, ())
    if not pool:
        return u'', hint_id
    try:
        seed = int(_battle_id) if _battle_id is not None else 0
    except Exception:
        seed = hash(str(_battle_id)) & 0x7fffffff
    n = len(pool)
    dna = _get_dna()
    agg = int(dna.get('aggression', 50)) if dna else 50
    risk = int(dna.get('risk', 50)) if dna else 50
    dna_off = (agg + risk) % max(n, 1)
    start = (seed + len(_said) * 11 + _tactical_n * 3 + _dmg_hint_n + dna_off) % n
    for i in xrange(n):
        idx = (start + i) % n
        try:
            txt = pool[idx] % kw
        except Exception:
            txt = pool[idx]
        if txt not in _said:
            return txt, hint_id
    try:
        return pool[start % n] % kw, hint_id
    except Exception:
        return pool[start % n], hint_id


def _legacy_blocked(hint_id):
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        if sc_cfg.legacy_random_hints():
            return False
    except Exception:
        return False
    hid = hint_id or ''
    # Rule Engine mode: только фоновые phase_* по таймеру — не событийные tac_*
    for prefix in ('phase_', 'spg_phase_', 'td_phase_', 'ht_phase_'):
        if hid.startswith(prefix):
            return True
    return False


def _urgent(hint_id, text):
    global _last_text, _last_text_t
    if _legacy_blocked(hint_id):
        return
    if not text or not _hints_enabled() or not common.hints_combat_active():
        return
    try:
        from gui.mods.smart_guide import hint_coord as _hc
        if _hc.is_suppressed(hint_id):
            return
    except Exception:
        pass
    p = _avatar()
    if p is not None:
        veh = p.getVehicleAttached()
        if veh is not None:
            if _is_spg(veh):
                if not _spg_hint_id(hint_id):
                    return
            elif _is_lt(veh):
                if not _lt_hint_id(hint_id):
                    return
            elif _is_td(veh):
                if not _td_hint_id(hint_id):
                    return
            elif _is_ht(veh):
                if not _ht_hint_id(hint_id):
                    return
            elif hint_id.startswith('situ_'):
                pass
            elif _idle(veh) and hint_id in _IDLE_BLOCK:
                return
    if text in _said:
        return
    common.show_battle_hint(text, hint_id=hint_id)
    _said.add(text)
    _last_text = text
    _last_text_t = _now()
    common.info('hint %s' % hint_id)


def _reset_battle_state():
    global _prev_hp, _was_low, _was_spotted, _was_reloading, _battle_id
    global _last_pos, _still_since, _battle_start, _last_by_id, _last_any
    global _prev_dmg, _prev_frags, _no_dmg_done, _dmg_anchor_hp, _dmg_hint_n
    global _tactical_n, _said, _last_text, _last_text_t, _phase_done
    global _chip_accum, _tac_once, _blind_n, _dmg_times
    _prev_hp = None
    _was_low = False
    _was_spotted = False
    _was_reloading = False
    _battle_id = None
    _last_pos = None
    _still_since = 0.0
    _battle_start = 0.0
    _last_by_id = {}
    _last_any = 0.0
    _prev_dmg = 0
    _prev_frags = 0
    _no_dmg_done = False
    _dmg_anchor_hp = None
    _dmg_hint_n = 0
    _tactical_n = 0
    _said = set()
    _phase_done = set()
    _chip_accum = 0.0
    _tac_once = set()
    _blind_n = 0
    _dmg_times = []
    _last_text = u''
    _last_text_t = 0.0
    _last_cheer_t[0] = 0.0
    _cheer_frags[0] = 0
    common.reset_battle_hints()


def _battle_voice_level():
    """Болтливость: 0 тихо, 1 норма, 2 часто."""
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc
        return sc.battle_voice()
    except Exception:
        return 1


def _cheer(text, hint_id, min_level=1):
    """Реакция на хорошую игру голосом напарника. Минует тактические фильтры _urgent,
    но имеет общий кулдаун _CHEER_GAP (чтобы фраг и крупный выстрел не задвоились).
    min_level — минимальная болтливость для показа."""
    if not text or not _hints_enabled() or not common.in_battle():
        return
    if _battle_voice_level() < min_level:
        return
    now = _now()
    if (now - _last_cheer_t[0]) < _CHEER_GAP:
        return
    try:
        ok, _err = common.show_battle_hint(text, hint_id=hint_id)
    except Exception:
        ok = False
    if ok:
        _last_cheer_t[0] = now


def _voice_frag_cheer():
    try:
        from gui.mods.smart_guide.smart_coach import voice
        _cheer_frags[0] += 1
        return voice.frag_cheer(_cheer_frags[0])
    except Exception:
        return u''


def _voice_shot_cheer(dmg):
    try:
        from gui.mods.smart_guide.smart_coach import voice
        return voice.shot_cheer(dmg)
    except Exception:
        return u''


def _voice_death_reaction():
    if _battle_voice_level() < 1:
        return u'Вылет — разберёшь в итогах боя.'
    try:
        from gui.mods.smart_guide.smart_coach import voice
        elapsed = (_now() - _battle_start) if _battle_start else 0.0
        early = 0.0 < elapsed < 90.0
        return voice.death_reaction(voice.read_memory(), early=early, dmg=_prev_dmg)
    except Exception:
        return u'Вылет — разберёшь в итогах боя.'


def _on_new_battle(arena):
    global _battle_id, _was_spotted, _prev_hp, _was_low, _was_reloading
    global _last_pos, _still_since, _battle_start, _last_by_id, _last_any
    global _prev_dmg, _prev_frags, _no_dmg_done, _dmg_anchor_hp, _dmg_hint_n
    global _tactical_n, _said, _last_text, _last_text_t, _phase_done, _chip_accum, _tac_once
    global _blind_n, _dmg_times
    bid = getattr(arena, 'arenaUniqueID', None)
    if bid is None:
        try:
            bid = arena.period
        except Exception:
            bid = None
    if bid == _battle_id:
        return False
    _battle_id = bid
    common.set_last_arena(bid)
    common.reset_battle_hints()
    common.clear_live_snapshot()
    _was_spotted = False
    _was_reloading = False
    _prev_hp = None
    _was_low = False
    _last_pos = None
    _still_since = _now()
    _battle_start = _now()
    _last_by_id = {}
    _last_any = 0.0
    _prev_dmg = 0
    _prev_frags = 0
    _no_dmg_done = False
    _dmg_anchor_hp = None
    _dmg_hint_n = 0
    _tactical_n = 0
    _said = set()
    _phase_done = set()
    _chip_accum = 0.0
    _tac_once = set()
    _blind_n = 0
    _dmg_times = []
    try:
        from gui.mods.smart_guide.smart_coach import coach_runtime
        coach_runtime.on_battle_start()
    except Exception:
        pass
    try:
        from gui.mods.smart_guide import hint_coord as _hc
        _hc.reset()
    except Exception:
        pass
    _battle_dna.clear()
    _dna_loaded_for[0] = None
    common.log_info('[SmartCoach][battle] started period=%s' % getattr(arena, 'period', '?'))
    return True


def _live_stats(p, veh):
    vid = getattr(p, 'playerVehicleID', None)
    if vid is None:
        try:
            vid = veh.id
        except Exception:
            return None, None
    arena = p.arena
    try:
        st = common.own_battle_stats(p, vid)
        if st:
            dmg = int(st.get('damageDealt', 0) or 0)
            fr = int(st.get('killCount', 0) or st.get('kills', 0) or 0)
            return dmg, fr
    except Exception:
        pass
    try:
        sc = arena.statisticsCollector
        if sc is not None:
            st = sc.getVehicleStats(vid)
            if st is not None:
                dmg = int(getattr(st, 'damageDealt', 0) or 0)
                fr = int(getattr(st, 'killCount', 0) or 0)
                return dmg, fr
    except Exception:
        pass
    return None, None


def _damage_hint(veh, drop, hp, mhp, chip=False):
    global _dmg_anchor_hp, _dmg_hint_n
    if _dmg_hint_n >= 3 and _dmg_anchor_hp is not None:
        if hp > _dmg_anchor_hp - mhp * 0.12:
            return
    if _dmg_anchor_hp is not None and (_dmg_anchor_hp - hp) < max(90.0, mhp * 0.05):
        return
    tags = _veh_tags(veh)
    lit = _lit(veh)
    role = _role(tags)
    d = int(drop)
    if chip:
        if role == 'spg':
            key, hid = 'dmg_spg', 'dmg_spg'
        elif role == 'td':
            key, hid = 'dmg_td', 'dmg_td'
        elif role == 'ht':
            key, hid = 'dmg_ht', 'dmg_ht'
        else:
            key, hid = 'dmg_chip', 'dmg_chip'
    elif lit:
        key, hid = 'dmg_spot', 'dmg_spot'
    elif role == 'td':
        key, hid = 'dmg_td', 'dmg_td'
    elif role == 'ht':
        key, hid = 'dmg_ht', 'dmg_ht'
    elif role == 'lt':
        key, hid = 'dmg_lt', 'dmg_lt'
    elif role == 'spg':
        key, hid = 'dmg_spg', 'dmg_spg'
    elif role == 'mt':
        key, hid = 'dmg_mt', 'dmg_mt'
    elif not lit and d >= mhp * 0.1:
        key, hid = 'dmg_art', 'dmg_art'
    else:
        key, hid = 'dmg_pull', 'dmg_pull'
    txt, _ = _pick(key, hid, d=d)
    _urgent(hid, txt)
    _dmg_anchor_hp = hp
    _dmg_hint_n += 1


def _poll_phase(p, veh):
    global _phase_done
    if _idle(veh) or not _battle_start:
        return
    ph = _phase()
    if ph in _phase_done:
        return
    need = {'early': 14.0, 'mid': 70.0, 'late': 155.0}
    if (_now() - _battle_start) < need.get(ph, 9999.0):
        return
    pool = 'tac_' + ph
    if pool not in _POOLS:
        return
    _phase_done.add(ph)
    txt, _ = _pick(pool, 'phase_' + ph)
    _urgent('phase_' + ph, txt)


def _poll_tactical(p, veh):
    global _tactical_n
    if _idle(veh) or not _battle_start or _tactical_n >= 6:
        return
    tags = _veh_tags(veh)
    lit = _lit(veh)
    spotted = _team_spotted_enemies(p)
    my_dmg, _ = _live_stats(p, veh) or (0, 0)
    role = _role(tags)
    phase = _phase()
    us, them = _alive_counts(p)
    hp, mhp = _veh_hp(veh)
    hp_pct = int(100.0 * hp / max(mhp, 1.0))

    if them <= 4 and phase == 'late' and my_dmg > 300 and 'win_close' not in _tac_once:
        txt, _ = _pick('win_close', 'win_close')
        _urgent('win_close', txt)
        _tac_once.add('win_close')
        _tactical_n += 1
        return
    if spotted >= 2 and not lit and role in ('mt', 'ht', 'td') and 'flank' not in _tac_once:
        txt, _ = _pick('tac_flank', 'tac_flank', n=spotted)
        _urgent('tac_flank', txt)
        _tac_once.add('flank')
        _tactical_n += 1
        return
    if spotted > 0 and not lit:
        if role == 'td':
            pool = 'tac_spot_td'
        elif role == 'lt':
            pool = 'tac_spot_lt'
        else:
            pool = 'tac_spot_push'
        txt, _ = _pick(pool, 'tac_spot', n=spotted)
        _urgent('tac_spot', txt)
        _tactical_n += 1
        return
    if spotted > 0 and lit and my_dmg > 0 and 'bait' not in _tac_once:
        txt, _ = _pick('tac_bait', 'tac_bait')
        _urgent('tac_bait', txt)
        _tac_once.add('bait')
        _tactical_n += 1
        return
    if spotted == 0 and phase in ('mid', 'late') and role != 'spg' and 'dark' not in _tac_once:
        txt, _ = _pick('tac_dark', 'tac_dark')
        _urgent('tac_dark', txt)
        _tac_once.add('dark')
        _tactical_n += 1
        return
    if hp_pct < 40 and my_dmg > 0 and 'low_act' not in _tac_once:
        txt, _ = _pick('lowhp', 'lowhp', hp=hp_pct)
        _urgent('lowhp', txt)
        _tac_once.add('low_act')
        _tactical_n += 1


def _poll_spg_spotted(veh):
    global _was_spotted
    lit = _lit(veh)
    if lit and not _was_spotted:
        _was_spotted = True
        txt, _ = _pick('spg_lit', 'spg_lit')
        _urgent('spg_lit', txt)
    elif not lit and _was_spotted:
        _was_spotted = False
        txt, _ = _pick('spg_unlit', 'spg_unlit')
        _urgent('spg_unlit', txt)


def _poll_spg_reload(veh):
    global _was_reloading
    try:
        reloading = bool(veh.isGunReloading())
    except Exception:
        reloading = False
    if _was_reloading and not reloading:
        p = _avatar()
        spotted = _team_spotted_enemies(p) if p is not None else 0
        if spotted > 0:
            txt, _ = _pick('spg_reload_fire', 'spg_reload_fire')
            _urgent('spg_reload_fire', txt)
        else:
            txt, _ = _pick('spg_reload_hold', 'spg_reload_hold')
            _urgent('spg_reload_hold', txt)
    _was_reloading = reloading


def _poll_spg_static(veh):
    global _last_pos, _still_since
    try:
        pos = veh.position
        x, z = pos.x, pos.z
    except Exception:
        return
    now = _now()
    if _last_pos is None:
        _last_pos = (x, z)
        _still_since = now
        return
    if abs(x - _last_pos[0]) + abs(z - _last_pos[1]) > 2.5:
        _last_pos = (x, z)
        _still_since = now
        return
    dt = now - _still_since
    if dt > 24.0:
        txt, _ = _pick('spg_static', 'spg_static', t=dt)
        _urgent('spg_static', txt)
        _still_since = now


def _poll_spg_phase(p, veh):
    global _phase_done
    if not _battle_start:
        return
    ph = _phase()
    key = 'spg_' + ph
    if key in _phase_done:
        return
    need = {'early': 12.0, 'mid': 65.0, 'late': 150.0}
    if (_now() - _battle_start) < need.get(ph, 9999.0):
        return
    pool = 'tac_spg_' + ph
    if pool not in _POOLS:
        return
    _phase_done.add(key)
    txt, _ = _pick(pool, 'spg_phase_' + ph)
    _urgent('spg_phase_' + ph, txt)


def _poll_spg_tactical(p, veh):
    global _tactical_n
    if not _battle_start or _tactical_n >= 5:
        return
    spotted = _team_spotted_enemies(p)
    my_dmg, _ = _live_stats(p, veh) or (0, 0)
    phase = _phase()
    _, them = _alive_counts(p)
    if them <= 4 and phase == 'late' and my_dmg > 200 and 'spg_win' not in _tac_once:
        txt, _ = _pick('spg_win_close', 'spg_win_close')
        _urgent('spg_win_close', txt)
        _tac_once.add('spg_win')
        _tactical_n += 1
        return
    if spotted > 0:
        txt, _ = _pick('tac_spg_fire', 'spg_tac_fire', n=spotted)
        _urgent('spg_tac_fire', txt)
        _tactical_n += 1
        return
    if spotted == 0 and phase in ('mid', 'late') and 'spg_dark' not in _tac_once:
        txt, _ = _pick('tac_spg_dark', 'spg_tac_dark')
        _urgent('spg_tac_dark', txt)
        _tac_once.add('spg_dark')
        _tactical_n += 1


def _poll_spg_nodmg(p, veh):
    global _prev_dmg, _no_dmg_done
    dmg, _ = _live_stats(p, veh)
    if dmg is None:
        return
    _prev_dmg = max(_prev_dmg, dmg)
    if not _no_dmg_done and _battle_start and (_now() - _battle_start) > 95.0 and dmg == 0:
        t = _now() - _battle_start
        txt, _ = _pick('spg_nodmg', 'spg_nodmg', t=t)
        _urgent('spg_nodmg', txt)
        _no_dmg_done = True


def _poll_spg(p, veh):
    _sync_live_snapshot(p, veh)
    _poll_spg_spotted(veh)
    _poll_spg_reload(veh)
    _poll_spg_static(veh)
    _poll_spg_phase(p, veh)
    _poll_spg_tactical(p, veh)
    _poll_situational(p, veh)
    _poll_spg_nodmg(p, veh)


def _poll_td(p, veh):
    _sync_live_snapshot(p, veh)
    _poll_td_spotted(veh)
    _poll_td_reload(veh)
    _poll_td_static(veh)
    _poll_td_phase(p, veh)
    _poll_td_tactical(p, veh)
    _poll_situational(p, veh)
    _poll_td_nodmg(p, veh)


def _poll_td_spotted(veh):
    global _was_spotted
    lit = _lit(veh)
    if lit and not _was_spotted:
        _was_spotted = True
        txt, _ = _pick('td_lit', 'td_lit')
        _urgent('td_lit', txt)
    elif not lit and _was_spotted:
        _was_spotted = False
        txt, _ = _pick('td_unlit', 'td_unlit')
        _urgent('td_unlit', txt)


def _poll_td_reload(veh):
    global _was_reloading
    try:
        reloading = bool(veh.isGunReloading())
    except Exception:
        reloading = False
    if _was_reloading and not reloading:
        p = _avatar()
        spotted = _team_spotted_enemies(p) if p is not None else 0
        if spotted > 0:
            txt, _ = _pick('td_reload_fire', 'td_reload_fire')
            _urgent('td_reload_fire', txt)
        else:
            txt, _ = _pick('td_reload_hold', 'td_reload_hold')
            _urgent('td_reload_hold', txt)
    _was_reloading = reloading


def _poll_td_static(veh):
    global _last_pos, _still_since
    try:
        pos = veh.position
        x, z = pos.x, pos.z
    except Exception:
        return
    now = _now()
    if _last_pos is None:
        _last_pos = (x, z)
        _still_since = now
        return
    if abs(x - _last_pos[0]) + abs(z - _last_pos[1]) > 2.0:
        _last_pos = (x, z)
        _still_since = now
        return
    dt = now - _still_since
    if dt > 28.0:
        txt, _ = _pick('td_static', 'td_static', t=dt)
        _urgent('td_static', txt)
        _still_since = now


def _poll_td_phase(p, veh):
    global _phase_done
    if not _battle_start:
        return
    ph = _phase()
    key = 'td_' + ph
    if key in _phase_done:
        return
    need = {'early': 10.0, 'mid': 52.0, 'late': 135.0}
    if (_now() - _battle_start) < need.get(ph, 9999.0):
        return
    pool = 'tac_td_' + ph
    if pool not in _POOLS:
        return
    _phase_done.add(key)
    txt, _ = _pick(pool, 'td_phase_' + ph)
    _urgent('td_phase_' + ph, txt)


def _poll_td_tactical(p, veh):
    global _tactical_n
    if not _battle_start or _tactical_n >= 7:
        return
    spotted = _team_spotted_enemies(p)
    lit = _lit(veh)
    phase = _phase()
    my_dmg, _ = _live_stats(p, veh) or (0, 0)
    _, them = _alive_counts(p)

    if lit and 'td_lit_tac' not in _tac_once:
        txt, _ = _pick('td_lit', 'td_tac_lit')
        _urgent('td_tac_lit', txt)
        _tac_once.add('td_lit_tac')
        _tactical_n += 1
        return
    if spotted > 0 and not lit:
        txt, _ = _pick('tac_td_fire', 'td_tac_fire', n=spotted)
        _urgent('td_tac_fire', txt)
        _tactical_n += 1
        return
    if spotted == 0 and phase in ('mid', 'late') and 'td_dark' not in _tac_once:
        txt, _ = _pick('tac_td_dark', 'td_tac_dark')
        _urgent('td_tac_dark', txt)
        _tac_once.add('td_dark')
        _tactical_n += 1
        return
    if them <= 4 and phase == 'late' and my_dmg > 250 and 'td_win' not in _tac_once:
        txt, _ = _pick('win_close', 'td_win_close')
        _urgent('td_win_close', txt)
        _tac_once.add('td_win')
        _tactical_n += 1


def _poll_td_nodmg(p, veh):
    global _prev_dmg, _no_dmg_done
    dmg, _ = _live_stats(p, veh)
    if dmg is None:
        return
    _prev_dmg = max(_prev_dmg, dmg)
    if not _no_dmg_done and _battle_start and (_now() - _battle_start) > 78.0 and dmg == 0:
        t = _now() - _battle_start
        txt, _ = _pick('td_nodmg', 'td_nodmg', t=t)
        _urgent('td_nodmg', txt)
        _no_dmg_done = True


def _poll_ht(p, veh):
    _sync_live_snapshot(p, veh)
    _poll_ht_spotted(veh)
    _poll_ht_reload(veh)
    _poll_ht_phase(p, veh)
    _poll_ht_tactical(p, veh)
    _poll_situational(p, veh)
    _poll_ht_nodmg(p, veh)


def _note_damage(veh, drop, lit):
    global _blind_n, _dmg_times
    if drop < 25:
        return
    t = _now()
    if not lit:
        _blind_n += 1
    _dmg_times.append(t)
    cut = t - 15.0
    if cut > 0:
        _dmg_times = [x for x in _dmg_times if x >= cut]


def _poll_situational(p, veh):
    global _tactical_n
    if not _battle_start or _tactical_n >= 10:
        return
    role = _role(_veh_tags(veh))
    lit = _lit(veh)
    hp, mhp = _veh_hp(veh)
    hp_pct = int(100.0 * hp / max(mhp, 1.0))
    allies = _nearby_allies(p, veh)
    spotted = _team_spotted_enemies(p)
    phase = _phase()
    t = _now()
    hits = len([x for x in _dmg_times if t and (t - x) <= 14.0])
    my_dmg, _ = _live_stats(p, veh) or (0, 0)
    retreat_hp = {'spg': 32, 'lt': 35, 'td': 30, 'ht': 28, 'mt': 30}.get(role, 30)
    alone_ok = role != 'lt' or lit or _blind_n > 0 or hits >= 1
    # «один / нависаешь — откат» — только если рядом враги или по тебе стреляют
    threat = hits >= 1 or _enemies_near(p, veh) > 0

    if hp_pct < retreat_hp and allies <= 1 and (lit or hits >= 1) and 'situ_retreat' not in _tac_once:
        pool = _situ_pool('retreat', role)
        txt, _ = _pick(pool, 'situ_retreat', hp=hp_pct)
        _urgent('situ_retreat', txt)
        _tac_once.add('situ_retreat')
        _tactical_n += 1
        return
    if allies == 0 and phase != 'early' and alone_ok and threat and 'situ_alone' not in _tac_once:
        pool = _situ_pool('alone', role)
        txt, _ = _pick(pool, 'situ_alone')
        _urgent('situ_alone', txt)
        _tac_once.add('situ_alone')
        _tactical_n += 1
        return
    if (_blind_n > 0 and not lit and spotted == 0 and allies <= 1 and _nearby_allies(p, veh, 300.0) < 2
            and 'situ_push' not in _tac_once):
        pool = _situ_pool('push', role)
        txt, _ = _pick(pool, 'situ_push')
        _urgent('situ_push', txt)
        _tac_once.add('situ_push')
        _tactical_n += 1
        return
    if _blind_n > 0 and not lit and 'situ_blind' not in _tac_once:
        pool = _situ_pool('blind', role)
        txt, _ = _pick(pool, 'situ_blind')
        _urgent('situ_blind', txt)
        _tac_once.add('situ_blind')
        _tactical_n += 1
        return
    focus_hp = 60 if role in ('ht', 'mt') else 50
    if hits >= 2 and lit and hp_pct < focus_hp and 'situ_focus' not in _tac_once:
        pool = _situ_pool('focus', role)
        txt, _ = _pick(pool, 'situ_focus')
        _urgent('situ_focus', txt)
        _tac_once.add('situ_focus')
        _tactical_n += 1
        return
    if (allies == 0 and phase in ('mid', 'late') and not lit and _blind_n == 0 and threat
            and hits == 0 and my_dmg < 250 and 'situ_overext' not in _tac_once):
        pool = _situ_pool('overext', role)
        if pool in _POOLS:
            txt, _ = _pick(pool, 'situ_overext')
            _urgent('situ_overext', txt)
            _tac_once.add('situ_overext')
            _tactical_n += 1
            return
    if hp_pct < 42 and lit and allies == 0 and 'situ_retreat_soft' not in _tac_once:
        pool = _situ_pool('retreat', role)
        txt, _ = _pick(pool, 'situ_retreat_soft', hp=hp_pct)
        _urgent('situ_retreat_soft', txt)
        _tac_once.add('situ_retreat_soft')
        _tactical_n += 1


def _poll_ht_spotted(veh):
    global _was_spotted
    lit = _lit(veh)
    if lit and not _was_spotted:
        _was_spotted = True
        txt, _ = _pick('ht_lit', 'ht_lit')
        _urgent('ht_lit', txt)
    elif not lit and _was_spotted:
        _was_spotted = False
        txt, _ = _pick('ht_unlit', 'ht_unlit')
        _urgent('ht_unlit', txt)


def _poll_ht_reload(veh):
    global _was_reloading
    try:
        reloading = bool(veh.isGunReloading())
    except Exception:
        reloading = False
    if _was_reloading and not reloading:
        p = _avatar()
        spotted = _team_spotted_enemies(p) if p is not None else 0
        if spotted > 0:
            txt, _ = _pick('ht_reload_fire', 'ht_reload_fire')
            _urgent('ht_reload_fire', txt)
        else:
            txt, _ = _pick('ht_reload_hold', 'ht_reload_hold')
            _urgent('ht_reload_hold', txt)
    _was_reloading = reloading


def _poll_ht_phase(p, veh):
    global _phase_done
    if not _battle_start:
        return
    ph = _phase()
    key = 'ht_' + ph
    if key in _phase_done:
        return
    need = {'early': 12.0, 'mid': 58.0, 'late': 145.0}
    if (_now() - _battle_start) < need.get(ph, 9999.0):
        return
    pool = 'tac_ht_' + ph
    if pool not in _POOLS:
        return
    _phase_done.add(key)
    txt, _ = _pick(pool, 'ht_phase_' + ph)
    _urgent('ht_phase_' + ph, txt)


def _poll_ht_tactical(p, veh):
    global _tactical_n
    if not _battle_start or _tactical_n >= 10:
        return
    spotted = _team_spotted_enemies(p)
    lit = _lit(veh)
    my_dmg, _ = _live_stats(p, veh) or (0, 0)
    hp, mhp = _veh_hp(veh)
    hp_pct = int(100.0 * hp / max(mhp, 1.0))
    phase = _phase()
    _, them = _alive_counts(p)

    if spotted >= 2 and not lit and 'ht_push' not in _tac_once:
        txt, _ = _pick('tac_ht_push', 'ht_tac_push', n=spotted)
        _urgent('ht_tac_push', txt)
        _tac_once.add('ht_push')
        _tactical_n += 1
        return
    if lit and my_dmg > 0 and hp_pct < 75 and 'ht_tank' not in _tac_once:
        txt, _ = _pick('tac_ht_tank', 'ht_tac_tank')
        _urgent('ht_tac_tank', txt)
        _tac_once.add('ht_tank')
        _tactical_n += 1
        return
    if spotted > 0 and not lit:
        txt, _ = _pick('tac_ht_push', 'ht_tac_spot', n=spotted)
        _urgent('ht_tac_spot', txt)
        _tactical_n += 1
        return
    if spotted == 0 and phase in ('mid', 'late') and my_dmg < 350 and 'ht_go' not in _tac_once:
        txt, _ = _pick('tac_ht_mid', 'ht_tac_go')
        _urgent('ht_tac_go', txt)
        _tac_once.add('ht_go')
        _tactical_n += 1
        return
    if them <= 4 and phase == 'late' and my_dmg > 400 and 'ht_win' not in _tac_once:
        txt, _ = _pick('win_close', 'ht_win_close')
        _urgent('ht_win_close', txt)
        _tac_once.add('ht_win')
        _tactical_n += 1


def _poll_ht_nodmg(p, veh):
    global _prev_dmg, _no_dmg_done
    dmg, _ = _live_stats(p, veh)
    if dmg is None:
        return
    _prev_dmg = max(_prev_dmg, dmg)
    if not _no_dmg_done and _battle_start and (_now() - _battle_start) > 82.0 and dmg == 0:
        t = _now() - _battle_start
        txt, _ = _pick('ht_nodmg', 'ht_nodmg', t=t)
        _urgent('ht_nodmg', txt)
        _no_dmg_done = True


def _on_observed(vehicle_id, detection_type=None):
    global _was_spotted
    if not common.cfg('hints') or not common.hints_combat_active():
        return
    p = _avatar()
    if p is None:
        return
    veh = p.getVehicleAttached()
    if veh is None or veh.id != vehicle_id:
        return
    try:
        from constants import VEHICLE_DETECTION_TYPES as VDT
        if detection_type == VDT.NONE:
            return
    except Exception:
        if detection_type is not None and not detection_type:
            return
    _was_spotted = True
    if _is_spg(veh):
        pool, hid = 'spg_lit', 'spg_lit'
    elif _is_td(veh):
        pool, hid = 'td_lit', 'td_lit'
    elif _is_ht(veh):
        pool, hid = 'ht_lit', 'ht_lit'
    else:
        pool, hid = 'spot', 'spot'
    txt, _ = _pick(pool, hid)
    _urgent(hid, txt)


def _on_vehicle_killed(*args):
    if not common.cfg('hints'):
        return
    p = _avatar()
    if p is None:
        return
    my = getattr(p, 'playerVehicleID', None)
    if my is None:
        return
    victim = killer = None
    if len(args) >= 2:
        victim, killer = args[0], args[1]
    elif len(args) == 1:
        victim = args[0]
    if killer == my:
        # фраг -> живая реакция напарника (celebration), а не тактическая подсказка
        _cheer(_voice_frag_cheer(), 'cheer_frag')
    elif victim == my:
        dead = _voice_death_reaction()
        veh = p.getVehicleAttached()
        if veh and _is_spg(veh):
            _urgent('spg_dead', dead)
        elif veh and _is_td(veh):
            _urgent('td_dead', dead)
        elif veh and _is_ht(veh):
            _urgent('ht_dead', dead)
        else:
            _urgent('dead', dead)


def _poll_spotted(veh):
    global _was_spotted
    lit = _lit(veh)
    if lit and not _was_spotted:
        _was_spotted = True
        txt, _ = _pick('spot', 'spot')
        _urgent('spot', txt)
    elif not lit and _was_spotted:
        _was_spotted = False
        txt, _ = _pick('unspot', 'unspot')
        _urgent('unspot', txt)


def _poll_reload(veh):
    global _was_reloading
    try:
        reloading = bool(veh.isGunReloading())
    except Exception:
        reloading = False
    if _was_reloading and not reloading:
        if _lit(veh):
            txt, _ = _pick('reload_spot', 'reload_spot')
            _urgent('reload_spot', txt)
        else:
            txt, _ = _pick('reload_safe', 'reload_safe')
            _urgent('reload_safe', txt)
    _was_reloading = reloading


def _poll_stale_pos(veh):
    if _idle(veh):
        return
    global _last_pos, _still_since
    try:
        pos = veh.position
        x, z = pos.x, pos.z
    except Exception:
        return
    now = _now()
    if _last_pos is None:
        _last_pos = (x, z)
        _still_since = now
        return
    if abs(x - _last_pos[0]) + abs(z - _last_pos[1]) > 3.0:
        _last_pos = (x, z)
        _still_since = now
        return
    limit = 28.0 if 'AT-SPG' in _veh_tags(veh) else 42.0
    if (now - _still_since) > limit:
        txt, _ = _pick('stale', 'stale')
        _urgent('stale', txt)
        _still_since = now


def _sync_live_snapshot(p, veh):
    try:
        vid = getattr(p, 'playerVehicleID', None)
        if vid is None:
            vid = veh.id
        st = common.own_battle_stats(p, vid)
        if st:
            common.update_live_snapshot(st, common.veh_comp_from_vehicle(veh))
    except Exception:
        pass


def _poll_combat_stats(p, veh):
    global _prev_dmg, _prev_frags, _no_dmg_done
    dmg, fr = _live_stats(p, veh)
    if dmg is None:
        return
    _sync_live_snapshot(p, veh)
    # крупный выстрел -> реакция напарника (prev>0: пропускаем накопленный урон на 1-м поле)
    delta = dmg - _prev_dmg
    prev = _prev_dmg
    _prev_dmg = max(_prev_dmg, dmg)
    # порог крупного выстрела: на «часто» (уровень 2) ниже — больше реакций
    shot_min = 250 if _battle_voice_level() >= 2 else _BIG_HIT_MIN
    if prev > 0 and delta >= shot_min:
        _cheer(_voice_shot_cheer(delta), 'cheer_hit', min_level=1)
    if fr > _prev_frags:
        _prev_frags = fr
    elif not _no_dmg_done and _battle_start and (_now() - _battle_start) > 85.0 and dmg == 0:
        t = _now() - _battle_start
        if _is_lt(veh):
            if t > 95.0:
                txt, _ = _pick('lt_nodmg', 'lt_nodmg', t=t)
                _urgent('lt_nodmg', txt)
        elif not _idle(veh):
            txt, _ = _pick('no_dmg', 'no_dmg', t=t)
            _urgent('no_dmg', txt)
        _no_dmg_done = True


def _tick():
    global _prev_hp, _was_low, _chip_accum
    try:
        runtime = _battle_runtime_enabled()
        legacy = _hints_enabled()
        if not (runtime or legacy) or not common.in_battle():
            _reset_battle_state()
            BigWorld.callback(_poll_gap(), _tick)
            return
        p = _avatar()
        if p is None:
            BigWorld.callback(_poll_gap(), _tick)
            return
        arena = p.arena
        if not _battle_active(arena):
            BigWorld.callback(_poll_gap(), _tick)
            return
        _on_new_battle(arena)
        # только свой танк — не советы «за союзника» в постмортеме
        if not common.player_tank_alive():
            BigWorld.callback(_poll_gap(), _tick)
            return
        veh = common.player_own_vehicle()
        if veh is None:
            BigWorld.callback(_poll_gap(), _tick)
            return
        hp, mhp = _veh_hp(veh)
        ratio = hp / max(mhp, 1.0)
        if legacy and _prev_hp is not None and _prev_hp > hp:
            drop = _prev_hp - hp
            _note_damage(veh, drop, _lit(veh))
            if drop >= max(40.0, mhp * 0.02):
                try:
                    from gui.mods.smart_guide.smart_coach import coach_runtime
                    coach_runtime.note_damage(p, veh, _still_since)
                except Exception:
                    pass
            if drop >= max(70.0, mhp * 0.035):
                _damage_hint(veh, drop, hp, mhp)
            elif drop >= 22.0:
                _chip_accum += drop
                if _chip_accum >= 95.0:
                    _damage_hint(veh, _chip_accum, hp, mhp, chip=True)
                    _chip_accum = 0.0
        elif runtime and _prev_hp is not None and _prev_hp > hp:
            drop = _prev_hp - hp
            if drop >= max(40.0, mhp * 0.02):
                try:
                    from gui.mods.smart_guide.smart_coach import coach_runtime
                    coach_runtime.note_damage(p, veh, _still_since)
                except Exception:
                    pass
        if legacy:
            if _is_spg(veh):
                if ratio < 0.35 and not _was_low:
                    hp_pct = int(100.0 * ratio)
                    txt, _ = _pick('spg_lowhp', 'spg_lowhp', hp=hp_pct)
                    _urgent('spg_lowhp', txt)
                _was_low = ratio < 0.35
                _prev_hp = hp
                _poll_spg(p, veh)
            elif _is_td(veh):
                if ratio < 0.35 and not _was_low:
                    hp_pct = int(100.0 * ratio)
                    txt, _ = _pick('td_lowhp', 'td_lowhp', hp=hp_pct)
                    _urgent('td_lowhp', txt)
                _was_low = ratio < 0.35
                _prev_hp = hp
                _poll_td(p, veh)
            elif _is_ht(veh):
                if ratio < 0.35 and not _was_low:
                    hp_pct = int(100.0 * ratio)
                    txt, _ = _pick('ht_lowhp', 'ht_lowhp', hp=hp_pct)
                    _urgent('ht_lowhp', txt)
                _was_low = ratio < 0.35
                _prev_hp = hp
                _poll_ht(p, veh)
            else:
                if ratio < 0.35 and not _was_low:
                    hp_pct = int(100.0 * ratio)
                    txt, _ = _pick('lowhp', 'lowhp', hp=hp_pct)
                    _urgent('lowhp', txt)
                _was_low = ratio < 0.35
                _prev_hp = hp
                _poll_spotted(veh)
                _poll_reload(veh)
                _poll_stale_pos(veh)
                _poll_combat_stats(p, veh)
                _poll_phase(p, veh)
                _poll_tactical(p, veh)
                _poll_situational(p, veh)
        else:
            _prev_hp = hp
        if runtime:
            try:
                from gui.mods.smart_guide.smart_coach import coach_runtime
                coach_runtime.on_tick(p, veh, _still_since)
            except Exception:
                pass
    except Exception as ex:
        common.info('hints tick: %s' % ex)
    try:
        BigWorld.callback(_poll_gap(), _tick)
    except Exception:
        pass


def _on_battle_ready(*_a, **_k):
    pass


def capture_end_snapshot():
    """Сохранить статистику боя перед выходом (реплей / ранний leave)."""
    try:
        p = _avatar()
        if p is not None:
            veh = p.getVehicleAttached()
            if veh is not None:
                _sync_live_snapshot(p, veh)
            else:
                vid = getattr(p, 'playerVehicleID', None)
                arena = getattr(p, 'arena', None)
                if vid is not None and arena is not None:
                    st = common.own_battle_stats(p, vid)
                    if st:
                        common.update_live_snapshot(st, None)
    except Exception:
        pass
    if common.live_snapshot_blob() is None and _prev_dmg > 0:
        comp = None
        try:
            p = _avatar()
            veh = p.getVehicleAttached() if p is not None else None
            if veh is not None:
                comp = common.veh_comp_from_vehicle(veh)
        except Exception:
            pass
        common.update_live_snapshot({
            'damageDealt': _prev_dmg,
            'killCount': _prev_frags,
            'shotCount': max(1, _prev_dmg // 100),
        }, comp)
    common.stash_live_snapshot()


def _on_battle_end(*_a, **_k):
    capture_end_snapshot()
    _reset_battle_state()
    common.clear_battle_hud()
    try:
        from gui.mods.smart_guide import minimap_tactics
        minimap_tactics.destroy()
    except Exception:
        pass


def _hook_events():
    global _hooked, _kill_hooked
    if _hooked:
        return True
    try:
        from PlayerEvents import g_playerEvents
        g_playerEvents.onObservedByEnemy += _on_observed
        if hasattr(g_playerEvents, 'onVehicleKilled'):
            g_playerEvents.onVehicleKilled += _on_vehicle_killed
            _kill_hooked = True
        g_playerEvents.onAvatarReady += _on_battle_ready
        g_playerEvents.onAvatarBecomeNonPlayer += _on_battle_end
        _hooked = True
        common.info('hints: events OK')
        return True
    except Exception as ex:
        common.info('hints hook: %s' % ex)
        return False


def init():
    global _inited
    if _inited:
        common.log_info('[SmartCoach][battle] hooks skipped already registered')
        return
    _inited = True
    runtime = _battle_runtime_enabled()
    legacy = _hints_enabled()
    if not runtime and not legacy:
        common.info('hints: disabled')
        return
    if not legacy:
        common.info('hints: legacy idle (hard stabilize — Rule Engine only)')
    else:
        try:
            from gui.mods.smart_guide.smart_coach import settings as sc_cfg
            sc_cfg.load()
            if sc_cfg.legacy_random_hints():
                common.info('hints: legacy phrase-pools ON (user settings)')
            else:
                common.info('hints: legacy phrase-pools idle (Rule Engine + damage hints)')
        except Exception:
            pass
    if not _hook_events():
        try:
            BigWorld.callback(2.0, _hook_events)
        except Exception:
            pass
    try:
        BigWorld.callback(2.0, _tick)
        if legacy:
            n = sum(len(v) for v in _POOLS.itervalues())
            common.info('hints: v%s phrases=%d by-class' % (common.VERSION, n))
    except Exception as ex:
        common.info('hints init: %s' % ex)


def fini():
    global _hooked, _kill_hooked
    if _hooked:
        try:
            from PlayerEvents import g_playerEvents
            g_playerEvents.onObservedByEnemy -= _on_observed
            if _kill_hooked and hasattr(g_playerEvents, 'onVehicleKilled'):
                g_playerEvents.onVehicleKilled -= _on_vehicle_killed
            g_playerEvents.onAvatarReady -= _on_battle_ready
            g_playerEvents.onAvatarBecomeNonPlayer -= _on_battle_end
        except Exception:
            pass
        _hooked = False
        _kill_hooked = False
    _reset_battle_state()
    common.clear_battle_hud()
