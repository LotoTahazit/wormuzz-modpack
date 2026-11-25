# -*- coding: utf-8 -*-
"""Smart Coach 2.0 — сбор статистики одного боя."""
from __future__ import print_function

import time

_session = None


def _now():
    return time.time()


def _veh_name(veh):
    try:
        return getattr(veh, 'userName', u'?')
    except Exception:
        return u'?'


def _class_from_tags(tags):
    """Class tags beat wheeledVehicle (Saladin = mt, not lt)."""
    t = tags or ()
    if 'SPG' in t:
        return 'spg'
    if 'AT-SPG' in t:
        return 'td'
    if 'heavyTank' in t:
        return 'ht'
    if 'mediumTank' in t:
        return 'mt'
    if 'lightTank' in t:
        return 'lt'
    if 'wheeledVehicle' in t:
        return 'lt'
    return 'mt'


def _class_from_comp(comp):
    if not comp:
        return None
    try:
        from items import vehicles
        tags = set(getattr(vehicles.getVehicleType(comp), 'tags', ()) or ())
        return _class_from_tags(tags)
    except Exception:
        return None


def _tank_name_from_comp(comp):
    if not comp:
        return None
    try:
        from items import vehicles
        vt = vehicles.getVehicleType(comp)
        name = getattr(vt, 'userString', None)
        if name:
            return name if isinstance(name, unicode) else unicode(name)
    except Exception:
        pass
    return None


def _veh_class(veh):
    tags = set()
    try:
        td = veh.typeDescriptor
        tags.update(getattr(td.type, 'tags', None) or ())
        tags.update(getattr(td, 'tags', None) or ())
    except Exception:
        pass
    try:
        tags.update(getattr(veh.type, 'tags', None) or ())
    except Exception:
        pass
    if tags:
        return _class_from_tags(tags)
    try:
        from gui.mods.smart_guide import common
        return _class_from_comp(common.veh_comp_from_vehicle(veh)) or 'mt'
    except Exception:
        return 'mt'


def _veh_tier(veh):
    try:
        return int(getattr(veh, 'level', 0) or getattr(veh.type, 'level', 0) or 0)
    except Exception:
        return 0


def _tier_from_comp(comp):
    if not comp:
        return 0
    try:
        from items import vehicles
        return int(getattr(vehicles.getVehicleType(comp), 'level', 0) or 0)
    except Exception:
        return 0


def _map_name(arena):
    try:
        at = arena.arenaType
        return getattr(at, 'name', None) or getattr(at, 'geometryName', u'?')
    except Exception:
        return u'?'


def _stats_blob(p, veh):
    try:
        from gui.mods.smart_guide import common
        vid = getattr(p, 'playerVehicleID', None) or veh.id
        return common.own_battle_stats(p, vid) or {}
    except Exception:
        return {}


def _int(d, *keys):
    for k in keys:
        v = d.get(k) if isinstance(d, dict) else getattr(d, k, None)
        if v is not None:
            try:
                return int(v)
            except Exception:
                pass
    return 0


