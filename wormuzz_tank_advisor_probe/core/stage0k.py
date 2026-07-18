# -*- coding: utf-8 -*-
"""Stage 0K-A — read-only installed consumables snapshot (no advice)."""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

# Confirmed internal names from WG 2.3.1 scripts.pkg equipments.xml (packed).
# Numeric intCD is runtime-only; do not invent IDs here.
_CONFIRMED = {
    u'smallRepairkit': {
        u'category': u'repair_kit', u'variant': u'small', u'quality': u'standard',
    },
    u'largeRepairkit': {
        u'category': u'repair_kit', u'variant': u'large', u'quality': u'unknown',
    },
    u'smallMedkit': {
        u'category': u'med_kit', u'variant': u'small', u'quality': u'standard',
    },
    u'largeMedkit': {
        u'category': u'med_kit', u'variant': u'large', u'quality': u'unknown',
    },
    u'handExtinguishers': {
        u'category': u'fire_extinguisher', u'variant': u'manual', u'quality': u'standard',
    },
    u'autoExtinguishers': {
        u'category': u'fire_extinguisher', u'variant': u'automatic', u'quality': u'unknown',
    },
    u'chocolate': {
        u'category': u'food', u'variant': u'national', u'quality': u'unknown',
    },
    u'cocacola': {
        u'category': u'food', u'variant': u'national', u'quality': u'unknown',
    },
    u'hotCoffee': {
        u'category': u'food', u'variant': u'national', u'quality': u'unknown',
    },
    u'ration': {
        u'category': u'food', u'variant': u'national', u'quality': u'unknown',
    },
    u'ration_china': {
        u'category': u'food', u'variant': u'national', u'quality': u'unknown',
    },
    u'ration_czech': {
        u'category': u'food', u'variant': u'national', u'quality': u'unknown',
    },
    u'ration_italy': {
        u'category': u'food', u'variant': u'national', u'quality': u'unknown',
    },
    u'ration_japan': {
        u'category': u'food', u'variant': u'national', u'quality': u'unknown',
    },
    u'ration_poland': {
        u'category': u'food', u'variant': u'national', u'quality': u'unknown',
    },
    u'ration_sweden': {
        u'category': u'food', u'variant': u'national', u'quality': u'unknown',
    },
    u'ration_uk': {
        u'category': u'food', u'variant': u'national', u'quality': u'unknown',
    },
    u'qualityFuel': {
        u'category': u'fuel', u'variant': u'standard', u'quality': u'unknown',
    },
    u'excellentFuel': {
        u'category': u'fuel', u'variant': u'premium', u'quality': u'unknown',
    },
    # Evidence: builtin_equipments.xml — script=Repairkit; tags=repairkit,builtin,notForSale
    u'builtinRepairkit': {
        u'category': u'repair_kit', u'variant': u'builtin', u'quality': u'unknown',
        u'compatibility_status': u'vehicle_only',
    },
}

