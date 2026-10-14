# -*- coding: utf-8 -*-
"""
Full equipment what-if matrix (pure + optional client clone).

For each installed slot × compatible standard candidate:
  current / projected / delta on the confirmed param vector.
Statuses: complete | partial | unavailable.
partial/unavailable ⇒ recommendable=False (optimizer must not advise).

Never mutates a live VehicleDescr. No second inventory scan — uses report fields.
UI advice paths stay on advisor_delta; this module is debug/optimizer substrate.
"""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

# Minimum confirmed vector (user 0.2.16).
WHAT_IF_VECTOR = (
    u'reload',
    u'aiming_time',
    u'dispersion',       # accuracy
    u'stabilization',    # movement shot dispersion factor
    u'view_range',
    u'speed_forward',
    u'speed_backward',
    u'engine_power',
    u'hp',
    u'concealment',
    u'traverse',
    u'module_hp',
)

STATUS_COMPLETE = u'complete'
STATUS_PARTIAL = u'partial'
STATUS_UNAVAILABLE = u'unavailable'

# Substantial effects expected per family (for complete/partial).
# Params listed here must be measurable for status=complete.
_FAMILY_EFFECTS = {
    u'rammer': (u'reload',),
    u'aiming_drives': (u'aiming_time',),
    u'improved_aiming': (u'dispersion',),
    u'optics': (u'view_range',),
    u'turbo': (u'speed_forward', u'speed_backward', u'engine_power'),
    u'hardening': (u'hp',),
    # Ventilation ≈ +5% crew → many skills; must account for all readable ones.
    u'ventilation': (
        u'reload', u'aiming_time', u'view_range', u'traverse',
        u'speed_forward', u'dispersion',
    ),
    u'stabilizer': (u'stabilization',),
    u'exhaust': (u'concealment',),
    u'commander_vision': (u'view_range',),
    u'rotation_mechanism': (u'traverse', u'stabilization'),
    u'improved_configuration': (u'module_hp',),
}

# Formula multipliers when clone is unavailable (approx; marks partial unless
# every expected effect for both families has a formula entry).
# Ventilation: ~2.22% crew (1/1.0225≈0.978) on crew-linked params.
_VENT = 0.978
_VENT_UP = 1.0225
_WHAT_IF_FORMULA = {
    u'rammer': ((u'reload', u'mul', 0.90),),
    u'aiming_drives': ((u'aiming_time', u'mul', 0.90),),
    u'improved_aiming': ((u'dispersion', u'mul', 0.95),),
    u'optics': ((u'view_range', u'mul', 1.10),),
    u'turbo': (
        (u'speed_forward', u'mul', 1.04),
        (u'speed_backward', u'mul', 1.04),
        (u'engine_power', u'mul', 1.075),
    ),
    u'hardening': ((u'hp', u'mul', 1.08),),
    u'ventilation': (
        (u'reload', u'mul', _VENT),
        (u'aiming_time', u'mul', _VENT),
        (u'dispersion', u'mul', _VENT),
        (u'view_range', u'mul', _VENT_UP),
        (u'traverse', u'mul', _VENT_UP),
        (u'speed_forward', u'mul', _VENT_UP),
    ),
    u'stabilizer': (),  # needs movement dispersion — formula alone = partial
    u'exhaust': ((u'concealment', u'mul', 1.05),),
    u'commander_vision': ((u'view_range', u'mul', 1.02),),
    u'rotation_mechanism': (),
    u'improved_configuration': (),
}

_LOWER_BETTER = frozenset((
    u'reload', u'aiming_time', u'dispersion', u'stabilization',
))
_HIGHER_BETTER = frozenset((
    u'view_range', u'speed_forward', u'speed_backward', u'engine_power',
    u'hp', u'concealment', u'traverse', u'module_hp',
))

_PARAM_UNIT = {
    u'reload': u'с',
    u'aiming_time': u'с',
    u'dispersion': u'м/100 м',
    u'stabilization': u'',
    u'view_range': u'м',
    u'speed_forward': u'км/ч',
    u'speed_backward': u'км/ч',
    u'engine_power': u'л.с.',
    u'hp': u'ед.',
    u'concealment': u'',
    u'traverse': u'°/с',
    u'module_hp': u'',
}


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


def classify_param_delta(param, current, projected):
    cur = _f(current)
    proj = _f(projected)
    if cur is None or proj is None:
        return None
    delta = proj - cur
    if abs(delta) < 1e-9:
        return None
    if param in _LOWER_BETTER:
        return u'gain' if delta < 0 else u'loss'
    if param in _HIGHER_BETTER:
        return u'gain' if delta > 0 else u'loss'
    return None


