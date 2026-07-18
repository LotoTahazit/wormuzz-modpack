# -*- coding: utf-8 -*-
"""Stage 0D / 0D.1 — parameter sources, slots, compatibility selection (pure)."""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

PARAM_GUN_STATUS_CONFIGURATION = u'configuration_value'
PARAM_GUN_EVIDENCE = (
    u'veh.descriptor.gun fitted module; raw fields are base XML; '
    u'effective via items.utils.getReloadTime/getGunAimingTime; '
    u'dispersion via gui.shared.items_parameters.functions.getClientShotDispersion (WG 2.3.1)'
)

# WG 2.3.1: getClientShotDispersion moved from items.utils → gui.shared.items_parameters.functions.
# Returns tuple of radians; hangar UI: round(angle * 100, 4) → m/100m (VehicleParams.__shotDispersionAngle).
DISPERSION_EFFECTIVE_FORMULA = u'functions.getClientShotDispersion_standard_x100'
DISPERSION_API_MODULE = u'gui.shared.items_parameters.functions'
DISPERSION_API_NAME = u'getClientShotDispersion'

# Name-only inventory targets (no method calls).
DISPERSION_API_INVENTORY_NAMES = (
    u'items.utils.getClientShotDispersion',
    u'gui.shared.items_parameters.functions.getClientShotDispersion',
    u'items.utils.getReloadTime',
    u'items.utils.getGunAimingTime',
    u'gui.shared.items_parameters.functions.getVehicleFactors',
)

CANDIDATE_CATEGORIES = (
    u'ventilation',
    u'rammer',
    u'stabilizer',
    u'aiming_drives',
    u'improved_aiming',
    u'turbo',
    u'hardening',
    u'optics',
    u'exhaust',
    u'commander_vision',
    u'rotation_mechanism',
    u'improved_configuration',
)

# Standard families only (not advice). hardening = extraHealthReserve* (runtime 0D).
CANDIDATE_ID_STEMS = {
    u'ventilation': (u'improvedVentilation',),
    u'rammer': (u'tankRammer',),
    u'stabilizer': (u'aimingStabilizer',),
    u'aiming_drives': (u'enhancedAimDrives',),
    u'improved_aiming': (u'improvedSights',),
    u'turbo': (u'turbocharger',),
    u'hardening': (u'extraHealthReserve',),
    u'optics': (u'coatedOptics',),
    u'exhaust': (u'additionalInvisibilityDevice',),
    u'commander_vision': (u'commandersView',),
    u'rotation_mechanism': (u'improvedRotationMechanism',),
    u'improved_configuration': (u'improvedConfiguration',),
}

_SPECIAL_ID_MARKERS = (
    u'delux', u'deluxe', u'trophy', u'bounty', u'bond',
    u'modernized', u'experimental', u'battlebooster', u'directive',
)

_BONUS_MAP = {
    u'firepower': u'firepower',
    u'mobility': u'mobility',
    u'survivability': u'survivability',
    u'scouting': u'scouting',
    u'stealth': u'scouting',
    u'scout': u'scouting',
}


def _as_text(v):
    if v is None:
        return u''
    try:
        if isinstance(v, unicode):
            return v
        return unicode(v)
    except Exception:
        try:
            return unicode(str(v))
        except Exception:
            return u''


def is_special_equipment_id(eq_id):
    """Filter trophy/bond/deluxe/experimental by internal id markers."""
    key = _as_text(eq_id).lower().replace(u'_', u'').replace(u'-', u'')
    if not key:
        return False
    for m in _SPECIAL_ID_MARKERS:
        if m in key:
            return True
    return False


def is_standard_family_id(eq_id, stem):
    if not eq_id or not stem:
        return False
    if is_special_equipment_id(eq_id):
        return False
    key = _as_text(eq_id).lower().replace(u'_', u'')
    st = _as_text(stem).lower().replace(u'_', u'')
    return st in key


