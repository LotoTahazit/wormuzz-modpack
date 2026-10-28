# -*- coding: utf-8 -*-
"""Кусты карты (cover_map.json из _build_cover_map.py): точка ПТ/ЛТ/СТ/САУ — в ближайший плотный куст."""
import base64
import os
import zlib

SNAP_M = 60.0
_DOC = None
_GRIDS = {}


def _doc():
    global _DOC
    if _DOC is None:
        from gui.mods.smart_guide import tactical_map_planner as tmp
        for path in tmp._base_map_paths('cover_map.json'):
            _DOC = tmp._read_json(path)
            if isinstance(_DOC, dict):
                break
        _DOC = _DOC if isinstance(_DOC, dict) else {}
    return _DOC


def _grid(space):
    if space not in _GRIDS:
        try:
            x0, z0, w, h, b = _doc().get('maps', {})[space]
            _GRIDS[space] = (x0, z0, w, h, bytearray(zlib.decompress(base64.b64decode(b))))
        except Exception:
            _GRIDS[space] = None
    return _GRIDS[space]


def _on(g, ix, iz):
    if 0 <= ix < g[2] and 0 <= iz < g[3]:
        i = iz * g[2] + ix
        return (g[4][i >> 3] >> (i & 7)) & 1
    return 0


def _dense(g, ix, iz):
    return _on(g, ix, iz) and sum(
        _on(g, ix + a, iz + b) for a in (-1, 0, 1) for b in (-1, 0, 1)) >= 3


def _nearest_dense(space, wx, wz, radius, allow_here=False):
    """Мир → (wx,wz) плотного куста в radius м; allow_here=True — можно текущую клетку."""
    g = _grid(space)
    if g is None:
        return None
    c = float(_doc().get('cell', 10))
    cx, cz = int((wx - g[0]) // c), int((wz - g[1]) // c)
    r = int(radius // c)
    best = None
    for dz in range(-r, r + 1):
        for dx in range(-r, r + 1):
            d = dx * dx + dz * dz
            if d > r * r or (best and d >= best[0]) or not _dense(g, cx + dx, cz + dz):
                continue
            if d == 0 and not allow_here:
                continue
            best = (d, cx + dx, cz + dz)
    if best is None:
        return None
    return g[0] + (best[1] + 0.5) * c, g[1] + (best[2] + 0.5) * c


def snap_world(space, wx, wz):
    """Мир (x, z) → центр ближайшей клетки плотного куста в SNAP_M; уже в кусте/нет → None."""
    g = _grid(space)
    if g is None:
        return None
    c = float(_doc().get('cell', 10))
    if _dense(g, int((wx - g[0]) // c), int((wz - g[1]) // c)):
        return None  # уже в кусте — не двигаем (идемпотентность)
    return _nearest_dense(space, wx, wz, SNAP_M, allow_here=False)


def snap(pos, radius=None, allow_here=False):
    """[nx, ny] миникарты → [nx, ny] в кусте текущей карты или None."""
    import BigWorld
    from gui.mods.smart_guide import tactical_recorder as tr
    p = BigWorld.player()
    bbox = tr._arena_bbox(p.arena)
    if bbox is None:
        return None
    space = os.path.basename(str(getattr(p.arena.arenaType, 'geometryName', '') or ''))
    w = _nearest_dense(
        space,
        bbox[0] + float(pos[0]) * (bbox[2] - bbox[0]),
        bbox[1] + (1.0 - float(pos[1])) * (bbox[3] - bbox[1]),
        float(radius or SNAP_M), allow_here)
    if not w or not (bbox[0] < w[0] < bbox[2] and bbox[1] < w[1] < bbox[3]):
        return None  # декоративные кусты за красной линией
    return tr._world_to_norm(p, w[0], w[1])


def ambush_world(space, base, me, bbox, rmin=80.0, rmax=220.0):
    """Сбить захват: плотный куст в кольце вокруг базы, ближайший ко мне,
    но вне сектора ±45° прямого пути «я→база» — там захватчики ждут."""
    import math
    g = _grid(space)
    if g is None:
        return None
    c = float(_doc().get('cell', 10))
    bx, bz = base
    ax, az = me[0] - bx, me[1] - bz
    am = math.hypot(ax, az) or 1.0
    cx, cz, r = int((bx - g[0]) // c), int((bz - g[1]) // c), int(rmax // c)
    best = None
    for iz in range(cz - r, cz + r + 1):
        for ix in range(cx - r, cx + r + 1):
            wx, wz = g[0] + (ix + 0.5) * c, g[1] + (iz + 0.5) * c
            d = math.hypot(wx - bx, wz - bz)
            if not rmin <= d <= rmax or not (bbox[0] < wx < bbox[2] and bbox[1] < wz < bbox[3]):
                continue
            if ((wx - bx) * ax + (wz - bz) * az) / (d * am) > 0.7:
                continue
            route = math.hypot(wx - me[0], wz - me[1])
            if (best is None or route < best[0]) and _dense(g, ix, iz):
                best = (route, wx, wz)
    return best and (best[1], best[2])


def ambush_base():
    """[nx, ny] куста для сбития захвата своей базы или None."""
    import BigWorld
    from gui.mods.smart_guide import tactical_recorder as tr
    p = BigWorld.player()
    at = p.arena.arenaType
    bbox = tr._arena_bbox(p.arena)
    try:
        b = at.teamBasePositions[p.team - 1]
        base = list(b.values() if hasattr(b, 'values') else b)[0]
        me = p.getOwnVehiclePosition()
    except Exception:
        return None
    space = os.path.basename(str(getattr(at, 'geometryName', '') or ''))
    w = bbox and ambush_world(space, (base[0], base[1]), (me[0], me[2]), bbox)
    return tr._world_to_norm(p, w[0], w[1]) if w else None
