# -*- coding: utf-8 -*-
"""Stage 0L-A — read-only Field Modification (post-progression) effect decode.

Sources (WG 2.3.1): MultiModsItem.modifications[i].modifiers from
attributes_helpers.readModifiers (opType mul|add, attrType, attrName, value).
No Purchase/Discard/setPair/setActive/mutation. No recommendations.
"""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

STATUS_OK = u'ok'
STATUS_PARTIAL = u'partial'
STATUS_UNAVAILABLE = u'unavailable'
STATUS_ERROR = u'error'

SIDE_LEFT = u'left'
SIDE_RIGHT = u'right'
SIDE_NONE = u'none'
SIDE_UNKNOWN = u'unknown'

DIR_IMPROVES = u'improves'
DIR_WORSENS = u'worsens'
DIR_NEUTRAL = u'neutral'
DIR_UNKNOWN = u'unknown'
DIR_CONTEXT = u'context_dependent'

UNIT_PERCENT = u'percent'
UNIT_MULTIPLIER = u'multiplier'
UNIT_SECONDS = u'seconds'
UNIT_M_PER_100M = u'm_per_100m'
UNIT_KM_H = u'km_h'
UNIT_HP = u'hp'
UNIT_UNKNOWN = u'unknown'

SCOPE_VEHICLE = u'vehicle'
SCOPE_CHASSIS = u'chassis'
SCOPE_ENGINE = u'engine'
SCOPE_GUN = u'gun'
SCOPE_TURRET = u'turret'
SCOPE_AMMO = u'ammo_rack'
SCOPE_CREW = u'crew'
SCOPE_SHELL = u'shell'
SCOPE_UNKNOWN = u'unknown'

CMP_CONFIRMED = u'confirmed_in_effective_parameters'
CMP_DESCRIPTOR = u'descriptor_only'
CMP_UNRESOLVED = u'unresolved'
CMP_NA = u'not_applicable'
CMP_CONFLICT = u'conflict'

# Semantics for known miscAttrs / descrAttrs leaf names (proven WG 2.3.1 scripts/XML).
# lower_is_better: mul<1 or add<0 → improves (reload/aim/dispersion).
# higher_is_better: mul>1 or add>0 → improves (power/speed/HP/view/conceal).
# context_dependent: direction not auto benefit/tradeoff.
_SEM_LOWER = u'lower_is_better'
_SEM_HIGHER = u'higher_is_better'
_SEM_CONTEXT = u'context_dependent'

