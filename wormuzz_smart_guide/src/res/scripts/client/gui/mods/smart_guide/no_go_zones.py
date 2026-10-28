# -*- coding: utf-8 -*-
"""Непроезжие зоны миникарты: гора / вода / скала — туда маркер и «езжай» нельзя.

Координаты — нормализованные [0..1] как в tactical_maps (x вправо, y вниз по миникарте).
Плюс runtime: BigWorld.wg_collideWater — озеро/река без ручной карты.
"""

# map_key -> [(x0, y0, x1, y1, reason), ...]
_NO_GO = {
    # Ласвилль: тёмное пятно по центру = гора без проезда (долина/город по бокам)
    'lakeville': (
        (0.38, 0.32, 0.62, 0.68, 'central_mountain'),
    ),
    # Рудники: ядро отвесной скалы (не всё плато — только тёмная непроезжая глыба)
    'mines': (
        (0.44, 0.40, 0.56, 0.52, 'central_rock'),
    ),
    # Утёс: обрыв у воды
    'cliff': (
        (0.40, 0.55, 0.70, 0.85, 'cliff_water'),
    ),
    # Фьорды: озеро посередине (южный респаун — метка «к союзнику» тонула в H1–J2)
    'fjord': (
        (0.08, 0.55, 0.52, 0.92, 'fjord_lake'),
    ),
}


def center_forbidden(map_key):
    """Центр карты (0.5,0.5) непроезжий — нельзя тянуть точку «к середине»."""
    return bool(forbidden_reason(map_key, 0.5, 0.5))


def _static_forbidden(map_key, fx, fy):
    for x0, y0, x1, y1, reason in _NO_GO.get(map_key) or ():
        if x0 <= fx <= x1 and y0 <= fy <= y1:
            return reason
    return None


def _water_world(wx, wz):
    """True, если в (wx,wz) вода глубже ~1 м над дном (утопишься)."""
    try:
        import BigWorld
        import Math
        a = Math.Vector3(wx, 1000.0, wz)
        b = Math.Vector3(wx, -1000.0, wz)
        collide_w = getattr(BigWorld, 'wg_collideWater', None) or getattr(
            BigWorld, 'collideWater', None)
        if collide_w is None:
            return False
        wh = collide_w(a, b, False)
        if wh is None or wh == -1:
            return False
        fn = getattr(BigWorld, 'wg_collideSegment', None) or getattr(
            BigWorld, 'collideSegment', None)
        p = BigWorld.player()
        hit = fn(p.spaceID, a, b, 128) if fn is not None else None
        if hit is None:
            return True
        ty = hit.closestPoint.y if hasattr(hit, 'closestPoint') else hit[1]
        return float(ty) < float(wh) - 1.0
    except Exception:
        return False


def water_forbidden(pos):
    """Норм. [nx,ny] миникарты → 'water' или None (нужен живой BigWorld)."""
    if not pos or len(pos) < 2:
        return None
    try:
        import BigWorld
        from gui.mods.smart_guide import tactical_recorder as tr
        p = BigWorld.player()
        bbox = tr._arena_bbox(p.arena)
        if bbox is None:
            return None
        wx = bbox[0] + float(pos[0]) * (bbox[2] - bbox[0])
        wz = bbox[1] + (1.0 - float(pos[1])) * (bbox[3] - bbox[1])
        return 'water' if _water_world(wx, wz) else None
    except Exception:
        return None


def forbidden_reason(map_key, x, y):
    if not map_key and x is None:
        return None
    try:
        fx, fy = float(x), float(y)
    except Exception:
        return None
    return _static_forbidden(map_key, fx, fy) or water_forbidden([fx, fy])


def pos_forbidden(map_key, pos):
    if not pos or len(pos) < 2:
        return None
    return forbidden_reason(map_key, pos[0], pos[1])


def sanitize_plan(plan, map_key=None):
    """Если цель в no-go — снять маркер и квадрат, не слать в гору/воду."""
    if not plan:
        return plan
    mk = map_key or plan.get('map') or ''
    reason = pos_forbidden(mk, plan.get('target_pos') or [])
    if not reason:
        return plan
    out = dict(plan)
    out['target_pos'] = []
    out['target_square'] = u''
    out['marker'] = False
    out['movement_blocked'] = True
    out['no_go_reason'] = reason
    out['confidence'] = min(int(out.get('confidence', 50) or 50), 45)
    text = list(out.get('text') or [])
    if text:
        text[0] = u'Точка на горе/воде — не езжай туда.'
        while len(text) < 3:
            text.append(u'')
        text[2] = u'Играй объездом: долина или фланг, не в тёмную скалу.'
        out['text'] = text[:3]
    return out


def sanity_run_no_go_tests():
    tests = []
    tests.append((not forbidden_reason('lakeville', 0.5, 0.5), 'lakeville_center_blocked'))
    tests.append((bool(forbidden_reason('lakeville', 0.15, 0.50)), 'lakeville_valley_ok'))
    tests.append((bool(forbidden_reason('lakeville', 0.85, 0.50)), 'lakeville_city_ok'))
    tests.append((not center_forbidden('lakeville'), 'lakeville_center_flag'))
    tests.append((center_forbidden('prokhorovka'), 'open_map_center_ok'))
    tests.append((not _static_forbidden('fjord', 0.30, 0.75), 'fjord_lake_blocked'))
    tests.append((bool(_static_forbidden('fjord', 0.80, 0.80)), 'fjord_shore_ok'))
    bad = sanitize_plan({
        'map': 'lakeville', 'target_pos': [0.5, 0.5], 'target_square': u'E5',
        'marker': True, 'text': [u'Займи E5.', u'', u''], 'confidence': 80,
    })
    tests.append((bad.get('marker') or bad.get('target_pos'), 'sanitize_clears_marker'))
    tests.append((not bad.get('movement_blocked'), 'sanitize_blocks_move'))
    return tests