def _apply_formula(param, current, category, installing=True):
    cur = _f(current)
    if cur is None:
        return None
    for p, op, val in (_WHAT_IF_FORMULA.get(category) or ()):
        if p != param:
            continue
        if op == u'mul':
            factor = float(val) if installing else (
                1.0 / float(val) if abs(val) > 1e-9 else 1.0
            )
            return cur * factor
        if op == u'add':
            return cur + (float(val) if installing else -float(val))
    return None


def project_swap_vector_formula(current_params, remove_fam, install_fam):
    """
    Full-vector formula projection (gains + losses).
    Returns (current, projected, delta, effects).
    """
    cur = {}
    proj = {}
    delta = {}
    effects = []
    src = dict(current_params or {})
    for key in WHAT_IF_VECTOR:
        base = _f(src.get(key))
        # alias: legacy 'speed' → speed_forward
        if base is None and key == u'speed_forward':
            base = _f(src.get(u'speed'))
        if base is None:
            continue
        mid = base
        if remove_fam and remove_fam != install_fam:
            undone = _apply_formula(key, mid, remove_fam, installing=False)
            if undone is not None:
                mid = undone
        after = mid
        if install_fam:
            applied = _apply_formula(key, mid, install_fam, installing=True)
            if applied is not None:
                after = applied
        cur[key] = base
        proj[key] = after
        d = after - base
        delta[key] = d
        side = classify_param_delta(key, base, after)
        if side is not None:
            effects.append({
                u'param': key,
                u'current_value': base,
                u'projected_value': after,
                u'delta': d,
                u'unit': _PARAM_UNIT.get(key, u''),
                u'side': side,
                u'calculation_source': u'what_if_formula',
                u'confidence': u'approx',
            })
    return cur, proj, delta, effects


def family_expected_effects(family):
    return tuple(_FAMILY_EFFECTS.get(family) or ())


def formula_covers_family(family):
    """True if every expected effect has a non-empty formula rule."""
    rules = _WHAT_IF_FORMULA.get(family)
    if rules is None:
        return False
    covered = set(p for p, _op, _v in rules)
    expected = set(family_expected_effects(family))
    if not expected:
        return len(rules) > 0
    return expected.issubset(covered)


def classify_calculation_status(remove_fam, install_fam, measured_keys,
                                mode=u'formula', clone_ok=False):
    """
    complete — all substantial effects of removed+new accounted for.
    partial — some effects known missing / unreadable.
    unavailable — calculation not proven.
    """
    if mode == u'unavailable' or (mode == u'clone' and not clone_ok):
        return STATUS_UNAVAILABLE
    expected = set()
    for fam in (remove_fam, install_fam):
        if fam:
            expected.update(family_expected_effects(fam))
    if not expected:
        return STATUS_PARTIAL
    measured = set(measured_keys or ())
    if mode == u'formula':
        for fam in (remove_fam, install_fam):
            if not fam:
                continue
            if not formula_covers_family(fam):
                return STATUS_PARTIAL
        # formula path never claims complete for stabilizer/rotation/config
        hard = (u'stabilizer', u'rotation_mechanism', u'improved_configuration')
        if remove_fam in hard or install_fam in hard:
            return STATUS_PARTIAL
        return STATUS_COMPLETE
    # clone: complete only if every expected param was readable on before or after
    missing = expected - measured
    if missing:
        return STATUS_PARTIAL
    return STATUS_COMPLETE


def is_recommendable(calculation_status, veto=None, compatible=True):
    if veto:
        return False
    if compatible is False:
        return False
    return calculation_status == STATUS_COMPLETE


def evaluate_swap_veto(report, remove_fam, install_fam, installed_special=False,
                       candidate_special=False, compatible=True):
    """
    Returns (veto_code_or_None, reason).
    special→ordinary forbidden; rammer on magazine; incompatible.
    """
    if installed_special and not candidate_special:
        return u'special_to_ordinary', u'special_installed_ordinary_forbidden'
    if candidate_special:
        return u'candidate_special', u'ordinary_candidates_only'
    if compatible is False:
        return u'incompatible', u'vehicle_incompatible'
    if install_fam == u'rammer':
        try:
            from core import advisor_actionable as aa
        except Exception:
            try:
                import advisor_actionable as aa
            except Exception:
                aa = None
        if aa is not None:
            try:
                veto, reason, _conflict = aa.rammer_hard_veto(report)
                if veto:
                    return u'rammer_magazine', reason or u'rammer_hard_veto'
            except Exception:
                pass
        # fallback magazine traits on report
        gun = (report or {}).get(u'gun') if isinstance(report, dict) else {}
        gun = gun if isinstance(gun, dict) else {}
        ls = _t(gun.get(u'loading_system')).lower()
        if (
            gun.get(u'is_clip')
            or ls in (u'magazine', u'clip', u'autoreload', u'autoreloader')
            or (_i(gun.get(u'clip_size')) or 0) > 1
        ):
            return u'rammer_magazine', u'magazine_trait'
    return None, None


