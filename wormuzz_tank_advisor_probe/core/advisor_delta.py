# -*- coding: utf-8 -*-
"""MVP 0.2.1 — numeric equipment delta helpers (pure + optional client clone).

Never mutates a live vehicle descriptor. Client what-if uses VehicleDescr(compactDescr=…).
"""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

# Transparent category formulas when client clone is unavailable.
# Values are approximate stock WG multipliers for *standard* modules.
_FORMULA = {
    # param: (op, factor_or_add)  op=mul|add
    u'rammer': ((u'reload', u'mul', 0.90), (u'dpm', u'mul', 1.111)),
    u'aiming_drives': ((u'aiming_time', u'mul', 0.90),),
    u'improved_aiming': ((u'dispersion', u'mul', 0.95),),
    u'optics': ((u'view_range', u'mul', 1.10),),
    u'turbo': ((u'speed', u'mul', 1.04), (u'engine_power', u'mul', 1.075)),
    u'hardening': ((u'hp', u'mul', 1.08),),
    u'ventilation': ((u'reload', u'mul', 0.978), (u'aiming_time', u'mul', 0.978)),
    u'stabilizer': (),  # movement dispersion — no safe stationary delta
    u'exhaust': ((u'concealment', u'mul', 1.05),),
    u'commander_vision': ((u'view_range', u'mul', 1.02),),
    u'rotation_mechanism': (),
    u'improved_configuration': (),
}

_PARAM_UNIT = {
    u'reload': u'с',
    u'aiming_time': u'с',
    u'dispersion': u'м/100 м',
    u'view_range': u'м',
    u'speed': u'км/ч',
    u'engine_power': u'л.с.',
    u'hp': u'ед.',
    u'dpm': u'',
    u'concealment': u'',
}

_PARAM_RU = {
    u'reload': u'Перезарядка',
    u'aiming_time': u'Сведение',
    u'dispersion': u'Точность',
    u'view_range': u'Обзор',
    u'speed': u'Максимальная скорость',
    u'engine_power': u'Мощность двигателя',
    u'hp': u'Прочность',
    u'dpm': u'Средний урон в минуту',
    u'concealment': u'Незаметность',
}


def _as_text(v):
    if v is None:
        return u''
    try:
        if isinstance(v, unicode):
            return v
        return unicode(v)
    except Exception:
        return u'%s' % v


def _f(v):
    try:
        if v is None or isinstance(v, bool):
            return None
        return float(v)
    except Exception:
        return None


def format_ru_number(value, digits=2):
    v = _f(value)
    if v is None:
        return u'?'
    if abs(v - round(v)) < 1e-9 and abs(v) >= 10:
        return u'%s' % int(round(v))
    fmt = u'%%.%df' % digits
    s = fmt % v
    if u'.' in s:
        s = s.rstrip(u'0').rstrip(u'.')
    return s.replace(u'.', u',')


def format_delta_line(param, current, projected, approx=False, unit=None):
    cur = _f(current)
    proj = _f(projected)
    if cur is None or proj is None:
        return None
    delta = proj - cur
    if abs(delta) < 1e-9:
        return None
    # lower-is-better params
    better_if_lower = param in (u'reload', u'aiming_time', u'dispersion')
    if better_if_lower and delta > 0:
        return None  # not an improvement
    if (not better_if_lower) and delta < 0:
        return None
    u = unit if unit is not None else _PARAM_UNIT.get(param, u'')
    label = _PARAM_RU.get(param, param)
    dig = 3 if param in (u'dispersion',) else 2
    if param in (u'aiming_time', u'reload'):
        dig = 2
    if param in (u'view_range', u'hp', u'speed', u'dpm', u'engine_power'):
        dig = 0 if abs(delta) >= 1 else 1
    cur_s = format_ru_number(cur, dig)
    proj_s = format_ru_number(proj, dig)
    d_abs = abs(delta)
    d_s = format_ru_number(d_abs, dig)
    pct = None
    if abs(cur) > 1e-9:
        pct = abs(delta / cur) * 100.0
    unit_part = (u' %s' % u) if u else u''
    approx_s = u'≈' if approx else u''
    # Concrete gain-first wording (seconds/meters), then absolute values.
    if better_if_lower:
        verb = {
            u'reload': u'быстрее на',
            u'aiming_time': u'быстрее на',
            u'dispersion': u'точнее на',
        }.get(param, u'лучше на')
        line = u'%s %s %s%s%s: %s → %s%s' % (
            label, verb, approx_s, d_s, unit_part, cur_s, proj_s, unit_part)
    else:
        line = u'%s больше на %s%s%s: %s → %s%s' % (
            label, approx_s, d_s, unit_part, cur_s, proj_s, unit_part)
    if pct is not None and pct >= 0.5:
        line += u' (%s%%)' % format_ru_number(pct, 1)
    return line + u'.'


