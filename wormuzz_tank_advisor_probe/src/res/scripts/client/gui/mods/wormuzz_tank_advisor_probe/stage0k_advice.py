# -*- coding: utf-8 -*-
"""Stage 0K-B — read-only consumables decision contract (no final user advice)."""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

# Static audit (WG 2.3.1): no mutation-free mayInstall for candidates.
# Universal categories: repair_kit, med_kit, fire_extinguisher.
# Nation/vehicle-bound: food, fuel, builtin repair — only proven via installed item.
# Candidate compatibility without install proof → unknown (never confident alt).

SAFE_REASON_CODES = frozenset((
    u'empty_slot_detected',
    u'repair_coverage_missing',
    u'med_coverage_missing',
    u'fire_protection_optional',
    u'food_specialization_preserved',
    u'fuel_specialization_preserved',
    u'builtin_repair_preserved',
    u'balanced_profile_confirmed',
    u'compatibility_unproven',
    u'repair_coverage_present',
    u'med_coverage_present',
    u'fire_protection_present',
    u'performance_support_present',
    u'mobility_support_present',
    u'incomplete_setup',
    u'redundant_repair',
    u'unknown_consumable',
    u'insufficient_consumables_data',
    u'specialized_performance',
    u'specialized_mobility',
    u'builtin_supported',
    u'mixed_profile',
    u'firefighting_learned',
    u'firefighting_learning',
    u'alt_balanced_safe',
    u'alt_performance_focused',
    u'alt_mobility_focused',
    u'skipped_food_unproven',
    u'skipped_fuel_unproven',
    u'keep_installed',
    u'review_unknown',
    u'slot_empty',
))