# leaf → (parameter, semantics, display_unit_for_mul, scope)
_ATTR_MAP = {
    u'gunReloadTimeFactor': (u'reload', _SEM_LOWER, UNIT_PERCENT, SCOPE_GUN),
    u'gun/reloadTime': (u'reload', _SEM_LOWER, UNIT_SECONDS, SCOPE_GUN),
    u'gunAimingTimeFactor': (u'aiming_time', _SEM_LOWER, UNIT_PERCENT, SCOPE_GUN),
    u'gun/aimingTime': (u'aiming_time', _SEM_LOWER, UNIT_SECONDS, SCOPE_GUN),
    u'multShotDispersionFactor': (u'dispersion', _SEM_LOWER, UNIT_PERCENT, SCOPE_GUN),
    u'gun/shotDispersionRadius': (u'dispersion', _SEM_LOWER, UNIT_M_PER_100M, SCOPE_GUN),
    u'chassis/shotDispersionFactors/movement': (u'movement_dispersion', _SEM_LOWER, UNIT_PERCENT, SCOPE_CHASSIS),
    u'chassis/shotDispersionFactors/rotation': (u'hull_traverse_dispersion', _SEM_LOWER, UNIT_PERCENT, SCOPE_CHASSIS),
    u'gun/shotDispersionFactors/turretRotation': (u'turret_traverse_dispersion', _SEM_LOWER, UNIT_PERCENT, SCOPE_GUN),
    u'gun/shotDispersionFactors/afterShot': (u'accuracy_after_shot', _SEM_LOWER, UNIT_PERCENT, SCOPE_GUN),
    u'gun/shotDispersionFactors/whileGunDamaged': (u'dispersion_while_gun_damaged', _SEM_LOWER, UNIT_PERCENT, SCOPE_GUN),
    u'forwardMaxSpeedKMHTerm': (u'top_speed_forward', _SEM_HIGHER, UNIT_KM_H, SCOPE_VEHICLE),
    u'backwardMaxSpeedKMHTerm': (u'top_speed_backward', _SEM_HIGHER, UNIT_KM_H, SCOPE_VEHICLE),
    u'vehicle/maxSpeed/forward': (u'top_speed_forward', _SEM_HIGHER, UNIT_KM_H, SCOPE_VEHICLE),
    u'vehicle/maxSpeed/backward': (u'top_speed_backward', _SEM_HIGHER, UNIT_KM_H, SCOPE_VEHICLE),
    u'enginePowerFactor': (u'engine_power', _SEM_HIGHER, UNIT_PERCENT, SCOPE_ENGINE),
    u'engine/power': (u'engine_power', _SEM_HIGHER, UNIT_HP, SCOPE_ENGINE),
    u'turretRotationSpeed': (u'traverse_speed', _SEM_HIGHER, UNIT_PERCENT, SCOPE_TURRET),
    u'onMoveRotationSpeedFactor': (u'traverse_speed', _SEM_HIGHER, UNIT_PERCENT, SCOPE_CHASSIS),
    u'onStillRotationSpeedFactor': (u'traverse_speed', _SEM_HIGHER, UNIT_PERCENT, SCOPE_CHASSIS),
    u'circularVisionRadiusFactor': (u'view_range', _SEM_HIGHER, UNIT_PERCENT, SCOPE_VEHICLE),
    u'circularVisionRadiusBaseFactor': (u'view_range', _SEM_HIGHER, UNIT_PERCENT, SCOPE_VEHICLE),
    u'increaseCircularVisionRadius': (u'view_range', _SEM_HIGHER, UNIT_PERCENT, SCOPE_VEHICLE),
    u'circularVisionRadius': (u'view_range', _SEM_HIGHER, UNIT_UNKNOWN, SCOPE_VEHICLE),
    u'invisibilityBaseAdditive': (u'concealment', _SEM_HIGHER, UNIT_PERCENT, SCOPE_VEHICLE),
    u'invisibilityAdditiveTerm': (u'concealment', _SEM_HIGHER, UNIT_PERCENT, SCOPE_VEHICLE),
    u'invisibilityMultFactor': (u'concealment', _SEM_HIGHER, UNIT_PERCENT, SCOPE_VEHICLE),
    u'invisibilityFactorAtShot': (u'camouflage_after_shot', _SEM_HIGHER, UNIT_PERCENT, SCOPE_GUN),
    u'demaskFoliageFactor': (u'camouflage_penalty_foliage', _SEM_LOWER, UNIT_PERCENT, SCOPE_VEHICLE),
    u'demaskMovingFactor': (u'camouflage_penalty_moving', _SEM_LOWER, UNIT_PERCENT, SCOPE_VEHICLE),
    u'healthFactor': (u'durability', _SEM_HIGHER, UNIT_PERCENT, SCOPE_VEHICLE),
    u'chassisHealthFactor': (u'module_durability', _SEM_HIGHER, UNIT_PERCENT, SCOPE_CHASSIS),
    u'ammoBayHealthFactor': (u'module_durability', _SEM_HIGHER, UNIT_PERCENT, SCOPE_AMMO),
    u'fuelTankHealthFactor': (u'module_durability', _SEM_HIGHER, UNIT_PERCENT, SCOPE_UNKNOWN),
    u'gunHealthFactor': (u'module_durability', _SEM_HIGHER, UNIT_PERCENT, SCOPE_GUN),
    u'chassisRepairSpeedFactor': (u'repair_speed', _SEM_HIGHER, UNIT_PERCENT, SCOPE_CHASSIS),
    u'repairSpeedFactor': (u'repair_speed', _SEM_HIGHER, UNIT_PERCENT, SCOPE_VEHICLE),
    u'stunResistanceEffect': (u'stun_resistance', _SEM_HIGHER, UNIT_PERCENT, SCOPE_VEHICLE),
    u'stunResistanceDuration': (u'stun_resistance', _SEM_HIGHER, UNIT_PERCENT, SCOPE_VEHICLE),
    u'rollingFrictionFactor': (u'terrain_resistance', _SEM_LOWER, UNIT_PERCENT, SCOPE_CHASSIS),
    u'crewChanceToHitFactor': (u'crew_hit_chance', _SEM_LOWER, UNIT_PERCENT, SCOPE_CREW),
    u'antifragmentationLiningFactor': (u'spalling_resistance', _SEM_HIGHER, UNIT_PERCENT, SCOPE_VEHICLE),
    u'ammoBayReduceFineFactor': (u'ammo_rack_penalty', _SEM_LOWER, UNIT_PERCENT, SCOPE_AMMO),
    u'rammingFactor': (u'ramming', _SEM_CONTEXT, UNIT_MULTIPLIER, SCOPE_VEHICLE),
}

