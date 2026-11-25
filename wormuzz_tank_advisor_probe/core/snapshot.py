# -*- coding: utf-8 -*-
"""Чистая нормализация snapshot для tank advisor probe (без клиента)."""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

OK = u'ok'
UNKNOWN = u'unknown'
NOT_AVAILABLE = u'not_available'

# Class tags before wheeledVehicle (Saladin = MT+wheeled → MT, not LT).
CLASS_TAGS = (
    (u'SPG', u'SPG'),
    (u'AT-SPG', u'TD'),
    (u'heavyTank', u'HT'),
    (u'mediumTank', u'MT'),
    (u'lightTank', u'LT'),
    (u'wheeledVehicle', u'LT'),
)

# XVM damageLog/hitLog: str(shell.kind).lower() → these tokens
_SHELL_KIND_OK = {
    u'armor_piercing': u'armor_piercing',
    u'armor_piercing_cr': u'armor_piercing_cr',
    u'hollow_charge': u'hollow_charge',
    u'high_explosive': u'high_explosive',
}


def field(value, present):
    if not present:
        return {u'status': NOT_AVAILABLE, u'value': None}
    if value is None:
        return {u'status': UNKNOWN, u'value': None}
    return {u'status': OK, u'value': value}


def class_from_tags(tags):
    if tags is None:
        return None
    try:
        tagset = set(tags)
    except Exception:
        return None
    for tag, cls in CLASS_TAGS:
        if tag in tagset:
            return cls
    return None


def _clip_str(v, n=96):
    if v is None:
        return None
    try:
        s = v if isinstance(v, unicode) else unicode(v)
    except Exception:
        try:
            s = unicode(str(v))
        except Exception:
            return None
    if len(s) > n:
        return s[:n]
    return s


def resolve_shell_from_shot(shot):
    """Shot → shell descriptor. Evidence: XVM `for shot in gun.shots: _shell = shot.shell`."""
    if shot is None:
        return None, None
    try:
        shell = getattr(shot, 'shell', None)
        if shell is not None:
            return shell, u'shot.shell'
    except Exception:
        pass
    try:
        if hasattr(shot, 'armorDamage') or hasattr(shot, 'kind'):
            return shot, u'shot'
    except Exception:
        pass
    return None, None


def parse_shell_damage(shell):
    """
    Nominal shell armor damage as shown in client tooling.
    Evidence (XVM damageLog/hitLog):
      shell.armorDamage[0] if hasattr(armorDamage) else shell.damage[0]
    Does NOT average sequence elements (armor vs devices are different axes).
    Returns dict: value, status (ok|missing|unsupported_shape), attr, shape
    """
    out = {
        u'value': None,
        u'status': u'missing',
        u'attr': None,
        u'shape': None,
        u'elem_type': None,
    }
    if shell is None:
        return out
    for attr in (u'armorDamage', u'damage'):
        if not hasattr(shell, attr):
            continue
        try:
            val = getattr(shell, attr)
        except Exception:
            continue
        out[u'attr'] = attr
        out[u'shape'] = type(val).__name__
        if val is None:
            out[u'status'] = u'missing'
            continue
        # plain number
        if isinstance(val, bool):
            out[u'status'] = u'unsupported_shape'
            continue
        if isinstance(val, (int, float)):
            out[u'value'] = int(val)
            out[u'status'] = u'ok'
            out[u'elem_type'] = type(val).__name__
            return out
        # sequence — only index 0 (XVM); require numeric element
        try:
            if hasattr(val, '__len__') and hasattr(val, '__getitem__'):
                out[u'shape'] = u'%s[%d]' % (type(val).__name__, len(val))
                if len(val) < 1:
                    out[u'status'] = u'unsupported_shape'
                    continue
                el0 = val[0]
                out[u'elem_type'] = type(el0).__name__
                if isinstance(el0, bool):
                    out[u'status'] = u'unsupported_shape'
                    continue
                if isinstance(el0, (int, float)):
                    out[u'value'] = int(el0)
                    out[u'status'] = u'ok'
                    return out
                out[u'status'] = u'unsupported_shape'
                continue
        except Exception:
            out[u'status'] = u'unsupported_shape'
            continue
        out[u'status'] = u'unsupported_shape'
    return out


def normalize_shell_kind(raw_kind, source_field=None):
    """
    Returns dict: value (normalized|None), status, source_field, raw
    Evidence: XVM str(shell.kind).lower()
    """
    out = {
        u'value': None,
        u'status': u'missing',
        u'source_field': source_field,
        u'raw': None,
    }
    if raw_kind is None:
        return out
    try:
        raw = raw_kind if isinstance(raw_kind, unicode) else unicode(raw_kind)
    except Exception:
        raw = unicode(str(raw_kind))
    out[u'raw'] = raw
    key = raw.lower().strip()
    # strip enum-like prefixes Namespace.ARMOR_PIERCING
    if u'.' in key:
        key = key.rsplit(u'.', 1)[-1]
    mapped = _SHELL_KIND_OK.get(key)
    if mapped is not None:
        out[u'value'] = mapped
        out[u'status'] = u'ok'
        return out
    out[u'status'] = u'unknown'
    return out


