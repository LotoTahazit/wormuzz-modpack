# -*- coding: utf-8 -*-
"""
TD combat sub-role classifier (pure).

Deterministic from vehicle scalars — not player stats, not tank name lists.
Missing fields stay unknown; never invent values.
"""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

PROFILE_SNIPER = u'sniper_td'
PROFILE_AMBUSH = u'ambush_td'
PROFILE_ASSAULT = u'assault_td'
PROFILE_MOBILE = u'mobile_fire'
PROFILE_CLIP = u'td_clip_support'
PROFILE_UNIVERSAL = u'td_universal'

_ALL = (
    PROFILE_SNIPER, PROFILE_AMBUSH, PROFILE_ASSAULT,
    PROFILE_MOBILE, PROFILE_CLIP, PROFILE_UNIVERSAL,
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


def _armor_front_mm(traits):
    if not isinstance(traits, dict):
        return None
    for k in (u'armor_front', u'armor_front_mm', u'hull_armor_front'):
        v = _f(traits.get(k))
        if v is not None and v > 0:
            return v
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


def collect_td_context(report=None, traits=None, gun=None, level=None):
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
        u'hp': _f(traits.get(u'hp') or report.get(u'max_health') or report.get(u'hp')),
        u'speed': _f(traits.get(u'speed') or report.get(u'max_speed')),
        u'armor_front': _armor_front_mm(traits),
        u'has_turret': _bool_trait(traits.get(u'has_turret')),
        u'camouflage': _f(
            traits.get(u'camouflage') or traits.get(u'invisibility')
            or traits.get(u'camo') or traits.get(u'invisibility_still')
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
        u'hp', u'speed', u'armor_front', u'has_turret', u'camouflage',
        u'siege_mode', u'engine_power', u'specific_power', u'avg_damage',
        u'piercing', u'dispersion', u'aiming_time', u'reload', u'level',
    )
    unk = []
    for k in keys:
        if ctx.get(k) is None:
            unk.append(k)
    ctx[u'unknown_fields'] = unk
    return ctx


def classify_td_combat_profile(report=None, traits=None, gun=None,
                               equipment_cats=None, level=None):
    """
    Returns dict:
      profile, confidence, evidence, scores, unknown_fields

    Profiles: sniper_td | ambush_td | assault_td | mobile_fire |
              td_clip_support | td_universal
    Universal only when evidence is insufficient.
    equipment_cats kept for API compat; not used for classification.
    """
    ctx = _mark_unknown(collect_td_context(report, traits, gun, level))
    evidence = []
    scores = {
        PROFILE_SNIPER: 0,
        PROFILE_AMBUSH: 0,
        PROFILE_ASSAULT: 0,
        PROFILE_MOBILE: 0,
        PROFILE_CLIP: 0,
    }

    if ctx[u'clip']:
        scores[PROFILE_CLIP] += 5
        evidence.append(u'loading_magazine')

    armor = ctx[u'armor_front']
    hp, lvl = ctx[u'hp'], ctx[u'level']
    hpl = (hp / float(lvl)) if (hp is not None and lvl) else None
    speed = ctx[u'speed']
    has_turret = ctx[u'has_turret']
    camo = ctx[u'camouflage']
    siege = ctx[u'siege_mode']
    alpha = ctx[u'avg_damage']
    pierce = ctx[u'piercing']
    disp = ctx[u'dispersion']
    aim = ctx[u'aiming_time']
    reload = ctx[u'reload']
    sp = ctx[u'specific_power']

    # --- Assault: armor + poor long-range gun ---
    if armor is not None and armor >= 200:
        scores[PROFILE_ASSAULT] += 3
        evidence.append(u'armor_heavy')
    elif armor is not None and armor >= 160:
        scores[PROFILE_ASSAULT] += 2
        evidence.append(u'armor_thick')
    elif armor is not None and armor >= 130:
        scores[PROFILE_ASSAULT] += 1
        evidence.append(u'armor_solid')
    if hpl is not None and hpl >= 215:
        scores[PROFILE_ASSAULT] += 2
        evidence.append(u'hp_high_for_tier')
    elif hpl is not None and hpl >= 195:
        scores[PROFILE_ASSAULT] += 1
        evidence.append(u'hp_sturdy_for_tier')
    if speed is not None and speed <= 28:
        scores[PROFILE_ASSAULT] += 2
        evidence.append(u'speed_superheavy')
    elif speed is not None and speed <= 38:
        scores[PROFILE_ASSAULT] += 1
        evidence.append(u'speed_slow')
    if has_turret is False and armor is not None and armor >= 150:
        scores[PROFILE_ASSAULT] += 1
        evidence.append(u'casemate_armored')
    if disp is not None and disp >= 0.42:
        scores[PROFILE_ASSAULT] += 2
        evidence.append(u'dispersion_poor_close_prefer')
    if aim is not None and aim >= 2.8:
        scores[PROFILE_ASSAULT] += 1
        evidence.append(u'slow_aim_close_prefer')

    # --- Sniper: glass + accurate gun (not TD-class alone) ---
    glass_base = armor is not None and armor <= 80
    if armor is not None and armor <= 50:
        scores[PROFILE_SNIPER] += 2
        evidence.append(u'armor_paper')
    elif armor is not None and armor <= 80:
        scores[PROFILE_SNIPER] += 1
        evidence.append(u'armor_thin')
    if hpl is not None and hpl <= 155:
        scores[PROFILE_SNIPER] += 1
        evidence.append(u'hp_low_for_tier')
    # Accuracy only counts toward sniper with glass/camo/siege foundation.
    sniper_foundation = (
        glass_base
        or siege is True
        or (camo is not None and camo >= 0.25)
    )
    if sniper_foundation:
        if disp is not None and disp <= 0.34:
            scores[PROFILE_SNIPER] += 3
            evidence.append(u'dispersion_sniper')
        elif disp is not None and disp <= 0.38:
            scores[PROFILE_SNIPER] += 2
            evidence.append(u'dispersion_accurate')
        if aim is not None and aim <= 2.1:
            scores[PROFILE_SNIPER] += 2
            evidence.append(u'aim_fast_sniper')
        elif aim is not None and aim <= 2.4:
            scores[PROFILE_SNIPER] += 1
            evidence.append(u'aim_good')
        if pierce is not None and pierce >= 260 and disp is not None and disp <= 0.38:
            scores[PROFILE_SNIPER] += 1
            evidence.append(u'piercing_accurate_sniper')
        if alpha is not None and alpha >= 480 and armor is not None and armor <= 80:
            scores[PROFILE_SNIPER] += 1
            evidence.append(u'high_alpha_on_paper')
        if reload is not None and reload >= 12.0 and scores[PROFILE_SNIPER] >= 2:
            scores[PROFILE_SNIPER] += 1
            evidence.append(u'slow_reload_peek')

    # --- Ambush: camo / siege / stationary glass ---
    if armor is not None and armor <= 80:
        scores[PROFILE_AMBUSH] += 1
        evidence.append(u'armor_fragile_ambush')
    if camo is not None and camo >= 0.35:
        scores[PROFILE_AMBUSH] += 3
        evidence.append(u'camouflage_high')
    elif camo is not None and camo >= 0.25:
        scores[PROFILE_AMBUSH] += 2
        evidence.append(u'camouflage_good')
    if siege is True:
        scores[PROFILE_AMBUSH] += 3
        evidence.append(u'siege_mode')
        scores[PROFILE_SNIPER] += 1
        evidence.append(u'siege_supports_sniper')
    if speed is not None and speed <= 40 and armor is not None and armor <= 80:
        scores[PROFILE_AMBUSH] += 1
        evidence.append(u'speed_camp_band')
    if has_turret is False and armor is not None and armor <= 100:
        scores[PROFILE_AMBUSH] += 1
        evidence.append(u'casemate_glass_ambush')
    if disp is not None and disp <= 0.38 and scores[PROFILE_AMBUSH] >= 2:
        scores[PROFILE_AMBUSH] += 1
        evidence.append(u'accurate_ambush_gun')

    # --- Mobile fire support: turret + speed (not paper-glass chassis) ---
    if has_turret is True:
        scores[PROFILE_MOBILE] += 2
        evidence.append(u'has_turret')
    if speed is not None and speed >= 55:
        scores[PROFILE_MOBILE] += 3
        evidence.append(u'speed_very_mobile')
    elif speed is not None and speed >= 48:
        scores[PROFILE_MOBILE] += 2
        evidence.append(u'speed_mobile')
    if sp is not None and sp >= 16.0 and speed is not None and speed >= 48:
        scores[PROFILE_MOBILE] += 1
        evidence.append(u'specific_power_mobile')
    if armor is not None and 60 < armor < 160 and has_turret is True:
        scores[PROFILE_MOBILE] += 1
        evidence.append(u'armor_support_band')
    # Paper TD uses speed to relocate for sniping — not mobile-support role.
    if armor is not None and armor <= 50 and scores[PROFILE_MOBILE] > 0:
        scores[PROFILE_MOBILE] = max(0, scores[PROFILE_MOBILE] - 4)
        evidence.append(u'mobile_downweight_glass')
        scores[PROFILE_SNIPER] += 2
        evidence.append(u'glass_prefers_sniper')

    # Magazine always wins if clip.
    if ctx[u'clip'] and scores[PROFILE_CLIP] >= 5:
        return {
            u'profile': PROFILE_CLIP,
            u'confidence': u'confirmed',
            u'evidence': evidence,
            u'scores': scores,
            u'unknown_fields': ctx[u'unknown_fields'],
        }

    ranked = sorted(
        ((k, scores[k]) for k in scores if k != PROFILE_UNIVERSAL),
        key=lambda x: -x[1],
    )
    best_key, best_sc = ranked[0]
    second_sc = ranked[1][1] if len(ranked) > 1 else 0

    if best_sc < 3 or (best_sc < 5 and best_sc - second_sc < 2):
        return {
            u'profile': PROFILE_UNIVERSAL,
            u'confidence': u'insufficient',
            u'evidence': evidence or [u'insufficient_td_traits'],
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


def playstyle_for_td(profile):
    """Two concrete tips per TD sub-role."""
    tips = {
        PROFILE_SNIPER: (
            u'Занимайте позицию с прострелом и путём отхода.',
            u'Стреляйте после полного сведения; не лезьте в ближний размен.',
        ),
        PROFILE_AMBUSH: (
            u'Занимайте куст или складку с хорошей незаметностью и не двигайтесь без нужды.',
            u'После выстрела смените позицию или ждите, пока снова скроетесь.',
        ),
        PROFILE_ASSAULT: (
            u'Используйте броню на ближней дистанции и продавливайте с союзниками.',
            u'Не стойте в дальней перестрелке — ваше орудие сильнее в клинче.',
        ),
        PROFILE_MOBILE: (
            u'Работайте мобильной огневой поддержкой: смена фланга и удар по подставленным.',
            u'Не вставайте в статичный куст как классическая ПТ — используйте башню и скорость.',
        ),
        PROFILE_CLIP: (
            u'Разряжайте магазин по изолированной цели, когда есть путь отхода.',
            u'На полной перезарядке не разменивайтесь — сразу меняйте позицию.',
        ),
        PROFILE_UNIVERSAL: (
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
        u'strv_s1': (PROFILE_SNIPER, PROFILE_AMBUSH),
        u'xm57': (PROFILE_ASSAULT, PROFILE_UNIVERSAL, PROFILE_MOBILE),
        u'armored_poor_acc': (PROFILE_ASSAULT,),
        u'fast_turret_td': (PROFILE_MOBILE,),
        u'td_magazine': (PROFILE_CLIP,),
    }.get(_t(example_id).lower())
    if expect is None:
        return u'unknown_example'
    got = (result or {}).get(u'profile')
    if got in expect:
        return None
    scores = (result or {}).get(u'scores') or {}
    unk = (result or {}).get(u'unknown_fields') or []
    return (
        u'divergence example=%s expected_one_of=%s got=%s scores=%s unknown=%s evidence=%s' % (
            example_id, expect, got, scores, unk, (result or {}).get(u'evidence'),
        )
    )


def extract_combat_traits_from_descr(descr):
    """
    Read-only scalars from VehicleDescriptor / typeDescriptor.
    Safe outside client tests when descr is a plain stub.
    """
    out = {}
    if descr is None:
        return out
    try:
        hp = getattr(descr, 'maxHealth', None)
        if hp is None:
            t = getattr(descr, 'type', None)
            hp = getattr(t, 'maxHealth', None) if t is not None else None
        hp = _f(hp)
        if hp is not None:
            out[u'hp'] = hp
    except Exception:
        pass
    try:
        hull = getattr(descr, 'hull', None)
        pa = getattr(hull, 'primaryArmor', None) if hull is not None else None
        if pa is None and hull is not None:
            pa = getattr(hull, 'armor', None)
        if pa is not None:
            try:
                front = pa[0] if hasattr(pa, '__getitem__') else pa
                front = _f(front)
                if front is not None and front > 0:
                    out[u'armor_front'] = front
            except Exception:
                pass
    except Exception:
        pass
    try:
        turret = getattr(descr, 'turret', None)
        out[u'has_turret'] = turret is not None
    except Exception:
        pass
    try:
        ch = getattr(descr, 'chassis', None)
        if ch is not None:
            spd = getattr(ch, 'maxSpeedForward', None)
            if spd is None:
                spd = getattr(ch, 'maxSpeed', None)
            spd = _f(spd)
            if spd is not None:
                out[u'speed'] = spd
    except Exception:
        pass
    try:
        t = getattr(descr, 'type', None)
        tags = getattr(t, 'tags', None) if t is not None else None
        if tags is not None:
            try:
                tagset = set(_t(x) for x in tags)
            except Exception:
                tagset = set()
            if u'siegeMode' in tagset or u'siege_mode' in tagset:
                out[u'siege_mode'] = True
            elif u'siegeMode' in _t(tags):
                out[u'siege_mode'] = True
        inv = getattr(t, 'invisibility', None) if t is not None else None
        if inv is not None:
            still = None
            if hasattr(inv, '__getitem__'):
                try:
                    still = _f(inv[0])
                except Exception:
                    still = None
            if still is None:
                still = _f(getattr(inv, 'camouflageBonus', None))
            if still is None:
                still = _f(getattr(inv, 'still', None))
            if still is not None:
                out[u'camouflage'] = still
                out[u'invisibility_still'] = still
    except Exception:
        pass
    try:
        if out.get(u'siege_mode') is None:
            for obj in (descr, getattr(descr, 'type', None), getattr(descr, 'chassis', None)):
                if obj is None:
                    continue
                for attr in (u'hasSiegeMode', u'siegeMode', u'isSiegeVehicle'):
                    v = getattr(obj, attr, None)
                    b = _bool_trait(v)
                    if b is True:
                        out[u'siege_mode'] = True
                        break
                if out.get(u'siege_mode'):
                    break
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
            tons = mass / 1000.0 if mass > 200 else mass
            if tons > 0:
                out[u'specific_power'] = out[u'engine_power'] / tons
                out[u'mass_t'] = tons
    except Exception:
        pass
    return out
