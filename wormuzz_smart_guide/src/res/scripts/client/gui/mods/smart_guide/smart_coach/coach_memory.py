# -*- coding: utf-8 -*-
"""Smart Coach — память тренера: куда игрок встал на старте и чем кончился бой.

У каждого игрока своя: res_mods/configs/wormuzz/smart_coach_memory.json.
По ней стартовая метка советует клетку, которая лучше работает именно у него
(любые карты и танки, в том числе без точек в tactical_maps.json).
"""
from __future__ import print_function

import json
import math
import os
import time

from gui.mods.smart_guide import common

SCHEMA = 1
MAX_BATTLES = 1000
_FILE = 'smart_coach_memory.json'
_BAK = 'smart_coach_memory.bak.json'

# «Куда встал»: сек боя после отсчёта. До 20 с — выезд с респа, 20–45 — маршрут (вес меньше).
_ROUTE_FROM = 20.0
OPEN_FROM = 45.0
OPEN_TO = 150.0
_TICK = 1.0
_LATE_TICK = 3.0

# Сглаживание: PRIOR_K псевдо-боёв приора; клетка из базы чуть лучше среднего;
# соседние клетки делят часть опыта; UCB — немного исследовать редкие клетки.
PRIOR_K = 4.0
DB_BONUS = 0.04
DB_NEAR_BONUS = 0.02
EDGE_SHARE = 0.3
DIAG_SHARE = 0.15
UCB_C = 0.02
MIN_OVERRIDE = 3  # своя клетка вместо клетки из базы — от 3 боёв
MIN_UNKNOWN = 2   # карта/класс без базы — своя клетка от 2 боёв
MIN_LINE = 2      # строку «по вашему опыту» показываем от 2 боёв
SAME_TANK_W = 1.5
# Нет боёв на этом танке — опыт роли (у нового танка роль есть сразу, по характеристикам):
# та же роль 1.0, роль не записана 0.7, другая роль того же класса 0.3.
ROLE_W_SAME = 1.0
ROLE_W_UNKNOWN = 0.7
ROLE_W_OTHER = 0.3
HALF_LIFE = 400.0
SIDE_R = 0.3
ENEMY_BASE_R = 0.25
EARLY_DEATH_S = 180
START_MIN_NORM = 0.15  # стартовая клетка не «прямо перед танком» (~150 м на карте 1 км)

# Поддержка команды: союзник «на моём фланге» — ближе SUPPORT_R (норма отрыва роли, как
# _ALONE_M в dynamic_intents). Опыт делится по условиям: один / пара / группа (2+);
# успех с группой не считается успехом в одиночку (и наоборот).
SUPPORT_R = {'ht': 180.0, 'mt': 220.0, 'lt': 260.0, 'td': 300.0}
ENEMY_R = 350.0
BUCKETS = ('alone', 'few', 'group')
SUPPORT_CHECK_T = (12.0, 25.0, 45.0)  # сек боя: союзники уже разъехались — проверить свою клетку
_PROJECT_S = 45.0               # куда союзник доедет при той же скорости
_PROJECT_MAX_M = 300.0
_MOVED_M = 40.0
# Итоги боя, из которого вышли раньше конца: сервер отдаёт их только когда бой кончится.
PENDING_MAX_S = 3 * 3600.0
_POLL_DELAYS = (15.0, 30.0, 60.0)
_POLL_EVERY = 120.0
BATTLE_OVER_S = 20 * 60.0   # с начала боя: бой точно закончился
MAX_FAILS_AFTER_END = 3     # сервер столько раз не дал итоги закончившегося боя — их не будет

# «Хороший» урон за бой по уровню — нормировка урона/ассиста.
_TIER_DMG = {1: 250, 2: 350, 3: 450, 4: 550, 5: 700, 6: 900, 7: 1150, 8: 1500,
             9: 1900, 10: 2400, 11: 2800}
# (победа, выживание, урон+ассист, засвет)
_WEIGHTS = {'lt': (0.30, 0.20, 0.25, 0.25), 'spg': (0.30, 0.20, 0.50, 0.0)}
_W_DEFAULT = (0.35, 0.25, 0.30, 0.10)
_RESULT_KEYS = ('dmg', 'assist', 'spotted', 'alive', 'battle_t', 'death_t',
                'veh', 'tier', 'cls', 'tank', 'bonus')
_ROWS = 'ABCDEFGHJK'

_data = None
_path_override = None
_qa_learn = None
_live = None
_token = 0
_cache_gen = 0
_awaiting = set()
_orphans = {}
_inflight = {}
_fails = {}
_fail_logged = set()
_hooked = False


def _log(msg):
    common.log_info('[SmartCoach][memory] ' + msg)


def learning_enabled():
    """Галочка «Учиться на моих боях»: выкл — не запоминает и не советует по памяти."""
    if _qa_learn is not None:
        return bool(_qa_learn)
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        return bool(sc_cfg.enabled() and sc_cfg.learn_from_battles())
    except Exception:
        return False


# ---------- файл ----------

def path():
    if _path_override:
        return _path_override
    try:
        cwd = os.getcwd()
        if cwd:
            return os.path.join(cwd, 'res_mods', 'configs', 'wormuzz', _FILE)
    except Exception:
        pass
    return None


def _empty():
    return {'schema': SCHEMA, 'battles': [], 'updated': 0}


def _migrate(data):
    if not isinstance(data, dict):
        return _empty()
    try:
        schema = int(data.get('schema', 0) or 0)
    except Exception:
        schema = 0
    battles = data.get('battles')
    out = {
        'schema': SCHEMA,
        'battles': [b for b in (battles if isinstance(battles, list) else []) if isinstance(b, dict)],
        'updated': data.get('updated', 0),
    }
    if schema > SCHEMA:
        out['readonly'] = True  # файл от новой версии мода — не затираем
        _log('newer schema=%d read-only' % schema)
    return out


def load():
    global _data
    if _data is not None:
        return _data
    p = path()
    data = None
    for cand in (p, p + '.tmp' if p else None):
        if not cand or not os.path.isfile(cand):
            continue
        try:
            with open(cand, 'rb') as f:
                data = json.loads(f.read().decode('utf-8'))
            break
        except Exception as ex:
            _log('load failed file=%s err=%s' % (os.path.basename(cand), ex))
    _data = _migrate(data)
    return _data


def save():
    data = load()
    if data.get('readonly'):
        return False
    p = path()
    if not p:
        return False
    data['battles'] = data['battles'][-MAX_BATTLES:]
    data['updated'] = int(time.time())
    head = json.dumps({'schema': SCHEMA, 'updated': data['updated'],
                       'count': len(data['battles'])}, sort_keys=True)
    # одна запись на строку: файл читается глазами и не раздувается отступами
    body = ',\n'.join(json.dumps(b, sort_keys=True) for b in data['battles'])
    text = head[:-1] + ', "battles": [\n' + body + '\n]}\n'
    tmp = p + '.tmp'
    try:
        folder = os.path.dirname(p)
        if folder and not os.path.isdir(folder):
            os.makedirs(folder)
        with open(tmp, 'wb') as f:
            f.write(text)
        if os.path.isfile(p):
            os.remove(p)
        os.rename(tmp, p)
        return True
    except Exception as ex:
        _log('save failed err=%s' % ex)
        return False


def reset():
    """«Сбросить память тренера»: файл → smart_coach_memory.bak.json. → число боёв или -1."""
    global _data
    p = path()
    n = len(load().get('battles') or [])
    try:
        if p and os.path.isfile(p):
            bak = os.path.join(os.path.dirname(p), _BAK)
            if os.path.isfile(bak):
                os.remove(bak)
            os.rename(p, bak)
        if p and os.path.isfile(p + '.tmp'):
            os.remove(p + '.tmp')
    except Exception as ex:
        _log('reset failed err=%s' % ex)
        return -1
    _data = _empty()
    _awaiting.clear()
    _orphans.clear()
    _log('reset battles=%d' % n)
    return n


def battles():
    return list(load().get('battles') or [])


# ---------- клетки ----------

def _square(pos):
    try:
        from gui.mods.smart_guide import tactical_recorder as tr
        return tr._square_from_norm(pos)
    except Exception:
        return u''


def _rc(sq):
    if not sq or len(sq) != 2 or sq[0].upper() not in _ROWS or not sq[1].isdigit():
        return None
    return _ROWS.index(sq[0].upper()), (int(sq[1]) - 1) % 10


def _share(a, b):
    """Доля опыта клетки a, которая достаётся клетке b (сама 1, соседи меньше)."""
    ra, rb = _rc(a), _rc(b)
    if ra is None or rb is None:
        return 0.0
    dr, dc = abs(ra[0] - rb[0]), abs(ra[1] - rb[1])
    if dr == 0 and dc == 0:
        return 1.0
    if dr <= 1 and dc <= 1:
        return EDGE_SHARE if dr + dc == 1 else DIAG_SHARE
    return 0.0


def _d2(a, b):
    return (float(a[0]) - float(b[0])) ** 2 + (float(a[1]) - float(b[1])) ** 2


def _near_enemy_base(pos, home):
    """У зеркального респа (вражеской базы): туда стартовую метку не ставим."""
    if not home or not pos:
        return False
    return _d2(pos, (1.0 - float(home[0]), 1.0 - float(home[1]))) < ENEMY_BASE_R ** 2


def _forbidden(map_key, pos):
    try:
        from gui.mods.smart_guide import no_go_zones as ngz
        return bool(ngz.pos_forbidden(map_key, pos))
    except Exception:
        return False


# ---------- старт боя: где игрок встал ----------

def new_session(arena_id, map_key, bonus=None):
    return {
        'arena': arena_id, 'map': map_key, 'bonus': bonus, 'ts': int(time.time()),
        'cells': {}, 'last_sq': u'', 'last_pos': None, 'spawn_pos': None, 'side': u'',
        'veh': None, 'cls': u'', 'tier': 0, 'tank': u'', 'role': u'',
        'seen_alive': False, 'died_t': None, 'alive_end': None, 'last_t': 0,
        'won': None, 'draw': False, 'ended': False,
        # союзники/враги рядом на старте; респы союзников — понять, кто куда поехал
        'sup_n': 0, 'sup_sum': 0.0, 'sup_cls': {}, 'foes': 0, 'ally_spawn': {},
        'checks': [], 'team_note': False,
    }


def _sample_weight(t):
    if t < _ROUTE_FROM:
        return 0.0
    if t < OPEN_FROM:
        return 0.35
    return 1.0


def add_sample(live, t, pos):
    """Точка своего танка: t — сек боя (None = отсчёт), pos — миникарта [0..1]."""
    if not live or not pos or len(pos) < 2:
        return
    pos = [round(float(pos[0]), 4), round(float(pos[1]), 4)]
    # респ — только с отсчёта/первых секунд (переподключение в середине боя не считаем)
    if live.get('spawn_pos') is None and (t is None or t < _ROUTE_FROM):
        live['spawn_pos'] = list(pos)
    if t is None or t > OPEN_TO:
        return
    live['last_t'] = max(int(live.get('last_t') or 0), int(t))
    sq = _square(pos)
    if not sq:
        return
    live['last_sq'], live['last_pos'] = sq, list(pos)
    w = _sample_weight(float(t))
    if w <= 0:
        return
    c = live['cells'].setdefault(sq, [0.0, 0.0, 0.0])
    c[0] += w
    c[1] += w * pos[0]
    c[2] += w * pos[1]