def read_shell_kind(shell):
    if shell is None:
        return normalize_shell_kind(None, None)
    for attr in (u'kind', u'type', u'shellType', u'name'):
        if not hasattr(shell, attr):
            continue
        try:
            val = getattr(shell, attr)
        except Exception:
            continue
        if val is None:
            continue
        # type may be nested object with .name
        if attr == u'type' and not isinstance(val, (str, unicode, int)):
            try:
                nested = getattr(val, 'name', None) or getattr(val, '__name__', None)
                if nested is not None:
                    return normalize_shell_kind(nested, u'type.name')
            except Exception:
                pass
        res = normalize_shell_kind(val, attr)
        if res[u'status'] == u'ok':
            return res
        if res[u'status'] == u'unknown' and res[u'raw']:
            return res
    return normalize_shell_kind(None, None)


def _call_or_val(obj, name):
    try:
        attr = getattr(obj, name, None)
    except Exception:
        return None, False
    if attr is None and not hasattr(obj, name):
        return None, False
    try:
        if callable(attr):
            return attr(), True
        return attr, True
    except Exception:
        return None, True


def _truthy_flag(obj, names):
    for name in names:
        val, found = _call_or_val(obj, name)
        if not found:
            continue
        if val is True:
            return True, name
        if val is False:
            return False, name
    return None, None


def classify_pp_pair(step, pair_idx):
    """
    Returns dict: idx, state (left|right|none|locked|unknown), choice (1|2|None),
    mod_id, reason.
    Only uses public getattr/callable names — no __private__ dig.
    """
    rec = {
        u'idx': pair_idx,
        u'state': u'unknown',
        u'choice': None,
        u'mod_id': None,
        u'reason': u'no_api',
    }
    try:
        action = step.action
    except Exception:
        rec[u'reason'] = u'no_action'
        return rec
    try:
        if not action.isMultiAction():
            rec[u'reason'] = u'not_multi'
            return rec
    except Exception:
        rec[u'reason'] = u'isMultiAction_fail'
        return rec

    # locked?
    locked, lname = _truthy_flag(step, (u'isLocked', u'isDisabled'))
    if locked is True:
        rec[u'state'] = u'locked'
        rec[u'reason'] = lname or u'locked'
        return rec
    unlocked, uname = _truthy_flag(step, (u'isReceived', u'isUnlocked', u'isAvailable'))
    if unlocked is False and locked is not False:
        # explicit not unlocked
        rec[u'state'] = u'locked'
        rec[u'reason'] = uname or u'not_unlocked'
        return rec

    purchased = None
    purchased_src = None
    for name in (
        u'getPurchasedID', u'getPurchasedModificationID', u'purchasedID',
        u'getActiveID', u'getPurchasedIdx', u'purchasedIdx',
    ):
        val, found = _call_or_val(action, name)
        if found and val is not None:
            purchased = val
            purchased_src = name
            break

    mods = None
    try:
        mods = action.modifications
    except Exception:
        mods = None

    if purchased is not None and mods is not None:
        # idx-style purchase (0/1)
        try:
            if isinstance(purchased, (int, float)) and not isinstance(purchased, bool):
                pi = int(purchased)
                if 0 <= pi < len(mods) and pi in (0, 1):
                    # could be idx OR actionID that happens to be 0/1 — only trust if
                    # actionIDs don't match OR getPurchasedIdx used
                    if purchased_src in (u'getPurchasedIdx', u'purchasedIdx'):
                        rec[u'choice'] = pi + 1
                        rec[u'state'] = u'left' if pi == 0 else u'right'
                        rec[u'mod_id'] = getattr(mods[pi], 'actionID', pi)
                        rec[u'reason'] = purchased_src
                        return rec
        except Exception:
            pass
        try:
            for i, m in enumerate(mods):
                mid = getattr(m, 'actionID', None)
                if mid == purchased:
                    rec[u'choice'] = i + 1
                    rec[u'state'] = u'left' if i == 0 else (u'right' if i == 1 else u'unknown')
                    rec[u'mod_id'] = mid
                    rec[u'reason'] = purchased_src or u'mod_match'
                    return rec
        except Exception:
            pass

    # per-mod received flags (only if exactly one)
    if mods is not None:
        got = []
        try:
            for i, m in enumerate(mods):
                ok, _fn = _truthy_flag(m, (u'isReceived', u'isPurchased', u'isSelected'))
                if ok is True:
                    got.append(i)
        except Exception:
            got = []
        if len(got) == 1:
            i = got[0]
            rec[u'choice'] = i + 1
            rec[u'state'] = u'left' if i == 0 else (u'right' if i == 1 else u'unknown')
            try:
                rec[u'mod_id'] = getattr(mods[i], 'actionID', None)
            except Exception:
                pass
            rec[u'reason'] = u'mod_flag'
            return rec

    if unlocked is True or locked is False:
        rec[u'state'] = u'none'
        rec[u'reason'] = u'unlocked_no_purchase'
        return rec

    rec[u'state'] = u'unknown'
    rec[u'reason'] = u'api_insufficient'
    return rec


