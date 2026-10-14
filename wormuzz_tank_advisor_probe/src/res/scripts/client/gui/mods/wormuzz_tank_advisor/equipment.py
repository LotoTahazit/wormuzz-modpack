# -*- coding: utf-8 -*-
"""Equipment family normalization (pure). Id/tags first; RU text only for display."""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

# Family ← internal id fragments (lowercase, separators stripped). Order matters.
_EQ_ID_RULES = (
    # experimental kits before generic fragments
    (u'experimental_fire_control', (u'firecontrol', u'modernizedaimdrivesfirecontrol', u'experimentalaim')),
    (u'experimental_mobility', (u'mobilityenhancement', u'experimentalturbo', u'modernizedturbo')),
    (u'experimental_survivability', (u'experimentalsurviv', u'modernizedextrahealth', u'modernizedhardening')),
    (u'ventilation', (u'ventilation',)),
    (u'rammer', (u'rammer',)),
    (u'stabilizer', (u'stabilizer', u'aimingstabilizer')),
    (u'aiming_drives', (u'aimdrives', u'aimingdrives', u'enhancedaimdrives')),
    (u'improved_aiming', (u'improvedsights',)),
    (u'optics', (u'coatedoptics',)),
    (u'hardening', (u'extrahealthreserve', u'hardening')),
    (u'turbo', (u'turbocharger',)),
    # additionalInvisibilityDevice — маскировка (не вентиляция)
    (u'exhaust', (u'invisibilitydevice', u'additinvisibility', u'additionalinvisibility')),
    (u'commander_vision', (u'commandersview',)),
    (u'rotation_mechanism', (u'rotationmechanism',)),
    (u'improved_configuration', (u'improvedconfiguration',)),
    (u'radio', (u'radiocommunication',)),
)

# Display-only family fallback from localized text (never for installed exact names).
# «Система отвода пороховых газов» = deluxImprovedVentilation (ventilation), NOT exhaust.
_EQ_NAME_RULES = (
    (u'ventilation', (u'вентиляц', u'пороховых газов', u'отвода пороховых')),
    (u'rammer', (u'досылател',)),
    (u'stabilizer', (u'стабилизатор',)),
    (u'aiming_drives', (u'приводы наводки', u'привод наводки')),
    (u'improved_aiming', (u'улучшенный прицел',)),
    (u'optics', (u'просветл', u'трофейная оптика', u'юстированн',)),
    (u'hardening', (u'закалк',)),
    (u'turbo', (u'турбонагнетател',)),
    (u'exhaust', (u'малошумная', u'система выхлопа', u'трофейная система выхлопа')),
    (u'commander_vision', (u'командирский обзорный', u'обзорный прибор')),
    (u'rotation_mechanism', (u'механизм поворота', u'механизмы поворота', u'поворота башни')),
    (u'improved_configuration', (u'усовершенствованная компоновка',)),
    (u'experimental_fire_control', (u'управления огнём', u'управления огнем')),
    (u'experimental_mobility', (u'повышения мобильности',)),
)

# Family → generic category label for explanations only (not installed item titles).
FAMILY_LABEL_RU = {
    u'ventilation': u'вентиляция',
    u'rammer': u'досылатель',
    u'stabilizer': u'стабилизатор',
    u'aiming_drives': u'приводы наводки',
    u'improved_aiming': u'улучшенный прицел',
    u'optics': u'оптика',
    u'hardening': u'закалка',
    u'turbo': u'турбонагнетатель',
    u'exhaust': u'система выхлопа',
    u'commander_vision': u'командирский обзор',
    u'rotation_mechanism': u'механизмы поворота',
    u'improved_configuration': u'компоновка',
}

SCOPE_LEGACY_CATEGORY = u'scope'
SCOPE_MIGRATED_TO = u'improved_aiming'

_SPECIAL_ID_MARKERS = (
    u'delux', u'deluxe', u'trophy', u'bounty', u'bond',
    u'modernized', u'experimental', u'battlebooster', u'directive',
)