_FORBIDDEN_MUTATOR_EXACT = (
    u'purchasepostprogressionpair',
    u'discardpostprogressionpairs',
    u'setpair',
    u'setactive',
    u'removepair',
    u'installpostprogression',
    u'clearpostprogression',
)

_FORBIDDEN_LOG = (
    u'purchasepostprogressionpair',
    u'discardpostprogressionpairs',
    u'setpair=',
    u'setactive=',
    u'installpostprogression',
    # avoid bare "buy"/"purchase"/"recommend" — collide with getPurchasedID / recommendations=no
)


def log_has_forbidden(text):
    t = _as_text(text).lower()
    for ok in (
        u'recommendations=no',
        u'mutation=no',
        u'read_only=yes',
        u'network=no',
        u'ai=no',
    ):
        t = t.replace(ok, u'')
    for m in _FORBIDDEN_LOG:
        if m in t:
            return True
    return False


def is_forbidden_mutator_name(name):
    n = _as_text(name).lower().replace(u'_', u'')
    if u'purchasepostprogressionpair' in n:
        return True
    if u'discardpostprogressionpairs' in n:
        return True
    if n in (
        u'setpair', u'setactive', u'removepair',
        u'installpostprogression', u'clearpostprogression',
    ):
        return True
    return False


_PII = (u'@', u'http://', u'https://', u'www.')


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


def _dedupe(seq):
    out = []
    seen = set()
    for x in seq or []:
        t = _as_text(x)
        if not t or t in seen:
            continue
        seen.add(t)
        out.append(t)
    return out


def _to_float(v):
    """Preserve explicit 0; return None only when missing/unparseable."""
    if v is None:
        return None
    if isinstance(v, bool):
        return None
    try:
        return float(v)
    except Exception:
        return None


def _strip_attr_prefix(attr_type, attr_name):
    name = _as_text(attr_name)
    if not name:
        return u''
    # Already full path in some dumps
    for pref in (u'miscAttrs/', u'dynAttrs/', u'descrAttrs/', u'autoShootAttrs/'):
        if name.startswith(pref):
            return name[len(pref):]
    at = _as_text(attr_type).lower()
    # attrType may be 'miscAttrs' without slash
    return name


def _lookup_param(attr_type, attr_name):
    leaf = _strip_attr_prefix(attr_type, attr_name)
    if leaf in _ATTR_MAP:
        return _ATTR_MAP[leaf] + (leaf,)
    full = _as_text(attr_name)
    if full in _ATTR_MAP:
        return _ATTR_MAP[full] + (full,)
    return (u'unknown', None, UNIT_UNKNOWN, SCOPE_UNKNOWN, leaf or full or u'unknown')


