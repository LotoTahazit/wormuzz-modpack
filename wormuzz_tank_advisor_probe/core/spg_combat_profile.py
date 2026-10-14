# -*- coding: utf-8 -*-
"""
SPG combat sub-role classifier (pure).

Deterministic from vehicle scalars — not player stats, not tank name lists.
Missing fields stay unknown; never invent values.
"""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

SPG_STUN = u'spg_stun'
SPG_ALPHA = u'spg_alpha'
SPG_RAPID = u'spg_rapid'
SPG_MOBILE = u'mobile_artillery'
SPG_CLIP = u'spg_clip'
SPG_UNIVERSAL = u'universal_spg'

_ALL = (
    SPG_STUN, SPG_ALPHA, SPG_RAPID, SPG_MOBILE, SPG_CLIP, SPG_UNIVERSAL,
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


def collect_spg_context(report=None, traits=None, gun=None, level=None):
    report = report if isinstance(report, dict) else {}
    traits = dict(traits or {})
    nested = report.get(u'combat_traits')
    if isinstance(nested, dict):
        for k, v in nested.items():
            if traits.get(k) is None and v is not None:
                traits[k] = v
    params = report.get(u'effective_params')
    if isinstance(params, dict):
        for k in (u'speed', u'aiming_time', u'dispersion', u'reload'):
            if traits.get(k) is None and params.get(k) is not None:
                traits[k] = params.get(k)

    gun = dict(gun or report.get(u'gun') or {})
    if gun.get(u'avg_damage') is None and report.get(u'gun_avg_damage') is not None:
        gun[u'avg_damage'] = report.get(u'gun_avg_damage')
    for src, dst in (
        (u'gun_splash_radius', u'splash_radius'),
        (u'gun_stun_duration', u'stun_duration'),
        (u'gun_elevation', u'gun_elevation'),
        (u'gun_depression', u'gun_depression'),
    ):
        if gun.get(dst) is None and report.get(src) is not None:
            gun[dst] = report.get(src)
        if traits.get(dst) is None and gun.get(dst) is not None:
            traits[dst] = gun.get(dst)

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
        u'speed': _f(traits.get(u'speed') or report.get(u'max_speed')),
        u'specific_power': _f(traits.get(u'specific_power')),
        u'engine_power': _f(traits.get(u'engine_power')),
        u'avg_damage': _f(gun.get(u'avg_damage') or traits.get(u'avg_damage')),
        u'splash_radius': _f(
            gun.get(u'splash_radius') or traits.get(u'splash_radius')
            or traits.get(u'explosion_radius')
        ),
        u'stun_duration': _f(
            gun.get(u'stun_duration') or traits.get(u'stun_duration')
        ),
        u'dispersion': _f(
            gun.get(u'dispersion') or gun.get(u'dispersion_at_100m')
            or traits.get(u'dispersion')
        ),
        u'aiming_time': _f(gun.get(u'aiming_time') or traits.get(u'aiming_time')),
        u'reload': _f(
            gun.get(u'reload_time') or gun.get(u'reload') or traits.get(u'reload')
        ),
        u'gun_elevation': _f(
            gun.get(u'gun_elevation') or traits.get(u'gun_elevation')
        ),
        u'gun_depression': _f(
            gun.get(u'gun_depression') or traits.get(u'gun_depression')
        ),
        u'shell_kind': _t(
            gun.get(u'shell_kind') or traits.get(u'shell_kind')
            or report.get(u'gun_shell_kind')
        ).lower(),
        u'clip': clip,
        u'unknown_fields': [],
    }


def _mark_unknown(ctx):
    keys = (
        u'speed', u'specific_power', u'engine_power', u'avg_damage',
        u'splash_radius', u'stun_duration', u'dispersion', u'aiming_time',
        u'reload', u'gun_elevation', u'gun_depression', u'level',
    )
    unk = []
    for k in keys:
        if ctx.get(k) is None:
            unk.append(k)
    ctx[u'unknown_fields'] = unk
    return ctx