def settle(live):
    """→ (клетка, pos, доля времени): где игрок провёл больше всего времени на старте."""
    cells = (live or {}).get('cells') or {}
    total = sum(c[0] for c in cells.values())
    if total > 0:
        sq, c = max(cells.items(), key=lambda kv: (kv[1][0], kv[0]))
        return sq, [round(c[1] / c[0], 3), round(c[2] / c[0], 3)], round(c[0] / total, 2)
    if live and live.get('last_sq') and live.get('last_pos'):
        return live['last_sq'], [round(v, 3) for v in live['last_pos']], 0.0
    return u'', None, 0.0


def support_bucket(allies):
    """Союзников рядом в среднем → 'alone' / 'few' (один-два) / 'group' (2+)."""
    if allies is None:
        return None
    a = float(allies)
    if a < 0.75:
        return 'alone'
    if a < 1.75:
        return 'few'
    return 'group'


def _bucket_share(rec_b, cur_b):
    """Сколько опыта из условий rec_b переносится на нынешние cur_b (группа → один: 0)."""
    if cur_b is None:
        return 1.0
    if rec_b not in BUCKETS:
        return 0.5
    d = abs(BUCKETS.index(rec_b) - BUCKETS.index(cur_b))
    return 1.0 if d == 0 else (0.5 if d == 1 else 0.0)


def add_support_sample(live, allies, by_cls=None, foes=0):
    """Одна точка старта: союзники рядом (по классам) и враги, пришедшие на фланг."""
    live['sup_n'] = int(live.get('sup_n') or 0) + 1
    live['sup_sum'] = float(live.get('sup_sum') or 0.0) + float(allies)
    cls_sum = live.setdefault('sup_cls', {})
    for c, n in (by_cls or {}).iteritems():
        cls_sum[c] = cls_sum.get(c, 0) + n
    live['foes'] = max(int(live.get('foes') or 0), int(foes or 0))


def support_summary(live):
    """→ (союзников рядом в среднем, условие, {класс: в среднем}) за окно старта."""
    n = int((live or {}).get('sup_n') or 0)
    if not n:
        return None, None, {}
    avg = float(live.get('sup_sum') or 0.0) / n
    by_cls = dict((c, round(v / float(n), 1)) for c, v in (live.get('sup_cls') or {}).iteritems()
                  if v / float(n) >= 0.1)
    return round(avg, 2), support_bucket(avg), by_cls


def _xz(pos):
    if hasattr(pos, 'x'):
        return float(pos.x), float(pos.z)
    return float(pos[0]), float(pos[2])


def _seg_dist(pt, a, b):
    vx, vz = b[0] - a[0], b[1] - a[1]
    ll = vx * vx + vz * vz
    u = 0.0 if ll <= 0 else max(0.0, min(1.0, ((pt[0] - a[0]) * vx + (pt[1] - a[1]) * vz) / ll))
    return math.hypot(pt[0] - (a[0] + u * vx), pt[1] - (a[1] + u * vz))


def team_spread(vehicles, spawns, t):
    """Союзники без САУ: (класс, где сейчас, куда доедут, едет ли) — мировые x, z.

    Направление — смещение от респа; прогноз на _PROJECT_S с той же скоростью (≤ _PROJECT_MAX_M).
    """
    out = []
    for vid, (x, z, ally, cls) in vehicles.iteritems():
        if not ally or cls == 'spg':
            continue
        sx, sz = spawns.get(vid, (x, z))
        dx, dz = x - sx, z - sz
        moved = math.hypot(dx, dz)
        if moved < _MOVED_M:
            out.append((cls, (x, z), (x, z), False))
            continue
        k = min(_PROJECT_S / max(float(t or 0), 5.0), _PROJECT_MAX_M / moved)
        out.append((cls, (x, z), (x + dx * k, z + dz * k), True))
    return out


def support_at(spread, world_pos, radius):
    """Сколько союзников будет у точки: уже рядом или едут через неё."""
    return sum(1 for _c, cur, proj, _m in spread if _seg_dist(world_pos, cur, proj) <= radius)


def team_target(spread, radius):
    """Куда едет больше всего союзников → ((x, z), сколько) или None (меньше двоих)."""
    pts = [proj for _c, _cur, proj, moving in spread if moving]
    best = []
    for c in pts:
        near = [q for q in pts if math.hypot(q[0] - c[0], q[1] - c[1]) <= radius]
        if len(near) > len(best):
            best = near
    if len(best) < 2:
        return None
    return (sum(q[0] for q in best) / len(best), sum(q[1] for q in best) / len(best)), len(best)


# СТ на старте: клетка, куда стекаются тяжи, — клинч и броня, не их игра. Своя — с СТ/ЛТ.
_HEAVY_LANE_MIN = 2
_LANE_SPLIT_M = 250.0  # группа СТ/ЛТ должна ехать не туда же, где тяжи


def lane_mix(spread, world_pos, radius):
    """(тяжей, СТ/ЛТ) у точки: уже рядом или едут через неё."""
    ht = mt = 0
    for cls, cur, proj, _m in spread:
        if _seg_dist(world_pos, cur, proj) <= radius:
            if cls == 'ht':
                ht += 1
            elif cls in ('mt', 'lt'):
                mt += 1
    return ht, mt


def medium_target(spread, radius, away_from=None):
    """Куда едут союзные СТ/ЛТ не вместе с тяжами → ((x, z), сколько) или None."""
    tt = team_target([s for s in spread if s[0] in ('mt', 'lt')], radius)
    if not tt:
        return None
    if away_from is not None and math.hypot(
            tt[0][0] - away_from[0], tt[0][1] - away_from[1]) < _LANE_SPLIT_M:
        return None
    return tt


def decide_lane(cls, plan_sq, mix, med=None, my_pos=None, min_norm=None, learned=False):
    """СТ: стартовая клетка — направление тяжей? → {'action': 'keep'|'redirect'|'note', ...}.

    mix = (тяжей, СТ/ЛТ) у клетки; med = (pos, клетка, сколько) — группа СТ/ЛТ в другом месте.
    Клетку, где игрок сам побеждал (learned), не трогаем."""
    keep = {'action': 'keep'}
    if cls != 'mt' or not plan_sq or learned:
        return keep
    ht, mt = mix
    if ht < _HEAVY_LANE_MIN or ht <= mt:
        return keep
    head = u'На %s едут тяжи (%d) — СТ в их клинче делать нечего.' % (plan_sq, ht)
    if (med and med[1] and med[1] != plan_sq and med[2] >= 2
            and not _near_spawn(med[0], my_pos, min_norm)):
        n = int(med[2])
        return {'action': 'redirect', 'square': med[1], 'pos': list(med[0]), 'source': 'lane',
                'lines': [head, u'Езжай к своим СТ на %s — туда едут %d %s.' % (
                    med[1], n, _plural(n, u'машина', u'машины', u'машин')),
                          u'Играй от обзора и манёвра, бей в борта.']}
    return {'action': 'note', 'square': plan_sq,
            'lines': [head, u'Играй за тяжами второй линией — в клинч не лезь.',
                      u'Стреляй по засвету, ищи борта.']}


def battle_score(rec):
    """Оценка боя 0..1 по классу: победа, выживание, урон+ассист к уровню, засвет."""
    cls = rec.get('cls') or ''
    w_win, w_surv, w_dmg, w_spot = _WEIGHTS.get(cls, _W_DEFAULT)
    parts = []
    if rec.get('draw'):
        parts.append((w_win, 0.5))
    elif rec.get('won') is not None:
        parts.append((w_win, 1.0 if rec.get('won') else 0.0))
    alive = rec.get('alive')
    if alive is True:
        parts.append((w_surv, 1.0))
    elif alive is False:
        dt = float(rec.get('death_t') or 0)
        bt = float(rec.get('battle_t') or 0)
        ref = max(240.0, min(bt or 420.0, 420.0))
        parts.append((w_surv, max(0.0, min(1.0, dt / ref)) if dt > 0 else 0.3))
    if rec.get('dmg') is not None:
        norm = float(_TIER_DMG.get(int(rec.get('tier') or 0), 1200))
        assist = float(rec.get('assist') or 0) * (1.0 if cls == 'lt' else 0.5)
        parts.append((w_dmg, min(1.0, (float(rec.get('dmg') or 0) + assist) / norm / 1.3)))
    if w_spot and rec.get('spotted') is not None:
        parts.append((w_spot, min(1.0, float(rec.get('spotted') or 0) / 3.0)))
    tot = sum(w for w, _ in parts)
    if tot <= 0:
        return None
    return round(sum(w * v for w, v in parts) / tot, 3)


def record_from_session(live):
    """Сессия старта → запись памяти (без итогов сервера) или None."""
    if not live or not live.get('map') or live.get('spawn_pos') is None:
        return None
    sq, pos, share = settle(live)
    if not sq:
        return None
    died = live.get('died_t')
    rec = {
        'arena': live.get('arena'), 'ts': live.get('ts'), 'map': live['map'],
        'side': live.get('side') or u'', 'spawn': list(live['spawn_pos']),
        'bonus': live.get('bonus'), 'veh': live.get('veh'), 'tank': live.get('tank') or u'',
        'cls': live.get('cls') or u'', 'tier': int(live.get('tier') or 0),
        'role': live.get('role') or u'',
        'square': sq, 'pos': pos, 'share': share,
        'won': live.get('won'), 'draw': bool(live.get('draw')),
        'alive': False if died is not None else live.get('alive_end'),
        'death_t': int(died) if died is not None else None,
        'battle_t': int(live.get('last_t') or 0) if live.get('ended') else None,
        'dmg': None, 'assist': None, 'spotted': None, 'src': 'local',
    }
    sup, sup_b, sup_cls = support_summary(live)
    rec.update({'sup': sup, 'sup_b': sup_b, 'sup_cls': sup_cls, 'foes': int(live.get('foes') or 0)})
    rec['score'] = battle_score(rec)
    return rec


def _find(arena_id):
    if arena_id is None:
        return None
    for rec in reversed(load()['battles']):
        if rec.get('arena') == arena_id:
            return rec
    return None


def _apply_outcome(rec, out):
    for k in _RESULT_KEYS:
        if out.get(k) is not None:
            rec[k] = out[k]
    if out.get('won') is not None:
        rec['won'] = out['won']
    if out.get('draw'):
        rec['won'], rec['draw'] = None, True
    if rec.get('alive'):
        rec['death_t'] = None
    rec['src'] = 'server'
    rec['score'] = battle_score(rec)