def _classify_equipment_items(items):
    if items is None:
        return None
    try:
        from core.equipment import classify_equipment_list
        return classify_equipment_list(items)
    except Exception:
        pass
    try:
        from equipment import classify_equipment_list
        return classify_equipment_list(items)
    except Exception:
        pass
    try:
        from .equipment import classify_equipment_list
        return classify_equipment_list(items)
    except Exception:
        pass
    try:
        return list(items)
    except Exception:
        return None


def build_probe_report(raw):
    if not isinstance(raw, dict):
        raw = {}

    empty = not raw.get(u'has_vehicle')
    if empty:
        return {
            u'event': u'vehicle_empty',
            u'fields': {
                u'compactDescr': field(None, False),
                u'internal_name': field(None, False),
                u'user_name': field(None, False),
                u'nation_id': field(None, False),
                u'nation_name': field(None, False),
                u'vehicle_class': field(None, False),
                u'level': field(None, False),
                u'gun': field(None, False),
                u'equipment': field(None, False),
                u'post_progression': field(None, False),
            },
            u'notes': {},
        }

    tags = raw.get(u'tags')
    cls = raw.get(u'vehicle_class')
    if cls is None and u'tags' in raw:
        cls = class_from_tags(tags)

    gun_present = bool(raw.get(u'gun_present'))
    gun_val = None
    if gun_present:
        gun_val = {
            u'avg_damage': raw.get(u'gun_avg_damage'),
            u'damage_status': raw.get(u'gun_damage_status'),
            u'damage_attr': raw.get(u'gun_damage_attr'),
            u'damage_shape': raw.get(u'gun_damage_shape'),
            u'piercing': raw.get(u'gun_piercing'),
            u'reload_time': raw.get(u'gun_reload_time'),
            u'reload': raw.get(u'gun_reload_time'),
            u'reload_kind': raw.get(u'gun_reload_kind'),
            u'aiming_time': raw.get(u'gun_aiming_time'),
            u'dispersion': raw.get(u'gun_dispersion'),
            u'dispersion_angle': raw.get(u'gun_dispersion_angle'),
            u'dispersion_at_100m': raw.get(u'gun_dispersion_at_100m'),
            u'dispersion_unit': raw.get(u'gun_dispersion_unit'),
            u'dispersion_status': raw.get(u'gun_dispersion_status'),
            u'dispersion_source': raw.get(u'gun_dispersion_source'),
            u'dispersion_formula': raw.get(u'gun_dispersion_formula'),
            u'shell_kind': raw.get(u'gun_shell_kind'),
            u'shell_kind_raw': raw.get(u'gun_shell_kind_raw'),
            u'shell_kind_field': raw.get(u'gun_shell_kind_field'),
            u'shell_kind_status': raw.get(u'gun_shell_kind_status'),
            u'shell_source': raw.get(u'gun_shell_source'),
            u'clip_size': raw.get(u'gun_clip_size'),
            u'is_clip': raw.get(u'gun_is_clip'),
            u'intra_clip_reload': raw.get(u'gun_intra_clip_reload'),
            u'intra_clip_status': raw.get(u'gun_intra_clip_status'),
            u'loading_system': raw.get(u'gun_loading_system'),
            u'source': raw.get(u'gun_source'),
        }

    eq_present = bool(raw.get(u'equipment_present'))
    eq_val = None
    if eq_present:
        items = raw.get(u'equipment_items')
        eq_val = None if items is None else _classify_equipment_items(items)

    pp_present = bool(raw.get(u'post_progression_present'))
    pp_val = None
    if pp_present:
        model = raw.get(u'post_progression_model')
        pp_val = {
            u'step_count': raw.get(u'pp_step_count'),
            u'pair_step_count': raw.get(u'pp_pair_step_count'),
            u'selected_pairs': raw.get(u'pp_selected_pairs'),
            u'has_api': True,
        }
        if isinstance(model, dict):
            pp_val[u'status'] = model.get(u'status')
            pp_val[u'steps_count'] = model.get(u'steps_count')
            pp_val[u'pairs_count'] = model.get(u'pairs_count')
            pp_val[u'pairs'] = model.get(u'pairs')
            pp_val[u'steps'] = model.get(u'steps')
            pp_val[u'reason'] = model.get(u'reason')
    elif isinstance(raw.get(u'post_progression_model'), dict):
        # explicit unavailable model without present flag
        model = raw[u'post_progression_model']
        pp_val = {
            u'step_count': 0,
            u'pair_step_count': 0,
            u'selected_pairs': [],
            u'has_api': False,
            u'status': model.get(u'status'),
            u'steps_count': model.get(u'steps_count'),
            u'pairs_count': model.get(u'pairs_count'),
            u'pairs': model.get(u'pairs'),
            u'steps': model.get(u'steps'),
            u'reason': model.get(u'reason'),
        }
        pp_present = True

    return {
        u'event': u'vehicle_selected',
        u'fields': {
            u'compactDescr': field(raw.get(u'compactDescr'), u'compactDescr' in raw),
            u'internal_name': field(_clip_str(raw.get(u'internal_name')), u'internal_name' in raw),
            u'user_name': field(_clip_str(raw.get(u'user_name')), u'user_name' in raw),
            u'nation_id': field(raw.get(u'nation_id'), u'nation_id' in raw),
            u'nation_name': field(_clip_str(raw.get(u'nation_name')), u'nation_name' in raw),
            u'vehicle_class': field(cls, (u'vehicle_class' in raw) or (u'tags' in raw)),
            u'level': field(raw.get(u'level'), u'level' in raw),
            u'gun': field(gun_val, gun_present),
            u'equipment': field(eq_val, eq_present),
            u'post_progression': field(pp_val, pp_present),
        },
        u'parameter_sources': raw.get(u'parameter_sources'),
        u'equipment_slots': raw.get(u'equipment_slots'),
        u'compatible_equipment': raw.get(u'compatible_equipment'),
        u'dispersion_api_inventory': raw.get(u'dispersion_api_inventory'),
        u'post_progression_model': raw.get(u'post_progression_model'),
        u'pp_effects': raw.get(u'pp_effects'),
        u'crew_model': raw.get(u'crew_model'),
        u'vehicle_stats': raw.get(u'vehicle_stats'),
        u'player_baseline': raw.get(u'player_baseline'),
        u'vehicle_fit': raw.get(u'vehicle_fit'),
        u'setup_advice': raw.get(u'setup_advice'),
        u'consumables': raw.get(u'consumables'),
        u'consumables_advice': raw.get(u'consumables_advice'),
        u'notes': {
            u'gun_probe_note': raw.get(u'gun_probe_note'),
            u'stage0d_note': raw.get(u'stage0d_note'),
            u'pp_note': raw.get(u'pp_note'),
            u'pp_effects_note': raw.get(u'pp_effects_note'),
            u'crew_note': raw.get(u'crew_note'),
            u'stats_note': raw.get(u'stats_note'),
            u'baseline_note': raw.get(u'baseline_note'),
            u'fit_note': raw.get(u'fit_note'),
            u'setup_note': raw.get(u'setup_note'),
            u'consumables_note': raw.get(u'consumables_note'),
            u'consumables_advice_note': raw.get(u'consumables_advice_note'),
        },
    }