def _normalize_op(op):
    s = _as_text(op).lower()
    # Enum-like: MODIFIER_TYPE.MUL / name
    name = getattr(op, 'name', None)
    if name is not None:
        s = _as_text(name).lower()
    if s in (u'mul', u'mult', u'multiply', u'*') or s.endswith(u'.mul') or s == u'mul':
        return u'mul'
    if u'mul' in s and u'add' not in s and u'set' not in s:
        return u'mul'
    if s in (u'add', u'+') or s.endswith(u'.add'):
        return u'add'
    if u'add' in s and u'mul' not in s:
        return u'add'
    if s in (u'set',) or s.endswith(u'.set'):
        return u'set'
    return s or u'unknown'



def direction_for_modifier(parameter, semantics, op, raw_value):
    """Direction only when parameter+semantics proven; else unknown."""
    if parameter == u'unknown' or semantics is None:
        return DIR_UNKNOWN
    if semantics == _SEM_CONTEXT:
        return DIR_CONTEXT
    rv = _to_float(raw_value)
    if rv is None:
        return DIR_UNKNOWN
    opn = _normalize_op(op)
    if opn == u'mul':
        if rv == 1.0:
            return DIR_NEUTRAL
        if semantics == _SEM_LOWER:
            if rv < 1.0:
                return DIR_IMPROVES
            if rv > 1.0:
                return DIR_WORSENS
        if semantics == _SEM_HIGHER:
            if rv > 1.0:
                return DIR_IMPROVES
            if rv < 1.0:
                return DIR_WORSENS
        return DIR_UNKNOWN
    if opn == u'add':
        if rv == 0.0:
            return DIR_NEUTRAL
        if semantics == _SEM_LOWER:
            if rv < 0.0:
                return DIR_IMPROVES
            if rv > 0.0:
                return DIR_WORSENS
        if semantics == _SEM_HIGHER:
            if rv > 0.0:
                return DIR_IMPROVES
            if rv < 0.0:
                return DIR_WORSENS
        return DIR_UNKNOWN
    return DIR_UNKNOWN


def normalize_modifier(raw):
    """
    raw keys: op|opType, attr_type|attrType, attr_name|attrName|name, value,
              source (optional).
    Zero stays 0.0 (never coerced to None).
    """
    if not isinstance(raw, dict):
        return {
            u'parameter': u'unknown',
            u'raw_id': u'bad_raw',
            u'raw_value': None,
            u'normalized_value': None,
            u'unit': UNIT_UNKNOWN,
            u'direction': DIR_UNKNOWN,
            u'scope': SCOPE_UNKNOWN,
            u'condition': u'none',
            u'confidence': u'unknown',
            u'source': u'invalid',
            u'reason': u'bad_modifier_raw',
            u'op': u'unknown',
        }
    op = _normalize_op(raw.get(u'op') or raw.get(u'opType') or raw.get(u'op_type'))
    attr_type = raw.get(u'attr_type') or raw.get(u'attrType') or u''
    attr_name = raw.get(u'attr_name') or raw.get(u'attrName') or raw.get(u'name') or u''
    condition_raw = raw.get(u'filter')
    if condition_raw is None:
        condition_raw = raw.get(u'filterName')
    if condition_raw is None:
        condition_raw = raw.get(u'condition')
    fname = getattr(condition_raw, 'name', None) if condition_raw is not None else None
    if fname is not None:
        condition = _as_text(fname).lower() or u'none'
    else:
        condition = _as_text(condition_raw).lower() if condition_raw not in (None, u'') else u'none'
        if not condition:
            condition = u'none'
    # Preserve explicit 0
    if u'value' in raw:
        raw_value = _to_float(raw.get(u'value'))
        if raw.get(u'value') is not None and raw_value is None:
            pass
        elif raw.get(u'value') == 0 or raw.get(u'value') == 0.0:
            raw_value = 0.0
    else:
        raw_value = None

    parameter, semantics, unit_hint, scope, leaf = _lookup_param(attr_type, attr_name)
    raw_id = leaf
    if _as_text(attr_type):
        raw_id = u'%s/%s' % (_as_text(attr_type).rstrip(u'/'), leaf) if leaf else _as_text(attr_type)

    unit = UNIT_UNKNOWN
    normalized = None
    reason = u'unknown_attr'
    confidence = u'unknown'

    if parameter != u'unknown' and raw_value is not None:
        confidence = u'confirmed'
        reason = u'attr_map_exact'
        if semantics == _SEM_CONTEXT:
            confidence = u'partial'
            reason = u'attr_map_context_dependent'
        if op == u'mul':
            unit = unit_hint if unit_hint != UNIT_UNKNOWN else UNIT_PERCENT
            if unit == UNIT_PERCENT:
                normalized = (raw_value - 1.0) * 100.0
            else:
                unit = UNIT_MULTIPLIER
                normalized = raw_value
        elif op == u'add':
            unit = unit_hint if unit_hint != UNIT_UNKNOWN else UNIT_UNKNOWN
            normalized = raw_value
            if parameter == u'concealment' and unit == UNIT_PERCENT:
                normalized = raw_value * 100.0
                reason = u'attr_map_exact_add_fraction'
            if parameter == u'ramming' and unit == UNIT_MULTIPLIER:
                normalized = raw_value
        else:
            confidence = u'partial'
            reason = u'unknown_op'
            unit = UNIT_UNKNOWN
            normalized = raw_value
    elif raw_value is not None:
        reason = u'unmapped_attr'
        confidence = u'partial'
        unit = UNIT_MULTIPLIER if op == u'mul' else UNIT_UNKNOWN
        normalized = raw_value
        scope = SCOPE_UNKNOWN
    else:
        reason = u'missing_value'
        confidence = u'unknown'
        scope = SCOPE_UNKNOWN

    direction = direction_for_modifier(parameter, semantics, op, raw_value)
    source = _as_text(raw.get(u'source') or u'descriptor_modifiers')

    return {
        u'parameter': parameter,
        u'raw_id': raw_id or u'unknown',
        u'raw_value': raw_value,
        u'normalized_value': normalized,
        u'unit': unit,
        u'direction': direction,
        u'scope': scope or SCOPE_UNKNOWN,
        u'condition': condition,
        u'confidence': confidence,
        u'source': source,
        u'reason': reason,
        u'op': op,
    }