def store(rec):
    """Запись боя: новая или слияние с уже записанной по arena (серверное не затираем)."""
    if not rec:
        return False
    data = load()
    old = _find(rec.get('arena'))
    if old is None:
        data['battles'].append(rec)
        old = rec
    elif old.get('src') != 'server':
        old.update(rec)
    out = _orphans.pop(rec.get('arena'), None)
    if out:
        _apply_outcome(old, out)
    if old.get('src') != 'server' and old.get('arena') is not None:
        _awaiting.add(old.get('arena'))
    ok = save()
    _log('recorded map=%s side=%s cls=%s tier=%s sq=%s share=%.2f allies=%s(%s) foes=%s '
         'won=%s alive=%s score=%s src=%s total=%d' % (
             old.get('map'), old.get('side') or '-', old.get('cls') or '-', old.get('tier'),
             old.get('square'), float(old.get('share') or 0), old.get('sup'), old.get('sup_b') or '-',
             old.get('foes'), old.get('won'), old.get('alive'), old.get('score'), old.get('src'),
             len(data['battles'])))
    return ok


# ---------- итоги боя ----------

def _win_from_root(root, personal):
    cblk = root.get('common') if isinstance(root.get('common'), dict) else {}
    winner = cblk.get('winnerTeam')
    team = personal.get('team') if isinstance(personal, dict) else None
    pers = root.get('personal') if isinstance(root.get('personal'), dict) else {}
    if team is None:
        for v in pers.itervalues():
            if isinstance(v, dict) and v.get('team') is not None:
                team = v.get('team')
                break
    if team is None:
        dbid = (pers.get('avatar') or {}).get('accountDBID') if isinstance(pers.get('avatar'), dict) else None
        players = root.get('players') if isinstance(root.get('players'), dict) else {}
        team = (players.get(dbid) or {}).get('team') if dbid is not None else None
    try:
        winner, team = int(winner), int(team)
    except Exception:
        return None, False
    if winner == 0:
        return None, True
    return winner == team, False


def outcome_from_results(root):
    """Итоги боя (fullForm) → поля памяти; None, если это не итоги."""
    if not isinstance(root, dict) or not (
            'personal' in root or 'common' in root or 'arenaUniqueID' in root):
        return None
    br = common.parse_battle_results(root)
    personal = common.personal_battle_blob(root) or {}
    out = {
        'arena': root.get('arenaUniqueID'),
        'dmg': int(br.get('dmg', 0) or 0),
        'assist': int(br.get('assist', 0) or 0),
        'spotted': int(br.get('spotted', 0) or 0),
        'alive': bool(br.get('survived', True)),
        'battle_t': int(br.get('battle_duration_sec') or 0) or None,
    }
    if not out['alive']:
        out['death_t'] = int(br.get('player_death_time_sec') or 0) or None
    out['won'], out['draw'] = _win_from_root(root, personal)
    cblk = root.get('common') if isinstance(root.get('common'), dict) else {}
    if cblk.get('bonusType') is not None:
        out['bonus'] = cblk.get('bonusType')
    comp = common.type_comp_descr(common.veh_comp_from_results(root))
    if comp:
        out['veh'] = int(comp)
        try:
            from gui.mods.smart_guide.smart_coach import statistics
            out['tier'] = statistics._tier_from_comp(comp) or None
            out['cls'] = statistics._class_from_comp(comp)
            out['tank'] = statistics._tank_name_from_comp(comp)
        except Exception:
            pass
    return out


def apply_results(root):
    """Итоги сервера → дополнить запись этого боя. True, если запись нашлась."""
    out = outcome_from_results(root)
    if not out or out.get('arena') is None:
        return False
    rec = _find(out['arena'])
    if rec is None:
        # итоги раньше записи старта (или старта не было) — подождут
        _orphans[out['arena']] = out
        while len(_orphans) > 4:
            _orphans.pop(next(iter(_orphans)))
        return False
    _apply_outcome(rec, out)
    _awaiting.discard(out['arena'])
    save()
    _log('results map=%s sq=%s won=%s draw=%s alive=%s dmg=%s score=%s' % (
        rec.get('map'), rec.get('square'), rec.get('won'), rec.get('draw'),
        rec.get('alive'), rec.get('dmg'), rec.get('score')))
    return True


# ---------- рекомендация ----------

def _plural(n, one, few, many):
    n = abs(int(n))
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def _cell():
    return {'n': 0, 'px': 0.0, 'py': 0.0, 'pn': 0, 'b': {}}


def _bstat():
    return {'n': 0, 'known': 0, 'wins': 0, 'alive': 0, 'early': 0, 'tank': 0,
            'ne': 0.0, 'w': 0.0, 's': 0.0}


def _role_weight(rec, veh=None, role=None):
    """Насколько бой похож на нынешний танк: тот же танк > та же роль > другая роль класса."""
    if veh and rec.get('veh') == veh:
        return SAME_TANK_W
    if not role:
        return 1.0
    if not rec.get('role'):
        return ROLE_W_UNKNOWN
    return ROLE_W_SAME if rec.get('role') == role else ROLE_W_OTHER


def _same_side(rec, spawn_pos, side):
    sp = rec.get('spawn')
    if spawn_pos and sp and len(sp) >= 2:
        return _d2(sp, spawn_pos) <= SIDE_R ** 2
    if side and rec.get('side'):
        return rec.get('side') == side
    return True


def evidence(map_key, cls, spawn_pos=None, side=None, bonus=None, veh=None, role=None):
    """Опыт игрока по клеткам для (карта, свой респ, класс): {клетка: {'b': {условие: счётчики}}}.

    Бои взвешены по похожести танка (_role_weight); в счёт «N боёв» идут тот же танк и та же роль.
    """
    cells = {}
    rows = load()['battles']
    last = len(rows) - 1
    for i, rec in enumerate(rows):
        if rec.get('map') != map_key or rec.get('cls') != cls:
            continue
        if bonus is not None and rec.get('bonus') not in (None, bonus):
            continue
        if not _same_side(rec, spawn_pos, side):
            continue
        sq = rec.get('square')
        if _rc(sq) is None:
            continue
        c = cells.setdefault(sq, _cell())
        c['n'] += 1
        pos = rec.get('pos')
        if pos and len(pos) >= 2:
            c['px'] += float(pos[0])
            c['py'] += float(pos[1])
            c['pn'] += 1
        st = c['b'].setdefault(rec.get('sup_b') if rec.get('sup_b') in BUCKETS else '?', _bstat())
        rw = _role_weight(rec, veh, role)
        st['ne'] += rw
        if rw >= ROLE_W_UNKNOWN:
            st['n'] += 1
            st['tank'] += 1 if veh and rec.get('veh') == veh else 0
            if rec.get('won') is not None:
                st['known'] += 1
                st['wins'] += 1 if rec.get('won') else 0
            if rec.get('alive'):
                st['alive'] += 1
            elif rec.get('alive') is False and 0 < int(rec.get('death_t') or 0) < EARLY_DEATH_S:
                st['early'] += 1
        sc = rec.get('score')
        if sc is None:
            continue
        w = 0.5 ** ((last - i) / HALF_LIFE) * rw
        st['w'] += w
        st['s'] += w * float(sc)
    return cells


def baseline(cls):
    """Средняя оценка игрока на этом классе (сжата к 0.5, пока боёв мало)."""
    s, n = 0.0, 0
    for rec in load()['battles']:
        if rec.get('cls') == cls and rec.get('score') is not None:
            s += float(rec['score'])
            n += 1
    return max(0.3, min(0.7, (0.5 * 6.0 + s) / (6.0 + n)))


def _bshare(b, cur_b):
    return _bucket_share(None if b == '?' else b, cur_b)


def view(c, cur_b=None):
    """Опыт клетки при нынешней поддержке: бои (доля > 0), n_eff и с кем он набран (need)."""
    out = {'n': 0, 'known': 0, 'wins': 0, 'alive': 0, 'early': 0, 'tank': 0, 'n_eff': 0.0,
           'w': 0.0, 'need': None}
    sup = alone = 0
    for b, st in ((c or {}).get('b') or {}).iteritems():
        if b in ('few', 'group'):
            sup += st['n']
        elif b == 'alone':
            alone += st['n']
        f = _bshare(b, cur_b)
        if f <= 0:
            continue
        for k in ('n', 'known', 'wins', 'alive', 'early', 'tank'):
            out[k] += st[k]
        out['n_eff'] += f * st['ne']
        out['w'] += f * st['w']
    if sup + alone:
        if sup >= 0.7 * (sup + alone):
            out['need'] = 'support'
        elif alone >= 0.7 * (sup + alone):
            out['need'] = 'alone'
        else:
            out['need'] = 'mixed'
    return out


def _mean(sq, cells, prior, cur_b=None):
    w = s = 0.0
    for other, c in cells.iteritems():
        f = _share(other, sq)
        if f <= 0:
            continue
        for b, st in c['b'].iteritems():
            g = f * _bshare(b, cur_b)
            if g > 0:
                w += g * st['w']
                s += g * st['s']
    return (prior * PRIOR_K + s) / (PRIOR_K + w)


def _role_label(role):
    try:
        from gui.mods.smart_guide import tactical_map_planner as tmp
        return tmp._role_label(role)
    except Exception:
        return role


def experience_line(sq, v, cur_b=None, role=None):
    """«По вашему опыту: E5 — 4 боя, 3 победы.» (от MIN_LINE боёв; «с союзниками», если так и было;
    «(ТТ пуш)» — опыт в основном с других танков этой роли)."""
    n = int((v or {}).get('n') or 0)
    if n < MIN_LINE:
        return u''
    who = u' (%s)' % _role_label(role) if role and int(v.get('tank') or 0) * 2 < n else u''
    head = u'По вашему опыту%s: %s — %d %s' % (who, sq, n, _plural(n, u'бой', u'боя', u'боёв'))
    if n >= 3 and v.get('early', 0) * 2 > n:
        return head + u', рано гибли в %d: осторожнее.' % v['early']
    if v.get('known'):
        w = v.get('wins', 0)
        body = head + u', %d %s' % (w, _plural(w, u'победа', u'победы', u'побед'))
    else:
        body = head + u', выжили в %d' % v.get('alive', 0)
    if cur_b is None and v.get('need') == 'support':
        body += u' (с союзниками)'  # на отсчёте разъезд команды ещё не виден — честно об условии
    return body + u'.'


def _near_spawn(pos, spawn_pos, min_norm=None):
    """Точка «прямо перед танком»: ближе min_norm или в той же/соседней клетке."""
    if not pos or not spawn_pos:
        return False
    if _d2(pos, spawn_pos) < float(min_norm or START_MIN_NORM) ** 2:
        return True
    a, b = _rc(_square(pos)), _rc(_square(spawn_pos))
    return bool(a and b and abs(a[0] - b[0]) <= 1 and abs(a[1] - b[1]) <= 1)