def classify_spg_combat_profile(report=None, traits=None, gun=None, level=None):
    """
    Returns dict: profile, confidence, evidence, scores, unknown_fields.
    Universal only when evidence is insufficient.
    """
    ctx = _mark_unknown(collect_spg_context(report, traits, gun, level))
    evidence = []
    scores = {
        SPG_STUN: 0,
        SPG_ALPHA: 0,
        SPG_RAPID: 0,
        SPG_MOBILE: 0,
        SPG_CLIP: 0,
    }

    if ctx[u'clip']:
        scores[SPG_CLIP] += 5
        evidence.append(u'loading_magazine_or_autoreload')

    # Magazine SPG always wins when present.
    if ctx[u'clip'] and scores[SPG_CLIP] >= 5:
        return {
            u'profile': SPG_CLIP,
            u'confidence': u'confirmed',
            u'evidence': evidence,
            u'scores': scores,
            u'unknown_fields': ctx[u'unknown_fields'],
        }

    alpha = ctx[u'avg_damage']
    splash = ctx[u'splash_radius']
    stun = ctx[u'stun_duration']
    disp = ctx[u'dispersion']
    aim = ctx[u'aiming_time']
    reload = ctx[u'reload']
    speed = ctx[u'speed']
    sp = ctx[u'specific_power']
    elev = ctx[u'gun_elevation']
    shell = ctx[u'shell_kind']

    # --- Stun support ---
    if stun is not None and stun >= 8.0:
        scores[SPG_STUN] += 4
        evidence.append(u'stun_duration_high')
    elif stun is not None and stun >= 5.0:
        scores[SPG_STUN] += 2
        evidence.append(u'stun_duration_ok')
    if splash is not None and splash >= 6.0 and stun is not None and stun >= 5.0:
        scores[SPG_STUN] += 2
        evidence.append(u'splash_with_stun')
    if alpha is not None and alpha >= 900 and stun is not None and stun >= 5.0:
        scores[SPG_STUN] += 1
        evidence.append(u'alpha_supports_stun')

    # --- Alpha / one-shot artillery ---
    if alpha is not None and alpha >= 1100:
        scores[SPG_ALPHA] += 4
        evidence.append(u'alpha_very_high')
    elif alpha is not None and alpha >= 900:
        scores[SPG_ALPHA] += 3
        evidence.append(u'alpha_high')
    elif alpha is not None and alpha >= 750:
        scores[SPG_ALPHA] += 1
        evidence.append(u'alpha_solid')
    if splash is not None and splash >= 7.0:
        scores[SPG_ALPHA] += 2
        evidence.append(u'splash_large')
    elif splash is not None and splash >= 5.0:
        scores[SPG_ALPHA] += 1
        evidence.append(u'splash_ok')
    if reload is not None and reload >= 40.0 and alpha is not None and alpha >= 850:
        scores[SPG_ALPHA] += 1
        evidence.append(u'slow_reload_alpha_cycle')

    # --- Rapid / accurate fire support ---
    if reload is not None and reload <= 28.0:
        scores[SPG_RAPID] += 3
        evidence.append(u'reload_fast')
    elif reload is not None and reload <= 35.0:
        scores[SPG_RAPID] += 2
        evidence.append(u'reload_good')
    if disp is not None and disp <= 0.50:
        scores[SPG_RAPID] += 3
        evidence.append(u'dispersion_accurate')
    elif disp is not None and disp <= 0.60:
        scores[SPG_RAPID] += 2
        evidence.append(u'dispersion_ok')
    if aim is not None and aim <= 5.0:
        scores[SPG_RAPID] += 2
        evidence.append(u'aim_fast')
    elif aim is not None and aim <= 6.5:
        scores[SPG_RAPID] += 1
        evidence.append(u'aim_ok')
    if alpha is not None and 600 <= alpha <= 950 and scores[SPG_RAPID] >= 2:
        scores[SPG_RAPID] += 1
        evidence.append(u'alpha_support_band')

    # --- Mobile artillery ---
    if speed is not None and speed >= 50:
        scores[SPG_MOBILE] += 3
        evidence.append(u'speed_mobile_arty')
    elif speed is not None and speed >= 40:
        scores[SPG_MOBILE] += 2
        evidence.append(u'speed_ok_arty')
    if sp is not None and sp >= 14.0:
        scores[SPG_MOBILE] += 2
        evidence.append(u'specific_power_mobile')
    elif sp is not None and sp >= 11.0:
        scores[SPG_MOBILE] += 1
        evidence.append(u'specific_power_ok')
    if elev is not None and elev >= 45.0 and speed is not None and speed >= 40:
        scores[SPG_MOBILE] += 1
        evidence.append(u'elevation_flexible')
    if shell and u'he' in shell and scores[SPG_MOBILE] >= 2:
        evidence.append(u'shell_he_noted')

    ranked = sorted(
        ((k, scores[k]) for k in scores),
        key=lambda x: -x[1],
    )
    best_key, best_sc = ranked[0]
    second_sc = ranked[1][1] if len(ranked) > 1 else 0

    if best_sc < 3 or (best_sc < 5 and best_sc - second_sc < 2):
        return {
            u'profile': SPG_UNIVERSAL,
            u'confidence': u'insufficient',
            u'evidence': evidence or [u'insufficient_spg_traits'],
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


def playstyle_for_spg(profile):
    """Two concrete tips per SPG sub-role."""
    tips = {
        SPG_STUN: (
            u'Поддерживайте атаку союзников оглушением и выбирайте группы целей.',
            u'Не тратьте снаряд на одиночную цель, если рядом есть пачка под удар.',
        ),
        SPG_ALPHA: (
            u'Заранее сводитесь по предсказуемым направлениям и ждите выхода цели.',
            u'Один точный выстрел важнее серии поспешных — берегите перезарядку.',
        ),
        SPG_RAPID: (
            u'Чаще меняйте цели и удерживайте постоянное давление по полю боя.',
            u'Не зацикливайтесь на одной клетке — переносите огонь по новым засветам.',
        ),
        SPG_MOBILE: (
            u'После выстрела сразу меняйте позицию — не стойте на Contour.',
            u'Используйте подвижность, чтобы уходить от контрзасвета и ответок.',
        ),
        SPG_CLIP: (
            u'Реализуйте магазин по приоритетной цели, когда она уже подставлена.',
            u'Заранее планируйте отход на полную перезарядку — не стойте пустым.',
        ),
        SPG_UNIVERSAL: (
            u'Держитесь с командой и бейте по подсвеченным приоритетным целям.',
            u'После выстрела оценивайте риск контрзасвета и при необходимости смещайтесь.',
        ),
    }.get(profile)
    if not tips:
        return []
    return list(tips)[:2]


def explain_example_expectation(example_id, result):
    """Debug helper. Returns None if matches; else divergence reason."""
    expect = {
        u'conqueror_gc': (SPG_STUN, SPG_ALPHA),
        u'object_261': (SPG_RAPID,),
        u'batchat_155_58': (SPG_CLIP,),
        u'mobile_spg': (SPG_MOBILE,),
        u'ordinary_spg': (SPG_UNIVERSAL,),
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


def extract_spg_traits_from_descr(descr):
    """Read-only SPG scalars; reuse MT extract for mobility when available."""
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
                from core import td_combat_profile as tcp
                out.update(tcp.extract_combat_traits_from_descr(descr) or {})
            except Exception:
                try:
                    import td_combat_profile as tcp
                    out.update(tcp.extract_combat_traits_from_descr(descr) or {})
                except Exception:
                    pass
    try:
        gun = getattr(descr, 'gun', None)
        if gun is not None:
            pl = getattr(gun, 'pitchLimits', None)
            if pl is None:
                pl = getattr(gun, 'staticPitchLimits', None)
            if pl is not None and hasattr(pl, '__getitem__'):
                try:
                    lo = _deg_from_pitch(pl[0])
                    hi = _deg_from_pitch(pl[1]) if len(pl) > 1 else None
                    if lo is not None:
                        out[u'gun_depression'] = lo if lo < 0 else -abs(lo)
                    if hi is not None:
                        out[u'gun_elevation'] = abs(hi)
                except Exception:
                    pass
            shot = None
            try:
                shots = getattr(gun, 'shots', None)
                if shots:
                    shot = shots[0]
            except Exception:
                shot = None
            if shot is None:
                try:
                    shot = gun.shot[0]
                except Exception:
                    shot = None
            shell = getattr(shot, 'shell', None) if shot is not None else None
            if shell is not None:
                for attr in (
                    u'explosionRadius', u'explosionRadiusMax', u'splashRadius',
                ):
                    v = _f(getattr(shell, attr, None))
                    if v is None:
                        st = getattr(shell, 'type', None)
                        v = _f(getattr(st, attr, None)) if st is not None else None
                    if v is not None and v > 0:
                        out[u'splash_radius'] = v
                        out[u'explosion_radius'] = v
                        break
                for attr in (u'stunDuration', u'stun_duration', u'stunTime'):
                    v = _f(getattr(shell, attr, None))
                    if v is None:
                        st = getattr(shell, 'type', None)
                        v = _f(getattr(st, attr, None)) if st is not None else None
                    if v is not None and v > 0:
                        out[u'stun_duration'] = v
                        break
                # hasStun flag without duration → mark presence only if duration known skip
                has_stun = getattr(shell, 'hasStun', None)
                if has_stun is None:
                    st = getattr(shell, 'type', None)
                    has_stun = getattr(st, 'hasStun', None) if st is not None else None
                if has_stun and out.get(u'stun_duration') is None:
                    # Do not invent duration; only note shell may stun via kind later.
                    out[u'has_stun'] = True
    except Exception:
        pass
    return out