def map_slot_bonus_category(categories):
    if categories is None:
        return u'unknown', u'categories_none'
    try:
        cats = list(categories)
    except Exception:
        return u'unknown', u'categories_unreadable'
    if not cats:
        return u'none', u'empty_categories'
    for c in cats:
        mapped = _BONUS_MAP.get(_as_text(c).lower().strip())
        if mapped:
            return mapped, u'slot.categories'
    return u'unknown', u'unmapped_categories'


def normalize_effective_dispersion_angle(angle_rad):
    """Client UI: m/100m = angle_radians * 100 (same as base formula)."""
    return float(angle_rad) * 100.0


def resolve_shot_dispersion_factor(sdf):
    """
    factors['shotDispersion'] may be float OR [mult, additive] after updateAttrFactors.
    Returns (factor_float, meta_reason).
    """
    if sdf is None:
        return 1.0, u'default_none'
    if isinstance(sdf, (list, tuple)):
        if not sdf:
            return 1.0, u'empty_sequence_default'
        try:
            return float(sdf[0]), u'sequence_index0'
        except Exception as ex:
            return None, u'sequence_parse_fail:%s' % ex
    try:
        return float(sdf), u'scalar'
    except Exception as ex:
        return None, u'scalar_parse_fail:%s' % ex


def _tag_set(gun_tags):
    out = set()
    if not gun_tags:
        return out
    try:
        for t in gun_tags:
            out.add(_as_text(t))
    except Exception:
        pass
    return out


def pick_dispersion_angle_from_client_values(values, gun_tags=None):
    """
    WG 2.3.1 functions.getClientShotDispersion returns tuple of radians:
      [optional afterShot|heated], standard shotDispersionAngle*mult, [optional twinGun siege].
    Pick the standard (non-afterShot, non-siege) angle.
    """
    if values is None:
        return None
    try:
        seq = list(values)
    except Exception:
        return None
    if not seq:
        return None
    tags = _tag_set(gun_tags)
    # dualAccuracy / heated prepend one value before standard
    prepended = (u'dualAccuracy' in tags)
    try:
        if prepended and len(seq) >= 2:
            return float(seq[1])
        # without prepend: standard is first; trailing twinGun siege ignored
        return float(seq[0])
    except Exception:
        return None


def build_effective_dispersion_result(api_values, gun_tags=None, api_source=None, api_error=None):
    """
    Pure effective dispersion builder. Never copies base into effective.
    Returns dict: effective, effective_unit, effective_source, effective_reason, comparison.
    """
    out = {
        u'effective': None,
        u'effective_unit': None,
        u'effective_source': api_source,
        u'effective_reason': None,
        u'comparison': u'base_only',
    }
    if api_error:
        out[u'effective_reason'] = _as_text(api_error)[:96]
        return out
    if api_source is None:
        out[u'effective_reason'] = u'getClientShotDispersion_missing'
        return out
    angle = pick_dispersion_angle_from_client_values(api_values, gun_tags=gun_tags)
    if angle is None:
        out[u'effective_reason'] = u'empty_client_dispersion_values'
        return out
    # zero is valid (not unknown)
    try:
        eff = normalize_effective_dispersion_angle(angle)
    except Exception as ex:
        out[u'effective_reason'] = u'normalize_fail:%s' % ex
        return out
    out[u'effective'] = eff
    out[u'effective_unit'] = u'm_per_100m'
    out[u'effective_source'] = DISPERSION_EFFECTIVE_FORMULA
    out[u'effective_reason'] = u'ok'
    out[u'comparison'] = u'confirmed'
    return out


def format_dispersion_api_inventory(presence):
    """presence: dict name -> bool/None. Names only, no object dumps."""
    parts = []
    for name in DISPERSION_API_INVENTORY_NAMES:
        flag = presence.get(name)
        if flag is True:
            v = u'yes'
        elif flag is False:
            v = u'no'
        else:
            v = u'unknown'
        parts.append(u'%s=%s' % (name, v))
    return u'dispersion_api_inventory ' + u' '.join(parts)