_PII_MARKERS = (u'@', u'http://', u'https://', u'www.')
_FORBIDDEN_TOKENS = (
    u'install', u'remove', u'swap', u'buy', u'sell',
    u'setinstalled', u'setconsumables', u'mayinstall',
    u'recommend', u'advice', u'купить', u'поставить', u'заменить', u'снять',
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


def _items_from_consumables(model):
    if not isinstance(model, dict):
        return []
    items = model.get(u'items') or []
    out = []
    for it in items:
        if isinstance(it, dict):
            out.append(it)
    return out


def count_firefighting(crew_model):
    """
    Count crew skills with id firefighting (WG RADIOMAN_SKILLS).
    Returns (learned_count, learning_count).
    """
    learned = 0
    learning = 0
    if not isinstance(crew_model, dict):
        return 0, 0
    for m in crew_model.get(u'members') or []:
        if not isinstance(m, dict):
            continue
        for sk in m.get(u'skills') or []:
            if not isinstance(sk, dict):
                continue
            sid = _as_text(sk.get(u'skill_id')).lower().replace(u'_', u'')
            if sid != u'firefighting':
                continue
            st = _as_text(sk.get(u'state')).lower()
            if st == u'learned':
                learned += 1
            elif st == u'learning':
                learning += 1
    return learned, learning


def _cats(items):
    return [_as_text(it.get(u'category')) for it in items]


def _has_cat(items, cat):
    return cat in _cats(items)


def _has_builtin_repair(items):
    for it in items:
        if it.get(u'category') == u'repair_kit' and it.get(u'variant') == u'builtin':
            return True
    return False


def _has_any_repair(items):
    return _has_cat(items, u'repair_kit')


def _repair_count(items):
    return sum(1 for it in items if it.get(u'category') == u'repair_kit')


def build_needs(consumables, crew_model=None):
    items = _items_from_consumables(consumables)
    empty = 0
    slots = 0
    status_model = u'ok'
    if isinstance(consumables, dict):
        try:
            empty = int(consumables.get(u'empty_count') or 0)
        except Exception:
            empty = 0
        try:
            slots = int(consumables.get(u'slots_count') or 0)
        except Exception:
            slots = 0
        status_model = consumables.get(u'status') or u'ok'

    unknown_items = [it for it in items if it.get(u'category') == u'unknown']
    ff_learned, ff_learning = count_firefighting(crew_model)

    needs = []

    # repair
    if _has_any_repair(items):
        ev = [u'repair_kit_installed']
        if _has_builtin_repair(items):
            ev.append(u'builtin_repairkit')
        needs.append({
            u'need': u'repair_coverage', u'priority': u'high', u'status': u'covered',
            u'evidence': ev, u'confidence': u'confirmed',
        })
    else:
        needs.append({
            u'need': u'repair_coverage', u'priority': u'high', u'status': u'missing',
            u'evidence': [u'no_repair_kit'], u'confidence': u'confirmed',
        })

    # med
    if _has_cat(items, u'med_kit'):
        needs.append({
            u'need': u'crew_recovery', u'priority': u'high', u'status': u'covered',
            u'evidence': [u'med_kit_installed'], u'confidence': u'confirmed',
        })
    else:
        needs.append({
            u'need': u'crew_recovery', u'priority': u'high', u'status': u'missing',
            u'evidence': [u'no_med_kit'], u'confidence': u'confirmed',
        })

    # fire
    has_fe = _has_cat(items, u'fire_extinguisher')
    has_food = _has_cat(items, u'food')
    has_fuel = _has_cat(items, u'fuel')
    if has_fe:
        needs.append({
            u'need': u'fire_protection', u'priority': u'high', u'status': u'covered',
            u'evidence': [u'fire_extinguisher_installed'], u'confidence': u'confirmed',
        })
    else:
        pri = u'high'
        ev = [u'no_fire_extinguisher']
        conf = u'confirmed'
        st = u'missing'
        if has_food or has_fuel:
            # specialized — FE optional, not automatic fail
            pri = u'medium'
            st = u'not_applicable'
            ev.append(u'specialization_without_fe')
        if ff_learned > 0:
            pri = u'low' if pri == u'high' else pri
            if pri == u'medium':
                pri = u'low'
            ev.append(u'firefighting_learned')
            conf = u'partial'
            # still not not_applicable solely from skill if was missing without specialization
            if st == u'missing':
                st = u'missing'
                pri = u'medium' if ff_learned else pri
                if ff_learned:
                    pri = u'low'
        if ff_learning > 0 and ff_learned == 0:
            ev.append(u'firefighting_learning')
            conf = u'partial'
            if pri == u'high':
                pri = u'medium'
        needs.append({
            u'need': u'fire_protection', u'priority': pri, u'status': st,
            u'evidence': ev, u'confidence': conf,
        })

    # performance / mobility
    if has_food:
        needs.append({
            u'need': u'performance_support', u'priority': u'medium', u'status': u'covered',
            u'evidence': [u'food_installed'], u'confidence': u'confirmed',
        })
    else:
        needs.append({
            u'need': u'performance_support', u'priority': u'low', u'status': u'not_applicable',
            u'evidence': [u'food_not_installed'], u'confidence': u'confirmed',
        })
    if has_fuel:
        needs.append({
            u'need': u'mobility_support', u'priority': u'medium', u'status': u'covered',
            u'evidence': [u'fuel_installed'], u'confidence': u'confirmed',
        })
    else:
        needs.append({
            u'need': u'mobility_support', u'priority': u'low', u'status': u'not_applicable',
            u'evidence': [u'fuel_not_installed'], u'confidence': u'confirmed',
        })

    # redundancy
    if _repair_count(items) > 1:
        needs.append({
            u'need': u'redundancy', u'priority': u'low', u'status': u'partial',
            u'evidence': [u'duplicate_repair'], u'confidence': u'confirmed',
        })
    else:
        needs.append({
            u'need': u'redundancy', u'priority': u'low', u'status': u'not_applicable',
            u'evidence': [u'no_duplicate_repair'], u'confidence': u'confirmed',
        })

    # empty
    if empty > 0 or status_model == u'empty':
        needs.append({
            u'need': u'empty_slot_fill', u'priority': u'high', u'status': u'missing',
            u'evidence': [u'empty_slot_detected'], u'confidence': u'confirmed',
        })
    else:
        needs.append({
            u'need': u'empty_slot_fill', u'priority': u'low', u'status': u'covered',
            u'evidence': [u'no_empty_slots'], u'confidence': u'confirmed',
        })

    if unknown_items:
        # mark via evidence on a synthetic note — handled in profile
        pass
    return needs, ff_learned, ff_learning, unknown_items


def detect_current_profile(items, needs, consumables):
    empty = 0
    status_model = u'ok'
    if isinstance(consumables, dict):
        try:
            empty = int(consumables.get(u'empty_count') or 0)
        except Exception:
            empty = 0
        status_model = consumables.get(u'status') or u'ok'

    reasons = []
    has_repair = _has_any_repair(items)
    has_med = _has_cat(items, u'med_kit')
    has_fe = _has_cat(items, u'fire_extinguisher')
    has_food = _has_cat(items, u'food')
    has_fuel = _has_cat(items, u'fuel')
    has_builtin = _has_builtin_repair(items)
    unknown = any(it.get(u'category') == u'unknown' for it in items)

    if unknown and not (has_repair or has_med or has_fe or has_food or has_fuel):
        return u'insufficient_data', u'unknown', [u'unknown_consumable', u'insufficient_consumables_data']

    if empty > 0 or status_model == u'empty' or (not has_repair) or (not has_med):
        reasons.append(u'incomplete_setup')
        if empty > 0:
            reasons.append(u'empty_slot_detected')
        if not has_repair:
            reasons.append(u'repair_coverage_missing')
        if not has_med:
            reasons.append(u'med_coverage_missing')
        return u'incomplete', u'confirmed', reasons

    if has_repair and has_med and has_fe and not has_food and not has_fuel:
        reasons.append(u'balanced_profile_confirmed')
        return u'balanced_safe', u'confirmed', reasons

    if has_repair and has_med and has_food and not has_fe and not has_fuel:
        reasons.extend([u'specialized_performance', u'food_specialization_preserved'])
        if has_builtin:
            reasons.append(u'builtin_supported')
            return u'builtin_supported', u'confirmed', reasons
        return u'specialized_performance', u'confirmed', reasons

    if has_repair and has_med and has_fuel and not has_fe and not has_food:
        reasons.extend([u'specialized_mobility', u'fuel_specialization_preserved'])
        if has_builtin:
            reasons.append(u'builtin_supported')
            return u'builtin_supported', u'confirmed', reasons
        return u'specialized_mobility', u'confirmed', reasons

    if has_builtin and has_med and (has_fe or has_food or has_fuel):
        reasons.append(u'builtin_supported')
        reasons.append(u'builtin_repair_preserved')
        return u'builtin_supported', u'confirmed', reasons

    if _repair_count(items) > 1 and (not has_med or not has_fe):
        reasons.append(u'redundant_repair')
        return u'redundant', u'partial', reasons

    if unknown:
        reasons.append(u'unknown_consumable')
        return u'mixed', u'partial', reasons

    reasons.append(u'mixed_profile')
    return u'mixed', u'partial', reasons


def _alt(
    alt_id, categories, improves, tradeoffs, changes, reasons,
    preserves_builtin=False, compatibility=u'unknown', confidence=u'partial',
):
    return {
        u'id': alt_id,
        u'categories': list(categories),
        u'compatibility_status': compatibility,
        u'confidence': confidence,
        u'preserves_builtin': bool(preserves_builtin),
        u'availability_status': u'unknown',
        u'improves_needs': list(improves),
        u'tradeoffs': list(tradeoffs),
        u'changes': list(changes),
        u'reason_codes': _dedupe(reasons),
    }


def build_alternatives(items, needs, current_profile, has_food_installed, has_fuel_installed):
    """Only confident alts when categories are universal or proven installed."""
    alts = []
    skipped = []
    has_builtin = _has_builtin_repair(items)
    need_map = dict((n[u'need'], n) for n in needs if isinstance(n, dict))

    def missing(nid):
        n = need_map.get(nid) or {}
        return n.get(u'status') == u'missing'

    # repair slot category for profiles
    repair_cat = u'repair_kit'
    # balanced_safe — universal categories only
    cats_bal = [repair_cat, u'med_kit', u'fire_extinguisher']
    if current_profile != u'balanced_safe':
        improves = []
        if missing(u'repair_coverage'):
            improves.append(u'repair_coverage')
        if missing(u'crew_recovery'):
            improves.append(u'crew_recovery')
        if missing(u'fire_protection') or need_map.get(u'fire_protection', {}).get(u'status') == u'not_applicable':
            # offering FE as diagnostic alternative when specialized
            if need_map.get(u'fire_protection', {}).get(u'status') in (u'missing', u'not_applicable'):
                if u'fire_protection' not in improves:
                    improves.append(u'fire_protection')
        if missing(u'empty_slot_fill'):
            improves.append(u'empty_slot_fill')
        if improves or current_profile in (u'incomplete', u'specialized_performance', u'specialized_mobility', u'mixed', u'builtin_supported'):
            changes = []
            if has_food_installed:
                changes.append(u'food_to_fire_extinguisher')
            if has_fuel_installed:
                changes.append(u'fuel_to_fire_extinguisher')
            if missing(u'repair_coverage') and not has_builtin:
                changes.append(u'add_repair_kit')
            if missing(u'crew_recovery'):
                changes.append(u'add_med_kit')
            if missing(u'empty_slot_fill'):
                changes.append(u'fill_empty_slot')
            # Don't suggest replacing builtin with normal repair
            trade = []
            if has_food_installed:
                trade.append(u'lose_performance_support')
            if has_fuel_installed:
                trade.append(u'lose_mobility_support')
            alts.append(_alt(
                u'balanced_safe', cats_bal, improves, trade, changes,
                [u'alt_balanced_safe', u'balanced_profile_confirmed'],
                preserves_builtin=has_builtin,
                compatibility=u'compatible',  # universal trio
                confidence=u'confirmed',
            ))

    # performance_focused — only if food already proven on this vehicle
    if has_food_installed:
        if current_profile != u'specialized_performance':
            cats = [repair_cat, u'med_kit', u'food']
            improves = []
            if missing(u'performance_support'):
                improves.append(u'performance_support')
            if missing(u'empty_slot_fill'):
                improves.append(u'empty_slot_fill')
            alts.append(_alt(
                u'performance_focused', cats, improves or [u'performance_support'],
                [u'no_fire_extinguisher'], [u'keep_food'],
                [u'alt_performance_focused', u'food_specialization_preserved'],
                preserves_builtin=has_builtin,
                compatibility=u'compatible',  # food installed ⇒ proven
                confidence=u'confirmed',
            ))
    else:
        skipped.append(u'skipped_food_unproven')

    # mobility_focused — only if fuel installed
    if has_fuel_installed:
        if current_profile != u'specialized_mobility':
            cats = [repair_cat, u'med_kit', u'fuel']
            improves = []
            if missing(u'mobility_support'):
                improves.append(u'mobility_support')
            if missing(u'empty_slot_fill'):
                improves.append(u'empty_slot_fill')
            alts.append(_alt(
                u'mobility_focused', cats, improves or [u'mobility_support'],
                [u'no_fire_extinguisher'], [u'keep_fuel'],
                [u'alt_mobility_focused', u'fuel_specialization_preserved'],
                preserves_builtin=has_builtin,
                compatibility=u'compatible',
                confidence=u'confirmed',
            ))
    else:
        skipped.append(u'skipped_fuel_unproven')

    # dedupe by frozenset of categories
    uniq = []
    seen_sets = set()
    for a in alts:
        key = frozenset(a[u'categories'])
        if len(a[u'categories']) != 3:
            continue
        if len(key) != 3:
            continue
        if a[u'compatibility_status'] not in (u'compatible',):
            continue
        if a[u'confidence'] not in (u'confirmed', u'partial'):
            continue
        # unknown confidence alts already excluded
        if key in seen_sets:
            continue
        seen_sets.add(key)
        # installed availability if categories all covered by current items
        cur_cats = set(_cats(items))
        if key.issubset(cur_cats) or (
            u'repair_kit' in key and _has_any_repair(items)
            and u'med_kit' in key and _has_cat(items, u'med_kit')
            and (
                (u'fire_extinguisher' in key and _has_cat(items, u'fire_extinguisher'))
                or (u'food' in key and _has_cat(items, u'food'))
                or (u'fuel' in key and _has_cat(items, u'fuel'))
            )
        ):
            a[u'availability_status'] = u'installed'
        else:
            a[u'availability_status'] = u'unknown'
        # never owned
        uniq.append(a)
    return uniq[:3], skipped


def build_current_slot_actions(consumables, items, current_profile):
    rows = []
    slots = 0
    if isinstance(consumables, dict):
        try:
            slots = int(consumables.get(u'slots_count') or 0)
        except Exception:
            slots = 0
    by_slot = {}
    for it in items:
        try:
            by_slot[int(it.get(u'slot_index'))] = it
        except Exception:
            continue
    for i in range(slots):
        it = by_slot.get(i)
        if it is None:
            rows.append({
                u'slot_index': i, u'category': u'empty', u'variant': u'empty',
                u'action': u'empty', u'reason': u'slot_empty',
            })
            continue
        cat = it.get(u'category') or u'unknown'
        var = it.get(u'variant') or u'unknown'
        action = u'keep'
        reason = u'keep_installed'
        if cat == u'unknown':
            action = u'review'
            reason = u'review_unknown'
        elif cat == u'repair_kit' and var == u'builtin':
            reason = u'builtin_repair_preserved'
        elif cat == u'food':
            reason = u'food_specialization_preserved'
        elif cat == u'fuel':
            reason = u'fuel_specialization_preserved'
        rows.append({
            u'slot_index': i, u'category': cat, u'variant': var,
            u'action': action, u'reason': reason,
        })
    return rows


def build_consumables_advice(ctx):
    """
    ctx: consumables (0K-A model), crew_model (optional), setup_advice (ignored for win_rate),
         vehicle_fit (ignored for direct profile), vehicle_class (ignored for auto FE/fuel).
    """
    if not isinstance(ctx, dict):
        return {
            u'status': u'error',
            u'current_profile': u'insufficient_data',
            u'confidence': u'unknown',
            u'slots': 0, u'occupied': 0, u'empty': 0,
            u'covered_needs': [], u'missing_needs': [],
            u'specialization': u'none',
            u'alternatives': [], u'reason_codes': [u'bad_context'],
            u'needs': [], u'current_slots': [],
            u'no_final_user_advice': True,
        }
    consumables = ctx.get(u'consumables')
    if not isinstance(consumables, dict):
        return {
            u'status': u'insufficient_data',
            u'current_profile': u'insufficient_data',
            u'confidence': u'unknown',
            u'slots': 0, u'occupied': 0, u'empty': 0,
            u'covered_needs': [], u'missing_needs': [],
            u'specialization': u'none',
            u'alternatives': [], u'reason_codes': [u'insufficient_consumables_data'],
            u'needs': [], u'current_slots': [],
            u'no_final_user_advice': True,
        }

    items = _items_from_consumables(consumables)
    needs, ff_learned, ff_learning, unknown_items = build_needs(
        consumables, ctx.get(u'crew_model'),
    )
    profile, conf, reasons = detect_current_profile(items, needs, consumables)
    if ff_learned:
        reasons.append(u'firefighting_learned')
    if ff_learning:
        reasons.append(u'firefighting_learning')
    if _has_builtin_repair(items):
        reasons.append(u'builtin_repair_preserved')

    has_food = _has_cat(items, u'food')
    has_fuel = _has_cat(items, u'fuel')
    alts, skipped = build_alternatives(
        items, needs, profile, has_food, has_fuel,
    )
    reasons.extend(skipped)

    covered = [n[u'need'] for n in needs if n.get(u'status') == u'covered']
    missing = [n[u'need'] for n in needs if n.get(u'status') == u'missing']

    specialization = u'none'
    if profile == u'specialized_performance':
        specialization = u'performance'
    elif profile == u'specialized_mobility':
        specialization = u'mobility'
    elif profile == u'builtin_supported':
        if has_food:
            specialization = u'performance'
        elif has_fuel:
            specialization = u'mobility'
        else:
            specialization = u'builtin'

    try:
        slots = int(consumables.get(u'slots_count') or 0)
        occ = int(consumables.get(u'occupied_count') or 0)
        empty = int(consumables.get(u'empty_count') or 0)
    except Exception:
        slots = occ = empty = 0

    if consumables.get(u'status') in (u'error',):
        status = u'error'
    elif profile == u'insufficient_data' or (unknown_items and profile == u'mixed'):
        status = u'insufficient_data' if profile == u'insufficient_data' else u'partial'
    elif profile == u'incomplete':
        status = u'partial'
    else:
        status = u'ok'

    if unknown_items and status == u'ok':
        status = u'partial'
        reasons.append(u'unknown_consumable')

    current_slots = build_current_slot_actions(consumables, items, profile)

    return {
        u'status': status,
        u'current_profile': profile,
        u'confidence': conf,
        u'slots': slots,
        u'occupied': occ,
        u'empty': empty,
        u'covered_needs': covered,
        u'missing_needs': missing,
        u'specialization': specialization,
        u'alternatives': alts,
        u'reason_codes': _dedupe(reasons),
        u'needs': needs,
        u'current_slots': current_slots,
        u'no_final_user_advice': True,
        u'read_only': True,
    }


def format_stage0k_advice_log_lines(model):
    lines = []
    if not isinstance(model, dict):
        lines.append(
            u'consumables_advice_summary status=insufficient_data current_profile=insufficient_data '
            u'confidence=unknown slots=0 occupied=0 empty=0 alternatives=0 reason=no_model'
        )
        lines.append(
            u'consumables_advice_provenance deterministic=yes ai=no network=no read_only=yes '
            u'inventory_read=no mutation=no final_user_advice=no'
        )
        return lines
    reason = u','.join([_as_text(x) for x in (model.get(u'reason_codes') or [])[:8]])
    lines.append(
        u'consumables_advice_summary status=%s current_profile=%s confidence=%s '
        u'slots=%s occupied=%s empty=%s alternatives=%s reason=%s' % (
            model.get(u'status'),
            model.get(u'current_profile'),
            model.get(u'confidence'),
            model.get(u'slots'),
            model.get(u'occupied'),
            model.get(u'empty'),
            len(model.get(u'alternatives') or []),
            reason[:96],
        )
    )
    for n in model.get(u'needs') or []:
        if not isinstance(n, dict):
            continue
        ev = u','.join([_as_text(x) for x in (n.get(u'evidence') or [])[:4]])
        lines.append(
            u'consumables_need name=%s priority=%s status=%s evidence=%s confidence=%s' % (
                n.get(u'need'), n.get(u'priority'), n.get(u'status'),
                ev[:64], n.get(u'confidence'),
            )
        )
    for it in model.get(u'current_slots') or []:
        if not isinstance(it, dict):
            continue
        lines.append(
            u'consumables_current slot=%s category=%s variant=%s action=%s reason=%s' % (
                it.get(u'slot_index'), it.get(u'category'), it.get(u'variant'),
                it.get(u'action'), it.get(u'reason'),
            )
        )
    for a in model.get(u'alternatives') or []:
        if not isinstance(a, dict):
            continue
        lines.append(
            u'consumables_alternative id=%s categories=%s compatibility=%s confidence=%s '
            u'preserves_builtin=%s availability=%s improves=%s tradeoffs=%s changes=%s reason=%s' % (
                a.get(u'id'),
                u','.join(a.get(u'categories') or []),
                a.get(u'compatibility_status'),
                a.get(u'confidence'),
                u'yes' if a.get(u'preserves_builtin') else u'no',
                a.get(u'availability_status'),
                u','.join(a.get(u'improves_needs') or [])[:48],
                u','.join(a.get(u'tradeoffs') or [])[:32],
                u','.join(a.get(u'changes') or [])[:48],
                u','.join(a.get(u'reason_codes') or [])[:64],
            )
        )
    lines.append(
        u'consumables_advice_provenance deterministic=yes ai=no network=no read_only=yes '
        u'inventory_read=no mutation=no final_user_advice=no'
    )
    return lines


def log_has_pii(text):
    s = _as_text(text).lower()
    for m in _PII_MARKERS:
        if m in s:
            return True
    return False


def log_has_forbidden(text):
    s = _as_text(text).lower()
    for phrase in (u'купить', u'поставить', u'заменить', u'снять'):
        if phrase in s:
            return True
    parts = []
    cur = []
    for ch in s:
        if (u'a' <= ch <= u'z') or (u'0' <= ch <= u'9') or ch == u'_':
            cur.append(ch)
        else:
            if cur:
                parts.append(u''.join(cur))
                cur = []
    if cur:
        parts.append(u''.join(cur))
    for p in parts:
        if p in _FORBIDDEN_TOKENS:
            return True
        # allowlist structured reason codes containing substrings
        if p in SAFE_REASON_CODES or p.startswith(u'consumables_'):
            continue
        for seg in p.split(u'_'):
            if seg in _FORBIDDEN_TOKENS:
                # reason codes like repair_coverage_missing are fine as whole
                if p in SAFE_REASON_CODES:
                    continue
                # token "remove" inside removed — use whole token only for mutators
                if seg in (u'install', u'remove', u'buy', u'sell', u'swap'):
                    return True
    return False