def recommend(map_key, cls, spawn_pos=None, db_entry=None, side=None, veh=None, bonus=None,
              support=None, min_norm=None, role=None):
    """Клетка старта по опыту игрока.

    support(pos) — сколько союзников будет у точки (известно, когда команда разъехалась);
    None — на отсчёте. Опыт с группой не переносится на клетку, где сейчас будешь один.
    → {'square', 'pos', 'source': 'db'|'learned', 'battles', 'wins', 'mean', 'line', ...} или None.
    'db' — оставить клетку из базы (строка опыта, если он есть); 'learned' — своя клетка игрока.
    """
    if not map_key or not cls or cls == 'unknown' or not learning_enabled():
        return None
    live = _live or {}
    if live.get('map') == map_key and live.get('veh') is None:
        try:  # стартовую метку могут спросить раньше первого тика памяти
            own = common.player_own_vehicle()
            if own is not None:
                _fill_vehicle(live, own)
        except Exception:
            pass
    if live.get('map') == map_key:
        veh = veh or live.get('veh')
        role = role or live.get('role')
        bonus = bonus if bonus is not None else live.get('bonus')
        spawn_pos = spawn_pos or live.get('spawn_pos')
    if cls == 'spg':
        support = None  # САУ своим флангом не живёт
    cells = evidence(map_key, cls, spawn_pos, side, bonus, veh, role)
    if not cells:
        return None
    base = baseline(cls)
    db_sq = (db_entry or {}).get('square') or u''
    if _rc(db_sq) is None:
        db_sq = u''
    total = sum(c['n'] for c in cells.values())
    cands = {}
    if db_sq:
        cands[db_sq] = list((db_entry or {}).get('pos') or [])
    for sq, c in cells.iteritems():
        if sq in cands or not c['pn']:
            continue
        pos = [round(c['px'] / c['pn'], 3), round(c['py'] / c['pn'], 3)]
        if (_near_enemy_base(pos, spawn_pos) or _forbidden(map_key, pos)
                or _near_spawn(pos, spawn_pos, min_norm)):
            continue
        cands[sq] = pos
    scored = []
    for sq, pos in cands.iteritems():
        prior = base
        if db_sq:
            f = _share(db_sq, sq)
            prior += DB_BONUS if f >= 1.0 else (DB_NEAR_BONUS if f > 0 else 0.0)
        allies = float(support(pos)) if support is not None and pos else None
        cur_b = support_bucket(allies)
        mean = _mean(sq, cells, prior, cur_b)
        v = view(cells.get(sq), cur_b)
        ucb = mean + UCB_C * math.sqrt(math.log(1.0 + total) / (1.0 + v['w']))
        scored.append((ucb, sq, mean, pos, v, cur_b, allies))
    scored.sort(key=lambda x: (-x[0], x[1]))
    pick = None
    for row in scored:
        sq, mean, v = row[1], row[2], row[4]
        if sq == db_sq:
            pick = row + ('db',)
            break
        # 1–2 удачных боя не перебивают базу; на карте без базы — от 2 боёв и не хуже среднего.
        # Считаются только бои в похожих условиях поддержки (с группой ≠ одному).
        if v['n_eff'] >= (MIN_OVERRIDE if db_sq else MIN_UNKNOWN) and mean >= base:
            pick = row + ('learned',)
            break
    if pick is None:
        _log('pick map=%s cls=%s db=%s none cands=%d total=%d support=%s' % (
            map_key, cls, db_sq or '-', len(cands), total, 'known' if support else '-'))
        return None
    _ucb, sq, mean, pos, v, cur_b, allies, source = pick
    out = {
        'square': sq, 'pos': list(pos or []), 'source': source, 'mean': round(mean, 3),
        'base': round(base, 3), 'battles': v['n'], 'wins': v['wins'], 'known': v['known'],
        'alive': v['alive'], 'need': v['need'], 'bucket': cur_b, 'allies': allies,
        'tank_battles': v['tank'], 'role': role, 'line': experience_line(sq, v, cur_b, role),
    }
    _log('pick map=%s cls=%s role=%s db=%s pick=%s src=%s n=%d tank=%d wins=%d/%d need=%s now=%s '
         'mean=%.2f base=%.2f total=%d' % (map_key, cls, role or '-', db_sq or '-', sq, source,
                                           v['n'], v['tank'], v['wins'], v['known'], v['need'] or '-',
                                           cur_b or '-', mean, base, total))
    return out


def decide_support(map_key, cls, spawn_pos, plan_sq, plan_pos, support, db_entry=None,
                   team=None, my_pos=None, min_norm=None, veh=None, role=None):
    """Команда разъехалась: держать ли стартовую клетку.

    Клетка «работала с союзниками», а сейчас туда никто не едет → не толкать туда:
    лучшая клетка с поддержкой (по опыту) или к своим (team = (pos, клетка, сколько едет)),
    иначе прямо сказать, что фланг пустой. → {'action': 'keep'|'redirect'|'warn', ...}.
    """
    keep = {'action': 'keep'}
    if (not plan_sq or not plan_pos or support is None or cls in ('spg', '', 'unknown')
            or not learning_enabled()):
        return keep
    cur_b = support_bucket(float(support(plan_pos)))
    if cur_b != 'alone':
        return keep
    live = _live or {}
    if live.get('map') == map_key:
        veh, role = veh or live.get('veh'), role or live.get('role')
    cells = evidence(map_key, cls, spawn_pos, veh=veh, role=role)
    v_all = view(cells.get(plan_sq))
    v_now = view(cells.get(plan_sq), cur_b)
    base = baseline(cls)
    # работала только с поддержкой: в одиночку боёв нет или они хуже среднего
    if v_all['need'] != 'support' or v_all['n'] < MIN_LINE or (
            v_now['n_eff'] >= 1.0 and _mean(plan_sq, cells, base, cur_b) >= base):
        return keep
    head = u'На %s своих нет — там вы играли с союзниками.' % plan_sq
    rec = recommend(map_key, cls, spawn_pos, db_entry, support=support, min_norm=min_norm,
                    veh=veh, role=role)
    if (rec and rec['square'] != plan_sq and rec.get('bucket') != 'alone'
            and not _near_spawn(rec['pos'], my_pos, min_norm)):
        return {'action': 'redirect', 'square': rec['square'], 'pos': rec['pos'],
                'source': rec['source'],
                'lines': [head, u'Езжай на %s — туда едут свои.' % rec['square'],
                          rec.get('line') or u'Один на пустом фланге не стой.']}
    if (team and team[1] and team[2] >= 2 and team[1] != plan_sq
            and not _near_spawn(team[0], my_pos, min_norm)):
        n = int(team[2])
        return {'action': 'redirect', 'square': team[1], 'pos': list(team[0]), 'source': 'team',
                'lines': [head, u'Езжай к своим на %s: туда едут %d %s.' % (
                    team[1], n, _plural(n, u'союзник', u'союзника', u'союзников')),
                          u'Один на пустом фланге не стой.']}
    return {'action': 'warn', 'square': plan_sq,
            'lines': [head, u'Фланг пустой — один туда не езжай.', u'Держись ближе к союзникам.']}


def vehicle_summary(veh):
    """Сводка по танку (typeCompDescr): бои, победы, выживание, карты."""
    rows = [r for r in load()['battles'] if veh and r.get('veh') == veh]
    known = [r for r in rows if r.get('won') is not None]
    return {
        'battles': len(rows),
        'wins': sum(1 for r in known if r.get('won')),
        'known': len(known),
        'alive': sum(1 for r in rows if r.get('alive')),
        'maps': len(set(r.get('map') for r in rows)),
    }


# ---------- события клиента ----------

def _periods():
    try:
        from constants import ARENA_PERIOD
        return ARENA_PERIOD.BATTLE, ARENA_PERIOD.AFTERBATTLE
    except Exception:
        return 3, 4


def _elapsed(p):
    """→ (сек боя или None вне периода BATTLE, период)."""
    battle, _after = _periods()
    try:
        import BigWorld
        arena = p.arena
        period = int(arena.period)
        if period != battle:
            return None, period
        left = float(arena.periodEndTime) - float(BigWorld.serverTime())
        return max(0.0, float(arena.periodLength) - left), period
    except Exception:
        return None, None


def _fill_vehicle(live, veh):
    try:
        vt = veh.typeDescriptor.type
        live['veh'] = int(vt.compactDescr)
        live['tier'] = int(getattr(vt, 'level', 0) or 0)
        name = getattr(vt, 'userString', None) or getattr(vt, 'shortUserString', None)
        if name:
            live['tank'] = name if isinstance(name, unicode) else unicode(name, 'utf-8', 'ignore')
    except Exception:
        pass
    try:
        from gui.mods.smart_guide.smart_coach.live_features import _veh_class
        cls = _veh_class(veh)
        if cls and cls != 'unknown':
            live['cls'] = cls
    except Exception:
        pass
    try:  # роль по характеристикам танка — есть и у нового танка без своих боёв
        from gui.mods.smart_guide.smart_coach.tactics.tank_roles import (
            get_vehicle_role, vehicle_info_from_entity)
        vi = vehicle_info_from_entity(veh)
        role = get_vehicle_role(vi).get('role') if vi else None
        if role and role != 'unknown':
            live['role'] = role
    except Exception:
        pass
    if live.get('veh'):
        s = vehicle_summary(live['veh'])
        same_role = sum(1 for r in load()['battles']
                        if live.get('role') and r.get('role') == live['role'])
        _log('session tank=%s cls=%s role=%s tier=%s memory tank_battles=%d role_battles=%d '
             'maps=%d total=%d' % (live['veh'], live.get('cls') or '-', live.get('role') or '-',
                                   live.get('tier'), s['battles'], same_role, s['maps'],
                                   len(load()['battles'])))


def _info_cls(info):
    try:
        from gui.mods.smart_guide.smart_coach.vehicle_identity import _class_from_tags
        return _class_from_tags(set(info['vehicleType'].type.tags)) or u''
    except Exception:
        return u''


def _vehicles(p):
    """vid → (x, z, союзник, класс): живые машины с известной позицией, кроме своей."""
    out = {}
    try:
        import BigWorld
        arena = p.arena
        my = getattr(p, 'playerVehicleID', None)
        far = getattr(arena, 'positions', None)
        if not isinstance(far, dict):
            far = {}  # позиции дальних машин (миникарта), если клиент их отдаёт
        for vid, info in (arena.vehicles or {}).iteritems():
            if vid == my or not isinstance(info, dict) or info.get('isAlive') is False:
                continue
            ent = BigWorld.entity(vid)
            pos = ent.position if ent is not None else (far.get(vid) or info.get('position'))
            if pos is None:
                continue
            try:
                x, z = _xz(pos)
            except Exception:
                continue
            out[vid] = (x, z, info.get('team') == p.team, _info_cls(info))
    except Exception:
        pass
    return out


def _sample_support(p, own, live, vehicles):
    """Союзники рядом со мной (по классам) и враги на моём фланге — точка окна старта."""
    try:
        me = _xz(own.position)
    except Exception:
        return
    r = SUPPORT_R.get(live.get('cls'), 220.0)
    allies, foes, by_cls = 0, 0, {}
    for x, z, ally, cls in vehicles.itervalues():
        d = math.hypot(x - me[0], z - me[1])
        if ally and d <= r:
            allies += 1
            by_cls[cls or u'?'] = by_cls.get(cls or u'?', 0) + 1
        elif not ally and d <= ENEMY_R:
            foes += 1
    add_support_sample(live, allies, by_cls, foes)