def build_param_field(name, base=None, effective=None, status=None, source=None, note=None,
                      base_unit=None, effective_unit=None, effective_source=None,
                      effective_reason=None, comparison=None):
    st = status or u'UNKNOWN'
    if comparison is not None:
        cmp_st = comparison
    elif base is not None and effective is not None:
        cmp_st = u'confirmed'
    elif base is not None and effective is None:
        cmp_st = u'base_only'
    elif base is None and effective is not None:
        cmp_st = u'effective_only'
    else:
        cmp_st = u'unavailable'
    return {
        u'name': name,
        u'base': base,
        u'effective': effective,
        u'base_unit': base_unit,
        u'effective_unit': effective_unit,
        u'status': st,
        u'source': source,
        u'comparison_status': cmp_st,
        u'comparison': cmp_st,
        u'effective_source': effective_source,
        u'effective_reason': effective_reason,
        u'note': note,
    }


def build_parameter_sources(fields_dict, gun_status=None, evidence=None, effective_ok=False):
    fields = {}
    if isinstance(fields_dict, dict):
        for k, v in fields_dict.items():
            if isinstance(v, dict):
                fields[k] = build_param_field(
                    k,
                    base=v.get(u'base'),
                    effective=v.get(u'effective'),
                    status=v.get(u'status'),
                    source=v.get(u'source'),
                    note=v.get(u'note'),
                    base_unit=v.get(u'base_unit'),
                    effective_unit=v.get(u'effective_unit'),
                    effective_source=v.get(u'effective_source'),
                    effective_reason=v.get(u'effective_reason'),
                    comparison=v.get(u'comparison') or v.get(u'comparison_status'),
                )
    return {
        u'gun': {
            u'status': gun_status or PARAM_GUN_STATUS_CONFIGURATION,
            u'evidence': evidence or PARAM_GUN_EVIDENCE,
            u'effective_available': bool(effective_ok),
            u'fields': fields,
        }
    }


def build_slot_record(slot_index, installed_item_id=None, bonus_category=u'unknown',
                      locked=None, available=None, reason=None):
    return {
        u'slot_index': slot_index,
        u'installed_item_id': installed_item_id,
        u'bonus_category': bonus_category or u'unknown',
        u'locked': locked,
        u'available': available,
        u'reason': reason,
    }


def rammer_loading_expectation(loading_system):
    """Sanity expectation only — not primary compatibility source."""
    if loading_system == u'single_shot':
        return u'compatible'
    if loading_system in (u'magazine', u'autoreloader'):
        return u'incompatible'
    return u'unknown'


def rammer_consistency(api_compatible, loading_system):
    expect = rammer_loading_expectation(loading_system)
    if api_compatible is True:
        api = True
    elif api_compatible is False:
        api = False
    else:
        api = u'unknown'
    if api == u'unknown' or expect == u'unknown':
        return {
            u'api_compatible': api,
            u'loading_system_expectation': expect,
            u'consistency': u'unknown',
        }
    if api is True and expect == u'compatible':
        cons = u'confirmed'
    elif api is False and expect == u'incompatible':
        cons = u'confirmed'
    else:
        cons = u'conflict'
    return {
        u'api_compatible': api,
        u'loading_system_expectation': expect,
        u'consistency': cons,
    }