def build_side_effects(action_id, side, raw_modifiers, selected_side=None, error=None):
    effects = []
    benefits = []
    tradeoffs = []
    status = u'resolved'
    if error and not raw_modifiers:
        err_t = _as_text(error)
        if u'all_effect_sources_empty' in err_t or u'modifiers_empty' in err_t:
            status = u'unavailable'
        elif u'format_unknown' in err_t:
            status = u'unresolved'
        else:
            status = u'unavailable'
    if not isinstance(raw_modifiers, (list, tuple)):
        raw_modifiers = []
        if status == u'resolved':
            status = u'unavailable'

    unknown_n = 0
    real_n = 0
    for raw in raw_modifiers:
        try:
            eff = normalize_modifier(raw if isinstance(raw, dict) else {})
        except Exception:
            eff = normalize_modifier({})
            eff[u'reason'] = u'normalize_exception'
            status = u'partial'
        effects.append(eff)
        if (
            eff.get(u'parameter') == u'unknown'
            or eff.get(u'direction') in (DIR_UNKNOWN, DIR_CONTEXT)
        ):
            unknown_n += 1
        else:
            real_n += 1
        # context_dependent / unknown never auto-benefit or tradeoff
        if (
            eff.get(u'direction') == DIR_IMPROVES
            and eff.get(u'parameter') != u'unknown'
        ):
            benefits.append(eff.get(u'parameter'))
        elif (
            eff.get(u'direction') == DIR_WORSENS
            and eff.get(u'parameter') != u'unknown'
        ):
            tradeoffs.append(eff.get(u'parameter'))

    if effects:
        if real_n == 0 and unknown_n:
            status = u'partial'
        elif unknown_n and real_n:
            status = u'partial'
        elif real_n:
            status = u'resolved'
        else:
            status = u'unresolved'
    elif status == u'resolved':
        status = u'unavailable'

    sel = u'unknown'
    if selected_side in (SIDE_LEFT, SIDE_RIGHT, SIDE_NONE):
        if selected_side == SIDE_NONE:
            sel = u'no'
        elif selected_side == side:
            sel = u'yes'
        else:
            sel = u'no'
    elif selected_side is None:
        sel = u'unknown'

    return {
        u'action_id': action_id,
        u'side': side,
        u'effects': effects,
        u'benefits': _dedupe(benefits),
        u'tradeoffs': _dedupe(tradeoffs),
        u'status': status,
        u'selected': sel,
        u'error': _as_text(error) if error else None,
    }