def format_log_lines(report):
    lines = []
    if not isinstance(report, dict):
        return [u'bad_report']
    lines.append(u'event=%s' % (report.get(u'event') or u'?'))
    fields = report.get(u'fields') or {}
    order = (
        u'compactDescr', u'internal_name', u'user_name', u'nation_id', u'nation_name',
        u'vehicle_class', u'level', u'gun', u'equipment', u'post_progression',
    )
    for key in order:
        cell = fields.get(key) or {u'status': NOT_AVAILABLE, u'value': None}
        st = cell.get(u'status')
        val = cell.get(u'value')
        if st != OK:
            lines.append(u'%s status=%s' % (key, st))
            continue
        if key == u'gun' and isinstance(val, dict):
            lines.append(
                u'gun src=%s avg_dmg=%s dmg_status=%s dmg_attr=%s shell=%s shell_field=%s shell_raw=%s pen=%s reload=%s reload_kind=%s aim=%s dispersion_angle=%s dispersion=%s dispersion_unit=%s dispersion_status=%s dispersion_source=%s dispersion_formula=%s clip=%s is_clip=%s intra_clip_reload=%s intra_clip_status=%s loading_system=%s' % (
                    val.get(u'source'),
                    val.get(u'avg_damage'),
                    val.get(u'damage_status'),
                    val.get(u'damage_attr'),
                    val.get(u'shell_kind'),
                    val.get(u'shell_kind_field'),
                    val.get(u'shell_kind_raw'),
                    val.get(u'piercing'),
                    val.get(u'reload_time'),
                    val.get(u'reload_kind'),
                    val.get(u'aiming_time'),
                    val.get(u'dispersion_angle'),
                    format_dispersion_for_log(val.get(u'dispersion_at_100m') if val.get(u'dispersion_at_100m') is not None else val.get(u'dispersion')),
                    val.get(u'dispersion_unit'),
                    val.get(u'dispersion_status'),
                    val.get(u'dispersion_source'),
                    val.get(u'dispersion_formula'),
                    val.get(u'clip_size'),
                    val.get(u'is_clip'),
                    val.get(u'intra_clip_reload'),
                    val.get(u'intra_clip_status'),
                    val.get(u'loading_system'),
                )
            )
        elif key == u'equipment' and isinstance(val, list):
            labels = []
            for x in val[:8]:
                if isinstance(x, dict):
                    labels.append(_clip_str(x.get(u'name') or x.get(u'id'), 40) or u'?')
                else:
                    labels.append(_clip_str(x, 40) or u'?')
            lines.append(
                u'equipment count=%d items=%s' % (len(val), u','.join(labels))
            )
            for x in val[:8]:
                if not isinstance(x, dict):
                    continue
                lines.append(
                    u'equipment_item id=%s category=%s match_source=%s confidence=%s name=%s' % (
                        x.get(u'id'),
                        x.get(u'category'),
                        x.get(u'match_source'),
                        x.get(u'confidence'),
                        _clip_str(x.get(u'name'), 64),
                    )
                )
        elif key == u'post_progression' and isinstance(val, dict):
            pairs = val.get(u'selected_pairs') or []
            pair_txt = u';'.join([
                u'%s:%s' % (p.get(u'idx'), p.get(u'state') or u'unknown')
                for p in pairs[:8]
            ])
            lines.append(
                u'post_progression steps=%s pairs=%s selected=[%s]' % (
                    val.get(u'step_count'),
                    val.get(u'pair_step_count'),
                    pair_txt,
                )
            )
        else:
            lines.append(u'%s=%s' % (key, val))
    note = (report.get(u'notes') or {}).get(u'gun_probe_note')
    if note:
        lines.append(u'gun_note=%s' % note)
    # Stage 0D diagnostic block
    try:
        from core.stage0d import format_stage0d_log_lines
    except Exception:
        try:
            from stage0d import format_stage0d_log_lines
        except Exception:
            try:
                from .stage0d import format_stage0d_log_lines
            except Exception:
                format_stage0d_log_lines = None
    if format_stage0d_log_lines is not None:
        try:
            lines.extend(format_stage0d_log_lines(
                report.get(u'parameter_sources'),
                report.get(u'equipment_slots'),
                report.get(u'compatible_equipment'),
                dispersion_api_inventory=report.get(u'dispersion_api_inventory'),
            ))
        except Exception:
            lines.append(u'stage0d_log_fail')
    # Stage 0E — post-progression choice diagnostics
    try:
        from core.stage0e import format_stage0e_log_lines
    except Exception:
        try:
            from stage0e import format_stage0e_log_lines
        except Exception:
            try:
                from .stage0e import format_stage0e_log_lines
            except Exception:
                format_stage0e_log_lines = None
    if format_stage0e_log_lines is not None:
        try:
            model = report.get(u'post_progression_model')
            if model is None:
                pp_cell = (report.get(u'fields') or {}).get(u'post_progression') or {}
                val = pp_cell.get(u'value')
                if isinstance(val, dict) and val.get(u'pairs') is not None:
                    model = val
            if model is not None:
                lines.extend(format_stage0e_log_lines(model))
        except Exception:
            lines.append(u'stage0e_log_fail')
    # Stage 0L-A — post-progression effect decode (no recommendations)
    try:
        from core.stage0l import (
            format_stage0l_log_lines, log_has_pii as pp_eff_pii,
            log_has_forbidden as pp_eff_forbid,
        )
    except Exception:
        try:
            from stage0l import (
                format_stage0l_log_lines, log_has_pii as pp_eff_pii,
                log_has_forbidden as pp_eff_forbid,
            )
        except Exception:
            try:
                from .stage0l import (
                    format_stage0l_log_lines, log_has_pii as pp_eff_pii,
                    log_has_forbidden as pp_eff_forbid,
                )
            except Exception:
                format_stage0l_log_lines = None
                pp_eff_pii = None
                pp_eff_forbid = None
    if format_stage0l_log_lines is not None:
        try:
            ppe = report.get(u'pp_effects')
            if ppe is not None:
                for line in format_stage0l_log_lines(ppe):
                    if pp_eff_pii is not None and pp_eff_pii(line):
                        lines.append(u'pp_effects_log_redacted')
                    elif pp_eff_forbid is not None and pp_eff_forbid(line):
                        lines.append(u'pp_effects_log_redacted')
                    else:
                        lines.append(line)
        except Exception:
            lines.append(u'stage0l_log_fail')
    # Stage 0F — crew / skills diagnostics (no PII)
    try:
        from core.stage0f import format_stage0f_log_lines, log_has_pii
    except Exception:
        try:
            from stage0f import format_stage0f_log_lines, log_has_pii
        except Exception:
            try:
                from .stage0f import format_stage0f_log_lines, log_has_pii
            except Exception:
                format_stage0f_log_lines = None
                log_has_pii = None
    if format_stage0f_log_lines is not None:
        try:
            crew = report.get(u'crew_model')
            if crew is not None:
                for line in format_stage0f_log_lines(crew):
                    if log_has_pii is not None and log_has_pii(line):
                        lines.append(u'crew_log_redacted')
                    else:
                        lines.append(line)
        except Exception:
            lines.append(u'stage0f_log_fail')
    # Stage 0G — vehicle random stats (no PII / no dossier dump)
    try:
        from core.stage0g import format_stage0g_log_lines, log_has_pii as stats_pii
    except Exception:
        try:
            from stage0g import format_stage0g_log_lines, log_has_pii as stats_pii
        except Exception:
            try:
                from .stage0g import format_stage0g_log_lines, log_has_pii as stats_pii
            except Exception:
                format_stage0g_log_lines = None
                stats_pii = None
    if format_stage0g_log_lines is not None:
        try:
            vstats = report.get(u'vehicle_stats')
            if vstats is not None:
                for line in format_stage0g_log_lines(vstats):
                    if stats_pii is not None and stats_pii(line):
                        lines.append(u'stats_log_redacted')
                    else:
                        lines.append(line)
        except Exception:
            lines.append(u'stage0g_log_fail')
    # Stage 0H — own-vehicle baseline (no PII / no advice)
    try:
        from core.stage0h import format_stage0h_log_lines, log_has_pii as base_pii
    except Exception:
        try:
            from stage0h import format_stage0h_log_lines, log_has_pii as base_pii
        except Exception:
            try:
                from .stage0h import format_stage0h_log_lines, log_has_pii as base_pii
            except Exception:
                format_stage0h_log_lines = None
                base_pii = None
    if format_stage0h_log_lines is not None:
        try:
            baseline = report.get(u'player_baseline')
            if baseline is not None:
                for line in format_stage0h_log_lines(baseline):
                    if base_pii is not None and base_pii(line):
                        lines.append(u'baseline_log_redacted')
                    else:
                        lines.append(line)
        except Exception:
            lines.append(u'stage0h_log_fail')
    # Stage 0I — vehicle fit signal (no PII / no final advice)
    try:
        from core.stage0i import format_stage0i_log_lines, log_has_pii as fit_pii
        from core.stage0i import log_has_forbidden_advice as fit_advice
    except Exception:
        try:
            from stage0i import format_stage0i_log_lines, log_has_pii as fit_pii
            from stage0i import log_has_forbidden_advice as fit_advice
        except Exception:
            try:
                from .stage0i import format_stage0i_log_lines, log_has_pii as fit_pii
                from .stage0i import log_has_forbidden_advice as fit_advice
            except Exception:
                format_stage0i_log_lines = None
                fit_pii = None
                fit_advice = None
    if format_stage0i_log_lines is not None:
        try:
            fit = report.get(u'vehicle_fit')
            if fit is not None:
                for line in format_stage0i_log_lines(fit):
                    if fit_pii is not None and fit_pii(line):
                        lines.append(u'fit_log_redacted')
                    elif fit_advice is not None and fit_advice(line):
                        lines.append(u'fit_log_redacted')
                    else:
                        lines.append(line)
        except Exception:
            lines.append(u'stage0i_log_fail')
    # Stage 0J — setup advice (read-only / no mutation / no final advice)
    try:
        from core.stage0j import format_stage0j_log_lines, log_has_pii as setup_pii
        from core.stage0j import log_has_forbidden as setup_forbid
    except Exception:
        try:
            from stage0j import format_stage0j_log_lines, log_has_pii as setup_pii
            from stage0j import log_has_forbidden as setup_forbid
        except Exception:
            try:
                from .stage0j import format_stage0j_log_lines, log_has_pii as setup_pii
                from .stage0j import log_has_forbidden as setup_forbid
            except Exception:
                format_stage0j_log_lines = None
                setup_pii = None
                setup_forbid = None
    if format_stage0j_log_lines is not None:
        try:
            setup = report.get(u'setup_advice')
            if setup is not None:
                for line in format_stage0j_log_lines(setup):
                    if setup_pii is not None and setup_pii(line):
                        lines.append(u'setup_log_redacted')
                    elif setup_forbid is not None and setup_forbid(line):
                        lines.append(u'setup_log_redacted')
                    else:
                        lines.append(line)
        except Exception:
            lines.append(u'stage0j_log_fail')
    # Stage 0K-A — installed consumables (read-only facts, no advice)
    try:
        from core.stage0k import format_stage0k_log_lines, log_has_pii as cons_pii
        from core.stage0k import log_has_forbidden as cons_forbid
    except Exception:
        try:
            from stage0k import format_stage0k_log_lines, log_has_pii as cons_pii
            from stage0k import log_has_forbidden as cons_forbid
        except Exception:
            try:
                from .stage0k import format_stage0k_log_lines, log_has_pii as cons_pii
                from .stage0k import log_has_forbidden as cons_forbid
            except Exception:
                format_stage0k_log_lines = None
                cons_pii = None
                cons_forbid = None
    if format_stage0k_log_lines is not None:
        try:
            cons = report.get(u'consumables')
            if cons is not None:
                for line in format_stage0k_log_lines(cons):
                    if cons_pii is not None and cons_pii(line):
                        lines.append(u'consumables_log_redacted')
                    elif cons_forbid is not None and cons_forbid(line):
                        lines.append(u'consumables_log_redacted')
                    else:
                        lines.append(line)
        except Exception:
            lines.append(u'stage0k_log_fail')
    # Stage 0K-B — consumables advice (diagnostic contract; no final advice)
    try:
        from core.stage0k_advice import (
            format_stage0k_advice_log_lines, log_has_pii as cadv_pii,
            log_has_forbidden as cadv_forbid,
        )
    except Exception:
        try:
            from stage0k_advice import (
                format_stage0k_advice_log_lines, log_has_pii as cadv_pii,
                log_has_forbidden as cadv_forbid,
            )
        except Exception:
            try:
                from .stage0k_advice import (
                    format_stage0k_advice_log_lines, log_has_pii as cadv_pii,
                    log_has_forbidden as cadv_forbid,
                )
            except Exception:
                format_stage0k_advice_log_lines = None
                cadv_pii = None
                cadv_forbid = None
    if format_stage0k_advice_log_lines is not None:
        try:
            cadv = report.get(u'consumables_advice')
            if cadv is not None:
                for line in format_stage0k_advice_log_lines(cadv):
                    if cadv_pii is not None and cadv_pii(line):
                        lines.append(u'consumables_advice_log_redacted')
                    elif cadv_forbid is not None and cadv_forbid(line):
                        lines.append(u'consumables_advice_log_redacted')
                    else:
                        lines.append(line)
        except Exception:
            lines.append(u'stage0k_advice_log_fail')
    return lines


