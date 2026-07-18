# -*- coding: utf-8 -*-
"""Stage 0E — post-progression (field modernization) read-only model (pure)."""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

# Client proof (WG 2.3.1 / post_progression_common.PAIR_TYPES):
#   NOT_SET=0, FIRST=1, SECOND=2
# MultiModsItem: _IDX_TO_PAIR_TYPE = {0: FIRST, 1: SECOND}
# getInnerPairType(modID) → PAIR_TYPES; getPurchasedID() → selected action id or None.
# Probe exposes FIRST→left, SECOND→right (official pair slots, not UI layout guess).
PAIR_TYPE_NOT_SET = 0
PAIR_TYPE_FIRST = 1
PAIR_TYPE_SECOND = 2

SIDE_LEFT = u'left'
SIDE_RIGHT = u'right'
SIDE_NONE = u'none'
SIDE_UNKNOWN = u'unknown'

UNLOCK_LOCKED = u'locked'
UNLOCK_AVAILABLE = u'available'
UNLOCK_UNKNOWN = u'unknown'

PP_STATUS_OK = u'ok'
PP_STATUS_PARTIAL = u'partial'
PP_STATUS_UNAVAILABLE = u'unavailable'
PP_STATUS_ERROR = u'error'

KIND_PAIR = u'pair'
KIND_SINGLE = u'single'
KIND_UNKNOWN = u'unknown'

_FORBIDDEN_PP_MUTATORS = (
    u'purchasepostprogressionpair',
    u'discardpostprogressionpairs',
    u'setpair',
    u'removepair',
    u'buy',
    u'purchase',
    u'unlock',
    u'install',
)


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


def _enum_name(v):
    if v is None:
        return None
    name = getattr(v, 'name', None)
    if name is not None:
        return _as_text(name).upper()
    # Enum.value may be int
    return None


def side_from_pair_type(pair_type):
    """
    Map PAIR_TYPES → selected_side.
    Accepts enum (name FIRST/SECOND), int 0/1/2, or str.
    """
    if pair_type is None:
        return SIDE_NONE, u'pair_type_none'
    name = _enum_name(pair_type)
    if name == u'FIRST':
        return SIDE_LEFT, u'PAIR_TYPES.FIRST'
    if name == u'SECOND':
        return SIDE_RIGHT, u'PAIR_TYPES.SECOND'
    if name == u'NOT_SET':
        return SIDE_NONE, u'PAIR_TYPES.NOT_SET'
    try:
        if isinstance(pair_type, bool):
            return SIDE_UNKNOWN, u'bool_not_pair_type'
        iv = int(pair_type)
    except Exception:
        s = _as_text(pair_type).lower()
        if s in (u'first', u'1', u'left'):
            return SIDE_LEFT, u'str_first'
        if s in (u'second', u'2', u'right'):
            return SIDE_RIGHT, u'str_second'
        if s in (u'not_set', u'0', u'none', u''):
            return SIDE_NONE, u'str_not_set'
        return SIDE_UNKNOWN, u'unmapped_pair_type'
    if iv == PAIR_TYPE_FIRST:
        return SIDE_LEFT, u'int_FIRST'
    if iv == PAIR_TYPE_SECOND:
        return SIDE_RIGHT, u'int_SECOND'
    if iv == PAIR_TYPE_NOT_SET:
        return SIDE_NONE, u'int_NOT_SET'
    return SIDE_UNKNOWN, u'unmapped_pair_type_int'


def side_from_child_index(idx):
    """Fallback when getInnerPairType unavailable: idx0=FIRST, idx1=SECOND (client fill order)."""
    if idx is None:
        return SIDE_UNKNOWN, u'no_index'
    try:
        if isinstance(idx, bool):
            return SIDE_UNKNOWN, u'bool_index'
        i = int(idx)
    except Exception:
        return SIDE_UNKNOWN, u'bad_index'
    if i == 0:
        return SIDE_LEFT, u'child_index_0_FIRST'
    if i == 1:
        return SIDE_RIGHT, u'child_index_1_SECOND'
    return SIDE_UNKNOWN, u'child_index_out_of_pair'