_STANDARD_STEMS = {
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

STANDARD_REC_FAMILIES = frozenset(_STANDARD_STEMS.keys())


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


def _id_key(eq_id):
    return _as_text(eq_id).lower().replace(u'_', u'').replace(u'-', u'')


def _stable_name(name):
    raw = _as_text(name)
    cut = raw.find(u'(Класс')
    if cut < 0:
        cut = raw.find(u'(класс')
    if cut >= 0:
        return raw[:cut]
    return raw


def is_special_equipment_id(eq_id):
    key = _id_key(eq_id)
    if not key:
        return False
    for m in _SPECIAL_ID_MARKERS:
        if m in key:
            return True
    return False


def is_standard_family_id(eq_id, family=None):
    """True if id looks like a normal (non-special) module of a known stem."""
    if not eq_id or is_special_equipment_id(eq_id):
        return False
    key = _id_key(eq_id)
    families = (family,) if family else _STANDARD_STEMS.keys()
    for fam in families:
        for stem in _STANDARD_STEMS.get(fam) or ():
            if _id_key(stem) in key:
                return True
    return False


def detect_variant(eq_id, tags=None):
    key = _id_key(eq_id)
    tagset = set()
    try:
        for t in list(tags or []):
            tagset.add(_as_text(t).lower())
    except Exception:
        pass
    if u'experimental' in key or u'experimental' in tagset:
        return u'experimental'
    if u'trophy' in key or u'trophy' in tagset:
        return u'trophy'
    if u'bounty' in key or u'bond' in key or u'delux' in key or u'deluxe' in key:
        return u'bond'
    if u'modernized' in key or u'improved' in key and u'tier' not in key:
        # modernized* often bond/improved line
        if u'modernized' in key:
            return u'improved'
    if u'tier' in key or key.startswith(u'improved') or key.startswith(u'tank') or key.startswith(u'aiming') or key.startswith(u'coated') or key.startswith(u'enhanced') or key.startswith(u'extra') or key.startswith(u'turbo') or key.startswith(u'additional') or key.startswith(u'commanders'):
        return u'standard'
    if is_special_equipment_id(eq_id):
        return u'special'
    return u'standard'


def category_from_internal_id(eq_id):
    if not eq_id:
        return None
    key = _id_key(eq_id)
    for cat, frags in _EQ_ID_RULES:
        for frag in frags:
            if frag.replace(u'_', u'') in key:
                return cat
    return None


def category_from_localized_name(name):
    key = _stable_name(name).lower().strip()
    if not key:
        return None
    for cat, frags in _EQ_NAME_RULES:
        for frag in frags:
            if frag in key:
                return cat
    return None


def family_from_item(item):
    """Return family code or None. Prefers internal id."""
    if isinstance(item, dict):
        eq_id = item.get(u'id')
        name = item.get(u'name') or item.get(u'user_name')
        tags = item.get(u'tags')
    else:
        eq_id, name, tags = None, item, None
    cat = category_from_internal_id(eq_id) if eq_id else None
    if cat:
        return cat
    return category_from_localized_name(name)


def normalize_equipment_item(item):
    """
    Unified record:
      id, name, family, category(=family), variant, special, match_source, confidence
    """
    eq_id = name = tags = slot = None
    occupied = True
    if isinstance(item, dict):
        if item.get(u'empty') or item.get(u'occupied') is False:
            occupied = False
        eq_id = item.get(u'id')
        name = item.get(u'name') or item.get(u'user_name')
        tags = item.get(u'tags')
        slot = item.get(u'slot_index')
        if item.get(u'occupied') is False or eq_id in (None, u'', u'empty') and not name:
            if item.get(u'empty') or item.get(u'occupied') is False:
                occupied = False
    else:
        name = item

    name_txt = _as_text(name) if name is not None else u''
    id_txt = _as_text(eq_id) if eq_id is not None else u''

    if not occupied or (not id_txt and not name_txt and item is None):
        return {
            u'id': None,
            u'name': u'',
            u'family': u'empty',
            u'category': u'empty',
            u'variant': u'empty',
            u'special': False,
            u'occupied': False,
            u'slot_index': slot,
            u'match_source': u'empty',
            u'confidence': u'confirmed',
        }

    fam = category_from_internal_id(id_txt) if id_txt else None
    src = u'internal_id'
    conf = u'confirmed'
    if fam is None:
        fam = category_from_localized_name(name_txt) if name_txt else None
        src = u'localized_name'
        conf = u'fallback'
    if fam is None:
        fam = u'unknown'
        src = u'unknown'
        conf = u'unknown'

    special = bool(is_special_equipment_id(id_txt)) or fam.startswith(u'experimental_')
    if isinstance(item, dict) and item.get(u'special'):
        special = True
    variant = detect_variant(id_txt, tags)
    if special and variant == u'standard':
        variant = u'special'

    return {
        u'id': id_txt or None,
        u'name': name_txt,
        u'family': fam,
        u'category': fam,  # backward compatible
        u'variant': variant,
        u'special': special,
        u'occupied': True,
        u'slot_index': slot,
        u'match_source': src,
        u'confidence': conf,
    }


def classify_equipment_item(item):
    """Backward-compatible wrapper used by Stage 0C–0J."""
    n = normalize_equipment_item(item)
    return {
        u'id': n.get(u'id'),
        u'name': n.get(u'name'),
        u'category': n.get(u'family'),
        u'family': n.get(u'family'),
        u'variant': n.get(u'variant'),
        u'special': n.get(u'special'),
        u'occupied': n.get(u'occupied', True),
        u'slot_index': n.get(u'slot_index'),
        u'match_source': n.get(u'match_source'),
        u'confidence': n.get(u'confidence'),
    }


def classify_equipment_list(items):
    if items is None:
        return []
    out = []
    try:
        seq = list(items)
    except Exception:
        return []
    for it in seq:
        if it is None:
            out.append(classify_equipment_item({u'empty': True, u'occupied': False}))
            continue
        out.append(classify_equipment_item(it))
    return out