def should_emit(prev_cd, new_cd):
    if new_cd is None and prev_cd is None:
        return False
    return prev_cd != new_cd


def log_prefix_ok(sample_line):
    """Exactly one probe tag in a formatted log body line (no manual duplicate)."""
    tag = u'[wormuzz.tank_advisor.probe]'
    if sample_line.startswith(tag + u' ' + tag):
        return False
    # message body itself must not start with the tag
    return not sample_line.startswith(tag)


def parse_dispersion_value(raw_val, source_name):
    """Parse raw gun dispersion scalar (angle rad or legacy radius)."""
    out = {u'value': None, u'status': u'missing', u'source': source_name}
    if raw_val is None:
        return out
    if isinstance(raw_val, bool):
        out[u'status'] = u'unsupported'
        return out
    try:
        if isinstance(raw_val, (int, float)):
            out[u'value'] = float(raw_val)
            out[u'status'] = u'ok'
            return out
    except Exception:
        pass
    out[u'status'] = u'unsupported'
    return out


# Client hangar display (WG 2.3.1):
#   gui.shared.items_parameters.functions.getClientShotDispersion → radians tuple
#   VehicleParams.__shotDispersionAngle: round(angle * 100, 4) → m/100m
# Dual-accuracy after-shot is prepended; standard shotDispersionAngle follows.
# items.utils.getClientShotDispersion removed in 2.3.1 client package.
DISPERSION_FORMULA_ANGLE_X100 = u'shotDispersionAngle_x100'
DISPERSION_FORMULA_RADIUS_AS_M = u'shotDispersionRadius_as_m_per_100m'
DISPERSION_UNIT = u'm_per_100m'