def select_category_compatibility(checked_rows, installed_id=None):
    """
    checked_rows: list of {id, compatible: True|False|None/'unknown', reason}
    Returns category-level result after checking ALL candidates.
    """
    rows = list(checked_rows or [])
    compatible_ids = []
    rejected = []
    unknown_ids = []
    for r in rows:
        if not isinstance(r, dict):
            continue
        eid = r.get(u'id')
        c = r.get(u'compatible')
        reason = _as_text(r.get(u'reason'))
        if c is True:
            compatible_ids.append(eid)
        elif c is False:
            rejected.append({u'id': eid, u'reason': reason})
        else:
            unknown_ids.append(eid)

    result = {
        u'candidates_count': len(rows),
        u'checked_count': len(rows),
        u'compatible_ids': compatible_ids,
        u'rejected_ids': rejected,
        u'unknown_ids': unknown_ids,
        u'selected_id': None,
        u'selection_reason': None,
        u'compatible': u'unknown',
        u'reason': u'',
        u'status': u'unknown',
        u'installed_id': installed_id,
        u'installed_consistency': u'unknown',
    }

    if not rows:
        result[u'reason'] = u'no_standard_descriptor_found'
        result[u'selection_reason'] = u'empty_candidates'
        return result

    if compatible_ids:
        # Prefer highest tier among compatible (tier3 > tier2 > tier1), else longest name
        def _tier_key(eid):
            s = _as_text(eid).lower()
            for t in (3, 2, 1):
                if u'tier%d' % t in s:
                    return t
            return 0

        selected = sorted(compatible_ids, key=lambda x: (_tier_key(x), len(_as_text(x))), reverse=True)[0]
        result[u'selected_id'] = selected
        result[u'selection_reason'] = u'vehicle_compatibility'
        result[u'compatible'] = True
        result[u'reason'] = u'at_least_one_standard_compatible'
        result[u'status'] = u'ok'
    elif unknown_ids and not rejected:
        result[u'compatible'] = u'unknown'
        result[u'reason'] = u'all_checks_unknown'
        result[u'selection_reason'] = u'api_inconclusive'
        result[u'status'] = u'unknown'
    elif unknown_ids and rejected:
        result[u'compatible'] = u'unknown'
        result[u'reason'] = u'partial_unknown_with_rejects'
        result[u'selection_reason'] = u'api_inconclusive'
        result[u'status'] = u'unknown'
    else:
        result[u'compatible'] = False
        result[u'reason'] = u'all_standard_incompatible'
        result[u'selection_reason'] = u'all_rejected'
        result[u'status'] = u'ok'

    # Installed standard control (does not override API)
    if installed_id:
        inst = _as_text(installed_id)
        if is_special_equipment_id(inst):
            result[u'installed_consistency'] = u'special_installed_skipped'
        elif result[u'compatible'] is True and inst in compatible_ids:
            result[u'installed_consistency'] = u'confirmed'
        elif result[u'compatible'] is False and any(
            is_standard_family_match(inst, r.get(u'id')) for r in rows
        ):
            # installed standard of family but API says all incompatible → conflict
            result[u'installed_consistency'] = u'inconsistent'
            result[u'status'] = u'inconsistent'
            result[u'reason'] = (result[u'reason'] or u'') + u'|installed_vs_api_conflict'
        elif result[u'compatible'] is True and inst not in compatible_ids:
            # installed id not in compatible list — may be different tier not in cache check
            family_hit = any(is_standard_family_match(inst, r.get(u'id')) for r in rows)
            if family_hit:
                result[u'installed_consistency'] = u'inconsistent'
                result[u'status'] = u'inconsistent'
            else:
                result[u'installed_consistency'] = u'installed_not_in_candidate_family'
        else:
            result[u'installed_consistency'] = u'unknown'
    return result


def is_standard_family_match(a, b):
    """True if both ids share a known stem family."""
    ka = _as_text(a).lower().replace(u'_', u'')
    kb = _as_text(b).lower().replace(u'_', u'')
    if not ka or not kb:
        return False
    for stems in CANDIDATE_ID_STEMS.values():
        for stem in stems:
            st = stem.lower().replace(u'_', u'')
            if st in ka and st in kb:
                return True
    return False


