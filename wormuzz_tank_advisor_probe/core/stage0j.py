# -*- coding: utf-8 -*-
"""
Stage 0J — deterministic equipment setup advice (read-only, no mutation, no UI).
No buy/install/remove. No AI/network. No final user advice text.
"""
from __future__ import print_function

import re

try:
    unicode
except NameError:
    unicode = str

try:
    from core.equipment import classify_equipment_item, classify_equipment_list
except Exception:
    try:
        from equipment import classify_equipment_item, classify_equipment_list
    except Exception:
        from .equipment import classify_equipment_item, classify_equipment_list

try:
    from core.stage0d import CANDIDATE_CATEGORIES, is_special_equipment_id
except Exception:
    try:
        from stage0d import CANDIDATE_CATEGORIES, is_special_equipment_id
    except Exception:
        from .stage0d import CANDIDATE_CATEGORIES, is_special_equipment_id

try:
    from core.advisor import THRESHOLDS as ADV_THRESHOLDS, detect_gun_traits
except Exception:
    try:
        from advisor import THRESHOLDS as ADV_THRESHOLDS, detect_gun_traits
    except Exception:
        from .advisor import THRESHOLDS as ADV_THRESHOLDS, detect_gun_traits

SETUP_THRESHOLDS = {
    u'long_reload': ADV_THRESHOLDS.get(u'long_reload', 18.0),
    u'slow_aim': ADV_THRESHOLDS.get(u'slow_aim', 2.8),
    u'high_dispersion_m': 0.42,
    u'max_presets': 3,
    u'preset_slots': 3,
}

# category → needs it supports when installed / recommended
CATEGORY_NEEDS = {
    u'rammer': (u'reload',),
    u'stabilizer': (u'gun_handling',),
    u'aiming_drives': (u'aiming_speed',),
    u'improved_aiming': (u'accuracy',),
    u'ventilation': (u'reload', u'gun_handling', u'aiming_speed'),  # soft balanced
    u'turbo': (u'mobility',),
    u'hardening': (u'survivability',),
    u'optics': (u'view_range', u'scouting_control'),
    u'exhaust': (u'concealment',),
    u'commander_vision': (u'scouting_control',),
    u'rotation_mechanism': (u'gun_handling', u'mobility'),
    u'improved_configuration': (u'module_protection',),
}

ALL_NEEDS = (
    u'reload', u'gun_handling', u'aiming_speed', u'accuracy', u'mobility',
    u'survivability', u'view_range', u'concealment', u'module_protection',
    u'scouting_control',
)

ARCHETYPES = (
    u'sniper', u'assault', u'support', u'scout', u'active_scout', u'passive_scout',
    u'brawler', u'mobile_support', u'universal', u'clip_support', u'unknown',
)

SCOUT_EQUIPMENT_CATEGORIES = (u'commander_vision', u'optics', u'exhaust')

# category → keep reason (never reuse ventilation reason for other cats)
CATEGORY_KEEP_REASON = {
    u'rammer': u'reload_need_rammer_compatible',
    u'stabilizer': u'gun_handling_need',
    u'aiming_drives': u'aiming_speed_need',
    u'improved_aiming': u'accuracy_need',
    u'ventilation': u'ventilation_supports_balanced',
    u'turbo': u'mobility_need',
    u'hardening': u'survivability_need',
    u'optics': u'view_range_need',
    u'exhaust': u'concealment_need',
    u'commander_vision': u'scouting_control_need',
    u'rotation_mechanism': u'gun_handling_mobility_need',
    u'improved_configuration': u'module_protection_need',
}

_PII_MARKERS = (
    u'accountdbid', u'databaseid', u'playerdbid', u'sessionid', u'token',
    u'nickname=', u'clandbname', u'realname',
)
# Imperative / UI advice phrases (substring OK — multi-word Russian).
_FORBIDDEN_PHRASES = (
    u'купи', u'поставь', u'сними', u'играй', u'не играй',
)
# Mutator / commerce verbs — whole lexical token or snake_case segment only.
# Must NOT match inside safe codes like duplicate_preset_removed (segment=removed).
_MUTATOR_WORDS = frozenset((
    u'remove', u'install', u'buy', u'sell', u'swap', u'setinstalled',
))
# Stable Stage 0J reason / limitation codes — never treated as free-text mutators.
SAFE_REASON_CODES = frozenset((
    u'duplicate_preset_removed',
    u'removed_by_dedupe',
    u'removal_note',
    u'slot_status_vehicle_only',
    u'class_unknown',
    u'matched_confirmed_needs_only',
    u'special_variant_preserved',
    u'category_candidates_only',
    u'category_keep_unknown',
    u'commander_name_unread',
    u'fewer_than_three_compatible_categories',
    u'role_focused_same_as_balanced',
    u'role_focused_skipped_unknown_archetype',
    u'role_focused_skipped_unknown_or_weak',
    u'balanced_preset',
    u'role_focused_preset',
    u'alternative_preset',
    u'explicit_alternative_not_correction',
    u'scout_setup_preserved',
    u'scout_alt_not_replacing_good_setup',
    u'scout_not_replaced_by_fit',
    u'fit_unknown_tank_traits_only',
    u'fit_mismatch_no_stat_promise',
    u'win_rate_ignored_for_equipment',
    u'no_auto_hardening_from_blocked',
    u'lt_vision_profile_possible',
    u'td_hit_inaccurate_partial',
    u'lt_class_without_scout_equipment',
    u'lt_class_only_insufficient',
    u'sniper_not_proven_by_class',
    u'assault_not_fully_proven',
    u'brawler_not_proven_by_class',
    u'specialized_not_bad',
    u'no_equipment_data',
    u'insufficient_proven_needs',
    u'installed_incompatible_inconsistency',
    u'bad_context',
    u'intra_clip_reload_unavailable',
    u'reload_need_rammer_compatible',
    u'gun_handling_need',
    u'aiming_speed_need',
    u'accuracy_need',
    u'ventilation_supports_balanced',
    u'mobility_need',
    u'survivability_need',
    u'view_range_need',
    u'concealment_need',
    u'scouting_control_need',
    u'gun_handling_mobility_need',
    u'module_protection_need',
))
_MUTATOR_MARKERS = (
    u'installoptionaldevice', u'mayinstalloptionaldevice',
    u'removeoptionaldevice', u'setinstalled', u'buyoptional',
)