def read_what_if_params_from_descr(descr):
    """Expanded param vector from VehicleDescr (live or clone). Missing → omit."""
    out = {}
    if descr is None:
        return out
    try:
        gun = getattr(descr, 'gun', None)
        if gun is not None:
            out[u'reload'] = _f(getattr(gun, 'reloadTime', None))
            out[u'aiming_time'] = _f(getattr(gun, 'aimingTime', None))
            disp = _f(getattr(gun, 'shotDispersionRadius', None))
            if disp is not None and abs(disp) < 1.5:
                # radians → m/100m client convention
                disp = disp * 100.0
            out[u'dispersion'] = disp
            try:
                sdf = getattr(gun, 'shotDispersionFactors', None)
                if sdf is not None:
                    tr = _f(getattr(sdf, 'turretRotation', None))
                    if tr is None and hasattr(sdf, '__getitem__'):
                        try:
                            tr = _f(sdf[0])
                        except Exception:
                            tr = None
                    if tr is not None:
                        out[u'stabilization'] = tr
            except Exception:
                pass
            try:
                trs = _f(getattr(gun, 'rotationSpeed', None))
                if trs is not None:
                    out[u'traverse'] = trs
            except Exception:
                pass
    except Exception:
        pass
    try:
        tur = getattr(descr, 'turret', None)
        if tur is not None and out.get(u'traverse') is None:
            out[u'traverse'] = _f(getattr(tur, 'rotationSpeed', None))
    except Exception:
        pass
    try:
        ma = getattr(descr, 'miscAttrs', None)
        if ma is not None:
            vr = _f(getattr(ma, 'circularVisionRadius', None))
            if vr is None and hasattr(ma, 'get'):
                vr = _f(ma.get(u'circularVisionRadius'))
            if vr is not None:
                out[u'view_range'] = vr
            for attr in (
                u'invisibilityBaseAdditive', u'invisibilityAdditiveTerm',
                u'invisibilityMultFactor',
            ):
                cv = _f(getattr(ma, attr, None))
                if cv is None and hasattr(ma, 'get'):
                    cv = _f(ma.get(attr))
                if cv is not None:
                    out[u'concealment'] = cv
                    break
    except Exception:
        pass
    if out.get(u'view_range') is None:
        try:
            out[u'view_range'] = _f(getattr(descr, 'circularVisionRadius', None))
        except Exception:
            pass
    try:
        eng = getattr(descr, 'engine', None)
        if eng is not None:
            out[u'engine_power'] = _f(getattr(eng, 'power', None))
            mh = _f(getattr(eng, 'maxHealth', None) or getattr(eng, 'health', None))
            if mh is not None:
                out[u'module_hp'] = mh
    except Exception:
        pass
    try:
        ch = getattr(descr, 'chassis', None)
        if ch is not None:
            out[u'speed_forward'] = _f(
                getattr(ch, 'maxSpeedForward', None) or getattr(ch, 'maxSpeed', None)
            )
            out[u'speed_backward'] = _f(
                getattr(ch, 'maxSpeedBack', None)
                or getattr(ch, 'maxSpeedBackward', None)
            )
            if out.get(u'stabilization') is None:
                try:
                    sdf = getattr(ch, 'shotDispersionFactors', None)
                    if sdf is not None:
                        mv = _f(getattr(sdf, 'movement', None))
                        if mv is None and hasattr(sdf, '__getitem__'):
                            try:
                                mv = _f(sdf[0])
                            except Exception:
                                mv = None
                        if mv is not None:
                            out[u'stabilization'] = mv
                except Exception:
                    pass
            if out.get(u'traverse') is None:
                out[u'traverse'] = _f(getattr(ch, 'rotationSpeed', None))
            mh = _f(getattr(ch, 'maxHealth', None))
            if mh is not None:
                # prefer chassis module HP as module durability proxy
                out[u'module_hp'] = mh
    except Exception:
        pass
    try:
        out[u'hp'] = _f(getattr(descr, 'maxHealth', None))
    except Exception:
        pass
    return out