def check_selected_consistency(selected_side, selected_action_id, left_id, right_id):
    """Return (ok|conflict|n/a, reason). Does not invent or fix data."""
    if selected_side in (SIDE_NONE, None) and selected_action_id is None:
        return u'ok', u'none_selected'
    if selected_side == SIDE_LEFT:
        if selected_action_id is None:
            return u'conflict', u'left_without_action_id'
        if left_id is not None and selected_action_id != left_id:
            return u'conflict', u'selected_id_ne_left'
        return u'ok', u'left_matches'
    if selected_side == SIDE_RIGHT:
        if selected_action_id is None:
            return u'conflict', u'right_without_action_id'
        if right_id is not None and selected_action_id != right_id:
            return u'conflict', u'selected_id_ne_right'
        return u'ok', u'right_matches'
    if selected_side == SIDE_UNKNOWN:
        return u'conflict', u'side_unknown'
    if selected_action_id is not None and selected_side == SIDE_NONE:
        return u'conflict', u'action_without_side'
    return u'ok', u'consistency_default'


def comparison_for_pair(unlock_state, selected_side, selected_action_id,
                        left_status, right_status, consistency, active_ids=None,
                        left_has_effects=False, right_has_effects=False):
    if consistency == u'conflict':
        return CMP_CONFLICT, u'selected_inconsistent'
    if not left_has_effects and not right_has_effects:
        if left_status == u'unavailable' and right_status == u'unavailable':
            return CMP_UNRESOLVED, u'all_effect_sources_empty'
        return CMP_UNRESOLVED, u'both_sides_no_effects'
    if left_status in (u'unavailable', u'unresolved', u'unknown') and right_status in (
        u'unavailable', u'unresolved', u'unknown',
    ):
        return CMP_UNRESOLVED, u'both_sides_unresolved'
    if active_ids is not None and selected_action_id is not None:
        try:
            if selected_action_id in set(active_ids):
                return CMP_CONFIRMED, u'selected_in_active_modifications'
        except Exception:
            pass
    if left_has_effects or right_has_effects:
        return CMP_DESCRIPTOR, u'descriptor_modifiers_resolved'
    return CMP_UNRESOLVED, u'unresolved_default'