def normalize_unlock_state(is_locked=None, is_unlocked=None, is_received=None,
                           is_restricted=None, state_name=None):
    """
    Availability of the step (not the selected side).
    locked ≠ selected. False/0 are real values, not unknown.
    """
    sn = _as_text(state_name).lower()
    if sn in (u'locked', u'restricted'):
        return UNLOCK_LOCKED, u'step_state_%s' % sn
    if sn in (u'unlocked', u'received'):
        return UNLOCK_AVAILABLE, u'step_state_%s' % sn
    if is_restricted is True:
        return UNLOCK_LOCKED, u'isRestricted'
    if is_locked is True:
        return UNLOCK_LOCKED, u'isLocked'
    if is_received is True or is_unlocked is True:
        return UNLOCK_AVAILABLE, u'received_or_unlocked'
    if is_locked is False and is_unlocked is False and is_received is False:
        # explicit all-false without state name → treat as locked/unavailable
        return UNLOCK_LOCKED, u'explicit_not_open'
    if is_locked is False or is_unlocked is False or is_received is False:
        # partial negatives without positive available signal
        if is_unlocked is False and is_received is False:
            return UNLOCK_LOCKED, u'not_unlocked'
    return UNLOCK_UNKNOWN, u'unlock_api_insufficient'


def build_pair_record(
    pair_id=None,
    left_action_id=None,
    right_action_id=None,
    selected_action_id=None,
    selected_side=SIDE_UNKNOWN,
    unlock_state=UNLOCK_UNKNOWN,
    reason=u'',
    pair_index=None,
    pair_type_proof=None,
):
    side = selected_side
    if side not in (SIDE_LEFT, SIDE_RIGHT, SIDE_NONE, SIDE_UNKNOWN):
        side = SIDE_UNKNOWN
    unlock = unlock_state
    if unlock not in (UNLOCK_LOCKED, UNLOCK_AVAILABLE, UNLOCK_UNKNOWN):
        unlock = UNLOCK_UNKNOWN
    return {
        u'pair_id': pair_id,
        u'pair_index': pair_index,
        u'left_action_id': left_action_id,
        u'right_action_id': right_action_id,
        u'selected_action_id': selected_action_id,
        u'selected_side': side,
        u'unlock_state': unlock,
        u'pair_type_proof': pair_type_proof,
        u'reason': reason or u'',
    }


def build_step_record(
    step_index=None,
    step_id=None,
    kind=KIND_UNKNOWN,
    state=UNLOCK_UNKNOWN,
    selected_action_id=None,
    selected_side=None,
    reason=u'',
):
    return {
        u'step_index': step_index,
        u'step_id': step_id,
        u'kind': kind if kind in (KIND_PAIR, KIND_SINGLE, KIND_UNKNOWN) else KIND_UNKNOWN,
        u'state': state,
        u'selected_action_id': selected_action_id,
        u'selected_side': selected_side,
        u'reason': reason or u'',
    }