def _to_world(bbox, pos):
    return (bbox[0] + float(pos[0]) * (bbox[2] - bbox[0]),
            bbox[1] + (1.0 - float(pos[1])) * (bbox[3] - bbox[1]))


def _to_norm(bbox, w):
    nx = (w[0] - bbox[0]) / max(bbox[2] - bbox[0], 1.0)
    nz = (w[1] - bbox[1]) / max(bbox[3] - bbox[1], 1.0)
    return [round(max(0.0, min(1.0, nx)), 4), round(max(0.0, min(1.0, 1.0 - nz)), 4)]


def _team_point(p, live, spread, bbox, r):
    """Куда едет больше всего союзников → (pos, клетка, сколько) или None."""
    tt = team_target(spread, r)
    if not tt:
        return None
    (wx, wz), n = tt
    sp = live.get('spawn_pos')
    if live.get('cls') == 'td' and sp:
        hx, hz = _to_world(bbox, sp)  # ПТ — на вторую линию за своими
        wx, wz = wx + (hx - wx) * 0.3, wz + (hz - wz) * 0.3
    pos = _to_norm(bbox, (wx, wz))
    try:
        from gui.mods.smart_guide import tactical_map_planner as tmp
        c = tmp._cover_snap(pos, live.get('cls'), {})
        if c:
            pos = list(c[0])
    except Exception:
        pass
    if _forbidden(live.get('map'), pos):
        return None
    return pos, _square(pos), n


def _world_target(live, bbox, w, n):
    """Мировая точка группы → (pos, клетка, сколько) с укрытием рядом; None — запретная зона."""
    pos = _to_norm(bbox, w)
    try:
        from gui.mods.smart_guide import tactical_map_planner as tmp
        c = tmp._cover_snap(pos, live.get('cls'), {})
        if c:
            pos = list(c[0])
    except Exception:
        pass
    if _forbidden(live.get('map'), pos):
        return None
    return pos, _square(pos), n


def follow_team(p, live, spread, bbox, r):
    """Стартовой клетки нет (карты/стороны/класса нет в базе точек): куда едут свои → решение «redirect».

    ТТ — к своим тяжам, СТ/ЛТ — к своим СТ/ЛТ (не в клинч к тяжам), ПТ — второй линией за группой,
    САУ — без метки. Нет группы (меньше двоих едут вместе) — None."""
    cls = live.get('cls')
    if cls in (None, '', 'spg', 'unknown'):
        return None
    target, label = None, u'Свои'
    if cls == 'ht':
        tt = team_target([s for s in spread if s[0] == 'ht'], r)
        if tt:
            target, label = _world_target(live, bbox, tt[0], tt[1]), u'Свои ТТ'
    elif cls in ('mt', 'lt'):
        tt = medium_target(spread, r)
        if tt:
            target, label = _world_target(live, bbox, tt[0], tt[1]), u'Свои СТ и ЛТ'
    if target is None:
        target, label = _team_point(p, live, spread, bbox, r), u'Свои'
    if not target:
        return None
    pos, sq, n = target
    if cls == 'td':
        lines = [u'Своя группа едет вперёд (%d).' % n, u'Встань второй линией: %s.' % sq,
                 u'Держи прострел за своими.']
    elif cls == 'ht':
        lines = [u'%s едут на %s (%d).' % (label, sq, n), u'Держись с ними — броня работает вместе.',
                 u'Не уезжай на фланг один.']
    else:
        lines = [u'%s едут на %s (%d).' % (label, sq, n), u'Держись с ними, играй от их засвета.',
                 u'Не лезь первым под фокус.']
    return {'action': 'redirect', 'square': sq, 'pos': list(pos), 'lines': lines}


def _apply_team_decision(plan, dec):
    """Сменить стартовую метку/текст по разъезду команды (один раз за бой)."""
    from gui.mods.smart_guide import tactical_map_planner as tmp
    new = dict(plan)
    new['text'] = list(dec.get('lines') or [])
    new['reason'] = 'team_spread'
    new['plan_id'] = (plan.get('plan_id') or 'opening') + '_team'
    if dec['action'] == 'redirect':
        new.update({'target_square': dec['square'], 'target_pos': list(dec['pos']),
                    'marker': True, 'movement_blocked': False, 'fallback_square': u'',
                    'fallback_pos': []})
    elif dec['action'] != 'note':  # note: метка та же, меняется только совет
        new.update({'target_square': u'', 'target_pos': [], 'marker': False,
                    'movement_blocked': True})
    tmp._ACTIVE = new
    if new.get('target_square'):
        tmp._LAST_SQUARE = new['target_square']
    try:
        from gui.mods.smart_guide import minimap_tactics as mmt
        if dec['action'] == 'note':
            pass
        elif new.get('marker'):
            mmt.force_plan_attention(new)
        else:
            mmt.hide_tactical_marker('flank_empty')
    except Exception as ex:
        _log('team marker err=%s' % ex)
    common.show_battle_hint(u' '.join(l for l in new['text'] if l),
                            hint_id='battle_tactic_team', force_visible=True)


def _support_check(p, live, t, vehicles):
    """25/45 с: союзники разъехались — не толкать на клетку, где играл только с ними."""
    try:
        from gui.mods.smart_guide import tactical_map_planner as tmp
        from gui.mods.smart_guide import tactical_recorder as tr
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        if live.get('team_note') or not sc_cfg.battle_hints():
            return
        plan = tmp.get_active_plan() or {}
        if plan.get('dynamic_intent') or plan.get('hold_base'):
            return
        if not plan.get('target_square'):
            # в базе точек нет этой карты / стороны / класса: на старте была только общая фраза —
            # подсказать, куда едут свои (раньше молчали весь старт)
            if plan.get('phase') not in (None, '', 'opening'):
                return
            bbox = tr._arena_bbox(p.arena)
            spread = team_spread(vehicles, live.get('ally_spawn') or {}, t)
            moving = sum(1 for s in spread if s[3])
            # 12 с: уже видно, куда тронулась команда (нужно 4 едущих); позже хватает трёх
            if bbox is None or (moving < (4 if t < 20.0 else 3) and t < SUPPORT_CHECK_T[-1]):
                return
            dec = follow_team(p, live, spread, bbox, SUPPORT_R.get(live.get('cls'), 220.0))
            _log('team follow t=%d (no start square) moving=%d to=%s' % (
                int(t), moving, (dec or {}).get('square') or '-'))
            if dec:
                live['team_note'] = True
                _apply_team_decision(dict(plan, phase='opening'), dec)
            return
        if plan.get('phase') != 'opening' or t < 20.0:
            return  # своя клетка из базы: сверка с разъездом — как раньше, с 25 с
        bbox = tr._arena_bbox(p.arena)
        spread = team_spread(vehicles, live.get('ally_spawn') or {}, t)
        moving = sum(1 for s in spread if s[3])
        if bbox is None or (moving < 3 and t < SUPPORT_CHECK_T[-1]):
            return
        r = SUPPORT_R.get(live.get('cls'), 220.0)
        min_norm = 150.0 / max(bbox[2] - bbox[0], 1.0)
        dec = decide_support(
            live.get('map'), live.get('cls'), live.get('spawn_pos'), plan['target_square'],
            plan.get('target_pos'), lambda pos: support_at(spread, _to_world(bbox, pos), r),
            db_entry=plan.get('db_entry'), team=_team_point(p, live, spread, bbox, r),
            my_pos=tr.get_current_minimap_pos(), min_norm=min_norm)
        if dec['action'] == 'keep' and live.get('cls') == 'mt' and plan.get('target_pos'):
            here = _to_world(bbox, plan['target_pos'])
            mix = lane_mix(spread, here, r)
            med = medium_target(spread, r, away_from=here)
            if med:
                med_pos = _to_norm(bbox, med[0])
                med = (med_pos, _square(med_pos), med[1])
                if _forbidden(live.get('map'), med_pos):
                    med = None
            dec = decide_lane('mt', plan['target_square'], mix, med,
                              my_pos=tr.get_current_minimap_pos(), min_norm=min_norm,
                              learned=(plan.get('memory') or {}).get('source') == 'learned')
            _log('lane check t=%d sq=%s heavies=%d mediums=%d action=%s to=%s' % (
                int(t), plan['target_square'], mix[0], mix[1], dec['action'],
                dec.get('square') or '-'))
        if (dec['action'] == 'keep' and live.get('cls') == 'lt' and moving >= 3
                and plan.get('target_square')):
            team = _team_point(p, live, spread, bbox, r)
            if (team and team[1] and team[1] != plan.get('target_square') and team[2] >= 3
                    and not _near_spawn(team[0], live.get('spawn_pos'), min_norm)):
                dec = {
                    'action': 'redirect',
                    'square': team[1],
                    'pos': list(team[0]),
                    'lines': [
                        u'Свои едут на %s.' % team[1],
                        u'Светляк едет туда — куст на %s.' % team[1],
                        u'Пустой центр не держи.',
                    ],
                }
        _log('team check t=%d sq=%s allies_moving=%d action=%s to=%s' % (
            int(t), plan['target_square'], moving, dec['action'], dec.get('square') or '-'))
        if dec['action'] != 'keep':
            live['team_note'] = True
            _apply_team_decision(plan, dec)
    except Exception as ex:
        _log('team check err=%s' % ex)


def _note_end(p, live):
    if live.get('ended'):
        return
    live['ended'] = True
    if live.get('died_t') is None and live.get('seen_alive'):
        live['alive_end'] = True
    try:
        info = getattr(p.arena, 'periodAdditionalInfo', None)
        winner = int(info[0]) if isinstance(info, (tuple, list)) and info else None
        team = int(getattr(p, 'team', 0) or 0)
        if winner == 0:
            live['draw'] = True
        elif winner in (1, 2) and team in (1, 2):
            live['won'] = winner == team
    except Exception:
        pass


def _tick(token):
    if token != _token or _live is None or not common.in_battle():
        return
    live = _live
    try:
        import BigWorld
        p = BigWorld.player()
        from gui.mods.smart_guide import tactical_recorder as tr
    except Exception:
        return
    t, period = _elapsed(p)
    own = common.player_own_vehicle()
    if own is not None and live.get('veh') is None:
        _fill_vehicle(live, own)
    alive = common.player_tank_alive()
    vehicles = _vehicles(p) if (t is None or t <= OPEN_TO) else {}
    spawns = live.setdefault('ally_spawn', {})
    for vid, (x, z, ally, _cls) in vehicles.iteritems():
        if ally and vid not in spawns:
            spawns[vid] = (x, z)  # первое место, где видели союзника, — его респ
    if alive:
        if t is not None:
            live['seen_alive'] = True
            live['last_t'] = max(int(live.get('last_t') or 0), int(t))
        pos = tr.get_current_minimap_pos()
        if pos:
            had_spawn = live.get('spawn_pos') is not None
            add_sample(live, t, pos)
            if not had_spawn and live.get('spawn_pos') is not None:
                live['side'] = tr.get_current_spawn_side() or u''
        if t is not None and _ROUTE_FROM <= t <= OPEN_TO and own is not None:
            _sample_support(p, own, live, vehicles)
        for ct in SUPPORT_CHECK_T:
            if t is not None and t >= ct and ct not in live['checks']:
                live['checks'].append(ct)
                _support_check(p, live, t, vehicles)
                break
    elif t is not None and live.get('seen_alive') and live.get('died_t') is None:
        live['died_t'] = int(t)
        _log('died t=%d last_sq=%s' % (int(t), live.get('last_sq') or '-'))
    if period == _periods()[1]:
        _note_end(p, live)
        return
    delay = _TICK if (t is None or t <= OPEN_TO) else _LATE_TICK
    try:
        BigWorld.callback(delay, lambda: _tick(token))
    except Exception:
        pass