def apply_category_formula(param, current, category, installing=True):
    """Apply known mul/add for category. Returns (projected, approx, source)."""
    cur = _f(current)
    if cur is None:
        return None, True, u'no_current'
    rules = _FORMULA.get(category) or ()
    for p, op, val in rules:
        if p != param:
            continue
        if op == u'mul':
            factor = float(val) if installing else (1.0 / float(val) if abs(val) > 1e-9 else 1.0)
            return cur * factor, True, u'formula_mul_%s' % category
        if op == u'add':
            add = float(val) if installing else -float(val)
            return cur + add, True, u'formula_add_%s' % category
    return None, True, u'no_formula'


def project_swap_formula(current_params, remove_cat, install_cat):
    """Gain-only effects (backward compatible)."""
    signed = project_swap_signed(current_params, remove_cat, install_cat)
    out = []
    for eff in signed:
        if eff.get(u'side') != u'gain':
            continue
        out.append({
            u'param': eff.get(u'param'),
            u'current_value': eff.get(u'current_value'),
            u'projected_value': eff.get(u'projected_value'),
            u'delta': abs(eff.get(u'delta') or 0) if eff.get(u'param') in (
                u'reload', u'aiming_time', u'dispersion') else eff.get(u'delta'),
            u'unit': eff.get(u'unit'),
            u'calculation_source': eff.get(u'calculation_source'),
            u'confidence': u'approx',
            u'rounding': u'approx',
            u'applied_modifiers': [remove_cat, install_cat],
        })
        # keep signed delta for lower-is-better as negative in original API
        if eff.get(u'param') in (u'reload', u'aiming_time', u'dispersion'):
            out[-1][u'delta'] = eff.get(u'delta')
    return out[:2]


def project_swap_signed(current_params, remove_cat, install_cat):
    """
    All param deltas for a swap (gains and losses).
    Returns [{param, current_value, projected_value, delta, unit, side}].
    side = u'gain' | u'loss'
    """
    out = []
    if not install_cat:
        return out
    for key in (u'reload', u'aiming_time', u'dispersion', u'view_range', u'hp', u'speed', u'dpm'):
        base = _f((current_params or {}).get(key))
        if base is None:
            continue
        mid = base
        if remove_cat and remove_cat != install_cat:
            mid2, _, _ = apply_category_formula(key, mid, remove_cat, installing=False)
            if mid2 is not None:
                mid = mid2
        proj, approx, src = apply_category_formula(key, mid, install_cat, installing=True)
        if proj is None:
            # install doesn't touch this param — keep post-remove value
            if abs(mid - base) < 1e-9:
                continue
            proj, approx, src = mid, True, u'remove_only_%s' % (remove_cat or u'')
        delta = proj - base
        if abs(delta) < 1e-9:
            continue
        better_if_lower = key in (u'reload', u'aiming_time', u'dispersion')
        is_gain = (delta < 0) if better_if_lower else (delta > 0)
        out.append({
            u'param': key,
            u'current_value': base,
            u'projected_value': proj,
            u'delta': delta,
            u'unit': _PARAM_UNIT.get(key, u''),
            u'side': u'gain' if is_gain else u'loss',
            u'calculation_source': src,
            u'confidence': u'approx',
            u'approx': approx,
        })
    return out


def format_signed_delta_bullet(eff):
    """«+ перезарядка 8,7 → 8,4 с» / «− обзор 430 → 405 м»."""
    if not isinstance(eff, dict):
        return None
    param = eff.get(u'param')
    cur = _f(eff.get(u'current_value'))
    proj = _f(eff.get(u'projected_value'))
    if cur is None or proj is None:
        return None
    label = _PARAM_RU.get(param, param).lower()
    u = eff.get(u'unit')
    if u is None:
        u = _PARAM_UNIT.get(param, u'')
    dig = 2 if param in (u'reload', u'aiming_time', u'dispersion') else 0
    if param == u'dispersion':
        dig = 3
    cur_s = format_ru_number(cur, dig)
    proj_s = format_ru_number(proj, dig)
    unit_part = (u' %s' % u) if u else u''
    mark = u'+' if eff.get(u'side') == u'gain' else u'−'
    return u'%s %s %s → %s%s' % (mark, label, cur_s, proj_s, unit_part)