def signed_effects_from_vectors(before, after, source=u'client_descriptor_clone'):
    effects = []
    for key in WHAT_IF_VECTOR:
        b = _f((before or {}).get(key))
        a = _f((after or {}).get(key))
        side = classify_param_delta(key, b, a)
        if side is None:
            continue
        effects.append({
            u'param': key,
            u'current_value': b,
            u'projected_value': a,
            u'delta': a - b,
            u'unit': _PARAM_UNIT.get(key, u''),
            u'side': side,
            u'calculation_source': source,
            u'confidence': u'client' if u'clone' in _t(source) else u'approx',
        })
    return effects


def clone_swap_what_if(veh, remove_slot, install_compact_descr):
    """
    Clone via compactDescr; swap only on clone.
    Returns (before, after, reason) — reason 'ok' on success.
    """
    if veh is None:
        return None, None, u'no_vehicle'
    try:
        live = getattr(veh, 'descriptor', None)
        if live is None:
            return None, None, u'no_descriptor'
        cd = live.makeCompactDescr()
        from items.vehicles import VehicleDescr
        clone = VehicleDescr(compactDescr=cd)
        before = read_what_if_params_from_descr(clone)
        if remove_slot is not None:
            try:
                clone.removeOptionalDevice(int(remove_slot), True)
            except Exception as ex:
                return None, None, u'remove_fail:%s' % ex
        if install_compact_descr is not None and remove_slot is not None:
            try:
                clone.installOptionalDevice(install_compact_descr, int(remove_slot), True)
            except Exception as ex:
                return None, None, u'install_fail:%s' % ex
        after = read_what_if_params_from_descr(clone)
        return before, after, u'ok'
    except Exception as ex:
        return None, None, u'clone_fail:%s' % ex


def _compat_row(report, family):
    for row in (report or {}).get(u'compatible_equipment') or []:
        if isinstance(row, dict) and row.get(u'category') == family:
            return row
    return None


def _candidate_ids_for_family(report, family):
    """Reuse compatible_equipment rows — no new inventory scan."""
    row = _compat_row(report, family)
    if not isinstance(row, dict):
        return []
    ids = []
    for key in (u'compatible_ids',):
        raw = row.get(key)
        if isinstance(raw, (list, tuple)):
            for x in raw:
                if x and _t(x) not in ids:
                    ids.append(_t(x))
    sid = row.get(u'selected_id') or row.get(u'equipment_id') or row.get(u'id')
    if sid and _t(sid) not in ids:
        ids.insert(0, _t(sid))
    # also rejected (still enumerate; mark incompatible)
    for x in row.get(u'rejected_ids') or []:
        if x and _t(x) not in ids:
            ids.append(_t(x))
    return ids


def _id_compatible(report, family, eq_id):
    row = _compat_row(report, family)
    if not isinstance(row, dict):
        return True  # unknown → allow compute, status may be partial
    if row.get(u'compatible') is False:
        # family-level false: still check if id is in rejected
        rej = set(_t(x) for x in (row.get(u'rejected_ids') or []))
        if _t(eq_id) in rej or not (row.get(u'compatible_ids') or []):
            return False
    ok_ids = set(_t(x) for x in (row.get(u'compatible_ids') or []))
    if ok_ids:
        return _t(eq_id) in ok_ids
    if row.get(u'compatible') is True:
        return True
    if row.get(u'compatible') is False:
        return False
    return True