def _replay_playing():
    try:
        import BattleReplay
        ctrl = getattr(BattleReplay, 'g_replayCtrl', None)
        return bool(ctrl is not None and ctrl.isPlaying)
    except Exception:
        return False


def _on_avatar_ready(*_a, **_k):
    global _live, _token
    _token += 1
    _live = None
    if not learning_enabled():
        return
    if _replay_playing():
        _log('session skipped reason=replay')
        return
    try:
        import BigWorld
        from gui.mods.smart_guide import tactical_map_planner as tmp
        p = BigWorld.player()
        arena = p.arena
        map_key = tmp.map_key_from_arena_type(arena.arenaType)
    except Exception as ex:
        _log('session skipped err=%s' % ex)
        return
    if not map_key:
        _log('session skipped reason=unknown_map')
        return
    bonus = getattr(p, 'arenaBonusType', None)
    if bonus is None:
        bonus = getattr(arena, 'bonusType', None)
    _live = new_session(getattr(p, 'arenaUniqueID', None), map_key, bonus)
    token = _token
    _log('session start map=%s bonus=%s' % (map_key, bonus))
    try:
        BigWorld.callback(_TICK, lambda: _tick(token))
    except Exception:
        pass


def close_session():
    """Выход из боя: записать, куда игрок встал (итоги сервера дополнят позже)."""
    global _live
    live, _live = _live, None
    if not live or not learning_enabled():
        return None
    rec = record_from_session(live)
    if rec is None:
        _log('skip map=%s reason=no_opening_data' % live.get('map'))
        return None
    store(rec)
    return rec


def _on_leave(*_a, **_k):
    global _token
    _token += 1
    try:
        close_session()
    except Exception as ex:
        _log('close err=%s' % ex)


def _roots(args, kwargs):
    for a in list(args) + list(kwargs.values()):
        if isinstance(a, dict) and ('personal' in a or 'common' in a or 'arenaUniqueID' in a):
            yield a


def _on_results(*args, **kwargs):
    if not learning_enabled():
        return
    for root in _roots(args, kwargs):
        try:
            if apply_results(root):
                return
        except Exception as ex:
            _log('results err=%s' % ex)


def resume_pending():
    """Бои без итогов сервера (недавние, из файла) — снова ждать их итоги (перезапуск клиента)."""
    now = time.time()
    for rec in load()['battles'][-50:]:
        aid = rec.get('arena')
        if aid is None or rec.get('src') == 'server':
            continue
        if now - float(rec.get('ts') or 0) <= PENDING_MAX_S:
            _awaiting.add(aid)
    return len(_awaiting)


def _cached_root(arena_id):
    """Итоги боя из локального кэша клиента (fullForm), если событие не пришло."""
    try:
        import BigWorld
        from Account import PlayerAccount
        from shared_utils.account_helpers.BattleResultsCache import load as br_load, convertToFullForm
        p = BigWorld.player()
        if not isinstance(p, PlayerAccount):
            return None
        keys = [k for k in (getattr(p, 'name', None), getattr(p, 'databaseID', None)) if k]
        if getattr(p, 'databaseID', None):
            keys.append(str(p.databaseID))
        for key in keys:
            try:
                compact = br_load(key, arena_id)
                if compact:
                    return convertToFullForm(compact)
            except Exception:
                pass
    except Exception:
        pass
    return None


def _request_results(aid):
    """Запросить итоги у сервера, как окно «Результаты боя» (до конца боя сервер их не даёт)."""
    try:
        import BigWorld
        cache = getattr(BigWorld.player(), 'battleResultsCache', None)
        if cache is None:
            return False  # в бою (не аккаунт) — спросим из ангара
        if time.time() - _inflight.get(aid, 0.0) < 60.0:
            return True

        def done(*args):
            _inflight.pop(aid, None)
            for a in args:
                if isinstance(a, dict) and apply_results(a):
                    _log('results via=request arena=%s' % aid)
                    return
            _note_request_fail(aid, args[0] if args else None)
        _inflight[aid] = time.time()
        cache.get(int(aid), done)
        return True
    except Exception as ex:
        _inflight.pop(aid, None)
        _log('results request err=%s' % ex)
        return False


def _note_request_fail(aid, code):
    """Сервер не дал итоги: до конца боя — норма; после конца — 3 раза и хватит (запись остаётся)."""
    rec = _find(aid) or {}
    over = time.time() - float(rec.get('ts') or 0) > BATTLE_OVER_S
    if (aid, over) not in _fail_logged:
        _fail_logged.add((aid, over))
        _log('results not ready arena=%s code=%s battle_over=%s' % (aid, code, 'yes' if over else 'no'))
    if not over:
        return
    _fails[aid] = _fails.get(aid, 0) + 1
    if _fails[aid] >= MAX_FAILS_AFTER_END:
        _awaiting.discard(aid)
        _fails.pop(aid, None)
        _log('results gave up arena=%s map=%s: server has none (local score kept)' % (
            aid, rec.get('map')))


def _poll_results(gen, attempt):
    """Ждём итоги боёв, из которых вышли раньше конца: кэш клиента → запрос серверу."""
    if gen != _cache_gen or not _awaiting or not learning_enabled():
        return
    now = time.time()
    for aid in list(_awaiting):
        rec = _find(aid)
        if rec is None or rec.get('src') == 'server':
            _awaiting.discard(aid)
            continue
        if now - float(rec.get('ts') or 0) > PENDING_MAX_S:
            _awaiting.discard(aid)
            _log('results gave up arena=%s map=%s (local score kept)' % (aid, rec.get('map')))
            continue
        root = _cached_root(aid)
        if root is not None and apply_results(root):
            _log('results via=cache arena=%s' % aid)
            continue
        _request_results(aid)
    if _awaiting:
        delay = _POLL_DELAYS[attempt] if attempt < len(_POLL_DELAYS) else _POLL_EVERY
        try:
            import BigWorld
            BigWorld.callback(delay, lambda: _poll_results(gen, attempt + 1))
        except Exception:
            pass


def _start_poll(delay=15.0):
    global _cache_gen
    _cache_gen += 1
    gen = _cache_gen
    try:
        import BigWorld
        BigWorld.callback(delay, lambda: _poll_results(gen, 0))
    except Exception:
        pass


def _on_hangar(*_a, **_k):
    if not learning_enabled():
        return
    resume_pending()  # вход в игру: бои прошлой сессии без итогов
    if _awaiting:
        _log('waiting results battles=%d' % len(_awaiting))
        _start_poll()


def _on_client_update(diff=None, *_a, **_k):
    """Бой закончился для аккаунта (арена ушла из potapovQuestIDs) — итоги уже есть на сервере."""
    try:
        ids = ((diff or {}).get('cache') or {}).get('potapovQuestIDs') or {}
        ended = [aid for aid, v in ids.iteritems() if v is None and aid in _awaiting]
    except Exception:
        return
    if not ended:
        return
    _log('battle over arena=%s, requesting results' % ','.join(str(a) for a in ended))
    _start_poll(3.0)


_EVENTS = (
    ('onAvatarReady', _on_avatar_ready),
    ('onAvatarBecomeNonPlayer', _on_leave),
    ('onBattleResultsReceived', _on_results),
    ('onAccountShowGUI', _on_hangar),
    ('onClientUpdated', _on_client_update),
)


def init():
    global _hooked
    if _hooked:
        return
    try:
        from PlayerEvents import g_playerEvents
        for name, fn in _EVENTS:
            ev = getattr(g_playerEvents, name, None)
            if ev is not None:
                ev += fn
        _hooked = True
        _log('hooked learn=%s battles=%d pending=%d' % (
            'on' if learning_enabled() else 'off', len(load()['battles']), resume_pending()))
    except Exception as ex:
        _log('hook failed err=%s' % ex)


def fini():
    global _hooked, _token
    _token += 1
    if not _hooked:
        return
    try:
        from PlayerEvents import g_playerEvents
        for name, fn in _EVENTS:
            ev = getattr(g_playerEvents, name, None)
            if ev is not None:
                ev -= fn
    except Exception:
        pass
    _hooked = False


# ---------- QA ----------

def qa_set_path(p):
    global _path_override, _data
    _path_override = p
    _data = None


def qa_set_learning(on):
    global _qa_learn
    _qa_learn = on


def qa_reset_state():
    global _data, _live
    _data = None
    _live = None
    _awaiting.clear()
    _orphans.clear()
    _inflight.clear()
    _fails.clear()
    _fail_logged.clear()


def qa_record(map_key, cls, square, pos, spawn, won=True, alive=True, dmg=1500, tier=8,
              death_t=None, veh=None, bonus=None, assist=0, spotted=1, arena=None, support=None,
              role=None):
    """Готовый бой с итогами (для QA): клетка старта, союзников рядом (support), исход."""
    rec = {
        'arena': arena, 'ts': 0, 'map': map_key, 'side': u'', 'spawn': list(spawn),
        'bonus': bonus, 'veh': veh, 'tank': u'', 'cls': cls, 'tier': tier,
        'square': square, 'pos': list(pos), 'share': 1.0, 'won': won, 'draw': False,
        'alive': alive, 'death_t': None if alive else (death_t or 120), 'battle_t': 420,
        'dmg': dmg, 'assist': assist, 'spotted': spotted, 'src': 'server',
        'sup': support, 'sup_b': support_bucket(support), 'sup_cls': {}, 'foes': 0,
        'role': role or u'',
    }
    rec['score'] = battle_score(rec)
    load()['battles'].append(rec)
    return rec


def qa_fake_results(arena_id, won=True, alive=True, dmg=2000, life=300, team=1, comp=None):
    """Минимальный fullForm итогов боя (для QA)."""
    veh = {'damageDealt': dmg, 'damageAssistedRadio': 300, 'spottedEnemiesCount': 2,
           'deathCount': 0 if alive else 1, 'lifeTime': life, 'team': team,
           'shotCount': 8, 'piercedCount': 6}
    if comp:
        veh['typeCompDescr'] = comp
    return {
        'arenaUniqueID': arena_id,
        'common': {'winnerTeam': team if won else (3 - team), 'duration': 420, 'bonusType': 1},
        'personal': {'avatar': {'team': team}, (comp or 4097): veh},
    }


