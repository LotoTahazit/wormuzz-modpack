# -*- coding: utf-8 -*-
"""
HT combat sub-role classifier (pure).

Deterministic from vehicle scalars — not player stats, not tank name lists.
Missing fields stay unknown; never invent values.
"""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

# Advisor role keys (user-facing via _ROLE_USER).
HT_ASSAULT = u'ht_assault'
HT_TURRET = u'ht_turret'
HT_FIRE_SUPPORT = u'ht_fire_support'
HT_CLIP_SUPPORT = u'ht_clip_support'
HT_SUPERHEAVY = u'ht_superheavy'
HT_UNIVERSAL = u'ht_universal'

_ALL = (
    HT_ASSAULT, HT_TURRET, HT_FIRE_SUPPORT, HT_CLIP_SUPPORT,
    HT_SUPERHEAVY, HT_UNIVERSAL,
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


def _deg_from_pitch(raw):
    """Client pitchLimits often radians; values already in degrees stay as-is."""
    v = _f(raw)
    if v is None:
        return None
    # typical depression -5..-15 degrees; radians would be ~-0.1..-0.3
    if abs(v) <= 1.5:
        try:
            import math
            return v * 180.0 / math.pi
        except Exception:
            return v
    return v


def collect_ht_context(report=None, traits=None, gun=None, level=None):
    report = report if isinstance(report, dict) else {}
    traits = dict(traits or {})
    nested = report.get(u'combat_traits')
    if isinstance(nested, dict):
        for k, v in nested.items():
            if traits.get(k) is None and v is not None:
                traits[k] = v
    params = report.get(u'effective_params')
    if isinstance(params, dict):
        for k in (u'hp', u'speed', u'aiming_time', u'dispersion', u'reload'):
            if traits.get(k) is None and params.get(k) is not None:
                traits[k] = params.get(k)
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
        or loading in (u'magazine', u'clip')
        or (_i(gun.get(u'clip_size')) or 0) > 1
    )
    return {
        u'level': lvl,
        u'hp': _f(traits.get(u'hp')),
        u'speed': _f(traits.get(u'speed')),
        u'armor_hull': _f(traits.get(u'armor_front') or traits.get(u'armor_hull')),
        u'armor_turret': _f(traits.get(u'armor_turret') or traits.get(u'turret_armor_front')),
        u'gun_depression': _f(traits.get(u'gun_depression')),
        u'engine_power': _f(traits.get(u'engine_power')),
        u'specific_power': _f(traits.get(u'specific_power')),
        u'avg_damage': _f(gun.get(u'avg_damage')),
        u'piercing': _f(gun.get(u'piercing') or gun.get(u'piercing_power')),
        u'dispersion': _f(gun.get(u'dispersion') or gun.get(u'dispersion_at_100m')
                          or traits.get(u'dispersion')),
        u'aiming_time': _f(gun.get(u'aiming_time') or traits.get(u'aiming_time')),
        u'reload': _f(gun.get(u'reload_time') or gun.get(u'reload') or traits.get(u'reload')),
        u'clip': clip,
        u'unknown_fields': [],
    }


def _mark_unknown(ctx):
    keys = (
        u'hp', u'speed', u'armor_hull', u'armor_turret', u'gun_depression',
        u'engine_power', u'specific_power', u'avg_damage', u'piercing',
        u'dispersion', u'aiming_time', u'reload', u'level',
    )
    unk = []
    for k in keys:
        if ctx.get(k) is None:
            unk.append(k)
    ctx[u'unknown_fields'] = unk
    return ctx