def classify_step_scalars(step_data):
    """
    Pure classification from extracted scalars (no client objects).
    step_data keys:
      step_index, step_id,
      is_multi, is_locked, is_unlocked, is_received, is_restricted, state_name,
      purchased_id, purchased_idx, pair_type (from getInnerPairType),
      left_action_id, right_action_id, child_ids (list),
      step_error (optional)
    """
    if not isinstance(step_data, dict):
        return None, build_step_record(reason=u'bad_step_data')

    idx = step_data.get(u'step_index')
    step_id = step_data.get(u'step_id')
    if step_data.get(u'step_error'):
        st = build_step_record(
            idx, step_id, KIND_UNKNOWN, UNLOCK_UNKNOWN, reason=u'step_error:%s' % step_data[u'step_error'],
        )
        return None, st

    unlock, unlock_reason = normalize_unlock_state(
        is_locked=step_data.get(u'is_locked'),
        is_unlocked=step_data.get(u'is_unlocked'),
        is_received=step_data.get(u'is_received'),
        is_restricted=step_data.get(u'is_restricted'),
        state_name=step_data.get(u'state_name'),
    )

    is_multi = step_data.get(u'is_multi')
    if is_multi is True:
        kind = KIND_PAIR
    elif is_multi is False:
        kind = KIND_SINGLE
    else:
        kind = KIND_UNKNOWN

    if kind == KIND_SINGLE:
        # single / feature: no left/right; received ⇒ selected_action_id if known
        sel_id = step_data.get(u'action_id')
        if unlock == UNLOCK_LOCKED:
            st = build_step_record(
                idx, step_id, KIND_SINGLE, unlock, None, SIDE_NONE,
                reason=unlock_reason,
            )
            return None, st
        if unlock == UNLOCK_AVAILABLE and step_data.get(u'is_received') is True:
            st = build_step_record(
                idx, step_id, KIND_SINGLE, unlock, sel_id, SIDE_NONE,
                reason=u'single_received',
            )
            return None, st
        if unlock == UNLOCK_AVAILABLE:
            st = build_step_record(
                idx, step_id, KIND_SINGLE, unlock, None, SIDE_NONE,
                reason=u'single_available',
            )
            return None, st
        st = build_step_record(
            idx, step_id, KIND_SINGLE, unlock, None, SIDE_NONE,
            reason=unlock_reason,
        )
        return None, st

    if kind != KIND_PAIR:
        st = build_step_record(idx, step_id, kind, unlock, reason=u'kind_unknown')
        return None, st

    # pair
    left_id = step_data.get(u'left_action_id')
    right_id = step_data.get(u'right_action_id')
    purchased = step_data.get(u'purchased_id')
    pair_type = step_data.get(u'pair_type')
    purchased_idx = step_data.get(u'purchased_idx')

    selected_side = SIDE_NONE
    selected_id = None
    proof = None
    reason = unlock_reason

    if unlock == UNLOCK_LOCKED:
        # locked is availability; do not invent a side
        pair = build_pair_record(
            pair_id=step_id, left_action_id=left_id, right_action_id=right_id,
            selected_action_id=None, selected_side=SIDE_NONE,
            unlock_state=UNLOCK_LOCKED, reason=unlock_reason,
            pair_index=step_data.get(u'pair_index'),
        )
        st = build_step_record(
            idx, step_id, KIND_PAIR, unlock, None, SIDE_NONE, reason=unlock_reason,
        )
        return pair, st

    # selection
    if purchased is not None:
        selected_id = purchased
        if pair_type is not None:
            selected_side, proof = side_from_pair_type(pair_type)
            reason = u'getPurchasedID+getInnerPairType'
        elif purchased_idx is not None and purchased_idx != -1:
            selected_side, proof = side_from_child_index(purchased_idx)
            reason = u'getPurchasedID+getPurchasedIdx'
        elif left_id is not None and purchased == left_id:
            selected_side, proof = SIDE_LEFT, u'purchased_matches_left_id'
            reason = u'getPurchasedID+left_id'
        elif right_id is not None and purchased == right_id:
            selected_side, proof = SIDE_RIGHT, u'purchased_matches_right_id'
            reason = u'getPurchasedID+right_id'
        else:
            selected_side, proof = SIDE_UNKNOWN, u'purchased_id_unmapped'
            reason = u'getPurchasedID_unknown_side'
    else:
        # None means API reported no purchase (getPurchasedID returned None)
        if step_data.get(u'purchased_known') is True:
            selected_side = SIDE_NONE
            reason = u'unlocked_no_purchase'
        elif unlock == UNLOCK_AVAILABLE:
            selected_side = SIDE_NONE
            reason = u'unlocked_no_purchase'
        else:
            selected_side = SIDE_UNKNOWN
            reason = u'purchase_unknown'

    # zero/False must not become unknown for ids
    pair = build_pair_record(
        pair_id=step_id,
        left_action_id=left_id,
        right_action_id=right_id,
        selected_action_id=selected_id,
        selected_side=selected_side,
        unlock_state=unlock,
        reason=reason,
        pair_index=step_data.get(u'pair_index'),
        pair_type_proof=proof,
    )
    st = build_step_record(
        idx, step_id, KIND_PAIR, unlock, selected_id, selected_side, reason=reason,
    )
    return pair, st