def qa_drive_late_results(arena_id, fail_tries=2, signal=False, **res_kw):
    """QA: итоги отдаются не сразу (бой ещё идёт) — опрос из ангара их дожидается. → число запросов."""
    import BigWorld
    calls, queue = [], []

    class _Cache(object):
        def get(self, aid, cb):
            calls.append(aid)
            if aid != arena_id or calls.count(aid) <= fail_tries:
                cb(-1, None)  # сервер: бой ещё не закончен
            else:
                cb(1, qa_fake_results(aid, **res_kw))

    class _Account(object):
        battleResultsCache = _Cache()

    saved = dict((k, getattr(BigWorld, k)) for k in ('player', 'callback') if hasattr(BigWorld, k))
    BigWorld.player = lambda: _Account()
    BigWorld.callback = lambda delay, fn: queue.append(fn)
    _inflight.clear()
    try:
        if signal:
            _on_client_update({'cache': {'potapovQuestIDs': {arena_id: None}}})
        else:
            _on_hangar()
        n = 0
        while queue and n < 40:
            queue.pop(0)()
            _inflight.clear()  # без минутной паузы между повторами
            n += 1
            if arena_id not in _awaiting:
                break  # дождались; остальные бои ещё идут
    finally:
        for k in ('player', 'callback'):
            if k in saved:
                setattr(BigWorld, k, saved[k])
            elif hasattr(BigWorld, k):
                delattr(BigWorld, k)
    return calls.count(arena_id)