def build_pair_effects(row):
    """
    row: pair_index, pair_id, unlock_state, selected_side, selected_action_id,
         left_action_id, right_action_id,
         left_modifiers, right_modifiers,
         left_error, right_error,
         active_action_ids (optional),
         source, pair_type_proof
    Single steps must not be passed here.
    """
    if not isinstance(row, dict):
        return {
            u'pair_index': None,
            u'pair_id': None,
            u'unlock_state': u'unknown',
            u'selected_side': SIDE_UNKNOWN,
            u'selected_action_id': None,
            u'left': build_side_effects(None, SIDE_LEFT, [], error=u'bad_row'),
            u'right': build_side_effects(None, SIDE_RIGHT, [], error=u'bad_row'),
            u'comparison_status': CMP_UNRESOLVED,
            u'source': u'invalid',
            u'confidence': u'unknown',
            u'reason': u'bad_pair_row',
        }

    left = build_side_effects(
        row.get(u'left_action_id'), SIDE_LEFT,
        row.get(u'left_modifiers') or [],
        selected_side=row.get(u'selected_side'),
        error=row.get(u'left_error'),
    )
    right = build_side_effects(
        row.get(u'right_action_id'), SIDE_RIGHT,
        row.get(u'right_modifiers') or [],
        selected_side=row.get(u'selected_side'),
        error=row.get(u'right_error'),
    )
    # Partial side must not wipe the other: already independent

    cons, cons_reason = check_selected_consistency(
        row.get(u'selected_side'),
        row.get(u'selected_action_id'),
        row.get(u'left_action_id'),
        row.get(u'right_action_id'),
    )
    left_has = bool(left.get(u'effects'))
    right_has = bool(right.get(u'effects'))
    cmp_st, cmp_reason = comparison_for_pair(
        row.get(u'unlock_state'),
        row.get(u'selected_side'),
        row.get(u'selected_action_id'),
        left.get(u'status'),
        right.get(u'status'),
        cons,
        active_ids=row.get(u'active_action_ids'),
        left_has_effects=left_has,
        right_has_effects=right_has,
    )

    conf = u'confirmed'
    if cmp_st == CMP_UNRESOLVED or left.get(u'status') == u'unavailable' and right.get(u'status') == u'unavailable':
        conf = u'unknown'
    elif (
        left.get(u'status') in (u'partial', u'unresolved')
        or right.get(u'status') in (u'partial', u'unresolved')
        or cmp_st == CMP_CONFLICT
    ):
        conf = u'partial'
    elif left_has and right_has and left.get(u'status') == u'resolved' and right.get(u'status') == u'resolved':
        conf = u'confirmed'
    else:
        conf = u'partial'

    reasons = _dedupe([
        cons_reason, cmp_reason,
        _as_text(row.get(u'reason')),
    ])
    return {
        u'pair_index': row.get(u'pair_index'),
        u'pair_id': row.get(u'pair_id'),
        u'unlock_state': row.get(u'unlock_state') or u'unknown',
        u'selected_side': row.get(u'selected_side') or SIDE_UNKNOWN,
        u'selected_action_id': row.get(u'selected_action_id'),
        u'left': left,
        u'right': right,
        u'comparison_status': cmp_st,
        u'source': _as_text(row.get(u'source') or u'multi_mods_modifiers'),
        u'confidence': conf,
        u'reason': u','.join(reasons)[:96],
    }


def build_post_progression_effects(pair_rows, present=True, error=None):
    if error:
        return {
            u'status': STATUS_ERROR,
            u'pairs_count': 0,
            u'selected_count': 0,
            u'unresolved_count': 0,
            u'pairs': [],
            u'reason': _as_text(error)[:96],
            u'no_recommendations': True,
            u'read_only': True,
        }
    if not present:
        return {
            u'status': STATUS_UNAVAILABLE,
            u'pairs_count': 0,
            u'selected_count': 0,
            u'unresolved_count': 0,
            u'pairs': [],
            u'reason': u'pp_absent',
            u'no_recommendations': True,
            u'read_only': True,
        }
    pairs = []
    unresolved_sides = 0
    resolved_sides = 0
    selected = 0
    any_partial = False
    for row in pair_rows or []:
        try:
            p = build_pair_effects(row)
        except Exception as ex:
            any_partial = True
            p = build_pair_effects({})
            p[u'reason'] = u'pair_build_fail:%s' % ex
            p[u'comparison_status'] = CMP_UNRESOLVED
        pairs.append(p)
        if p.get(u'selected_side') in (SIDE_LEFT, SIDE_RIGHT):
            selected += 1
        if p.get(u'confidence') == u'partial' or p.get(u'comparison_status') == CMP_CONFLICT:
            any_partial = True
        left = p.get(u'left') or {}
        right = p.get(u'right') or {}
        for side in (left, right):
            st = side.get(u'status')
            if st == u'resolved' and side.get(u'effects'):
                resolved_sides += 1
            elif st in (u'unavailable', u'unresolved', u'unknown') or not side.get(u'effects'):
                unresolved_sides += 1
            if st in (u'partial', u'unknown', u'unresolved'):
                any_partial = True

    if not pairs:
        status = STATUS_OK
        reason = u'no_pairs'
    elif resolved_sides == 0:
        status = STATUS_UNAVAILABLE
        reason = u'all_effect_sources_empty'
    elif unresolved_sides and resolved_sides:
        status = STATUS_PARTIAL
        reason = u'partial_effects'
    elif any_partial:
        status = STATUS_PARTIAL
        reason = u'partial_effects'
    else:
        status = STATUS_OK
        reason = u'ok'

    return {
        u'status': status,
        u'pairs_count': len(pairs),
        u'selected_count': selected,
        u'unresolved_count': unresolved_sides,
        u'pairs': pairs,
        u'reason': reason,
        u'no_recommendations': True,
        u'read_only': True,
    }