def resolve_allowed_slots(vehicle_compatible, allowed_indexes=None, slot_probe=u'vehicle_only',
                          reason=None):
    """
    Separate vehicle compatibility from slot installability.
    Default Stage 0D.1: vehicle_only (no mayInstallOptionalDevice mutation).
    """
    slots = list(allowed_indexes) if allowed_indexes else []
    if vehicle_compatible is not True:
        return {
            u'allowed_slots': [],
            u'allowed_slots_status': u'unsupported',
            u'allowed_slots_reason': reason or u'vehicle_not_compatible',
        }
    if slot_probe == u'vehicle_only':
        return {
            u'allowed_slots': [],
            u'allowed_slots_status': u'vehicle_only',
            u'allowed_slots_reason': reason or u'read_only_no_slot_mutation',
        }
    if slot_probe == u'error':
        return {
            u'allowed_slots': [],
            u'allowed_slots_status': u'error',
            u'allowed_slots_reason': reason or u'slot_api_error',
        }
    if slots:
        return {
            u'allowed_slots': slots,
            u'allowed_slots_status': u'confirmed',
            u'allowed_slots_reason': reason or u'slot_check_ok',
        }
    return {
        u'allowed_slots': [],
        u'allowed_slots_status': u'none_available',
        u'allowed_slots_reason': reason or u'no_free_or_fitting_slot',
    }


def build_compatibility_record(
    equipment_id,
    category,
    compatible=u'unknown',
    compatibility_source=None,
    reason=None,
    allowed_slots=None,
    allowed_slots_status=None,
    allowed_slots_reason=None,
    level_restriction=u'unknown',
    class_restriction=u'unknown',
    loading_system_restriction=u'unknown',
    candidates_count=None,
    checked_count=None,
    compatible_ids=None,
    rejected_ids=None,
    selected_id=None,
    selection_reason=None,
    status=None,
    installed_consistency=None,
    rammer_meta=None,
):
    if compatible is True:
        comp = True
    elif compatible is False:
        comp = False
    else:
        comp = u'unknown'
    slots = list(allowed_slots) if allowed_slots else []
    slot_status = allowed_slots_status
    if slot_status is None:
        # Never leave True+empty without status
        if comp is True and not slots:
            slot_status = u'vehicle_only'
        elif slots:
            slot_status = u'confirmed'
        else:
            slot_status = u'unsupported'
    rec = {
        u'equipment_id': equipment_id if equipment_id is not None else selected_id,
        u'category': category,
        u'compatible': comp,
        u'compatibility_source': compatibility_source or u'unknown',
        u'reason': reason or u'',
        u'allowed_slots': slots,
        u'allowed_slots_status': slot_status,
        u'allowed_slots_reason': allowed_slots_reason or u'',
        u'level_restriction': level_restriction,
        u'class_restriction': class_restriction,
        u'loading_system_restriction': loading_system_restriction,
        u'candidates_count': candidates_count,
        u'checked_count': checked_count,
        u'compatible_ids': list(compatible_ids or []),
        u'rejected_ids': list(rejected_ids or []),
        u'selected_id': selected_id if selected_id is not None else equipment_id,
        u'selection_reason': selection_reason,
        u'status': status or u'unknown',
        u'installed_consistency': installed_consistency or u'unknown',
    }
    if isinstance(rammer_meta, dict):
        rec[u'api_compatible'] = rammer_meta.get(u'api_compatible')
        rec[u'loading_system_expectation'] = rammer_meta.get(u'loading_system_expectation')
        rec[u'consistency'] = rammer_meta.get(u'consistency')
    return rec


def is_forbidden_mutator_name(name):
    n = _as_text(name).lower().replace(u'_', u'')
    if n.startswith(u'may'):
        return False
    banned = (
        u'installoptionaldevice',
        u'installcomponent',
        u'removeoptionaldevice',
        u'buy',
        u'purchase',
        u'sell',
        u'setinstalled',
    )
    for b in banned:
        if n == b or n.endswith(b):
            return True
    return False