def sanity_run_memory_tests():
    """(missed, label) — память тренера: старт, оценка, сглаживание, неизвестная карта, сброс."""
    global _data, _live
    import shutil
    import tempfile
    tests = []
    saved = (_path_override, _qa_learn, _data, _live)
    tmpdir = tempfile.mkdtemp(prefix='wormuzz_mem_')

    def fresh(name):  # каждая проверка — на своём файле памяти
        qa_set_path(os.path.join(tmpdir, name + '_' + _FILE))
        qa_reset_state()
    try:
        qa_set_path(os.path.join(tmpdir, _FILE))
        qa_set_learning(True)
        qa_reset_state()
        # старт: респ → маршрут D4 → стоит в E5
        live = new_session(111, 'malinovka', 1)
        live.update({'cls': 'td', 'tier': 8, 'veh': 4097})
        add_sample(live, None, [0.52, 0.88])
        for t in range(1, 20):
            add_sample(live, t, [0.52, 0.80])
        for t in range(20, 45):
            add_sample(live, t, [0.35, 0.35])
        for t in range(45, 151):
            add_sample(live, t, [0.45, 0.45])
        add_sample(live, 200, [0.95, 0.05])
        sq, pos, share = settle(live)
        tests.append((sq != u'E5' or share < 0.8, 'opening_settle_square'))
        tests.append((live.get('spawn_pos') != [0.52, 0.88], 'opening_spawn_pos'))
        late = new_session(112, 'malinovka', 1)
        add_sample(late, 100, [0.45, 0.45])
        tests.append((record_from_session(late) is not None, 'reconnect_without_spawn_skipped'))
        # оценка боя
        good = battle_score({'cls': 'td', 'tier': 8, 'won': True, 'alive': True, 'dmg': 2500, 'spotted': 2})
        bad = battle_score({'cls': 'td', 'tier': 8, 'won': False, 'alive': False, 'death_t': 60,
                            'battle_t': 400, 'dmg': 200, 'spotted': 0})
        tests.append((good is None or good < 0.8, 'score_good_battle'))
        tests.append((bad is None or bad > 0.25, 'score_bad_battle'))
        tests.append((battle_score({'cls': 'mt'}) is not None, 'score_unknown_is_none'))
        low = battle_score({'cls': 'mt', 'tier': 4, 'dmg': 600, 'won': None, 'alive': True})
        high = battle_score({'cls': 'mt', 'tier': 10, 'dmg': 600, 'won': None, 'alive': True})
        tests.append((not low or not high or low <= high, 'score_damage_by_tier'))
        # запись: локально при выходе, потом итоги сервера (одна запись на бой)
        live['ended'], live['alive_end'] = False, None
        for allies, foes in ((2, 1), (3, 0), (2, 4), (1, 2)):
            add_support_sample(live, allies, {'ht': allies}, foes)
        rec = record_from_session(live)
        tests.append((not rec or rec.get('square') != u'E5' or rec.get('src') != 'local',
                      'record_local_square'))
        tests.append((not rec or rec.get('sup') != 2.0 or rec.get('sup_b') != 'group'
                      or rec.get('foes') != 4 or rec.get('sup_cls', {}).get('ht') != 2.0,
                      'record_support_context'))
        tests.append((support_bucket(0.2) != 'alone' or support_bucket(1.0) != 'few'
                      or support_bucket(2.0) != 'group' or _bucket_share('group', 'alone') != 0.0,
                      'support_buckets'))
        store(rec)
        apply_results(qa_fake_results(111, won=True, alive=True, dmg=2600, comp=4097))
        rows = [r for r in battles() if r.get('arena') == 111]
        tests.append((len(rows) != 1, 'record_dedupe_by_arena'))
        r0 = rows[0] if rows else {}
        tests.append((r0.get('src') != 'server' or r0.get('won') is not True
                      or r0.get('dmg') != 2600 or r0.get('score') is None, 'record_server_results'))
        store(record_from_session(live))
        tests.append((_find(111).get('dmg') != 2600 or _find(111).get('src') != 'server',
                      'local_does_not_overwrite_server'))
        apply_results(qa_fake_results(113, won=False, alive=False, dmg=100, life=70))
        early = new_session(113, 'malinovka', 1)
        early.update({'cls': 'td', 'tier': 8, 'died_t': 70})
        add_sample(early, None, [0.52, 0.88])
        add_sample(early, 50, [0.45, 0.45])
        store(record_from_session(early))
        r1 = _find(113) or {}
        tests.append((r1.get('won') is not False or r1.get('src') != 'server', 'results_before_record_applied'))
        tests.append((_win_from_root({'common': {'winnerTeam': 0}}, {'team': 1}) != (None, True),
                      'draw_detected'))
        # сглаживание: база F7, 2 удачных боя в E5 не перебивают базу
        fresh('smooth')
        db = {'square': u'F7', 'pos': [0.65, 0.55]}
        home = [0.5, 0.9]
        for i in range(6):  # средний уровень игрока на ПТ (другие карты)
            qa_record('ensk', 'td', u'D4', [0.35, 0.35], home, won=bool(i % 2), dmg=1200)
        for _ in range(2):
            qa_record('malinovka', 'td', u'E5', [0.45, 0.45], home, won=True, dmg=3000)
        r = recommend('malinovka', 'td', home, db) or {}
        tests.append((r.get('source') != 'db' or r.get('square') != u'F7', 'two_wins_do_not_override_db'))
        qa_record('malinovka', 'td', u'E5', [0.44, 0.46], home, won=False, alive=False, dmg=900)
        qa_record('malinovka', 'td', u'E5', [0.46, 0.44], home, won=True, dmg=2600)
        r = recommend('malinovka', 'td', home, db) or {}
        tests.append((r.get('source') != 'learned' or r.get('square') != u'E5', 'four_battles_override_db'))
        tests.append((u'4 боя, 3 победы' not in (r.get('line') or u''), 'experience_line_text'))
        tests.append((recommend('malinovka', 'ht', home, db) is not None, 'other_class_not_mixed'))
        tests.append((recommend('malinovka', 'td', [0.5, 0.1], db) is not None, 'other_spawn_not_mixed'))
        # соседние клетки делят опыт
        fresh('near')
        for _ in range(3):
            qa_record('himmelsdorf', 'mt', u'E6', [0.55, 0.45], home, won=True, dmg=2500)
        cells = evidence('himmelsdorf', 'mt', home)
        tests.append((_mean(u'E5', cells, 0.5) <= 0.5, 'neighbour_shares_evidence'))
        tests.append((_mean(u'A1', cells, 0.5) != 0.5, 'far_square_no_evidence'))
        # карта без базы: 1 бой — нет; 2 хороших — своя клетка; 2 плохих — нет
        fresh('unknown')
        qa_record('lost_city', 'lt', u'D4', [0.35, 0.35], [0.1, 0.1], won=True, dmg=1800, spotted=5)
        tests.append((recommend('lost_city', 'lt', [0.1, 0.1]) is not None, 'unknown_map_one_battle_none'))
        qa_record('lost_city', 'lt', u'D4', [0.36, 0.34], [0.1, 0.1], won=True, dmg=1600, spotted=4)
        r = recommend('lost_city', 'lt', [0.1, 0.1]) or {}
        tests.append((r.get('source') != 'learned' or r.get('square') != u'D4', 'unknown_map_learned_square'))
        fresh('unknown_bad')
        for _ in range(2):
            qa_record('lost_city', 'lt', u'D4', [0.35, 0.35], [0.1, 0.1], won=False,
                      alive=False, death_t=50, dmg=0, spotted=0)
        qa_record('malinovka', 'lt', u'E5', [0.45, 0.45], home, won=True, dmg=2000, spotted=4)
        tests.append((recommend('lost_city', 'lt', [0.1, 0.1]) is not None, 'unknown_map_bad_square_none'))
        # погиб рано и вышел: итоги приходят через минуты (после конца боя), даже после перезапуска
        fresh('late')
        for aid in (301, 302):
            s_late = new_session(aid, 'malinovka', 1)
            s_late.update({'cls': 'mt', 'tier': 8, 'died_t': 90})
            add_sample(s_late, None, [0.52, 0.88])
            add_sample(s_late, 60, [0.45, 0.65])
            store(record_from_session(s_late))
        tests.append((301 not in _awaiting, 'pending_after_local_record'))
        qa_reset_state()
        resume_pending()
        tests.append((301 not in _awaiting or 302 not in _awaiting, 'pending_survives_restart'))
        n = qa_drive_late_results(301, fail_tries=2, won=True, alive=False, dmg=1900, life=90)
        r = _find(301) or {}
        tests.append((r.get('src') != 'server' or r.get('won') is not True or r.get('dmg') != 1900
                      or 301 in _awaiting or n < 3, 'late_results_polled'))
        qa_drive_late_results(302, fail_tries=0, signal=True, won=False, alive=False, dmg=300, life=90)
        r = _find(302) or {}
        tests.append((r.get('src') != 'server' or r.get('won') is not False or _awaiting,
                      'late_results_on_battle_over_signal'))
        old_s = new_session(303, 'malinovka', 1)
        old_s.update({'cls': 'mt', 'ts': int(time.time() - PENDING_MAX_S - 60)})
        add_sample(old_s, None, [0.52, 0.88])
        add_sample(old_s, 60, [0.45, 0.65])
        store(record_from_session(old_s))
        qa_reset_state()
        resume_pending()
        tests.append((303 in _awaiting or (_find(303) or {}).get('src') != 'local', 'old_pending_kept_local'))
        # бой давно закончился, а сервер итогов не даёт (перезапуск клиента) — 3 запроса и хватит
        gone = new_session(304, 'malinovka', 1)
        gone.update({'cls': 'mt', 'ts': int(time.time() - BATTLE_OVER_S - 300)})
        add_sample(gone, None, [0.52, 0.88])
        add_sample(gone, 60, [0.45, 0.65])
        store(record_from_session(gone))
        n = qa_drive_late_results(304, fail_tries=99)
        tests.append((304 in _awaiting or n != MAX_FAILS_AFTER_END
                      or (_find(304) or {}).get('src') != 'local', 'finished_battle_no_results_gives_up'))
        # у вражеской базы стартовую метку не ставим
        fresh('enemy')
        for _ in range(4):
            qa_record('lost_city', 'mt', u'B2', [0.15, 0.15], [0.9, 0.9], won=True, dmg=3000)
        tests.append((recommend('lost_city', 'mt', [0.9, 0.9]) is not None, 'enemy_base_rejected'))
        # поддержка команды: G5 работала только с союзниками — одному туда не советуем
        fresh('support')
        for _ in range(3):
            qa_record('malinovka', 'mt', u'G5', [0.45, 0.65], home, won=True, dmg=2500, support=2.5)
        qa_record('malinovka', 'mt', u'G5', [0.45, 0.65], home, won=False, alive=False, dmg=800,
                  support=2.0)
        r = recommend('malinovka', 'mt', home, db, support=lambda pos: 3) or {}
        tests.append((r.get('square') != u'G5' or r.get('source') != 'learned', 'support_group_learned'))
        r = recommend('malinovka', 'mt', home, db, support=lambda pos: 0) or {}
        tests.append((r.get('square') == u'G5', 'support_group_not_alone'))
        r = recommend('malinovka', 'mt', home, db) or {}
        tests.append((u'(с союзниками)' not in (r.get('line') or u''), 'support_line_condition'))
        d = decide_support('malinovka', 'mt', home, u'G5', [0.45, 0.65], lambda pos: 0,
                           team=([0.75, 0.7], u'H8', 3), my_pos=[0.5, 0.85])
        tests.append((d.get('action') != 'redirect' or d.get('square') != u'H8',
                      'team_check_redirect_to_allies'))
        tests.append((u'своих нет' not in u' '.join(d.get('lines') or []), 'team_check_says_flank_empty'))
        d = decide_support('malinovka', 'mt', home, u'G5', [0.45, 0.65], lambda pos: 0,
                           my_pos=[0.5, 0.85])
        tests.append((d.get('action') != 'warn', 'team_check_warn_without_team'))
        d = decide_support('malinovka', 'mt', home, u'G5', [0.45, 0.65], lambda pos: 3,
                           team=([0.75, 0.7], u'H8', 3), my_pos=[0.5, 0.85])
        tests.append((d.get('action') != 'keep', 'team_check_keep_with_support'))
        fresh('support_alone')
        for _ in range(3):
            qa_record('malinovka', 'lt', u'G5', [0.45, 0.65], home, won=True, dmg=1800, spotted=4,
                      support=0)
        r = recommend('malinovka', 'lt', home, db, support=lambda pos: 0) or {}
        tests.append((r.get('square') != u'G5', 'support_alone_point_ok_alone'))
        d = decide_support('malinovka', 'lt', home, u'G5', [0.45, 0.65], lambda pos: 0)
        tests.append((d.get('action') != 'keep', 'team_check_alone_point_kept'))
        # СТ: к стартовой клетке едут тяжи — не туда (бой на «Карелии» 30.10: F0 у тяжей)
        lane = decide_lane('mt', u'F0', (4, 1), ([0.2, 0.6], u'F3', 3), my_pos=[0.5, 0.1])
        tests.append((lane.get('action') != 'redirect' or lane.get('square') != u'F3',
                      'lane_mt_off_heavy_lane'))
        tests.append((u'тяжи' not in u' '.join(lane.get('lines') or []), 'lane_mt_says_heavies'))
        lane = decide_lane('mt', u'F0', (4, 1), None)
        tests.append((lane.get('action') != 'note' or u'второй линией' not in u' '.join(
            lane.get('lines') or []), 'lane_mt_note_without_medium_group'))
        tests.append((decide_lane('mt', u'F0', (1, 3), ([0.2, 0.6], u'F3', 3)).get('action') != 'keep',
                      'lane_mt_keep_medium_lane'))
        tests.append((decide_lane('ht', u'F0', (4, 1), ([0.2, 0.6], u'F3', 3)).get('action') != 'keep',
                      'lane_ht_keeps'))
        tests.append((decide_lane('mt', u'F0', (4, 1), ([0.2, 0.6], u'F3', 3),
                                  learned=True).get('action') != 'keep', 'lane_mt_learned_kept'))
        heavy = [('ht', (900.0, 500.0), (950.0, 600.0), True)] * 3
        meds = [('mt', (300.0, 500.0), (200.0, 600.0), True), ('lt', (310.0, 500.0), (210.0, 620.0), True)]
        tests.append((lane_mix(heavy + meds, (950.0, 600.0), 220.0) != (3, 0), 'lane_mix_counts'))
        mt_t = medium_target(heavy + meds, 220.0, away_from=(950.0, 600.0))
        tests.append((not mt_t or mt_t[1] != 2, 'lane_medium_group_found'))
        tests.append((medium_target(heavy + meds, 220.0, away_from=(205.0, 610.0)) is not None,
                      'lane_medium_group_not_with_heavies'))
        # разъезд команды: кто куда едет (мир, м)
        spr = team_spread({1: (100.0, 0.0, True, 'ht'), 2: (0.0, 300.0, True, 'mt'),
                           3: (0.0, 0.0, True, 'spg'), 4: (5.0, 5.0, False, 'ht'),
                           5: (110.0, 20.0, True, 'mt')},
                          {1: (0.0, 0.0), 2: (0.0, 200.0), 5: (0.0, 0.0)}, 20.0)
        tests.append((len(spr) != 3 or support_at(spr, (250.0, 0.0), 100.0) != 2
                      or support_at(spr, (-300.0, -300.0), 100.0) != 0, 'team_spread_support_at'))
        tt = team_target(spr, 150.0)
        tests.append((not tt or tt[1] != 2 or tt[0][0] < 200.0, 'team_target_cluster'))
        # карты нет в базе точек: метка туда, куда едут свои своего класса
        fbox = (0.0, 0.0, 1000.0, 1000.0)
        fsp = [('ht', (800.0, 200.0), (850.0, 300.0), True)] * 2 + \
            [('mt', (200.0, 200.0), (150.0, 300.0), True), ('lt', (210.0, 210.0), (160.0, 310.0), True)]
        f_ht = follow_team(None, {'cls': 'ht'}, fsp, fbox, 180.0)
        f_mt = follow_team(None, {'cls': 'mt'}, fsp, fbox, 220.0)
        f_td = follow_team(None, {'cls': 'td', 'spawn_pos': [0.5, 1.0]}, fsp, fbox, 300.0)
        tests.append((not f_ht or f_ht['pos'][0] < 0.7 or u'ТТ' not in f_ht['lines'][0], 'follow_team_heavies'))
        tests.append((not f_mt or f_mt['pos'][0] > 0.3 or u'СТ' not in f_mt['lines'][0], 'follow_team_mediums'))
        tests.append((not f_td or u'второй линией' not in f_td['lines'][1], 'follow_team_td_second_line'))
        tests.append((follow_team(None, {'cls': 'spg'}, fsp, fbox, 300.0) is not None
                      or follow_team(None, {'cls': 'mt'}, fsp[:1], fbox, 220.0) is not None,
                      'follow_team_spg_or_no_group_silent'))
        # стартовая клетка не «прямо перед танком»
        tests.append((not _near_spawn([0.52, 0.86], [0.5, 0.9]) or not _near_spawn([0.62, 0.9], [0.5, 0.9])
                      or _near_spawn([0.45, 0.65], [0.5, 0.9]), 'near_spawn_rule'))
        fresh('near_spawn')
        for _ in range(4):
            qa_record('lost_city', 'td', u'K6', [0.55, 0.92], [0.5, 0.95], won=True, dmg=2500)
        tests.append((recommend('lost_city', 'td', [0.5, 0.95]) is not None, 'learned_near_spawn_rejected'))
        # новый танк без своих боёв — опыт его роли; другая роль класса почти не считается
        fresh('role')
        for _ in range(3):
            qa_record('malinovka', 'ht', u'G5', [0.45, 0.65], home, won=True, dmg=2500, veh=111,
                      role='heavy_push')
        r = recommend('malinovka', 'ht', home, db, veh=222, role='heavy_push') or {}
        tests.append((r.get('square') != u'G5' or r.get('source') != 'learned',
                      'new_tank_uses_role_experience'))
        tests.append((u'(ТТ пуш)' not in (r.get('line') or u''), 'role_experience_line'))
        r = recommend('malinovka', 'ht', home, db, veh=333, role='heavy_anchor') or {}
        tests.append((r.get('square') == u'G5', 'other_role_not_enough'))
        r = recommend('malinovka', 'ht', home, db, veh=111, role='heavy_push') or {}
        tests.append((r.get('square') != u'G5' or u'(ТТ пуш)' in (r.get('line') or u''),
                      'same_tank_experience_line'))
        # лимит и схема файла
        fresh('cap')
        for i in range(MAX_BATTLES + 5):
            load()['battles'].append({'arena': i, 'map': 'm', 'cls': 'mt', 'square': u'E5'})
        save()
        qa_reset_state()
        tests.append((len(battles()) != MAX_BATTLES or battles()[0].get('arena') != 5, 'size_cap'))
        with open(path(), 'rb') as f:
            doc = json.loads(f.read().decode('utf-8'))
        tests.append((doc.get('schema') != SCHEMA, 'schema_version'))
        with open(path(), 'wb') as f:
            f.write(json.dumps({'schema': SCHEMA + 1, 'battles': []}))
        qa_reset_state()
        tests.append((save(), 'newer_schema_read_only'))
        # выкл «Учиться на моих боях» — не пишет и не советует
        qa_set_path(os.path.join(tmpdir, 'off_' + _FILE))
        qa_reset_state()
        qa_set_learning(False)
        _live = live
        tests.append((close_session() is not None or battles(), 'learning_off_no_record'))
        qa_set_learning(True)
        for _ in range(4):
            qa_record('malinovka', 'td', u'E5', [0.45, 0.45], home, won=True)
        qa_set_learning(False)
        tests.append((recommend('malinovka', 'td', home, db) is not None, 'learning_off_no_advice'))
        qa_set_learning(True)
        save()
        # сброс памяти: копия .bak, память пуста, советов нет
        n = reset()
        tests.append((n != 4, 'reset_count'))
        tests.append((not os.path.isfile(os.path.join(tmpdir, _BAK)), 'reset_backup'))
        tests.append((battles() or os.path.isfile(path()), 'reset_empty'))
        tests.append((recommend('malinovka', 'td', home, db) is not None, 'reset_no_advice'))
        tests.append((_plural(1, 'a', 'b', 'c') != 'a' or _plural(3, 'a', 'b', 'c') != 'b'
                      or _plural(11, 'a', 'b', 'c') != 'c' or _plural(22, 'a', 'b', 'c') != 'b',
                      'plural_ru'))
    finally:
        qa_set_path(saved[0])
        qa_set_learning(saved[1])
        _data, _live = saved[2], saved[3]
        _awaiting.clear()
        _orphans.clear()
        shutil.rmtree(tmpdir, ignore_errors=True)
    return tests