def format_stage0l_log_lines(model):
    lines = []
    if not isinstance(model, dict):
        lines.append(
            u'pp_effects_summary status=unavailable pairs=0 selected=0 unresolved=0 reason=no_model'
        )
        lines.append(
            u'pp_effects_provenance vehicle_scope=selected read_only=yes mutation=no '
            u'network=no ai=no recommendations=no'
        )
        return lines
    lines.append(
        u'pp_effects_summary status=%s pairs=%s selected=%s unresolved=%s reason=%s' % (
            model.get(u'status'),
            model.get(u'pairs_count'),
            model.get(u'selected_count'),
            model.get(u'unresolved_count'),
            _as_text(model.get(u'reason'))[:64],
        )
    )
    for p in model.get(u'pairs') or []:
        if not isinstance(p, dict):
            continue
        lines.append(
            u'pp_effect_pair index=%s pair_id=%s unlocked=%s selected_side=%s '
            u'selected_action_id=%s comparison_status=%s confidence=%s reason=%s' % (
                p.get(u'pair_index'),
                p.get(u'pair_id'),
                p.get(u'unlock_state'),
                p.get(u'selected_side'),
                p.get(u'selected_action_id'),
                p.get(u'comparison_status'),
                p.get(u'confidence'),
                _as_text(p.get(u'reason'))[:64],
            )
        )
        for side_key in (u'left', u'right'):
            side = p.get(side_key) or {}
            if not isinstance(side, dict):
                continue
            effs = side.get(u'effects') or []
            if not effs:
                lines.append(
                    u'pp_effect side=%s action_id=%s parameter=none raw_id=none raw_value=none '
                    u'normalized_value=none unit=none direction=none selected=%s '
                    u'confidence=%s source=%s reason=%s scope=none condition=none' % (
                        side_key,
                        side.get(u'action_id'),
                        side.get(u'selected'),
                        side.get(u'status'),
                        u'descriptor_modifiers',
                        _as_text(side.get(u'error') or side.get(u'status'))[:48],
                    )
                )
                continue
            for eff in effs:
                if not isinstance(eff, dict):
                    continue
                lines.append(
                    u'pp_effect side=%s action_id=%s parameter=%s raw_id=%s raw_value=%s '
                    u'normalized_value=%s unit=%s direction=%s selected=%s confidence=%s '
                    u'source=%s reason=%s scope=%s condition=%s' % (
                        side_key,
                        side.get(u'action_id'),
                        eff.get(u'parameter'),
                        eff.get(u'raw_id'),
                        eff.get(u'raw_value'),
                        eff.get(u'normalized_value'),
                        eff.get(u'unit'),
                        eff.get(u'direction'),
                        side.get(u'selected'),
                        eff.get(u'confidence'),
                        eff.get(u'source'),
                        _as_text(eff.get(u'reason'))[:48],
                        eff.get(u'scope') or SCOPE_UNKNOWN,
                        eff.get(u'condition') or u'none',
                    )
                )
    lines.append(
        u'pp_effects_provenance vehicle_scope=selected read_only=yes mutation=no '
        u'network=no ai=no recommendations=no'
    )
    for inv in model.get(u'source_inventory_lines') or []:
        lines.append(_as_text(inv))
    if model.get(u'source_summary_line'):
        lines.append(_as_text(model.get(u'source_summary_line')))
    return lines


def log_has_pii(text):
    t = _as_text(text).lower()
    for m in _PII:
        if m in t:
            return True
    return False