def build_post_progression_model(step_datas, present=True, error=None):
    """
    step_datas: list of scalar dicts from runtime.
    Returns normalized post_progression structure.
    """
    if error:
        return {
            u'status': PP_STATUS_ERROR,
            u'steps_count': 0,
            u'pairs_count': 0,
            u'pairs': [],
            u'steps': [],
            u'reason': _as_text(error)[:96],
        }
    if not present:
        return {
            u'status': PP_STATUS_UNAVAILABLE,
            u'steps_count': 0,
            u'pairs_count': 0,
            u'pairs': [],
            u'steps': [],
            u'reason': u'postProgression_missing',
        }
    if step_datas is None:
        return {
            u'status': PP_STATUS_PARTIAL,
            u'steps_count': 0,
            u'pairs_count': 0,
            u'pairs': [],
            u'steps': [],
            u'reason': u'steps_unreadable',
        }

    pairs = []
    steps = []
    pair_i = 0
    any_error = False
    any_unknown = False
    for sd in list(step_datas or []):
        try:
            if not isinstance(sd, dict):
                any_error = True
                steps.append(build_step_record(reason=u'non_dict_step'))
                continue
            if sd.get(u'is_multi') is True:
                pair_i += 1
                sd = dict(sd)
                sd[u'pair_index'] = pair_i
            pair, step = classify_step_scalars(sd)
            steps.append(step)
            if pair is not None:
                pairs.append(pair)
            if step.get(u'state') == UNLOCK_UNKNOWN or (
                pair and pair.get(u'selected_side') == SIDE_UNKNOWN
            ):
                any_unknown = True
            if sd.get(u'step_error'):
                any_error = True
        except Exception as ex:
            any_error = True
            steps.append(build_step_record(
                sd.get(u'step_index') if isinstance(sd, dict) else None,
                reason=u'classify_fail:%s' % ex,
            ))

    if any_error:
        status = PP_STATUS_PARTIAL
        reason = u'partial_step_errors'
    elif any_unknown:
        status = PP_STATUS_PARTIAL
        reason = u'partial_unknown'
    else:
        status = PP_STATUS_OK
        reason = u'ok'

    return {
        u'status': status,
        u'steps_count': len(steps),
        u'pairs_count': len(pairs),
        u'pairs': pairs,
        u'steps': steps,
        u'reason': reason,
    }


def legacy_selected_pairs(model):
    """Backward-compatible list for advisor/snapshot: idx/state/choice/mod_id/reason."""
    out = []
    if not isinstance(model, dict):
        return out
    for p in model.get(u'pairs') or []:
        if not isinstance(p, dict):
            continue
        unlock = p.get(u'unlock_state')
        side = p.get(u'selected_side')
        if unlock == UNLOCK_LOCKED:
            state = u'locked'
            choice = None
        elif side == SIDE_LEFT:
            state = u'left'
            choice = 1
        elif side == SIDE_RIGHT:
            state = u'right'
            choice = 2
        elif side == SIDE_NONE:
            state = u'none'
            choice = None
        else:
            state = u'unknown'
            choice = None
        out.append({
            u'idx': p.get(u'pair_index'),
            u'state': state,
            u'choice': choice,
            u'mod_id': p.get(u'selected_action_id'),
            u'reason': p.get(u'reason'),
        })
    return out


def format_stage0e_log_lines(model):
    lines = []
    if not isinstance(model, dict):
        lines.append(u'post_progression_summary status=unavailable steps=0 pairs=0')
        return lines
    lines.append(
        u'post_progression_summary status=%s steps=%s pairs=%s reason=%s' % (
            model.get(u'status') or u'unknown',
            model.get(u'steps_count'),
            model.get(u'pairs_count'),
            _as_text(model.get(u'reason'))[:64],
        )
    )
    for p in (model.get(u'pairs') or [])[:24]:
        if not isinstance(p, dict):
            continue
        lines.append(
            u'post_progression_pair index=%s pair_id=%s unlocked=%s selected_action_id=%s selected_side=%s left_id=%s right_id=%s reason=%s' % (
                p.get(u'pair_index'),
                p.get(u'pair_id'),
                p.get(u'unlock_state'),
                p.get(u'selected_action_id'),
                p.get(u'selected_side'),
                p.get(u'left_action_id'),
                p.get(u'right_action_id'),
                _as_text(p.get(u'reason'))[:48],
            )
        )
    for s in (model.get(u'steps') or [])[:32]:
        if not isinstance(s, dict):
            continue
        lines.append(
            u'post_progression_step index=%s step_id=%s kind=%s state=%s selected_action_id=%s selected_side=%s reason=%s' % (
                s.get(u'step_index'),
                s.get(u'step_id'),
                s.get(u'kind'),
                s.get(u'state'),
                s.get(u'selected_action_id'),
                s.get(u'selected_side'),
                _as_text(s.get(u'reason'))[:48],
            )
        )
    return lines


def is_forbidden_pp_mutator_name(name):
    n = _as_text(name).lower().replace(u'_', u'')
    for b in _FORBIDDEN_PP_MUTATORS:
        if n == b or n.endswith(b):
            # allow mayPurchase* checks
            if n.startswith(u'may'):
                return False
            return True
    return False