def normalize_dispersion_angle_rad(angle_rad):
    """Proven client formula: display_m_per_100m = angle_rad * 100."""
    return float(angle_rad) * 100.0


def format_dispersion_for_log(at_100m):
    """Reasonable log precision without mutating stored value."""
    if at_100m is None:
        return None
    try:
        return round(float(at_100m), 2)
    except Exception:
        return at_100m


def read_gun_dispersion(gun):
    """
    Returns dict:
      angle, at_100m, value(=at_100m compat), unit, status, source, formula
    Evidence:
      - Gun.shotDispersionAngle (radians)
      - params.__shotDispersionAngle: round(angle * 100, 4) → m/100m
    Compat: field «dispersion» / value = normalized at_100m (not raw radians).
    """
    empty = {
        u'angle': None,
        u'at_100m': None,
        u'value': None,
        u'unit': None,
        u'status': u'missing',
        u'source': None,
        u'formula': None,
    }
    if gun is None:
        return empty
    # Prefer angle (2.3.x)
    if hasattr(gun, 'shotDispersionAngle'):
        try:
            raw = getattr(gun, 'shotDispersionAngle')
        except Exception:
            raw = None
        parsed = parse_dispersion_value(raw, u'shotDispersionAngle')
        if parsed[u'status'] == u'ok':
            at = normalize_dispersion_angle_rad(parsed[u'value'])
            return {
                u'angle': parsed[u'value'],
                u'at_100m': at,
                u'value': at,
                u'unit': DISPERSION_UNIT,
                u'status': u'ok',
                u'source': u'shotDispersionAngle',
                u'formula': DISPERSION_FORMULA_ANGLE_X100,
            }
        if parsed[u'status'] == u'unsupported':
            empty[u'status'] = u'unsupported'
            empty[u'source'] = u'shotDispersionAngle'
            return empty
    # Legacy radius already in m/100m (old vehicle XML shotDispersionRadius)
    if hasattr(gun, 'shotDispersionRadius'):
        try:
            raw = getattr(gun, 'shotDispersionRadius')
        except Exception:
            raw = None
        parsed = parse_dispersion_value(raw, u'shotDispersionRadius')
        if parsed[u'status'] == u'ok':
            at = parsed[u'value']
            return {
                u'angle': None,
                u'at_100m': at,
                u'value': at,
                u'unit': DISPERSION_UNIT,
                u'status': u'ok',
                u'source': u'shotDispersionRadius',
                u'formula': DISPERSION_FORMULA_RADIUS_AS_M,
            }
        if parsed[u'status'] == u'unsupported':
            empty[u'status'] = u'unsupported'
            empty[u'source'] = u'shotDispersionRadius'
            return empty
    return empty