def _installed_slots(report):
    out = []
    slots = (report or {}).get(u'equipment_slots') or []
    items = (report or {}).get(u'equipment_items') or []
    by_idx = {}
    for it in items:
        if not isinstance(it, dict):
            continue
        idx = it.get(u'slot_index')
        if idx is None:
            idx = it.get(u'index')
        if idx is not None:
            by_idx[_i(idx)] = it
    for i, s in enumerate(slots):
        if not isinstance(s, dict):
            continue
        idx = s.get(u'slot_index')
        if idx is None:
            idx = s.get(u'index')
        if idx is None:
            idx = i
        idx = _i(idx)
        eid = (
            s.get(u'installed')
            or s.get(u'installed_item_id')
            or s.get(u'installed_id')
            or s.get(u'item_id')
        )
        fam = s.get(u'family') or s.get(u'category')
        special = bool(s.get(u'special'))
        it = by_idx.get(idx) if idx is not None else None
        if it:
            eid = eid or it.get(u'id')
            fam = fam or it.get(u'category') or it.get(u'family')
            if it.get(u'special') is not None:
                special = bool(it.get(u'special'))
        if not eid and not fam:
            continue
        # classify special from id if unmarked
        if not special and eid:
            try:
                from core import equipment as eq
            except Exception:
                try:
                    import equipment as eq
                except Exception:
                    eq = None
            if eq is not None:
                try:
                    special = bool(eq.is_special_equipment_id(eid))
                    if not fam:
                        fam = eq.category_from_internal_id(eid)
                except Exception:
                    pass
        out.append({
            u'slot_index': idx if idx is not None else i,
            u'installed_id': _t(eid) if eid else None,
            u'installed_family': fam,
            u'installed_special': special,
        })
    if out:
        return out
    # fallback: equipment_items only
    for i, it in enumerate(items):
        if not isinstance(it, dict):
            continue
        eid = it.get(u'id')
        fam = it.get(u'category') or it.get(u'family')
        if not eid and not fam:
            continue
        special = bool(it.get(u'special'))
        out.append({
            u'slot_index': _i(it.get(u'slot_index', it.get(u'index', i))),
            u'installed_id': _t(eid) if eid else None,
            u'installed_family': fam,
            u'installed_special': special,
        })
    return out


def _standard_families():
    try:
        from core import equipment as eq
        return tuple(sorted(eq.STANDARD_REC_FAMILIES))
    except Exception:
        try:
            import equipment as eq
            return tuple(sorted(eq.STANDARD_REC_FAMILIES))
        except Exception:
            return (
                u'ventilation', u'rammer', u'stabilizer', u'aiming_drives',
                u'improved_aiming', u'turbo', u'hardening', u'optics',
                u'exhaust', u'commander_vision', u'rotation_mechanism',
                u'improved_configuration',
            )


def _params_from_report(report):
    """Seed formula current vector from effective_params / combat_traits / gun."""
    p = {}
    ep = (report or {}).get(u'effective_params')
    if isinstance(ep, dict):
        p.update(ep)
    if p.get(u'speed_forward') is None and p.get(u'speed') is not None:
        p[u'speed_forward'] = p.get(u'speed')
    gun = (report or {}).get(u'gun')
    if isinstance(gun, dict):
        for src, dst in (
            (u'reload_time', u'reload'),
            (u'aiming_time', u'aiming_time'),
            (u'dispersion', u'dispersion'),
        ):
            if p.get(dst) is None and gun.get(src) is not None:
                p[dst] = gun.get(src)
    traits = (report or {}).get(u'combat_traits')
    if isinstance(traits, dict):
        for src, dst in (
            (u'view_range', u'view_range'),
            (u'speed', u'speed_forward'),
            (u'engine_power', u'engine_power'),
            (u'hp', u'hp'),
            (u'camouflage', u'concealment'),
            (u'camouflage_still', u'concealment'),
        ):
            if p.get(dst) is None and traits.get(src) is not None:
                p[dst] = traits.get(src)
    return p


def build_candidate_result(report, slot, install_fam, candidate_id,
                           current_params=None, before=None, after=None,
                           clone_reason=None, compatible=True,
                           candidate_special=False):
    """One slot×candidate evaluation."""
    remove_fam = slot.get(u'installed_family')
    installed_special = bool(slot.get(u'installed_special'))
    veto, veto_reason = evaluate_swap_veto(
        report, remove_fam, install_fam,
        installed_special=installed_special,
        candidate_special=candidate_special,
        compatible=compatible,
    )
    mode = u'unavailable'
    cur = {}
    proj = {}
    delta = {}
    effects = []
    measured = set()
    clone_ok = False

    if before is not None and after is not None and clone_reason == u'ok':
        mode = u'clone'
        clone_ok = True
        cur = dict(before)
        proj = dict(after)
        for k in WHAT_IF_VECTOR:
            b = _f(before.get(k))
            a = _f(after.get(k))
            if b is not None or a is not None:
                measured.add(k)
            if b is not None and a is not None:
                delta[k] = a - b
        effects = signed_effects_from_vectors(before, after)
    elif veto is None or veto in (u'rammer_magazine', u'incompatible'):
        # Still compute formula for debug when not special veto; unavailable if no params
        seed = current_params if current_params is not None else _params_from_report(report)
        if seed:
            mode = u'formula'
            cur, proj, delta, effects = project_swap_vector_formula(
                seed, remove_fam, install_fam)
            measured = set(cur.keys())
        else:
            mode = u'unavailable'
            clone_reason = clone_reason or u'no_params'
    else:
        mode = u'unavailable'
        clone_reason = veto_reason or veto

    status = classify_calculation_status(
        remove_fam, install_fam, measured, mode=mode, clone_ok=clone_ok,
    )
    if veto:
        # veto always blocks recommendation; keep computed status for debug
        pass
    if mode == u'unavailable' and not effects:
        status = STATUS_UNAVAILABLE

    rec = is_recommendable(status, veto=veto, compatible=compatible)
    return {
        u'candidate_id': candidate_id,
        u'candidate_family': install_fam,
        u'compatible': compatible,
        u'veto': veto,
        u'veto_reason': veto_reason,
        u'calculation_status': status,
        u'calculation_mode': mode,
        u'recommendable': rec,
        u'current': cur,
        u'projected': proj,
        u'delta': delta,
        u'effects': effects,
        u'clone_reason': clone_reason,
    }