def classify_ht_combat_profile(report=None, traits=None, gun=None, level=None):
    """
    Returns dict:
      profile, confidence, evidence, scores, unknown_fields
    Universal only when evidence is insufficient.
    """
    ctx = _mark_unknown(collect_ht_context(report, traits, gun, level))
    evidence = []
    scores = {
        HT_ASSAULT: 0,
        HT_TURRET: 0,
        HT_FIRE_SUPPORT: 0,
        HT_CLIP_SUPPORT: 0,
        HT_SUPERHEAVY: 0,
    }

    if ctx[u'clip']:
        scores[HT_CLIP_SUPPORT] += 5
        evidence.append(u'loading_magazine')

    hp, lvl = ctx[u'hp'], ctx[u'level']
    hpl = (hp / float(lvl)) if (hp is not None and lvl) else None
    speed = ctx[u'speed']
    hull = ctx[u'armor_hull']
    turret = ctx[u'armor_turret']
    dep = ctx[u'gun_depression']  # negative degrees, e.g. -10
    alpha = ctx[u'avg_damage']
    disp = ctx[u'dispersion']
    aim = ctx[u'aiming_time']
    pierce = ctx[u'piercing']
    reload = ctx[u'reload']
    sp = ctx[u'specific_power']
    # Never invent specific_power from HP alone.

    # Superheavy: high HP/tier + very slow + thick hull
    if hpl is not None and hpl >= 280:
        scores[HT_SUPERHEAVY] += 2
        evidence.append(u'hp_very_high_for_tier')
    if hpl is not None and hpl >= 240:
        scores[HT_SUPERHEAVY] += 1
        evidence.append(u'hp_high_for_tier')
    if speed is not None and speed <= 24:
        scores[HT_SUPERHEAVY] += 3
        evidence.append(u'speed_crawl')
    elif speed is not None and speed <= 28:
        scores[HT_SUPERHEAVY] += 2
        evidence.append(u'speed_very_slow')
    if hull is not None and hull >= 200:
        scores[HT_SUPERHEAVY] += 2
        evidence.append(u'hull_armor_heavy')
    if sp is not None and sp <= 10.0 and speed is not None and speed <= 28:
        scores[HT_SUPERHEAVY] += 1
        evidence.append(u'specific_power_low')

    # Turret / hull-down: strong depression + turret armor advantage
    if dep is not None and dep <= -9.0:
        scores[HT_TURRET] += 3
        evidence.append(u'gun_depression_strong')
    elif dep is not None and dep <= -7.0:
        scores[HT_TURRET] += 2
        evidence.append(u'gun_depression_good')
    if turret is not None and hull is not None and turret >= hull + 40:
        scores[HT_TURRET] += 3
        evidence.append(u'turret_armor_over_hull')
    elif turret is not None and turret >= 220:
        scores[HT_TURRET] += 2
        evidence.append(u'turret_armor_strong')
    if alpha is not None and alpha >= 380 and scores[HT_TURRET] >= 2:
        scores[HT_TURRET] += 1
        evidence.append(u'high_alpha_with_turret_profile')
    if reload is not None and reload >= 12.0 and scores[HT_TURRET] >= 2:
        scores[HT_TURRET] += 1
        evidence.append(u'slow_reload_peek_cycle')

    # Assault: workable hull + not crawl-slow + close-fight gun
    if hull is not None and hull >= 160:
        scores[HT_ASSAULT] += 2
        evidence.append(u'hull_armor_solid')
    if speed is not None and 30 <= speed <= 45:
        scores[HT_ASSAULT] += 2
        evidence.append(u'speed_assault_band')
    if alpha is not None and alpha >= 320:
        scores[HT_ASSAULT] += 1
        evidence.append(u'alpha_assault')
    if dep is not None and dep > -6.0:
        scores[HT_ASSAULT] += 1
        evidence.append(u'depression_shallow_close_fight')
    if aim is not None and aim >= 2.8:
        scores[HT_ASSAULT] += 1
        evidence.append(u'slow_aim_close_prefer')
    if sp is not None and sp >= 14.0 and speed is not None and speed >= 30:
        scores[HT_ASSAULT] += 1
        evidence.append(u'specific_power_assault')

    # Fire support: accuracy / aim comfort, not crawl, weaker push
    if disp is not None and disp <= 0.38:
        scores[HT_FIRE_SUPPORT] += 2
        evidence.append(u'dispersion_accurate')
    if aim is not None and aim <= 2.3:
        scores[HT_FIRE_SUPPORT] += 2
        evidence.append(u'aim_fast')
    if speed is not None and speed >= 32:
        scores[HT_FIRE_SUPPORT] += 1
        evidence.append(u'speed_support_mobile')
    if hull is not None and hull <= 140:
        scores[HT_FIRE_SUPPORT] += 1
        evidence.append(u'hull_not_frontline')
    if alpha is not None and 250 <= alpha <= 360:
        scores[HT_FIRE_SUPPORT] += 1
        evidence.append(u'alpha_support_band')
    if pierce is not None and pierce >= 250 and disp is not None and disp <= 0.38:
        scores[HT_FIRE_SUPPORT] += 1
        evidence.append(u'piercing_accurate_support')

    # Pick winner with clear margin; else universal.
    ranked = sorted(
        ((k, scores[k]) for k in scores if k != HT_UNIVERSAL),
        key=lambda x: -x[1],
    )
    best_key, best_sc = ranked[0]
    second_sc = ranked[1][1] if len(ranked) > 1 else 0

    # Magazine always wins if clip and score competitive
    if ctx[u'clip'] and scores[HT_CLIP_SUPPORT] >= 5:
        best_key, best_sc = HT_CLIP_SUPPORT, scores[HT_CLIP_SUPPORT]

    if best_sc < 3 or (best_sc < 5 and best_sc - second_sc < 2 and best_key != HT_CLIP_SUPPORT):
        return {
            u'profile': HT_UNIVERSAL,
            u'confidence': u'insufficient',
            u'evidence': evidence or [u'insufficient_ht_traits'],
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


def playstyle_for_ht(profile):
    """Two concrete tips; never «играйте в сильную сторону»."""
    tips = {
        HT_TURRET: (
            u'Играйте от башни: прячьте корпус за рельефом, показывайте только башню.',
            u'После выстрела уходите за гребень — не выезжайте корпусом под огонь.',
        ),
        HT_ASSAULT: (
            u'Давите ближнюю дистанцию и продавливайте направление вместе с союзниками.',
            u'В клинче используйте броню корпуса; не стойте в дальней перестрелке.',
        ),
        HT_SUPERHEAVY: (
            u'Принимайте урон на направлении и удерживайте прорыв.',
            u'Не гонитесь по флангам — закрепляйте фронт и закрывайте союзников.',
        ),
        HT_FIRE_SUPPORT: (
            u'Держитесь за первой линией и реализуйте орудие по подставленным целям.',
            u'Не лезьте в первый размен — работайте со второй линии.',
        ),
        HT_CLIP_SUPPORT: (
            u'Поддерживайте союзников и разряжайте магазин, когда есть путь отхода.',
            u'На перезарядке не разменивайтесь — сразу меняйте позицию.',
        ),
        HT_UNIVERSAL: (
            u'Держитесь с союзниками на выбранном направлении.',
            u'Избегайте одиночного лобового размена без поддержки.',
        ),
    }.get(profile)
    if not tips:
        return []
    return list(tips)[:2]


def explain_example_expectation(example_id, result):
    """
    Debug helper for known examples. Does not affect classification.
    Returns None if matches; else divergence reason string.
    """
    expect = {
        u'ae_phase_i': HT_TURRET,
        u't34': HT_TURRET,
        u'is6_ch': HT_ASSAULT,
        u'maus': HT_SUPERHEAVY,
        u'type5': HT_SUPERHEAVY,
        u'ht_magazine': HT_CLIP_SUPPORT,
    }.get(_t(example_id).lower())
    if expect is None:
        return u'unknown_example'
    got = (result or {}).get(u'profile')
    if got == expect:
        return None
    scores = (result or {}).get(u'scores') or {}
    unk = (result or {}).get(u'unknown_fields') or []
    return (
        u'divergence example=%s expected=%s got=%s scores=%s unknown=%s evidence=%s' % (
            example_id, expect, got, scores, unk, (result or {}).get(u'evidence'),
        )
    )


def extract_ht_traits_from_descr(descr):
    """Extend descriptor read for HT-relevant scalars (read-only)."""
    out = {}
    if descr is None:
        return out
    # Reuse shared HP/speed/hull from td extractor when available.
    try:
        from core import td_combat_profile as tcp
    except Exception:
        try:
            import td_combat_profile as tcp
        except Exception:
            tcp = None
    if tcp is not None:
        try:
            out.update(tcp.extract_combat_traits_from_descr(descr) or {})
        except Exception:
            pass
    try:
        turret = getattr(descr, 'turret', None)
        if turret is not None:
            pa = getattr(turret, 'primaryArmor', None)
            if pa is None:
                pa = getattr(turret, 'armor', None)
            if pa is not None:
                front = pa[0] if hasattr(pa, '__getitem__') else pa
                front = _f(front)
                if front is not None and front > 0:
                    out[u'armor_turret'] = front
                    out[u'turret_armor_front'] = front
    except Exception:
        pass
    try:
        gun = getattr(descr, 'gun', None)
        if gun is not None:
            pl = getattr(gun, 'pitchLimits', None)
            if pl is None:
                pl = getattr(gun, 'staticPitchLimits', None)
            if pl is not None:
                try:
                    lo = pl[0] if hasattr(pl, '__getitem__') else pl
                    dep = _deg_from_pitch(lo)
                    if dep is not None:
                        # store as negative depression magnitude convention
                        out[u'gun_depression'] = dep if dep < 0 else -abs(dep)
                except Exception:
                    pass
    except Exception:
        pass
    try:
        eng = getattr(descr, 'engine', None)
        if eng is not None:
            pwr = _f(getattr(eng, 'power', None))
            if pwr is not None:
                out[u'engine_power'] = pwr
    except Exception:
        pass
    try:
        # mass / specific power if present
        mass = None
        for obj in (descr, getattr(descr, 'type', None)):
            if obj is None:
                continue
            for attr in (u'mass', u'weight', u'totalMass'):
                mass = _f(getattr(obj, attr, None))
                if mass:
                    break
            if mass:
                break
        if mass and out.get(u'engine_power'):
            # WG mass often kg; specific power hp/t
            tons = mass / 1000.0 if mass > 200 else mass
            if tons > 0:
                out[u'specific_power'] = out[u'engine_power'] / tons
                out[u'mass_t'] = tons
    except Exception:
        pass
    return out