def read_clip_pair(gun):
    """
    Evidence: component_constants.DEFAULT_GUN_CLIP = (1, 0.0)
    clip[0]=size, clip[1]=intra-clip interval.
    """
    out = {
        u'clip_size': None,
        u'intra_clip_reload': None,
        u'intra_clip_status': u'missing',
    }
    if gun is None:
        return out
    try:
        clip = getattr(gun, 'clip', None)
    except Exception:
        return out
    if clip is None:
        return out
    try:
        if hasattr(clip, '__getitem__'):
            out[u'clip_size'] = int(clip[0])
            try:
                if len(clip) >= 2:
                    ic = clip[1]
                    if isinstance(ic, bool):
                        out[u'intra_clip_status'] = u'unsupported'
                    elif isinstance(ic, (int, float)):
                        out[u'intra_clip_reload'] = float(ic)
                        if out[u'clip_size'] is not None and out[u'clip_size'] <= 1:
                            out[u'intra_clip_status'] = u'not_applicable'
                        else:
                            out[u'intra_clip_status'] = u'ok'
                    else:
                        out[u'intra_clip_status'] = u'unsupported'
                else:
                    out[u'intra_clip_status'] = u'missing'
            except Exception:
                out[u'intra_clip_status'] = u'unsupported'
        else:
            out[u'clip_size'] = int(clip)
            out[u'intra_clip_status'] = u'not_applicable'
    except Exception:
        out[u'intra_clip_status'] = u'unsupported'
    return out