class BattleSession(object):
    def __init__(self, arena, veh):
        from gui.mods.smart_guide import common
        self.started = _now()
        self.arena_id = getattr(arena, 'arenaUniqueID', None)
        self.map = _map_name(arena)
        self.tank = _veh_name(veh)
        self.tank_class = _veh_class(veh)
        self.veh_comp = None
        try:
            self.veh_comp = veh.intCD
        except Exception:
            pass
        if not self.veh_comp:
            self.veh_comp = common.veh_comp_from_vehicle(veh)
        self.tier = _veh_tier(veh) or _tier_from_comp(self.veh_comp)
        common.stash_battle_vehicle(
            comp=self.veh_comp, tank_class=self.tank_class,
            name=self.tank, tier=self.tier)
        self.last_pos = None
        self.distance = 0.0
        self.idle_sec = 0.0
        self._last_move = _now()
        self.death_time = None
        self.death_cause = None
        self._dmg_events = 0
        self._last_dmg_t = 0.0
        self._alone_at_death = False

    def tick(self, p, veh):
        try:
            pos = veh.position
            x, z = pos.x, pos.z
        except Exception:
            return
        now = _now()
        if self.last_pos is not None:
            dx = x - self.last_pos[0]
            dz = z - self.last_pos[1]
            dist = (dx * dx + dz * dz) ** 0.5
            self.distance += dist
            if dist < 0.4:
                self.idle_sec += now - self._last_move
            else:
                self._last_move = now
        self.last_pos = (x, z)

    def note_damage(self):
        self._dmg_events += 1
        self._last_dmg_t = _now()

    def note_death(self, alone=False):
        self.death_time = _now() - self.started
        self._alone_at_death = alone
        if self._last_dmg_t and (_now() - self._last_dmg_t) < 8.0:
            self.death_cause = 'repeek'
        elif alone:
            self.death_cause = 'no_support'
        else:
            self.death_cause = 'overextend'

    def finalize(self, results_blob=None, win=None):
        from gui.mods.smart_guide import common
        br = {}
        if results_blob:
            br = common.parse_battle_results(results_blob)
            comp = common.battle_veh_comp(results_blob) or self.veh_comp
            if comp:
                self.veh_comp = comp
                cls = _class_from_comp(comp)
                if cls:
                    self.tank_class = cls
                name = _tank_name_from_comp(comp)
                if name:
                    self.tank = name
                tier = _tier_from_comp(comp)
                if tier:
                    self.tier = tier
        common.stash_battle_vehicle(
            comp=self.veh_comp, tank_class=self.tank_class,
            name=self.tank, tier=getattr(self, 'tier', 0))
        alive = br.get('survived', True) if br else self.death_time is None
        battle_time = int(br.get('battle_duration_sec') or br.get('battleTime') or 0)
        if battle_time <= 0:
            battle_time = int(max(0, _now() - self.started))
        death_t = int(br.get('player_death_time_sec') or 0)
        if not alive and death_t <= 0 and self.death_time is not None:
            death_t = int(self.death_time)
        rec = {
            'ts': int(self.started),
            'arena': self.arena_id,
            'map': self.map,
            'tank': self.tank,
            'class': self.tank_class,
            'veh': self.veh_comp,
            'battleTime': battle_time,
            'battle_duration_sec': battle_time,
            'player_death_time_sec': death_t if not alive else battle_time,
            'survival': battle_time if alive else (death_t or battle_time),
            'won': bool(win) if win is not None else None,
            'damage': br.get('dmg', 0),
            'assist': br.get('assist', 0),
            'blocked': br.get('blocked', 0),
            'received': br.get('received', 0),
            'shots': br.get('shots', 0),
            'hits': br.get('pierced', 0),
            'pens': br.get('pierced', 0),
            'spotted': br.get('spotted', 0),
            'distance': int(self.distance),
            'idleSec': int(self.idle_sec),
            'alive': alive,
            'deathCause': self.death_cause,
        }
        return rec


def active():
    return _session


def start(arena, veh):
    global _session
    _session = BattleSession(arena, veh)
    return _session


def from_results(results_blob, win=None):
    """Запись боя только из итогов (если сессия уже сброшена)."""
    from gui.mods.smart_guide import common
    br = common.parse_battle_results(results_blob)
    lb = common.last_battle_vehicle() or {}
    comp = common.battle_veh_comp(results_blob) or lb.get('comp')
    cls = _class_from_comp(comp) or lb.get('class') or 'mt'
    tank = _tank_name_from_comp(comp) or lb.get('name') or u'?'
    tier = _tier_from_comp(comp) or lb.get('tier') or 0
    common.stash_battle_vehicle(comp=comp, tank_class=cls, name=tank, tier=tier)
    alive = br.get('survived', True)
    bt = int(br.get('battle_duration_sec') or br.get('battleTime') or 0)
    if bt <= 0:
        bt = 600
    death_t = int(br.get('player_death_time_sec') or 0)
    if not alive and death_t <= 0:
        death_t = max(60, bt // 3)
    return {
        'ts': int(_now()),
        'arena': common.last_arena_id(),
        'map': u'?',
        'tank': tank,
        'class': cls,
        'veh': comp,
        'battleTime': bt,
        'battle_duration_sec': bt,
        'player_death_time_sec': death_t if not alive else bt,
        'survival': bt if alive else death_t,
        'damage': br.get('dmg', 0),
        'assist': br.get('assist', 0),
        'blocked': br.get('blocked', 0),
        'shots': br.get('shots', 0),
        'hits': br.get('pierced', 0),
        'pens': br.get('pierced', 0),
        'spotted': br.get('spotted', 0),
        'received': br.get('received', 0),
        'distance': 0,
        'idleSec': 0,
        'alive': alive,
        'won': bool(win) if win is not None else None,
        'deathCause': None,
    }


def clear():
    global _session
    _session = None


def tick(p, veh):
    if _session is not None:
        _session.tick(p, veh)
