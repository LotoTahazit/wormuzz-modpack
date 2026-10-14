# -*- coding: utf-8 -*-
"""
MT combat sub-role classifier (pure).

Deterministic from vehicle scalars — not player stats, not tank name lists.
Missing fields stay unknown; never invent values.
"""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

MT_ASSAULT = u'mt_assault'
MT_FLANK = u'mt_flank'
MT_FIRE_SUPPORT = u'mt_fire_support'
MT_SCOUT_SUPPORT = u'mt_scout_support'
MT_CLIP = u'clip_support'
MT_UNIVERSAL = u'universal_mt'

_ALL = (
    MT_ASSAULT, MT_FLANK, MT_FIRE_SUPPORT, MT_SCOUT_SUPPORT,
    MT_CLIP, MT_UNIVERSAL,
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


def _deg_from_pitch(raw):
    v = _f(raw)
    if v is None:
        return None
    if abs(v) <= 1.5:
        try:
            import math
            return v * 180.0 / math.pi
        except Exception:
            return v
    return v


def collect_mt_context(report=None, traits=None, gun=None, level=None):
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

    gun = dict(gun or report.get(u'gun') or {})
    if gun.get(u'avg_damage') is None and report.get(u'gun_avg_damage') is not None:
        gun[u'avg_damage'] = report.get(u'gun_avg_damage')
    if gun.get(u'piercing') is None and report.get(u'gun_piercing') is not None:
        gun[u'piercing'] = report.get(u'gun_piercing')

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
    return {
        u'level': lvl,
        u'hp': _f(traits.get(u'hp') or report.get(u'max_health') or report.get(u'hp')),
        u'speed': _f(traits.get(u'speed') or report.get(u'max_speed')),
        u'armor_front': _f(
            traits.get(u'armor_front') or traits.get(u'armor_hull')
        ),
        u'armor_turret': _f(
            traits.get(u'armor_turret') or traits.get(u'turret_armor_front')
        ),
        u'has_turret': _bool_trait(traits.get(u'has_turret')),
        u'gun_depression': _f(traits.get(u'gun_depression')),
        u'camouflage': _f(
            traits.get(u'camouflage') or traits.get(u'invisibility')
            or traits.get(u'camo') or traits.get(u'invisibility_still')
        ),
        u'view_range': _f(
            traits.get(u'view_range') or traits.get(u'circular_vision_radius')
        ),
        u'siege_mode': _bool_trait(
            traits.get(u'siege_mode') or traits.get(u'has_siege_mode')
        ),
        u'engine_power': _f(traits.get(u'engine_power')),
        u'specific_power': _f(traits.get(u'specific_power')),
        u'avg_damage': _f(gun.get(u'avg_damage')),
        u'piercing': _f(gun.get(u'piercing') or gun.get(u'piercing_power')),
        u'dispersion': _f(
            gun.get(u'dispersion') or gun.get(u'dispersion_at_100m')
            or traits.get(u'dispersion')
        ),
        u'aiming_time': _f(gun.get(u'aiming_time') or traits.get(u'aiming_time')),
        u'reload': _f(
            gun.get(u'reload_time') or gun.get(u'reload') or traits.get(u'reload')
        ),
        u'clip': clip,
        u'unknown_fields': [],
    }


def _mark_unknown(ctx):
    keys = (
        u'hp', u'speed', u'armor_front', u'armor_turret', u'has_turret',
        u'gun_depression', u'camouflage', u'view_range', u'siege_mode',
        u'engine_power', u'specific_power', u'avg_damage', u'piercing',
        u'dispersion', u'aiming_time', u'reload', u'level',
    )
    unk = []
    for k in keys:
        if ctx.get(k) is None:
            unk.append(k)
    ctx[u'unknown_fields'] = unk
    return ctx


def classify_mt_combat_profile(report=None, traits=None, gun=None, level=None):
    """
    Returns dict: profile, confidence, evidence, scores, unknown_fields.
    Universal only when evidence is insufficient.
    """
    ctx = _mark_unknown(collect_mt_context(report, traits, gun, level))
    evidence = []
    scores = {
        MT_ASSAULT: 0,
        MT_FLANK: 0,
        MT_FIRE_SUPPORT: 0,
        MT_SCOUT_SUPPORT: 0,
        MT_CLIP: 0,
    }

    if ctx[u'clip']:
        scores[MT_CLIP] += 5
        evidence.append(u'loading_magazine_or_autoreload')

    armor = ctx[u'armor_front']
    turret = ctx[u'armor_turret']
    hp, lvl = ctx[u'hp'], ctx[u'level']
    hpl = (hp / float(lvl)) if (hp is not None and lvl) else None
    speed = ctx[u'speed']
    view = ctx[u'view_range']
    camo = ctx[u'camouflage']
    dep = ctx[u'gun_depression']
    alpha = ctx[u'avg_damage']
    pierce = ctx[u'piercing']
    disp = ctx[u'dispersion']
    aim = ctx[u'aiming_time']
    sp = ctx[u'specific_power']
    siege = ctx[u'siege_mode']
    has_turret = ctx[u'has_turret']

    # --- Assault MT: armor + modest speed ---
    if armor is not None and armor >= 180:
        scores[MT_ASSAULT] += 3
        evidence.append(u'armor_heavy')
    elif armor is not None and armor >= 140:
        scores[MT_ASSAULT] += 2
        evidence.append(u'armor_thick')
    elif armor is not None and armor >= 110:
        scores[MT_ASSAULT] += 1
        evidence.append(u'armor_solid')
    if turret is not None and turret >= 200 and armor is not None and armor >= 110:
        scores[MT_ASSAULT] += 1
        evidence.append(u'turret_armor_assault')
    if speed is not None and speed <= 42:
        scores[MT_ASSAULT] += 2
        evidence.append(u'speed_slow_assault')
    elif speed is not None and speed <= 48:
        scores[MT_ASSAULT] += 1
        evidence.append(u'speed_modest')
    if hpl is not None and hpl >= 180:
        scores[MT_ASSAULT] += 1
        evidence.append(u'hp_sturdy_for_tier')
    if disp is not None and disp >= 0.40:
        scores[MT_ASSAULT] += 1
        evidence.append(u'dispersion_close_prefer')

    # --- Flank: high mobility ---
    if speed is not None and speed >= 60:
        scores[MT_FLANK] += 3
        evidence.append(u'speed_flank')
    elif speed is not None and speed >= 54:
        scores[MT_FLANK] += 2
        evidence.append(u'speed_mobile')
    if sp is not None and sp >= 18.0:
        scores[MT_FLANK] += 2
        evidence.append(u'specific_power_high')
    elif sp is not None and sp >= 15.0:
        scores[MT_FLANK] += 1
        evidence.append(u'specific_power_good')
    if siege is True:
        scores[MT_FLANK] += 2
        evidence.append(u'siege_or_turbo_mode')
    if has_turret is True and speed is not None and speed >= 54:
        scores[MT_FLANK] += 1
        evidence.append(u'turret_flank_kit')
    if armor is not None and armor <= 100 and speed is not None and speed >= 54:
        scores[MT_FLANK] += 1
        evidence.append(u'light_hull_flank')

    # --- Long-range fire support: glass + accurate gun ---
    if armor is not None and armor <= 90:
        scores[MT_FIRE_SUPPORT] += 2
        evidence.append(u'armor_glass_support')
    if disp is not None and disp <= 0.32:
        scores[MT_FIRE_SUPPORT] += 3
        evidence.append(u'dispersion_sniper_mt')
    elif disp is not None and disp <= 0.36:
        scores[MT_FIRE_SUPPORT] += 2
        evidence.append(u'dispersion_accurate')
    if aim is not None and aim <= 2.0:
        scores[MT_FIRE_SUPPORT] += 2
        evidence.append(u'aim_fast')
    elif aim is not None and aim <= 2.3:
        scores[MT_FIRE_SUPPORT] += 1
        evidence.append(u'aim_good')
    if pierce is not None and pierce >= 260 and disp is not None and disp <= 0.36:
        scores[MT_FIRE_SUPPORT] += 1
        evidence.append(u'piercing_accurate')
    if speed is not None and speed >= 50 and armor is not None and armor <= 100:
        scores[MT_FIRE_SUPPORT] += 1
        evidence.append(u'mobile_glass_support')
    if dep is not None and dep <= -8.0:
        scores[MT_FIRE_SUPPORT] += 1
        evidence.append(u'depression_ridge')
    if alpha is not None and 300 <= alpha <= 450 and scores[MT_FIRE_SUPPORT] >= 2:
        scores[MT_FIRE_SUPPORT] += 1
        evidence.append(u'alpha_support_band')

    # --- Scout support: vision / camo ---
    if view is not None and view >= 410:
        scores[MT_SCOUT_SUPPORT] += 3
        evidence.append(u'view_range_excellent')
    elif view is not None and view >= 390:
        scores[MT_SCOUT_SUPPORT] += 2
        evidence.append(u'view_range_high')
    if camo is not None and camo >= 0.30:
        scores[MT_SCOUT_SUPPORT] += 2
        evidence.append(u'camouflage_good')
    elif camo is not None and camo >= 0.22:
        scores[MT_SCOUT_SUPPORT] += 1
        evidence.append(u'camouflage_ok')
    if speed is not None and speed >= 50 and view is not None and view >= 390:
        scores[MT_SCOUT_SUPPORT] += 1
        evidence.append(u'mobile_vision')
    if armor is not None and armor <= 100 and view is not None and view >= 390:
        scores[MT_SCOUT_SUPPORT] += 1
        evidence.append(u'glass_vision_kit')

    # Magazine / autoreload always wins when present.
    if ctx[u'clip'] and scores[MT_CLIP] >= 5:
        # Scout-capable clip keeps clip role; evidence records vision if known.
        if view is not None and view >= 390:
            evidence.append(u'clip_with_scout_vision')
        if camo is not None and camo >= 0.22:
            evidence.append(u'clip_with_camo')
        return {
            u'profile': MT_CLIP,
            u'confidence': u'confirmed',
            u'evidence': evidence,
            u'scores': scores,
            u'unknown_fields': ctx[u'unknown_fields'],
        }

    ranked = sorted(
        ((k, scores[k]) for k in scores if k != MT_UNIVERSAL),
        key=lambda x: -x[1],
    )
    best_key, best_sc = ranked[0]
    second_sc = ranked[1][1] if len(ranked) > 1 else 0

    if best_sc < 3 or (best_sc < 5 and best_sc - second_sc < 2):
        return {
            u'profile': MT_UNIVERSAL,
            u'confidence': u'insufficient',
            u'evidence': evidence or [u'insufficient_mt_traits'],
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


def playstyle_for_mt(profile):
    """Two concrete tips per MT sub-role."""
    tips = {
        MT_ASSAULT: (
            u'Давите ближнюю дистанцию и продавливайте с союзниками.',
            u'Используйте броню в клинче; не стойте в дальней перестрелке.',
        ),
        MT_FLANK: (
            u'Обходите фланг на скорости и бейте по подставленным бортам.',
            u'Не застревайте в лобовом размене — смените сторону и снова зайдите.',
        ),
        MT_FIRE_SUPPORT: (
            u'Работайте со второй линии: точные выстрелы с дистанции и смена позиции.',
            u'Не лезьте в первый размен — реализуйте орудие по подсвеченным целям.',
        ),
        MT_SCOUT_SUPPORT: (
            u'Раньше занимайте позиции с обзором и давайте засвет союзникам.',
            u'Стреляйте только когда безопасно уйти; не теряйте танк в раннем размене.',
        ),
        MT_CLIP: (
            u'Разряжайте магазин по изолированной цели, когда есть путь отхода.',
            u'Используйте обзор для подсвета; на перезарядке не разменивайтесь.',
        ),
        MT_UNIVERSAL: (
            u'Держитесь с союзниками на выбранном направлении.',
            u'Избегайте одиночного лобового размена без поддержки.',
        ),
    }.get(profile)
    if not tips:
        return []
    return list(tips)[:2]


def explain_example_expectation(example_id, result):
    """Debug helper. Returns None if matches; else divergence reason."""
    expect = {
        u'bourrasque': (MT_CLIP,),
        u'leopard1': (MT_FIRE_SUPPORT,),
        u'cs63': (MT_FLANK,),
        u'armored_slow_mt': (MT_ASSAULT,),
        u'ordinary_mt': (MT_UNIVERSAL,),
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


def extract_mt_traits_from_descr(descr):
    """Read-only MT scalars; reuses HT/TD extractors when available."""
    out = {}
    if descr is None:
        return out
    try:
        from core import ht_combat_profile as htcp
        out.update(htcp.extract_ht_traits_from_descr(descr) or {})
    except Exception:
        try:
            import ht_combat_profile as htcp
            out.update(htcp.extract_ht_traits_from_descr(descr) or {})
        except Exception:
            try:
                from core import td_combat_profile as tcp
                out.update(tcp.extract_combat_traits_from_descr(descr) or {})
            except Exception:
                try:
                    import td_combat_profile as tcp
                    out.update(tcp.extract_combat_traits_from_descr(descr) or {})
                except Exception:
                    pass
    try:
        vr = None
        for obj in (descr, getattr(descr, 'type', None), getattr(descr, 'turret', None)):
            if obj is None:
                continue
            for attr in (
                u'circularVisionRadius', u'visionRadius', u'view_range',
            ):
                vr = _f(getattr(obj, attr, None))
                if vr is not None and vr > 0:
                    break
            if vr is not None and vr > 0:
                break
            ma = getattr(obj, 'miscAttrs', None)
            if ma is not None:
                vr = _f(getattr(ma, 'circularVisionRadius', None))
                if vr is not None and vr > 0:
                    break
        if vr is not None and vr > 0:
            out[u'view_range'] = vr
            out[u'circular_vision_radius'] = vr
    except Exception:
        pass
    return out