def read_effective_params_from_descr(descr):
    """Read gun/mobility params from a VehicleDescriptor (live or clone)."""
    out = {}
    if descr is None:
        return out
    try:
        gun = getattr(descr, 'gun', None)
        if gun is not None:
            out[u'reload'] = _f(getattr(gun, 'reloadTime', None))
            out[u'aiming_time'] = _f(getattr(gun, 'aimingTime', None))
            out[u'dispersion'] = _f(getattr(gun, 'shotDispersionRadius', None))
            try:
                dmg = None
                shots = getattr(gun, 'shots', None)
                if shots:
                    dmg = _f(getattr(shots[0], 'damage', [None])[0] if hasattr(getattr(shots[0], 'damage', None), '__getitem__') else getattr(shots[0], 'damage', None))
                if dmg and out.get(u'reload'):
                    out[u'dpm'] = dmg * 60.0 / out[u'reload']
            except Exception:
                pass
    except Exception:
        pass
    try:
        out[u'view_range'] = _f(getattr(getattr(descr, 'miscAttrs', None), 'invisibility', None))
    except Exception:
        pass
    try:
        # circularVisionRadius often on miscAttrs / optics
        ma = getattr(descr, 'miscAttrs', None)
        if ma is not None:
            vr = _f(getattr(ma, 'circularVisionRadius', None))
            if vr is None:
                vr = _f(ma.get(u'circularVisionRadius') if hasattr(ma, 'get') else None)
            if vr is not None:
                out[u'view_range'] = vr
        if out.get(u'view_range') is None:
            out[u'view_range'] = _f(getattr(descr, 'circularVisionRadius', None))
    except Exception:
        pass
    try:
        eng = getattr(descr, 'engine', None)
        if eng is not None:
            out[u'engine_power'] = _f(getattr(eng, 'power', None))
    except Exception:
        pass
    try:
        ch = getattr(descr, 'chassis', None)
        if ch is not None:
            out[u'speed'] = _f(getattr(ch, 'maxSpeedForward', None) or getattr(ch, 'maxSpeed', None))
    except Exception:
        pass
    try:
        out[u'hp'] = _f(getattr(descr, 'maxHealth', None))
    except Exception:
        pass
    return out


def project_swap_on_clone(veh, remove_slot, install_compact_descr):
    """
    Clone live descriptor via compactDescr, apply swap on clone only.
    Returns (effects_list, debug_meta) or (None, reason).
    """
    if veh is None:
        return None, u'no_vehicle'
    try:
        live = getattr(veh, 'descriptor', None)
        if live is None:
            return None, u'no_descriptor'
        cd = live.makeCompactDescr()
        from items.vehicles import VehicleDescr
        clone = VehicleDescr(compactDescr=cd)
        before = read_effective_params_from_descr(clone)
        if remove_slot is not None:
            try:
                clone.removeOptionalDevice(int(remove_slot), True)
            except Exception as ex:
                return None, u'remove_fail:%s' % ex
        if install_compact_descr is not None and remove_slot is not None:
            try:
                clone.installOptionalDevice(install_compact_descr, int(remove_slot), True)
            except Exception as ex:
                return None, u'install_fail:%s' % ex
        after = read_effective_params_from_descr(clone)
        effects = []
        for key in (u'reload', u'aiming_time', u'dispersion', u'view_range', u'hp', u'speed', u'dpm', u'engine_power'):
            b = _f(before.get(key))
            a = _f(after.get(key))
            if b is None or a is None:
                continue
            delta = a - b
            if abs(delta) < 1e-9:
                continue
            better_if_lower = key in (u'reload', u'aiming_time', u'dispersion')
            if better_if_lower and delta >= 0:
                continue
            if (not better_if_lower) and delta <= 0:
                continue
            effects.append({
                u'param': key,
                u'current_value': b,
                u'projected_value': a,
                u'delta': delta,
                u'unit': _PARAM_UNIT.get(key, u''),
                u'calculation_source': u'client_descriptor_clone',
                u'confidence': u'client',
                u'rounding': u'client',
                u'applied_modifiers': [u'slot_%s' % remove_slot],
            })
        return effects[:2], u'ok'
    except Exception as ex:
        return None, u'clone_fail:%s' % ex