# Names that must never be treated as hangar consumables if leaked into input.
_EXCLUDE_ID_MARKERS = (
    u'battlebooster', u'directive', u'builtinperk',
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


def _safe_id_token(v):
    """Serialize proven id for logs: ascii token or numeric; else placeholder."""
    if v is None:
        return u'none'
    try:
        if isinstance(v, bool):
            return u'none'
        if isinstance(v, (int, long)):
            return u'%d' % int(v)
    except NameError:
        if isinstance(v, int):
            return u'%d' % int(v)
    s = _as_text(v).strip()
    if not s:
        return u'none'
    if len(s) > 64:
        s = s[:64]
    ok = True
    for ch in s:
        o = ord(ch)
        if not ((48 <= o <= 57) or (65 <= o <= 90) or (97 <= o <= 122) or ch in u'_-.'):
            ok = False
            break
    if ok:
        return s
    return u'id_redacted'


def _is_excluded_id(eid):
    key = _as_text(eid).lower().replace(u'_', u'')
    if not key:
        return False
    for m in _EXCLUDE_ID_MARKERS:
        if m in key:
            return True
    return False


def classify_consumable_id(internal_id):
    """
    Exact catalog match only. Unknown id → category=unknown (does not fail).
    Returns dict: category, variant, quality, source, confidence, reason.
    """
    eid = _as_text(internal_id).strip()
    if not eid:
        return {
            u'category': u'unknown', u'variant': u'unknown', u'quality': u'unknown',
            u'source': u'empty_id', u'confidence': u'unknown',
            u'reason': u'missing_internal_id',
        }
    if _is_excluded_id(eid):
        return {
            u'category': u'other', u'variant': u'unknown', u'quality': u'unknown',
            u'source': u'excluded_marker', u'confidence': u'confirmed',
            u'reason': u'non_consumable_marker',
        }
    hit = _CONFIRMED.get(eid)
    if hit is not None:
        out = dict(hit)
        out[u'source'] = u'equipments_xml_name'
        out[u'confidence'] = u'confirmed'
        if eid == u'builtinRepairkit':
            out[u'reason'] = u'builtin_repairkit_confirmed'
        else:
            out[u'reason'] = u'catalog_exact'
        if u'compatibility_status' not in out:
            out[u'compatibility_status'] = u'unknown'
        return out
    # soft normalized fallback: ration_* already exact; prefix patterns only if safe
    # NEVER classify unknown builtin* as repair by prefix.
    low = eid.lower()
    if low.startswith(u'ration'):
        return {
            u'category': u'food', u'variant': u'national', u'quality': u'unknown',
            u'source': u'normalized_id', u'confidence': u'partial',
            u'reason': u'ration_prefix',
            u'compatibility_status': u'unknown',
        }
    return {
        u'category': u'unknown', u'variant': u'unknown', u'quality': u'unknown',
        u'source': u'unknown_id', u'confidence': u'unknown',
        u'reason': u'unlisted_internal_id',
        u'compatibility_status': u'unknown',
    }


def normalize_consumable_item(raw, slot_index=0):
    """
    raw: None → empty slot marker (caller usually skips);
         dict with internal_id / id / int_cd / compact_descr / reuse_* .
    """
    if raw is None:
        return None
    if not isinstance(raw, dict):
        return {
            u'slot_index': int(slot_index) if slot_index is not None else 0,
            u'internal_id': None,
            u'compact_descr': None,
            u'int_cd': None,
            u'category': u'unknown',
            u'variant': u'unknown',
            u'quality': u'unknown',
            u'reusable_status': u'unknown',
            u'compatibility_status': u'unknown',
            u'source': u'invalid_raw',
            u'confidence': u'unknown',
            u'reason': u'non_dict_item',
        }
    eid = raw.get(u'internal_id')
    if eid is None:
        eid = raw.get(u'id')
    int_cd = raw.get(u'int_cd')
    if int_cd is None:
        int_cd = raw.get(u'compact_descr')
    cls = classify_consumable_id(eid)
    reusable = u'unknown'
    if raw.get(u'reuse_count') is not None:
        try:
            rc = int(raw.get(u'reuse_count'))
            reusable = u'yes' if rc > 0 else u'no'
        except Exception:
            reusable = u'unknown'
    elif raw.get(u'reusable') in (True, False):
        reusable = u'yes' if raw.get(u'reusable') else u'no'
    compat = raw.get(u'compatibility_status')
    if not compat:
        compat = cls.get(u'compatibility_status') or u'unknown'
    if compat not in (u'compatible', u'incompatible', u'vehicle_only', u'unknown'):
        compat = u'unknown'
    return {
        u'slot_index': int(slot_index) if slot_index is not None else 0,
        u'internal_id': _as_text(eid) if eid is not None and _as_text(eid) else None,
        u'compact_descr': int_cd,
        u'int_cd': int_cd,
        u'category': cls[u'category'],
        u'variant': cls[u'variant'],
        u'quality': cls[u'quality'],
        u'reusable_status': reusable,
        u'compatibility_status': compat,
        u'source': cls[u'source'],
        u'confidence': cls[u'confidence'],
        u'reason': cls[u'reason'],
    }


def build_consumables_model(slot_rows, present=True, error=None):
    """
    slot_rows: list of dicts {slot_index, item|None} or raw item dicts with slot_index.
    present=False → unavailable; error → status=error.
    """
    if error:
        return {
            u'status': u'error',
            u'slots_count': 0,
            u'occupied_count': 0,
            u'empty_count': 0,
            u'items': [],
            u'slot_signature': u'',
            u'reason': _as_text(error)[:96],
        }
    if not present:
        return {
            u'status': u'unavailable',
            u'slots_count': 0,
            u'occupied_count': 0,
            u'empty_count': 0,
            u'items': [],
            u'slot_signature': u'',
            u'reason': u'consumables_container_missing',
        }
    rows = slot_rows if slot_rows is not None else []
    try:
        rows = list(rows)
    except Exception:
        return {
            u'status': u'error',
            u'slots_count': 0,
            u'occupied_count': 0,
            u'empty_count': 0,
            u'items': [],
            u'slot_signature': u'',
            u'reason': u'slots_not_iterable',
        }
    items = []
    empty = 0
    partial = False
    sig = []
    for i, row in enumerate(rows):
        if isinstance(row, dict) and u'item' in row:
            idx = row.get(u'slot_index')
            if idx is None:
                idx = i
            raw_item = row.get(u'item')
        elif isinstance(row, dict) and (
            row.get(u'internal_id') is not None or row.get(u'id') is not None
            or row.get(u'int_cd') is not None
        ):
            idx = row.get(u'slot_index')
            if idx is None:
                idx = i
            raw_item = row
        else:
            idx = i
            if isinstance(row, dict):
                idx = row.get(u'slot_index', i)
                raw_item = row.get(u'item')
            else:
                raw_item = row
        if raw_item is None:
            empty += 1
            sig.append(u'_')
            continue
        norm = normalize_consumable_item(raw_item, idx)
        if norm is None:
            empty += 1
            sig.append(u'_')
            continue
        if norm.get(u'confidence') != u'confirmed':
            partial = True
        if norm.get(u'internal_id') is None and norm.get(u'int_cd') is None:
            partial = True
        items.append(norm)
        cat = norm.get(u'category') or u'unknown'
        var = norm.get(u'variant') or u'unknown'
        # Signature: item lines remain source of truth; 'b' = builtin repair (not small/large).
        if cat == u'repair_kit' and var == u'builtin':
            sig.append(u'b')
        elif cat == u'unknown':
            sig.append(u'?')
        else:
            sig.append(cat[:1])
    n = len(rows)
    occupied = len(items)
    if n == 0:
        status = u'unavailable'
        reason = u'zero_slots'
    elif occupied == 0:
        status = u'empty'
        reason = u'all_slots_empty'
    elif partial:
        status = u'partial'
        reason = u'some_fields_or_ids_unknown'
    else:
        status = u'ok'
        reason = u'installed_read'
    return {
        u'status': status,
        u'slots_count': n,
        u'occupied_count': occupied,
        u'empty_count': empty,
        u'items': items,
        u'slot_signature': u''.join(sig),
        u'reason': reason,
    }


def format_stage0k_log_lines(model):
    lines = []
    if not isinstance(model, dict):
        lines.append(
            u'consumables_summary status=unavailable slots=0 occupied=0 empty=0 reason=no_model'
        )
        lines.append(
            u'consumables_provenance vehicle_scope=selected read_only=yes '
            u'inventory_read=no network=no mutation=no recommendations=no'
        )
        return lines
    lines.append(
        u'consumables_summary status=%s slots=%s occupied=%s empty=%s reason=%s' % (
            model.get(u'status'),
            model.get(u'slots_count'),
            model.get(u'occupied_count'),
            model.get(u'empty_count'),
            _as_text(model.get(u'reason'))[:80],
        )
    )
    for it in model.get(u'items') or []:
        if not isinstance(it, dict):
            continue
        lines.append(
            u'consumable_item slot=%s internal_id=%s category=%s variant=%s quality=%s '
            u'reusable=%s compatibility=%s source=%s confidence=%s reason=%s' % (
                it.get(u'slot_index'),
                _safe_id_token(it.get(u'internal_id') if it.get(u'internal_id') is not None else it.get(u'int_cd')),
                it.get(u'category'),
                it.get(u'variant'),
                it.get(u'quality'),
                it.get(u'reusable_status'),
                it.get(u'compatibility_status'),
                it.get(u'source'),
                it.get(u'confidence'),
                _as_text(it.get(u'reason'))[:48],
            )
        )
    lines.append(
        u'consumables_provenance vehicle_scope=selected read_only=yes '
        u'inventory_read=no network=no mutation=no recommendations=no'
    )
    return lines


_PII_MARKERS = (
    u'@', u'http://', u'https://', u'www.',
)
_FORBIDDEN_TOKENS = (
    u'install', u'remove', u'swap', u'buy', u'sell',
    u'setinstalled', u'setconsumables', u'mayinstall',
    u'recommend', u'advice', u'купить', u'поставить', u'заменить', u'снять',
)


def log_has_pii(text):
    s = _as_text(text).lower()
    for m in _PII_MARKERS:
        if m in s:
            return True
    return False


def log_has_forbidden(text):
    """Whole-token / snake segment check — avoid substring false positives."""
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
        for seg in p.split(u'_'):
            if seg in _FORBIDDEN_TOKENS:
                return True
    return False