def build_equipment_what_if(report, clone_swap_fn=None, resolve_compact_descr=None,
                            candidate_ids_by_family=None):
    """
    Build debug model equipment_what_if.

    clone_swap_fn(slot_index, install_cd) -> (before, after, reason) optional.
    resolve_compact_descr(eq_id) -> compactDescr optional (client).
    candidate_ids_by_family: optional dict family -> [ids]; else from report.
    """
    report = report if isinstance(report, dict) else {}
    slots = _installed_slots(report)
    seed = _params_from_report(report)
    families = _standard_families()
    slot_rows = []
    totals = {
        u'pairs': 0,
        u'complete': 0,
        u'partial': 0,
        u'unavailable': 0,
        u'recommendable': 0,
        u'vetoed': 0,
    }

    for slot in slots:
        remove_fam = slot.get(u'installed_family')
        candidates_out = []
        for fam in families:
            if fam == remove_fam and not slot.get(u'installed_special'):
                # same family retier still useful — keep
                pass
            ids = None
            if isinstance(candidate_ids_by_family, dict):
                ids = candidate_ids_by_family.get(fam)
            if not ids:
                ids = _candidate_ids_for_family(report, fam)
            if not ids:
                # placeholder id for pure formula tests
                ids = [u'%s_standard' % fam]
            for cid in ids:
                try:
                    from core import equipment as eq
                except Exception:
                    try:
                        import equipment as eq
                    except Exception:
                        eq = None
                cand_special = False
                if eq is not None:
                    try:
                        cand_special = bool(eq.is_special_equipment_id(cid))
                    except Exception:
                        cand_special = False
                compatible = _id_compatible(report, fam, cid)
                before = after = None
                clone_reason = None
                if clone_swap_fn is not None and resolve_compact_descr is not None:
                    cd = None
                    try:
                        cd = resolve_compact_descr(cid)
                    except Exception as ex:
                        clone_reason = u'resolve_fail:%s' % ex
                    if cd is not None and slot.get(u'slot_index') is not None:
                        try:
                            before, after, clone_reason = clone_swap_fn(
                                slot.get(u'slot_index'), cd)
                        except Exception as ex:
                            before = after = None
                            clone_reason = u'clone_fn_fail:%s' % ex
                result = build_candidate_result(
                    report, slot, fam, cid,
                    current_params=seed,
                    before=before, after=after,
                    clone_reason=clone_reason,
                    compatible=compatible,
                    candidate_special=cand_special,
                )
                candidates_out.append(result)
                totals[u'pairs'] += 1
                st = result.get(u'calculation_status')
                if st in totals:
                    totals[st] += 1
                if result.get(u'recommendable'):
                    totals[u'recommendable'] += 1
                if result.get(u'veto'):
                    totals[u'vetoed'] += 1
        slot_rows.append({
            u'slot_index': slot.get(u'slot_index'),
            u'installed_id': slot.get(u'installed_id'),
            u'installed_family': remove_fam,
            u'installed_special': slot.get(u'installed_special'),
            u'candidates': candidates_out,
        })

    return {
        u'version': u'0.2.16',
        u'vector': list(WHAT_IF_VECTOR),
        u'slots': slot_rows,
        u'totals': totals,
        u'status': u'ok' if slot_rows else u'empty',
    }


def optimizer_may_recommend(candidate_row):
    """Hard gate for future optimizer — only complete + no veto."""
    if not isinstance(candidate_row, dict):
        return False
    return bool(candidate_row.get(u'recommendable'))