def read_burst_count(gun):
    try:
        burst = getattr(gun, 'burst', None)
        if burst is None:
            return None
        if hasattr(burst, '__getitem__'):
            return int(burst[0])
        return int(burst)
    except Exception:
        return None


def read_autoreload_proven(gun):
    """
    Evidence: Gun.autoreload = Autoreload(reloadTime=(...), ...).
    Default reloadTime=(0.0,) means not an autoreloader — do not infer from tank name.
    """
    try:
        ar = getattr(gun, 'autoreload', None)
    except Exception:
        return False
    if ar is None:
        return False
    try:
        times = getattr(ar, 'reloadTime', None)
        if times is None:
            return False
        if hasattr(times, '__iter__') and not isinstance(times, (str, bytes)):
            for t in times:
                try:
                    if float(t) > 0.0:
                        return True
                except Exception:
                    continue
            return False
        return float(times) > 0.0
    except Exception:
        return False


def classify_loading_system(clip_size, burst_count, autoreload_proven):
    if autoreload_proven:
        return u'autoreloader'
    if clip_size is not None and clip_size > 1:
        return u'magazine'
    if burst_count is not None and burst_count > 1:
        return u'burst'
    if clip_size == 1:
        return u'single_shot'
    return u'unknown'


def classify_reload_kind(loading_system):
    if loading_system == u'magazine':
        return u'magazine_reload'
    if loading_system == u'single_shot':
        return u'single_shot'
    if loading_system == u'autoreloader':
        return u'autoreloader'
    if loading_system == u'burst':
        return u'unknown'
    return u'unknown'