def format_stage0d_log_lines(parameter_sources, equipment_slots, compatible_equipment,
                             dispersion_api_inventory=None):
    lines = []
    if dispersion_api_inventory:
        # already a full line or a fragment
        inv = _as_text(dispersion_api_inventory)
        if inv.startswith(u'dispersion_api_inventory'):
            lines.append(inv)
        else:
            lines.append(u'dispersion_api_inventory %s' % inv)
    gun = (parameter_sources or {}).get(u'gun') or {}
    lines.append(
        u'parameter_source gun=%s evidence=%s' % (
            gun.get(u'status') or u'unknown',
            _as_text(gun.get(u'evidence'))[:120],
        )
    )
    fields = gun.get(u'fields') or {}
    for key in (u'reload', u'aiming_time', u'dispersion', u'avg_dmg', u'penetration',
                u'clip_size', u'intra_clip_reload'):
        f = fields.get(key)
        if not isinstance(f, dict):
            continue
        if key == u'dispersion':
            lines.append(
                u'parameter dispersion base=%s effective=%s base_unit=%s effective_unit=%s status=%s comparison=%s effective_source=%s effective_reason=%s' % (
                    f.get(u'base'),
                    f.get(u'effective'),
                    f.get(u'base_unit'),
                    f.get(u'effective_unit'),
                    f.get(u'status'),
                    f.get(u'comparison') or f.get(u'comparison_status'),
                    f.get(u'effective_source'),
                    _as_text(f.get(u'effective_reason'))[:64],
                )
            )
        else:
            lines.append(
                u'parameter %s base=%s effective=%s status=%s comparison=%s' % (
                    key,
                    f.get(u'base'),
                    f.get(u'effective'),
                    f.get(u'status'),
                    f.get(u'comparison') or f.get(u'comparison_status'),
                )
            )
    slots = equipment_slots or []
    lines.append(u'equipment_slots count=%s' % len(slots))
    for s in slots[:6]:
        if not isinstance(s, dict):
            continue
        lines.append(
            u'equipment_slot index=%s installed=%s bonus_category=%s locked=%s available=%s' % (
                s.get(u'slot_index'),
                s.get(u'installed_item_id'),
                s.get(u'bonus_category'),
                s.get(u'locked'),
                s.get(u'available'),
            )
        )
    for c in (compatible_equipment or [])[:24]:
        if not isinstance(c, dict):
            continue
        rej = c.get(u'rejected_ids') or []
        rej_txt = u';'.join([
            u'%s:%s' % (x.get(u'id'), _as_text(x.get(u'reason'))[:24])
            for x in rej[:4] if isinstance(x, dict)
        ])
        lines.append(
            u'compatible_equipment category=%s compatible=%s selected_id=%s candidates=%s checked=%s compatible_ids=%s selection_reason=%s allowed_slots=%s allowed_slots_status=%s reason=%s source=%s status=%s' % (
                c.get(u'category'),
                c.get(u'compatible'),
                c.get(u'selected_id') or c.get(u'equipment_id'),
                c.get(u'candidates_count'),
                c.get(u'checked_count'),
                u','.join([_as_text(x) for x in (c.get(u'compatible_ids') or [])[:4]]),
                c.get(u'selection_reason'),
                u','.join([_as_text(x) for x in (c.get(u'allowed_slots') or [])[:6]]),
                c.get(u'allowed_slots_status'),
                _as_text(c.get(u'reason'))[:64],
                c.get(u'compatibility_source'),
                c.get(u'status'),
            )
        )
        if rej_txt:
            lines.append(u'compatible_equipment_rejects category=%s rejected=[%s]' % (
                c.get(u'category'), rej_txt,
            ))
        if c.get(u'category') == u'rammer' and c.get(u'consistency') is not None:
            lines.append(
                u'rammer_consistency api=%s expectation=%s consistency=%s' % (
                    c.get(u'api_compatible'),
                    c.get(u'loading_system_expectation'),
                    c.get(u'consistency'),
                )
            )
    return lines


def log_has_forbidden_account_data(text):
    t = _as_text(text).lower()
    for bad in (u'gold', u'credits', u'crystal', u'inventorycount', u'price', u'balance'):
        if bad in t:
            return True
    return False