def _as_text(v):
    if v is None:
        return u''
    try:
        if isinstance(v, unicode):
            return v
    except Exception:
        pass
    try:
        return unicode(v)
    except Exception:
        return u'%s' % v


def _safe_float(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        return float(v)
    except Exception:
        return None


def _safe_int(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        return int(v)
    except Exception:
        return None


def _dedupe(seq):
    out = []
    seen = set()
    for x in seq:
        if x in seen:
            continue
        seen.add(x)
        out.append(x)
    return out


def detect_equipment_variant(eq_id, name=None):
    """Normalize special variant from internal id; name is cautious fallback only."""
    key = _as_text(eq_id).lower().replace(u'_', u'').replace(u'-', u'')
    if key:
        if u'bounty' in key or u'bond' in key:
            return u'bond'
        if u'trophy' in key:
            return u'trophy'
        if u'experimental' in key:
            return u'experimental'
        if u'delux' in key or u'deluxe' in key:
            return u'improved'
        if u'modernized' in key or u'adjusted' in key:
            return u'improved'
        if is_special_equipment_id(eq_id):
            return u'special'
    # localized name fallback only when id did not classify
    nkey = _as_text(name).lower()
    if nkey:
        if u'трофейн' in nkey or u'trophy' in nkey:
            return u'trophy'
        if u'экспериментальн' in nkey or u'experimental' in nkey:
            return u'experimental'
        if u'улучшенн' in nkey and (u'оптик' in nkey or u'optics' in nkey):
            return u'improved'
        if u'bond' in nkey or u'бондов' in nkey:
            return u'bond'
    return u'standard'


def normalize_installed_item(item):
    """
    → {id, category, variant, confidence, special}
    Never suggests replacing special with standard as an upgrade.
    """
    classified = classify_equipment_item(item)
    eq_id = classified.get(u'id')
    name = classified.get(u'name')
    variant = detect_equipment_variant(eq_id, name=name)
    special = variant != u'standard'
    return {
        u'id': eq_id,
        u'name': name,
        u'category': classified.get(u'category') or u'unknown',
        u'variant': variant,
        u'confidence': classified.get(u'confidence') or u'unknown',
        u'special': special,
        u'match_source': classified.get(u'match_source'),
    }


def normalize_installed_list(items):
    if not items:
        return []
    out = []
    for it in items:
        if it is None:
            continue
        out.append(normalize_installed_item(it))
    return out


def _compat_by_category(compatible_equipment):
    out = {}
    if not isinstance(compatible_equipment, list):
        return out
    for row in compatible_equipment:
        if not isinstance(row, dict):
            continue
        cat = row.get(u'category')
        if not cat:
            continue
        out[cat] = row
    return out


def _is_compat_true(row):
    if not isinstance(row, dict):
        return False
    return row.get(u'compatible') is True


def _trait_ids(traits):
    out = set()
    for t in traits or []:
        if isinstance(t, dict) and t.get(u'id'):
            out.add(t[u'id'])
        elif isinstance(t, (str, unicode)):
            out.add(t)
    return out


def _gun_dict(ctx):
    gun = ctx.get(u'gun')
    if isinstance(gun, dict):
        return gun
    return {}


def _scout_installed_categories(inst_cats):
    return [c for c in SCOUT_EQUIPMENT_CATEGORIES if c in inst_cats]


def _is_scout_archetype(arch_name):
    return arch_name in (u'scout', u'active_scout', u'passive_scout')


def _canonical_preset_key(categories):
    """Order-independent uniqueness key for a 3-slot category set."""
    return tuple(sorted([c for c in (categories or []) if c]))


def _needs_only(seq):
    out = []
    for x in seq or []:
        if x in ALL_NEEDS and x not in out:
            out.append(x)
    return out


def _sanitize_gun_limitations(gun, limitations):
    """Drop false intra_clip_reload_unavailable when Stage 0D value/status is present."""
    if not isinstance(limitations, list):
        return
    intra_status = gun.get(u'intra_clip_status')
    intra_val = gun.get(u'intra_clip_reload')
    # not_applicable / ok → available (0 is valid numeric, not missing)
    if intra_status in (u'ok', u'not_applicable', u'normalized'):
        while u'intra_clip_reload_unavailable' in limitations:
            limitations.remove(u'intra_clip_reload_unavailable')
        return
    # numeric value present (including 0.0) with non-missing status → not unavailable
    if intra_val is not None and intra_status not in (u'missing', u'unsupported'):
        while u'intra_clip_reload_unavailable' in limitations:
            limitations.remove(u'intra_clip_reload_unavailable')
        return
    # True absence: None value and missing/unsupported/None status — keep or ensure marker
    if intra_val is None and intra_status in (None, u'missing', u'unsupported'):
        loading = gun.get(u'loading_system')
        is_mag = (
            loading in (u'magazine', u'autoreloader')
            or gun.get(u'is_clip') is True
            or (_safe_int(gun.get(u'clip_size')) or 0) > 1
        )
        if is_mag and u'intra_clip_reload_unavailable' not in limitations:
            limitations.append(u'intra_clip_reload_unavailable')


def _item_keep_reason(it, compat_map=None):
    cat = it.get(u'category')
    base = CATEGORY_KEEP_REASON.get(cat) or (u'category_keep_%s' % (cat or u'unknown'))
    if it.get(u'special'):
        return u'special_variant_preserved,%s' % base
    row = (compat_map or {}).get(cat) if cat else None
    if row is not None and row.get(u'compatible') is False:
        return u'installed_incompatible_inconsistency'
    return base


def detect_archetype(ctx, traits=None):
    """Cautious archetype — LT class alone is unknown; scout needs equipment evidence."""
    vclass = _as_text(ctx.get(u'vehicle_class'))
    gun = _gun_dict(ctx)
    traits = traits if traits is not None else detect_gun_traits(gun, [])
    tids = _trait_ids(traits)
    installed = normalize_installed_list(ctx.get(u'equipment') or ctx.get(u'equipment_items'))
    inst_cats = set(x[u'category'] for x in installed if x.get(u'category') != u'unknown')
    evidence = []
    limitations = []
    name = u'unknown'
    conf = u'unknown'

    scout_hit = _scout_installed_categories(inst_cats)
    # Equipment scout evidence applies on any class, but especially LT
    if len(scout_hit) >= 3:
        name, conf = u'scout', u'confirmed'
        evidence.append(u'scout_equipment_trio')
        evidence.extend([u'installed_%s' % c for c in scout_hit])
    elif len(scout_hit) >= 2:
        name, conf = u'scout', u'partial'
        evidence.append(u'scout_equipment_pair')
        evidence.extend([u'installed_%s' % c for c in scout_hit])
    elif vclass == u'LT':
        # LT alone does not create scout / universal
        name, conf = u'unknown', u'unknown'
        limitations.append(u'lt_class_without_scout_equipment')
        evidence.append(u'lt_class_only_insufficient')
    elif vclass == u'TD':
        # sniper only with gun evidence
        slow = u'slow_aim' in tids
        disp = _safe_float(gun.get(u'dispersion_at_100m'))
        if disp is None:
            disp = _safe_float(gun.get(u'dispersion'))
        inaccurate = (
            disp is not None
            and gun.get(u'dispersion_status') in (u'ok', u'normalized', None)
            and disp >= SETUP_THRESHOLDS[u'high_dispersion_m']
        )
        if slow or inaccurate or u'improved_aiming' in inst_cats:
            name, conf = u'sniper', u'partial'
            if slow:
                evidence.append(u'slow_aim')
            if inaccurate:
                evidence.append(u'high_dispersion')
            if u'improved_aiming' in inst_cats:
                evidence.append(u'installed_improved_aiming')
        else:
            name, conf = u'support', u'partial'
            evidence.append(u'td_without_sniper_evidence')
            limitations.append(u'sniper_not_proven_by_class')
    elif vclass == u'HT':
        if u'hardening' in inst_cats and (u'high_alpha' in tids or u'very_high_alpha' in tids):
            name, conf = u'assault', u'partial'
            evidence.extend([u'installed_hardening', u'high_alpha'])
        elif u'high_alpha' in tids or u'very_high_alpha' in tids:
            name, conf = u'brawler', u'partial'
            evidence.append(u'high_alpha')
            limitations.append(u'assault_not_fully_proven')
        else:
            name, conf = u'support', u'partial'
            evidence.append(u'ht_without_assault_evidence')
            limitations.append(u'brawler_not_proven_by_class')
    elif vclass == u'MT':
        # Magazine MT → clip support role (Bourrasque etc.), not mobile_support.
        if u'magazine' in tids or gun.get(u'is_clip') or gun.get(u'loading_system') == u'magazine':
            name, conf = u'clip_support', u'partial'
            evidence.append(u'mt_magazine')
            if gun.get(u'clip_size'):
                evidence.append(u'clip_size')
        elif u'turbo' in inst_cats or u'stabilizer' in inst_cats:
            name, conf = u'mobile_support', u'partial'
            evidence.append(u'mt_mobility_or_stabilizer')
            if u'turbo' in inst_cats:
                evidence.append(u'installed_turbo')
            if u'stabilizer' in inst_cats:
                evidence.append(u'installed_stabilizer')
        elif u'slow_aim' in tids or u'improved_aiming' in inst_cats:
            name, conf = u'support', u'partial'
            evidence.append(u'mt_accuracy_support')
        else:
            name, conf = u'universal', u'partial'
            evidence.append(u'mt_universal')
            limitations.append(u'mobile_support_not_proven_by_class')
    elif vclass == u'SPG':
        name, conf = u'support', u'partial'
        evidence.append(u'spg_class')
    else:
        name, conf = u'unknown', u'unknown'
        limitations.append(u'class_unknown')

    if not evidence and name != u'unknown':
        name, conf = u'unknown', u'unknown'
    return {
        u'archetype': name,
        u'confidence': conf,
        u'evidence': evidence,
        u'limitations': limitations,
    }


def _need(name, priority, evidence, confidence):
    return {
        u'need': name,
        u'priority': priority,
        u'evidence': list(evidence),
        u'confidence': confidence,
    }


def build_needs(ctx, compat_map=None, traits=None, archetype=None):
    gun = _gun_dict(ctx)
    vclass = _as_text(ctx.get(u'vehicle_class'))
    compat_map = compat_map if compat_map is not None else _compat_by_category(
        ctx.get(u'compatible_equipment')
    )
    traits = traits if traits is not None else detect_gun_traits(gun, [])
    tids = _trait_ids(traits)
    arch = (archetype or {}).get(u'archetype') or u'unknown'
    needs = []
    loading = gun.get(u'loading_system') or u'unknown'
    reload = _safe_float(gun.get(u'reload_time'))
    if reload is None:
        reload = _safe_float(gun.get(u'reload'))
    aim = _safe_float(gun.get(u'aiming_time'))
    disp = _safe_float(gun.get(u'dispersion_at_100m'))
    if disp is None:
        disp = _safe_float(gun.get(u'dispersion'))
    disp_ok = gun.get(u'dispersion_status') in (u'ok', u'normalized', None) and disp is not None

    # reload
    rammer_row = compat_map.get(u'rammer')
    if loading in (u'magazine', u'autoreloader') and rammer_row and rammer_row.get(u'compatible') is False:
        needs.append(_need(u'reload', u'low', [u'rammer_incompatible_%s' % loading], u'confirmed'))
    elif _is_compat_true(rammer_row):
        if u'long_reload' in tids or (reload is not None and reload >= SETUP_THRESHOLDS[u'long_reload']):
            needs.append(_need(u'reload', u'high', [u'long_reload', u'rammer_compatible'], u'confirmed'))
        elif loading == u'single_shot' or loading == u'unknown':
            needs.append(_need(u'reload', u'medium', [u'single_shot_rammer_ok'], u'partial'))
        else:
            needs.append(_need(u'reload', u'medium', [u'rammer_compatible'], u'partial'))
    else:
        needs.append(_need(u'reload', u'unknown', [u'rammer_compat_unknown'], u'unknown'))

    # gun_handling
    stab = compat_map.get(u'stabilizer')
    if _is_compat_true(stab) and (
        u'slow_aim' in tids or arch in (u'assault', u'brawler', u'mobile_support')
        or vclass in (u'HT', u'MT')
    ):
        pri = u'high' if u'slow_aim' in tids else u'medium'
        conf = u'confirmed' if u'slow_aim' in tids else u'partial'
        ev = [u'stabilizer_compatible']
        if u'slow_aim' in tids:
            ev.append(u'slow_aim')
        needs.append(_need(u'gun_handling', pri, ev, conf))
    elif stab and stab.get(u'compatible') is False:
        needs.append(_need(u'gun_handling', u'low', [u'stabilizer_incompatible'], u'confirmed'))
    else:
        needs.append(_need(u'gun_handling', u'unknown', [u'stabilizer_unproven'], u'unknown'))

    # aiming_speed (separate from stabilizer)
    drives = compat_map.get(u'aiming_drives')
    if _is_compat_true(drives) and (
        u'slow_aim' in tids or (aim is not None and aim >= SETUP_THRESHOLDS[u'slow_aim'])
    ):
        needs.append(_need(
            u'aiming_speed', u'high', [u'slow_aim', u'aiming_drives_compatible'], u'confirmed',
        ))
    elif _is_compat_true(drives):
        needs.append(_need(u'aiming_speed', u'low', [u'aiming_drives_compatible'], u'partial'))
    else:
        needs.append(_need(u'aiming_speed', u'unknown', [u'aiming_drives_unproven'], u'unknown'))

    # accuracy
    sights = compat_map.get(u'improved_aiming')
    inaccurate = disp_ok and disp >= SETUP_THRESHOLDS[u'high_dispersion_m']
    if _is_compat_true(sights) and (inaccurate or arch == u'sniper' or vclass == u'TD'):
        ev = [u'improved_aiming_compatible']
        conf = u'partial'
        pri = u'medium'
        if inaccurate:
            ev.append(u'high_dispersion')
            conf = u'confirmed'
            pri = u'high'
        if arch == u'sniper':
            ev.append(u'sniper_archetype')
        needs.append(_need(u'accuracy', pri, ev, conf))
    elif not disp_ok and _is_compat_true(sights):
        needs.append(_need(
            u'accuracy', u'low', [u'dispersion_unavailable', u'no_accuracy_promise'], u'partial',
        ))
    else:
        needs.append(_need(u'accuracy', u'unknown', [u'improved_aiming_unproven'], u'unknown'))

    # mobility — no invented slow mobility from class alone
    turbo = compat_map.get(u'turbo')
    if _is_compat_true(turbo) and (arch in (u'mobile_support',) or _is_scout_archetype(arch)):
        needs.append(_need(u'mobility', u'medium', [u'role_mobility_hint', u'turbo_compatible'], u'partial'))
    elif _is_compat_true(turbo):
        needs.append(_need(u'mobility', u'low', [u'turbo_compatible_no_speed_data'], u'partial'))
    else:
        needs.append(_need(u'mobility', u'unknown', [u'no_speed_data'], u'unknown'))

    # survivability / hardening — not HT alone
    hard = compat_map.get(u'hardening')
    if _is_compat_true(hard) and arch in (u'assault', u'brawler'):
        needs.append(_need(
            u'survivability', u'high', [u'assault_or_brawler', u'hardening_compatible'], u'partial',
        ))
    elif _is_compat_true(hard) and vclass == u'HT':
        needs.append(_need(
            u'survivability', u'low', [u'ht_class_only_not_enough'], u'partial',
        ))
    else:
        needs.append(_need(u'survivability', u'unknown', [u'hardening_unproven'], u'unknown'))

    # view / scout
    optics = compat_map.get(u'optics')
    if _is_compat_true(optics) and _is_scout_archetype(arch):
        conf = u'confirmed' if (
            arch == u'scout' and (archetype or {}).get(u'confidence') == u'confirmed'
        ) else u'partial'
        needs.append(_need(u'view_range', u'high', [u'scout_role', u'optics_compatible'], conf))
    elif _is_compat_true(optics) and vclass == u'MT':
        needs.append(_need(u'view_range', u'medium', [u'mt_vision_option'], u'partial'))
    else:
        needs.append(_need(u'view_range', u'unknown', [u'view_range_unread'], u'unknown'))

    exhaust = compat_map.get(u'exhaust')
    if _is_compat_true(exhaust) and _is_scout_archetype(arch):
        conf = u'confirmed' if (
            arch == u'scout' and (archetype or {}).get(u'confidence') == u'confirmed'
        ) else u'partial'
        needs.append(_need(u'concealment', u'high', [u'exhaust_compatible', arch or vclass], conf))
    elif _is_compat_true(exhaust) and vclass == u'TD' and arch == u'sniper':
        needs.append(_need(u'concealment', u'medium', [u'exhaust_compatible', arch], u'partial'))
    elif vclass == u'HT':
        needs.append(_need(u'concealment', u'low', [u'ht_no_exhaust_default'], u'confirmed'))
    else:
        needs.append(_need(u'concealment', u'unknown', [u'concealment_unproven'], u'unknown'))

    cv = compat_map.get(u'commander_vision')
    if _is_compat_true(cv) and _is_scout_archetype(arch):
        conf = u'confirmed' if (
            arch == u'scout' and (archetype or {}).get(u'confidence') == u'confirmed'
        ) else u'partial'
        needs.append(_need(
            u'scouting_control', u'high', [u'commander_vision_compatible'], conf,
        ))
    else:
        needs.append(_need(u'scouting_control', u'unknown', [u'commander_vision_unproven'], u'unknown'))

    cfg = compat_map.get(u'improved_configuration')
    if _is_compat_true(cfg) and arch in (u'assault', u'brawler'):
        needs.append(_need(
            u'module_protection', u'medium', [u'role_modules', u'improved_configuration'], u'partial',
        ))
    else:
        needs.append(_need(u'module_protection', u'unknown', [u'module_protection_unproven'], u'unknown'))

    # stable order
    order = {n: i for i, n in enumerate(ALL_NEEDS)}
    needs.sort(key=lambda x: order.get(x[u'need'], 99))
    return needs


def _installed_supports_need(installed, need_name, allow_ventilation=False):
    for it in installed:
        cat = it.get(u'category')
        if cat not in CATEGORY_NEEDS:
            continue
        if need_name not in CATEGORY_NEEDS[cat]:
            continue
        # ventilation is soft balanced support — does not fully cover high needs alone
        if cat == u'ventilation' and not allow_ventilation:
            continue
        return True, cat, it
    return False, None, None


def evaluate_current_setup(installed, needs, compat_map, archetype=None):
    supported = []
    unsupported_high = []
    keep = []
    review = []
    reasons = []
    dup = []
    incompatible_installed = []
    cats_seen = {}
    arch_name = (archetype or {}).get(u'archetype') or u'unknown'
    arch_conf = (archetype or {}).get(u'confidence') or u'unknown'

    for it in installed:
        cat = it.get(u'category')
        if not cat or cat == u'unknown':
            continue
        if cat in cats_seen:
            dup.append(cat)
        cats_seen[cat] = it
        row = compat_map.get(cat)
        if row is not None and row.get(u'compatible') is False:
            incompatible_installed.append(cat)
            review.append(cat)
            it[u'reason'] = u'installed_incompatible_inconsistency'
            reasons.append(u'installed_incompatible_inconsistency')
        else:
            keep.append(cat)
            it[u'reason'] = _item_keep_reason(it, compat_map)
            reasons.append(it[u'reason'])

    has_vent = any(x.get(u'category') == u'ventilation' for x in installed)
    if has_vent and u'ventilation_supports_balanced' not in reasons:
        reasons.append(u'ventilation_supports_balanced')

    for n in needs:
        allow_vent = n.get(u'priority') not in (u'high',)
        ok, cat, _it = _installed_supports_need(
            installed, n[u'need'], allow_ventilation=allow_vent,
        )
        if ok:
            supported.append(n[u'need'])
        elif n.get(u'priority') == u'high':
            unsupported_high.append(n[u'need'])

    supported = _dedupe(supported)
    unsupported_high = _dedupe(unsupported_high)
    keep = _dedupe(keep)
    review = _dedupe(review)
    dup = _dedupe(dup)

    confirmed_needs = [n for n in needs if n.get(u'priority') not in (None, u'unknown')]
    if not installed and not needs:
        status = u'insufficient_data'
        reasons.append(u'no_equipment_data')
    elif incompatible_installed and len(unsupported_high) >= 2:
        status = u'questionable'
    elif unsupported_high and supported:
        status = u'partially_matched'
    elif unsupported_high and not supported:
        status = u'questionable' if unsupported_high else u'partially_matched'
    elif not unsupported_high and supported:
        if _is_scout_archetype(arch_name) and len(supported) >= 2:
            status = u'specialized' if arch_conf == u'confirmed' else u'well_matched'
            if status == u'specialized':
                reasons.append(u'specialized_not_bad')
            if arch_name == u'unknown' or arch_conf == u'unknown':
                reasons.append(u'matched_confirmed_needs_only')
        elif len(supported) <= 2 and len(confirmed_needs) >= 4:
            status = u'specialized'
            reasons.append(u'specialized_not_bad')
        else:
            status = u'well_matched'
            if arch_name == u'unknown' or arch_conf == u'unknown':
                reasons.append(u'matched_confirmed_needs_only')
    elif has_vent and unsupported_high:
        status = u'partially_matched'
    elif not confirmed_needs:
        status = u'insufficient_data'
        reasons.append(u'insufficient_proven_needs')
    else:
        status = u'partially_matched'

    # ensure every kept/reviewed item has non-empty reason
    for it in installed:
        if it.get(u'category') in (None, u'unknown'):
            continue
        if not it.get(u'reason'):
            it[u'reason'] = _item_keep_reason(it, compat_map)

    return {
        u'status': status,
        u'supported_needs': supported,
        u'unsupported_high_needs': unsupported_high,
        u'duplicate_categories': dup,
        u'incompatible_installed': incompatible_installed,
        u'keep_categories': keep,
        u'review_categories': review,
        u'reason_codes': _dedupe(reasons),
        u'installed': installed,
    }


def _true_compat_categories(compat_map):
    out = []
    for cat in CANDIDATE_CATEGORIES:
        row = compat_map.get(cat)
        if _is_compat_true(row):
            # unknown must not enter confident preset — True only
            out.append(cat)
    return out


def _preset(preset_id, style, categories, compat_map, improves, tradeoffs, keeps, changes, reasons, confidence, inst_cats=None):
    all_true = all(_is_compat_true(compat_map.get(c)) for c in categories)
    inst_cats = set(inst_cats or [])
    cat_avail = {}
    for c in categories:
        cat_avail[c] = u'installed' if c in inst_cats else u'unknown'
    return {
        u'preset_id': preset_id,
        u'style': style,
        u'categories': list(categories),
        u'compatible': True if all_true else False,
        u'confidence': confidence,
        u'improves_needs': _needs_only(improves),
        u'tradeoffs': list(tradeoffs),
        u'keeps_installed': list(keeps),
        u'changes_categories': list(changes),
        u'reason_codes': _dedupe(reasons),
        u'allowed_slots_status': u'vehicle_only',
        u'player_profile_relevance': u'none',
        u'availability_status': u'unknown',
        u'category_availability': cat_avail,
        u'category_candidates_only': True,
    }


def _pick_categories(candidates, preferred, limit=3):
    picked = []
    for c in preferred:
        if c in candidates and c not in picked:
            picked.append(c)
        if len(picked) >= limit:
            return picked
    for c in candidates:
        if c not in picked:
            picked.append(c)
        if len(picked) >= limit:
            break
    return picked


def _append_unique_preset(presets, p, limitations):
    if not p or len(p.get(u'categories') or []) != SETUP_THRESHOLDS[u'preset_slots']:
        return False
    if p.get(u'compatible') is not True:
        return False
    key = _canonical_preset_key(p[u'categories'])
    existing = set(_canonical_preset_key(x[u'categories']) for x in presets)
    if key in existing:
        limitations.append(u'duplicate_preset_removed')
        return False
    presets.append(p)
    return True


def build_presets(ctx, needs, archetype, installed, compat_map, vehicle_fit=None):
    available = _true_compat_categories(compat_map)
    if len(available) < SETUP_THRESHOLDS[u'preset_slots']:
        return [], [u'fewer_than_three_compatible_categories']

    high_needs = [n[u'need'] for n in needs if n.get(u'priority') == u'high']
    arch = archetype.get(u'archetype') or u'unknown'
    arch_conf = archetype.get(u'confidence') or u'unknown'
    inst_cats = [x[u'category'] for x in installed if x.get(u'category') not in (None, u'unknown')]
    inst_set = set(inst_cats)
    special_cats = set(
        x[u'category'] for x in installed if x.get(u'special') and x.get(u'category') != u'unknown'
    )
    scout_installed = _scout_installed_categories(inst_set)
    presets = []
    limitations = []
    style = u'universal'

    # 1) balanced
    bal_pref = [u'ventilation']
    for need_name in high_needs + [u'gun_handling', u'reload', u'aiming_speed']:
        for cat, ns in CATEGORY_NEEDS.items():
            if need_name in ns and cat != u'ventilation':
                bal_pref.append(cat)
    bal_cats = _pick_categories(available, bal_pref, 3)
    if len(bal_cats) == 3:
        keeps = [c for c in bal_cats if c in inst_set]
        changes = [c for c in bal_cats if c not in inst_set and c not in special_cats]
        p = _preset(
            u'balanced', u'balanced', bal_cats, compat_map,
            improves=high_needs[:3] or [u'gun_handling'],
            tradeoffs=[u'not_role_specialized'],
            keeps=keeps, changes=changes,
            reasons=[u'balanced_preset', u'slot_status_vehicle_only', u'category_candidates_only'],
            confidence=u'partial',
            inst_cats=inst_set,
        )
        _append_unique_preset(presets, p, limitations)

    # 2) role_focused — skipped when archetype unknown (no fake universal role)
    role_cats = []
    if arch != u'unknown' and arch_conf != u'unknown':
        if _is_scout_archetype(arch):
            # preserve proven scout trio when all three installed & compatible
            if len(scout_installed) >= 3 and all(c in available for c in SCOUT_EQUIPMENT_CATEGORIES):
                role_cats = list(SCOUT_EQUIPMENT_CATEGORIES)
            else:
                role_pref = [u'optics', u'exhaust', u'commander_vision', u'ventilation']
                role_cats = _pick_categories(available, role_pref, 3)
            style = u'scout'
        elif arch == u'sniper':
            role_pref = [u'improved_aiming', u'rammer', u'aiming_drives', u'stabilizer']
            role_cats = _pick_categories(available, role_pref, 3)
            style = u'sniper'
        elif arch in (u'assault', u'brawler'):
            role_pref = [u'hardening', u'rammer', u'stabilizer', u'improved_configuration']
            role_cats = _pick_categories(available, role_pref, 3)
            style = u'assault'
        elif arch == u'mobile_support':
            role_pref = [u'turbo', u'stabilizer', u'ventilation', u'optics']
            role_cats = _pick_categories(available, role_pref, 3)
            style = u'mobile'
        elif arch == u'support':
            role_pref = [u'ventilation', u'aiming_drives', u'rammer']
            role_cats = _pick_categories(available, role_pref, 3)
            style = u'support'
        else:
            limitations.append(u'role_focused_skipped_unknown_or_weak')

        if len(role_cats) == 3:
            # skip if same canonical set as balanced (no meaningful role difference)
            if presets and _canonical_preset_key(role_cats) == _canonical_preset_key(
                presets[0][u'categories']
            ):
                limitations.append(u'role_focused_same_as_balanced')
            else:
                keeps = [c for c in role_cats if c in inst_set]
                if _is_scout_archetype(arch) and set(role_cats).issubset(inst_set):
                    changes = []
                else:
                    changes = [c for c in role_cats if c not in inst_set and c not in special_cats]
                improves = high_needs[:3]
                if _is_scout_archetype(arch):
                    improves = _needs_only(
                        [u'view_range', u'concealment', u'scouting_control'] + high_needs
                    )[:3]
                p = _preset(
                    u'role_focused', style, role_cats, compat_map,
                    improves=improves or [u'gun_handling'],
                    tradeoffs=[u'less_universal'],
                    keeps=keeps, changes=changes,
                    reasons=[
                        u'role_focused_preset', u'slot_status_vehicle_only',
                        u'archetype_%s' % arch, u'category_candidates_only',
                    ],
                    confidence=u'partial' if arch_conf != u'unknown' else u'unknown',
                    inst_cats=inst_set,
                )
                if _is_scout_archetype(arch) and not changes:
                    p[u'reason_codes'].append(u'scout_setup_preserved')
                _append_unique_preset(presets, p, limitations)
    else:
        limitations.append(u'role_focused_skipped_unknown_archetype')

    # 3) alternative_style — only if canonically distinct; never framed as fix for good scout
    alt_pref = []
    if style == u'sniper':
        alt_pref = [u'stabilizer', u'rammer', u'ventilation']
        alt_style = u'active_td'
    elif style == u'scout' or _is_scout_archetype(arch):
        alt_pref = [u'turbo', u'optics', u'ventilation']
        alt_style = u'active_scout_alt'
    elif style == u'assault':
        alt_pref = [u'stabilizer', u'rammer', u'ventilation']
        alt_style = u'support_heavy'
    else:
        alt_pref = [u'aiming_drives', u'improved_aiming', u'rammer']
        alt_style = u'gun_comfort'
    # magazine: never pick rammer when incompatible
    if not _is_compat_true(compat_map.get(u'rammer')):
        alt_pref = [c for c in alt_pref if c != u'rammer']
        alt_pref.extend([u'stabilizer', u'ventilation', u'aiming_drives'])
    alt_cats = _pick_categories(available, alt_pref, 3)
    if len(alt_cats) == 3:
        keeps = [c for c in alt_cats if c in inst_set]
        changes = [c for c in alt_cats if c not in inst_set and c not in special_cats]
        alt_reasons = [
            u'alternative_preset', u'slot_status_vehicle_only',
            u'category_candidates_only', u'explicit_alternative_not_correction',
        ]
        if _is_scout_archetype(arch):
            alt_reasons.append(u'scout_alt_not_replacing_good_setup')
        p = _preset(
            u'alternative_style', alt_style, alt_cats, compat_map,
            improves=[u'gun_handling', u'aiming_speed'],
            tradeoffs=[u'alternate_tradeoffs'],
            keeps=keeps, changes=changes,
            reasons=alt_reasons,
            confidence=u'partial' if arch != u'unknown' else u'unknown',
            inst_cats=inst_set,
        )
        _append_unique_preset(presets, p, limitations)

    # fit linkage (cautious) — never drive equipment from win_rate / replace scout
    fit = vehicle_fit if isinstance(vehicle_fit, dict) else {}
    signal = fit.get(u'signal') or u'unknown'
    for p in presets:
        p[u'player_profile_relevance'] = u'none'
        if signal == u'unknown':
            p[u'reason_codes'].append(u'fit_unknown_tank_traits_only')
        elif signal in (u'possible_mismatch', u'strong_mismatch'):
            p[u'reason_codes'].append(u'fit_mismatch_no_stat_promise')
            if _is_scout_archetype(arch):
                p[u'reason_codes'].append(u'scout_not_replaced_by_fit')
                # keep scout role_focused changes empty even under mismatch
                if p.get(u'preset_id') == u'role_focused' and set(
                    p.get(u'categories') or []
                ).issubset(inst_set):
                    p[u'changes_categories'] = []
            if _is_scout_archetype(arch) and u'optics' in p[u'categories']:
                neg = fit.get(u'evidence_negative') or []
                neg_m = set(e.get(u'metric') for e in neg if isinstance(e, dict))
                if u'assist_avg' in neg_m or u'spotted_avg' in neg_m:
                    p[u'player_profile_relevance'] = u'possible'
                    p[u'reason_codes'].append(u'lt_vision_profile_possible')
            if arch == u'sniper' and (
                u'improved_aiming' in p[u'categories'] or u'stabilizer' in p[u'categories']
            ):
                neg = fit.get(u'evidence_negative') or []
                neg_m = set(e.get(u'metric') for e in neg if isinstance(e, dict))
                gun = _gun_dict(ctx)
                disp = _safe_float(gun.get(u'dispersion_at_100m')) or _safe_float(gun.get(u'dispersion'))
                inaccurate = disp is not None and disp >= SETUP_THRESHOLDS[u'high_dispersion_m']
                if u'hit_rate' in neg_m and inaccurate:
                    p[u'player_profile_relevance'] = u'possible'
                    p[u'reason_codes'].append(u'td_hit_inaccurate_partial')
            p[u'reason_codes'].append(u'no_auto_hardening_from_blocked')
        p[u'reason_codes'].append(u'win_rate_ignored_for_equipment')
        # never claim owned/available
        p[u'reason_codes'] = [
            x for x in p[u'reason_codes']
            if x not in (u'owned', u'available', u'in_depot')
        ]
        p[u'reason_codes'] = _dedupe(p[u'reason_codes'])

    presets = presets[:SETUP_THRESHOLDS[u'max_presets']]
    return presets, limitations


def build_setup_advice(ctx):
    """
    ctx keys: vehicle_class, level, gun, equipment|equipment_items,
    compatible_equipment, vehicle_fit (optional), traits (optional)
    """
    if not isinstance(ctx, dict):
        return {
            u'status': u'error',
            u'archetype': u'unknown',
            u'archetype_confidence': u'unknown',
            u'needs': [],
            u'current_setup': {u'status': u'insufficient_data'},
            u'presets': [],
            u'limitations': [u'bad_context'],
            u'read_only': True,
            u'no_final_user_advice': True,
        }

    gun = _gun_dict(ctx)
    limitations = []
    traits = ctx.get(u'traits')
    if traits is None:
        traits = detect_gun_traits(gun, limitations)
    _sanitize_gun_limitations(gun, limitations)

    installed_raw = ctx.get(u'equipment')
    if installed_raw is None:
        installed_raw = ctx.get(u'equipment_items')
    # if already classified with category, still normalize variant
    installed = normalize_installed_list(installed_raw)
    compat_map = _compat_by_category(ctx.get(u'compatible_equipment'))
    for row in (ctx.get(u'compatible_equipment') or []):
        if isinstance(row, dict) and row.get(u'allowed_slots_status') == u'vehicle_only':
            limitations.append(u'slot_status_vehicle_only')
            break

    arch = detect_archetype(ctx, traits=traits)
    needs = build_needs(ctx, compat_map=compat_map, traits=traits, archetype=arch)
    current = evaluate_current_setup(installed, needs, compat_map, archetype=arch)
    presets, preset_lim = build_presets(
        ctx, needs, arch, installed, compat_map, vehicle_fit=ctx.get(u'vehicle_fit'),
    )
    # If current setup already fits role — strip forced changes (no advice-for-advice).
    cur_st = (current or {}).get(u'status')
    if cur_st in (u'well_matched', u'specialized'):
        for p in presets:
            if not isinstance(p, dict):
                continue
            p[u'changes_categories'] = []
            p[u'reason_codes'] = _dedupe(
                list(p.get(u'reason_codes') or []) + [u'current_setup_preserved']
            )
    # Never recommend installing a family already occupied.
    inst_fams = set(
        x.get(u'category') for x in installed
        if x.get(u'category') not in (None, u'unknown', u'empty')
    )
    for p in presets:
        if not isinstance(p, dict):
            continue
        changes = [
            c for c in (p.get(u'changes_categories') or [])
            if c not in inst_fams
        ]
        p[u'changes_categories'] = changes
    limitations.extend(preset_lim)
    limitations.extend(arch.get(u'limitations') or [])

    if not installed and not compat_map:
        status = u'insufficient_data'
    elif presets or current.get(u'status') != u'insufficient_data':
        status = u'ok' if presets else u'partial'
    else:
        status = u'partial'

    # mark needs supported flag for logging
    supported_set = set(current.get(u'supported_needs') or [])
    for n in needs:
        if n[u'need'] in supported_set:
            n[u'supported'] = u'yes'
        elif n.get(u'priority') == u'unknown':
            n[u'supported'] = u'unknown'
        else:
            n[u'supported'] = u'no'

    return {
        u'status': status,
        u'archetype': arch.get(u'archetype'),
        u'archetype_confidence': arch.get(u'confidence'),
        u'archetype_evidence': arch.get(u'evidence') or [],
        u'needs': needs,
        u'current_setup': current,
        u'presets': presets,
        u'limitations': _dedupe(limitations),
        u'read_only': True,
        u'no_final_user_advice': True,
    }


def format_stage0j_log_lines(model):
    lines = []
    if not isinstance(model, dict):
        lines.append(
            u'setup_advice_summary status=unavailable archetype=unknown confidence=unknown '
            u'current_setup=insufficient_data presets=0 reason=no_model'
        )
        return lines
    cur = model.get(u'current_setup') or {}
    presets = model.get(u'presets') or []
    lim = model.get(u'limitations') or []
    reason = u','.join([_as_text(x) for x in lim[:6]])
    lines.append(
        u'setup_advice_summary status=%s archetype=%s confidence=%s current_setup=%s '
        u'presets=%s reason=%s' % (
            model.get(u'status'),
            model.get(u'archetype'),
            model.get(u'archetype_confidence'),
            cur.get(u'status'),
            len(presets),
            reason[:80],
        )
    )
    for n in model.get(u'needs') or []:
        if not isinstance(n, dict):
            continue
        ev = u','.join([_as_text(x) for x in (n.get(u'evidence') or [])[:4]])
        lines.append(
            u'setup_need name=%s priority=%s supported=%s evidence=%s confidence=%s' % (
                n.get(u'need'), n.get(u'priority'), n.get(u'supported') or u'unknown',
                ev[:64], n.get(u'confidence'),
            )
        )
    for it in (cur.get(u'installed') or []):
        if not isinstance(it, dict):
            continue
        cat = it.get(u'category')
        action = u'keep'
        if cat in (cur.get(u'review_categories') or []):
            action = u'review'
        elif cat not in (cur.get(u'keep_categories') or []):
            action = u'unknown'
        reason = it.get(u'reason') or _item_keep_reason(it)
        if not reason:
            reason = u'category_keep_unknown'
        lines.append(
            u'setup_current category=%s variant=%s compatibility=%s action=%s reason=%s' % (
                cat, it.get(u'variant'),
                u'special' if it.get(u'special') else u'standard',
                action,
                reason,
            )
        )
    for p in presets:
        if not isinstance(p, dict):
            continue
        improves = _needs_only(p.get(u'improves_needs') or [])
        avail = p.get(u'availability_status') or u'unknown'
        lines.append(
            u'setup_preset id=%s style=%s categories=%s compatible=%s confidence=%s '
            u'improves=%s tradeoffs=%s changes=%s availability=%s' % (
                p.get(u'preset_id'),
                p.get(u'style'),
                u','.join(p.get(u'categories') or []),
                p.get(u'compatible'),
                p.get(u'confidence'),
                u','.join(improves)[:48],
                u','.join(p.get(u'tradeoffs') or [])[:32],
                u','.join(p.get(u'changes_categories') or [])[:48],
                avail,
            )
        )
    lines.append(
        u'setup_advice_provenance deterministic=yes ai=no network=no read_only=yes '
        u'equipment_mutation=no final_user_advice=no'
    )
    return lines


def log_has_pii(text):
    t = _as_text(text).lower().replace(u'_', u'').replace(u'-', u'')
    for m in _PII_MARKERS:
        mm = m.replace(u'_', u'').replace(u'-', u'')
        if mm and mm in t:
            return True
    return False


def _lexical_tokens(text):
    """Alphanumeric / snake_case tokens (keeps underscores inside a token)."""
    return re.findall(ur'[A-Za-zА-Яа-яЁё0-9_]+', _as_text(text).lower())


def _snake_segments(token):
    return [s for s in re.split(ur'[_-]+', _as_text(token).lower()) if s]


def _is_safe_reason_code(code):
    c = _as_text(code).lower().strip()
    if not c:
        return True
    if c in SAFE_REASON_CODES:
        return True
    # Generated keep / archetype tags — still structured, not free text.
    if c.startswith(u'category_keep_'):
        return True
    if c.startswith(u'archetype_'):
        return True
    if c.startswith(u'rammer_incompatible_'):
        return True
    return False


def _token_has_mutator_word(token):
    """
    True if token is a mutator verb or contains one as a snake_case segment.
    Exact segment match only: 'removed' != 'remove', so duplicate_preset_removed is safe
    unless the whole token is allowlisted (checked by caller).
    """
    tok = _as_text(token).lower()
    if not tok:
        return False
    if tok in _MUTATOR_WORDS:
        return True
    for seg in _snake_segments(tok):
        if seg in _MUTATOR_WORDS:
            return True
    return False


def log_has_forbidden(text):
    """
    Mutator / imperative filter for Stage 0J log lines.
    - PII is handled separately by log_has_pii.
    - Safe structured reason codes are allowlisted.
    - Mutator verbs use whole-token / snake_case-segment matching (not raw substring).
    """
    t = _as_text(text).lower()
    if not t:
        return False
    for phrase in _FORBIDDEN_PHRASES:
        if phrase in t:
            return True

    # Structured reason= field: validate each comma-separated code first.
    for m in re.finditer(ur'\breason=([^\s]*)', t):
        for code in m.group(1).split(u','):
            code = code.strip()
            if not code:
                continue
            if _is_safe_reason_code(code):
                continue
            # Unknown code: block only if it carries a mutator lexeme.
            if _token_has_mutator_word(code):
                return True

    # Free-text / remaining tokens: mutator words as whole tokens or segments,
    # skipping allowlisted reason codes that appear as tokens.
    for tok in _lexical_tokens(t):
        if _is_safe_reason_code(tok):
            continue
        if _token_has_mutator_word(tok):
            return True
    return False


def source_has_mutators(src_bytes):
    low = src_bytes.lower()
    for m in _MUTATOR_MARKERS:
        if m in low and b'def ' + m not in low:
            # allow mentioning in forbidden lists
            if m in (b'installoptionaldevice', b'mayinstalloptionaldevice'):
                if b'_mutator' in low or b'forbidden' in low or b'never' in low:
                    continue
            return True
    return False
