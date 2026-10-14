# -*- coding: utf-8 -*-
"""
LT combat sub-role classifier (pure).

Deterministic from vehicle scalars — not player stats, not tank name lists.
Missing fields stay unknown; never invent values.
"""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

LT_ACTIVE = u'active_scout'
LT_PASSIVE = u'passive_scout'
LT_COMBAT = u'combat_scout'
LT_CLIP = u'scout_clip'
LT_WHEELED = u'wheeled_scout'
LT_UNIVERSAL = u'lt_universal'

_ALL = (
    LT_ACTIVE, LT_PASSIVE, LT_COMBAT, LT_CLIP, LT_WHEELED, LT_UNIVERSAL,
)


def _t(v):
    if v is None:
        return u''
    try:
        if isinstance(v, unicode):
            return v
        return unicode(v)
    except Exception:
        return u'%s' % v


def _f(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        return float(v)
    except Exception:
        return None


def _i(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        return int(v)
    except Exception:
        return None


def _bool_trait(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return bool(v)
    s = _t(v).lower()
    if s in (u'1', u'true', u'yes'):
        return True
    if s in (u'0', u'false', u'no'):
        return False
    return None


def collect_lt_context(report=None, traits=None, gun=None, level=None):
    report = report if isinstance(report, dict) else {}
    traits = dict(traits or {})
    nested = report.get(u'combat_traits')
    if isinstance(nested, dict):
        for k, v in nested.items():
            if traits.get(k) is None and v is not None:
                traits[k] = v
    params = report.get(u'effective_params')
    if isinstance(params, dict):
        for k in (
            u'hp', u'speed', u'aiming_time', u'dispersion', u'reload',
            u'view_range',
        ):
            if traits.get(k) is None and params.get(k) is not None:
                traits[k] = params.get(k)
    if traits.get(u'view_range') is None and report.get(u'view_range') is not None:
        traits[u'view_range'] = report.get(u'view_range')

    # Tags may carry wheeled flag without inventing other scalars.
    tags = traits.get(u'tags') or report.get(u'tags') or []
    try:
        tagset = set(_t(x).lower() for x in tags)
    except Exception:
        tagset = set()

    gun = dict(gun or report.get(u'gun') or {})
    if gun.get(u'avg_damage') is None and report.get(u'gun_avg_damage') is not None:
        gun[u'avg_damage'] = report.get(u'gun_avg_damage')

    lvl = _i(level)
    if lvl is None:
        lvl = _i(traits.get(u'level'))
    if lvl is None:
        fields = report.get(u'fields') if isinstance(report.get(u'fields'), dict) else {}
        cell = fields.get(u'level')
        if isinstance(cell, dict):
            lvl = _i(cell.get(u'value'))
        if lvl is None:
            lvl = _i(report.get(u'level'))

    loading = _t(gun.get(u'loading_system')).lower()
    clip = bool(
        gun.get(u'is_clip')
        or gun.get(u'is_autoreload')
        or loading in (u'magazine', u'clip', u'autoreload', u'autoreloader')
        or (_i(gun.get(u'clip_size')) or 0) > 1
    )
    wheeled = _bool_trait(traits.get(u'wheeled'))
    if wheeled is None:
        wheeled = _bool_trait(traits.get(u'is_wheeled'))
    if wheeled is None and tagset:
        if (
            u'wheeledvehicle' in tagset
            or u'wheeled' in tagset
            or u'wheeled_vehicle' in tagset
        ):
            wheeled = True

    camo_still = _f(
        traits.get(u'camouflage_still') or traits.get(u'invisibility_still')
        or traits.get(u'camouflage') or traits.get(u'invisibility')
    )
    camo_move = _f(
        traits.get(u'camouflage_moving') or traits.get(u'invisibility_moving')
        or traits.get(u'camo_moving')
    )

    return {
        u'level': lvl,
        u'speed': _f(traits.get(u'speed') or report.get(u'max_speed')),
        u'view_range': _f(
            traits.get(u'view_range') or traits.get(u'circular_vision_radius')
        ),
        u'camouflage_still': camo_still,
        u'camouflage_moving': camo_move,
        u'specific_power': _f(traits.get(u'specific_power')),
        u'engine_power': _f(traits.get(u'engine_power')),
        u'wheeled': wheeled,
        u'avg_damage': _f(gun.get(u'avg_damage')),
        u'dispersion': _f(
            gun.get(u'dispersion') or gun.get(u'dispersion_at_100m')
            or traits.get(u'dispersion')
        ),
        u'aiming_time': _f(gun.get(u'aiming_time') or traits.get(u'aiming_time')),
        u'reload': _f(
            gun.get(u'reload_time') or gun.get(u'reload') or traits.get(u'reload')
        ),
        u'stabilization': _f(
            traits.get(u'stabilization')
            or traits.get(u'moving_dispersion')
            or gun.get(u'moving_dispersion')
        ),
        u'clip': clip,
        u'unknown_fields': [],
    }


def _mark_unknown(ctx):
    keys = (
        u'speed', u'view_range', u'camouflage_still', u'camouflage_moving',
        u'specific_power', u'engine_power', u'wheeled', u'avg_damage',
        u'dispersion', u'aiming_time', u'reload', u'stabilization', u'level',
    )
    unk = []
    for k in keys:
        if ctx.get(k) is None:
            unk.append(k)
    ctx[u'unknown_fields'] = unk
    return ctx


def classify_lt_combat_profile(report=None, traits=None, gun=None, level=None):
    """
    Returns dict: profile, confidence, evidence, scores, unknown_fields.
    Universal only when evidence is insufficient.
    """
    ctx = _mark_unknown(collect_lt_context(report, traits, gun, level))
    evidence = []
    scores = {
        LT_ACTIVE: 0,
        LT_PASSIVE: 0,
        LT_COMBAT: 0,
        LT_CLIP: 0,
        LT_WHEELED: 0,
    }

    if ctx[u'wheeled'] is True:
        scores[LT_WHEELED] += 5
        evidence.append(u'wheeled_chassis')
    if ctx[u'clip']:
        scores[LT_CLIP] += 5
        evidence.append(u'loading_magazine_or_autoreload')

    # Hard wins: wheeled chassis first, then magazine/autoreload.
    if ctx[u'wheeled'] is True and scores[LT_WHEELED] >= 5:
        if ctx[u'speed'] is not None and ctx[u'speed'] >= 60:
            evidence.append(u'wheeled_high_speed')
        return {
            u'profile': LT_WHEELED,
            u'confidence': u'confirmed',
            u'evidence': evidence,
            u'scores': scores,
            u'unknown_fields': ctx[u'unknown_fields'],
        }
    if ctx[u'clip'] and scores[LT_CLIP] >= 5:
        return {
            u'profile': LT_CLIP,
            u'confidence': u'confirmed',
            u'evidence': evidence,
            u'scores': scores,
            u'unknown_fields': ctx[u'unknown_fields'],
        }

    speed = ctx[u'speed']
    view = ctx[u'view_range']
    camo_s = ctx[u'camouflage_still']
    camo_m = ctx[u'camouflage_moving']
    sp = ctx[u'specific_power']
    alpha = ctx[u'avg_damage']
    disp = ctx[u'dispersion']
    aim = ctx[u'aiming_time']
    stab = ctx[u'stabilization']

    # --- Active scout: speed + moving camo / mobility ---
    if speed is not None and speed >= 60:
        scores[LT_ACTIVE] += 3
        evidence.append(u'speed_active')
    elif speed is not None and speed >= 54:
        scores[LT_ACTIVE] += 2
        evidence.append(u'speed_mobile')
    if sp is not None and sp >= 22.0:
        scores[LT_ACTIVE] += 2
        evidence.append(u'specific_power_active')
    elif sp is not None and sp >= 18.0:
        scores[LT_ACTIVE] += 1
        evidence.append(u'specific_power_good')
    if camo_m is not None and camo_m >= 0.18:
        scores[LT_ACTIVE] += 2
        evidence.append(u'camo_moving_usable')
    if view is not None and view >= 390:
        scores[LT_ACTIVE] += 1
        evidence.append(u'view_ok_active')

    # --- Passive scout: still camo + cautious mobility ---
    if camo_s is not None and camo_s >= 0.35:
        scores[LT_PASSIVE] += 3
        evidence.append(u'camo_still_high')
    elif camo_s is not None and camo_s >= 0.28:
        scores[LT_PASSIVE] += 2
        evidence.append(u'camo_still_good')
    if view is not None and view >= 400:
        scores[LT_PASSIVE] += 2
        evidence.append(u'view_passive')
    elif view is not None and view >= 380:
        scores[LT_PASSIVE] += 1
        evidence.append(u'view_ok_passive')
    if speed is not None and speed <= 55:
        scores[LT_PASSIVE] += 1
        evidence.append(u'speed_camp_band')
    if camo_m is not None and camo_s is not None and camo_s >= camo_m + 0.08:
        scores[LT_PASSIVE] += 2
        evidence.append(u'still_camo_advantage')

    # --- Combat scout: gun comfort + damage potential after open ---
    if alpha is not None and alpha >= 280:
        scores[LT_COMBAT] += 2
        evidence.append(u'alpha_combat')
    elif alpha is not None and alpha >= 220:
        scores[LT_COMBAT] += 1
        evidence.append(u'alpha_ok_combat')
    if disp is not None and disp <= 0.38:
        scores[LT_COMBAT] += 2
        evidence.append(u'dispersion_combat')
    if aim is not None and aim <= 2.2:
        scores[LT_COMBAT] += 1
        evidence.append(u'aim_combat')
    if stab is not None and stab <= 0.20:
        scores[LT_COMBAT] += 2
        evidence.append(u'stabilization_good')
    elif stab is not None and stab <= 0.28:
        scores[LT_COMBAT] += 1
        evidence.append(u'stabilization_ok')
    if speed is not None and speed >= 55 and alpha is not None and alpha >= 220:
        scores[LT_COMBAT] += 1
        evidence.append(u'mobile_gun_kit')
    if view is not None and view >= 380 and scores[LT_COMBAT] >= 2:
        scores[LT_COMBAT] += 1
        evidence.append(u'vision_then_fight')

    ranked = sorted(
        ((k, scores[k]) for k in scores if k not in (LT_UNIVERSAL,)),
        key=lambda x: -x[1],
    )
    best_key, best_sc = ranked[0]
    second_sc = ranked[1][1] if len(ranked) > 1 else 0

    if best_sc < 3 or (best_sc < 5 and best_sc - second_sc < 2):
        return {
            u'profile': LT_UNIVERSAL,
            u'confidence': u'insufficient',
            u'evidence': evidence or [u'insufficient_lt_traits'],
            u'scores': scores,
            u'unknown_fields': ctx[u'unknown_fields'],
        }

    conf = u'confirmed' if best_sc >= 6 and best_sc - second_sc >= 2 else u'partial'
    return {
        u'profile': best_key,
        u'confidence': conf,
        u'evidence': evidence,
        u'scores': scores,
        u'unknown_fields': ctx[u'unknown_fields'],
    }


def playstyle_for_lt(profile):
    """Two concrete tips per LT sub-role."""
    tips = {
        LT_ACTIVE: (
            u'Ведите маршруты активного засвета и не теряйте скорость без нужды.',
            u'После засвета сразу меняйте путь — не стойте под ответным огнём.',
        ),
        LT_PASSIVE: (
            u'Занимайте куст с хорошим обзором и держите незаметность.',
            u'Меняйте позицию осторожно, только когда куст уже «засвечен».',
        ),
        LT_COMBAT: (
            u'В начале боя работайте разведкой и раскрытием карты.',
            u'Когда карта открыта — реализуйте урон, не забывая про отход.',
        ),
        LT_CLIP: (
            u'Сначала обеспечивайте засвет, магазин держите для безопасного окна.',
            u'Разряжайте магазин по изолированной цели и сразу уходите на перезарядку.',
        ),
        LT_WHEELED: (
            u'Делайте динамический засвет на ходу — не останавливайтесь под огнём.',
            u'Используйте скорость для смены ракурса; статичный куст — не ваш стиль.',
        ),
        LT_UNIVERSAL: (
            u'Держитесь с союзниками и давайте засвет без лишнего риска.',
            u'Не лезьте в ранний лобовой размен без пути отхода.',
        ),
    }.get(profile)
    if not tips:
        return []
    return list(tips)[:2]


def explain_example_expectation(example_id, result):
    """Debug helper. Returns None if matches; else divergence reason."""
    expect = {
        u'm41': (LT_ACTIVE, LT_COMBAT),
        u'elc': (LT_PASSIVE,),
        u'char_mle_75': (LT_CLIP,),
        u'ebr': (LT_WHEELED,),
        u'ordinary_lt': (LT_UNIVERSAL,),
    }.get(_t(example_id).lower())
    if expect is None:
        return u'unknown_example'
    got = (result or {}).get(u'profile')
    if got in expect:
        return None
    return (
        u'divergence example=%s expected_one_of=%s got=%s scores=%s unknown=%s evidence=%s' % (
            example_id, expect, got,
            (result or {}).get(u'scores'),
            (result or {}).get(u'unknown_fields'),
            (result or {}).get(u'evidence'),
        )
    )


def extract_lt_traits_from_descr(descr):
    """Read-only LT scalars; reuse MT/HT extract when available."""
    out = {}
    if descr is None:
        return out
    try:
        from core import mt_combat_profile as mtcp
        out.update(mtcp.extract_mt_traits_from_descr(descr) or {})
    except Exception:
        try:
            import mt_combat_profile as mtcp
            out.update(mtcp.extract_mt_traits_from_descr(descr) or {})
        except Exception:
            try:
                from core import ht_combat_profile as htcp
                out.update(htcp.extract_ht_traits_from_descr(descr) or {})
            except Exception:
                try:
                    import ht_combat_profile as htcp
                    out.update(htcp.extract_ht_traits_from_descr(descr) or {})
                except Exception:
                    pass
    try:
        t = getattr(descr, 'type', None)
        tags = getattr(t, 'tags', None) if t is not None else None
        if tags is not None:
            out[u'tags'] = list(tags)
            tagset = set(_t(x).lower() for x in tags)
            if (
                u'wheeledvehicle' in tagset
                or u'wheeled' in tagset
                or u'wheeled_vehicle' in tagset
            ):
                out[u'wheeled'] = True
                out[u'is_wheeled'] = True
        inv = getattr(t, 'invisibility', None) if t is not None else None
        if inv is not None:
            still = move = None
            if hasattr(inv, '__getitem__'):
                try:
                    still = _f(inv[0])
                    move = _f(inv[1]) if len(inv) > 1 else None
                except Exception:
                    still = move = None
            if still is None:
                still = _f(getattr(inv, 'still', None))
            if move is None:
                move = _f(getattr(inv, 'moving', None))
            if still is not None:
                out[u'camouflage_still'] = still
                out[u'invisibility_still'] = still
                out.setdefault(u'camouflage', still)
            if move is not None:
                out[u'camouflage_moving'] = move
                out[u'invisibility_moving'] = move
    except Exception:
        pass
    try:
        gun = getattr(descr, 'gun', None)
        if gun is not None:
            # moving dispersion / stabilization proxy if present
            for attr in (
                u'shotDispersionFactors', u'movingDispersionFactors',
            ):
                fac = getattr(gun, attr, None)
                if fac is None:
                    continue
                try:
                    # often (movement, turretRotation, afterShot, ...)
                    move_f = _f(fac[0] if hasattr(fac, '__getitem__') else fac)
                    if move_f is not None:
                        out[u'stabilization'] = move_f
                        out[u'moving_dispersion'] = move_f
                        break
                except Exception:
                    pass
    except Exception:
        pass
    return out
