# -*- coding: utf-8 -*-
"""Stage 0F — crew / skills read-only model (pure, no PII)."""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

CREW_STATUS_OK = u'ok'
CREW_STATUS_PARTIAL = u'partial'
CREW_STATUS_UNAVAILABLE = u'unavailable'
CREW_STATUS_ERROR = u'error'

MATCH_NATIVE = u'native'
MATCH_OTHER = u'trained_for_other'
MATCH_UNKNOWN = u'unknown'

SKILL_LEARNED = u'learned'
SKILL_LEARNING = u'learning'
SKILL_UNKNOWN = u'unknown'

SPECIAL_ZERO = u'zero'
SPECIAL_REGULAR = u'regular'
SPECIAL_UNKNOWN = u'unknown'

GROUP_GROUP = u'group'
GROUP_PERSONAL = u'personal'
GROUP_UNKNOWN = u'unknown'

GROUP_SOURCE_DESCRIPTOR = u'descriptor'
GROUP_SOURCE_CLIENT_CATALOG = u'client_catalog'
GROUP_SOURCE_CONFIRMED_FALLBACK = u'confirmed_fallback'
GROUP_SOURCE_UNKNOWN = u'unknown'

FREE_YES = u'yes'
FREE_NO = u'no'
FREE_UNKNOWN = u'unknown'

# WG 2.3.1 skills_constants (scripts.pkg audit, Jul 2026).
# COMMON_SKILLS_ORDERED = ('brotherhood', 'repair', 'camouflage')
# fireFighting lives in RADIOMAN_SKILLS, not COMMON_SKILLS.
_WG_COMMON_SKILLS = frozenset((
    u'brotherhood', u'repair', u'camouflage',
))
_WG_SKILLS_BY_ROLE = {
    u'commander': frozenset((
        u'commander_coordination', u'commander_eagleeye', u'commander_emergency',
        u'commander_enemyshotpredictor', u'commander_holdline', u'commander_practical',
        u'commander_sixthsense', u'commander_staysharp', u'commander_tutor',
    )),
    u'gunner': frozenset((
        u'gunner_armorer', u'gunner_focus', u'gunner_lonewolf', u'gunner_pointblast',
        u'gunner_quickaiming', u'gunner_rancorous', u'gunner_smoothturret', u'gunner_sniper',
    )),
    u'driver': frozenset((
        u'driver_badroadsking', u'driver_bulletproof', u'driver_motorexpert',
        u'driver_rammingmaster', u'driver_reliableplacement', u'driver_smoothdriving',
        u'driver_suspensionrepair', u'driver_virtuoso',
    )),
    u'radioman': frozenset((
        u'firefighting', u'radioman_battletempered', u'radioman_expert', u'radioman_finder',
        u'radioman_interference', u'radioman_sidebyside', u'radioman_signalinterception',
        u'radioman_threatsearch',
    )),
    u'loader': frozenset((
        u'loader_ammunitionimprove', u'loader_desperado', u'loader_intuition',
        u'loader_magmastery', u'loader_melee', u'loader_pedant',
        u'loader_perfectcharge', u'loader_secondchance',
    )),
}
_WG_ALL_VALID_SKILLS = _WG_COMMON_SKILLS | frozenset(
    sid for bag in _WG_SKILLS_BY_ROLE.values() for sid in bag
)

# Backward-compatible aliases for classification fallback/tests.
_CONFIRMED_COMMON_SKILLS = _WG_COMMON_SKILLS
_CONFIRMED_ROLE_SKILLS = frozenset(
    sid for bag in _WG_SKILLS_BY_ROLE.values() for sid in bag
)

_CREW_ROLE_TYPES = frozenset(_WG_SKILLS_BY_ROLE.keys())


def normalize_skill_id(skill_id):
    return _as_text(skill_id).lower().replace(u'-', u'_')


def resolve_skill_catalogs(
    client_common_skills=None,
    client_role_skills=None,
    client_skills_by_role=None,
):
    """
    WG 2.3.1 catalogs: COMMON_SKILLS + SKILLS_BY_ROLES.
    Client tuples override fallback; ids are normalized to lowercase.
    """
    commons = None
    by_role = None
    if client_common_skills is not None:
        try:
            commons = frozenset(normalize_skill_id(x) for x in list(client_common_skills) if x)
        except Exception:
            commons = None
    if client_skills_by_role is not None:
        try:
            mapped = {}
            for role, bag in client_skills_by_role.items():
                rid = normalize_skill_id(role)
                if rid not in _CREW_ROLE_TYPES:
                    continue
                mapped[rid] = frozenset(
                    normalize_skill_id(x) for x in list(bag or ()) if x
                )
            if mapped:
                by_role = mapped
        except Exception:
            by_role = None
    if commons is None:
        commons = _WG_COMMON_SKILLS
    if by_role is None:
        by_role = dict(_WG_SKILLS_BY_ROLE)
    all_valid = frozenset(commons)
    for bag in by_role.values():
        all_valid |= frozenset(bag or ())
    return commons, by_role, all_valid


def skill_role_owner(skill_id):
    sid = normalize_skill_id(skill_id)
    if sid == u'firefighting':
        return u'radioman'
    for prefix, role in (
        (u'commander_', u'commander'),
        (u'gunner_', u'gunner'),
        (u'driver_', u'driver'),
        (u'radioman_', u'radioman'),
        (u'loader_', u'loader'),
    ):
        if sid.startswith(prefix):
            return role
    return None


def member_skill_allowed(member, skill_id, commons, skills_by_role):
    """Skill exists in WG catalog and is usable by this tankman's roles."""
    sid = normalize_skill_id(skill_id)
    if not sid:
        return False, u'missing_skill_id'
    if sid not in (commons | frozenset(
        s for bag in (skills_by_role or {}).values() for s in (bag or ())
    )):
        return False, u'unknown_skill_id'
    owner = skill_role_owner(sid)
    roles = []
    if isinstance(member, dict):
        primary = normalize_skill_id(member.get(u'primary_role_id'))
        if primary:
            roles.append(primary)
        for rid in member.get(u'additional_role_ids') or []:
            r = normalize_skill_id(rid)
            if r and r not in roles:
                roles.append(r)
    if owner is None:
        if sid in commons:
            return True, u'common_catalog'
        return False, u'not_in_common_catalog'
    if owner not in roles:
        return False, u'role_mismatch'
    role_catalog = (skills_by_role or {}).get(owner) or _WG_SKILLS_BY_ROLE.get(owner)
    if role_catalog and sid in role_catalog:
        return True, u'role_catalog'
    return False, u'not_in_role_catalog'

_FORBIDDEN_CREW_MUTATORS = (
    u'recruit', u'dismiss', u'restore', u'retrain', u'train',
    u'movecrew', u'unequip', u'equipcrew', u'setcrew',
    u'resetskills', u'dropSkills', u'learnskill', u'addskill',
)

_PII_LOG_MARKERS = (
    u'firstname', u'lastname', u'fullname', u'fullnameid', u'fullnamename',
    u'accountid', u'accountdbid', u'databaseid', u'inventoryid', u'invid',
    u'passport', u'iconfile', u'portrait',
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


def normalize_skill_level(level, max_level=100):
    """
    Keep numeric level as reported. Do not round 99.9→100.
    Clamp only if clearly outside [0, max] by float error.
    """
    lv = _safe_float(level)
    if lv is None:
        return None
    if max_level is not None:
        mx = float(max_level)
        if lv < 0.0:
            return 0.0
        if lv > mx:
            # only clamp tiny float overshoot
            if lv <= mx + 1e-6:
                return mx
            return lv  # leave as-is if wildly out — caller marks unknown units
    return lv


def vehicle_match_status(is_in_native=None, native_type_cd=None, current_type_cd=None):
    if is_in_native is True:
        return MATCH_NATIVE, u'isInNativeTank'
    if is_in_native is False:
        return MATCH_OTHER, u'not_native'
    if native_type_cd is not None and current_type_cd is not None:
        if native_type_cd == current_type_cd:
            return MATCH_NATIVE, u'type_cd_equal'
        return MATCH_OTHER, u'type_cd_differ'
    return MATCH_UNKNOWN, u'match_api_insufficient'


def classify_skill_group(
    skill_id,
    role_type=None,
    type_name=None,
    is_common_flag=None,
    client_common_skills=None,
    client_role_skills=None,
):
    """
    group | personal | unknown with provenance.
    Priority: descriptor flag/roleType → runtime COMMON_SKILLS → confirmed fallback
    → roleType role / role catalogs → unknown (never silent personal fallback).
    typeName alone is not used: SkillTypeName / CommonSkill reader ≠ COMMON_SKILLS.
    """
    sid = _as_text(skill_id).lower()
    rt = _as_text(role_type).lower()

    if is_common_flag is True:
        return GROUP_GROUP, GROUP_SOURCE_DESCRIPTOR, u'api_common_flag'
    if is_common_flag is False:
        return GROUP_PERSONAL, GROUP_SOURCE_DESCRIPTOR, u'api_personal_flag'

    # items.tankmen.getSkillRoleType → COMMON_SKILL_ROLE_TYPE ('common')
    if rt in (u'common', u'common_skill'):
        return GROUP_GROUP, GROUP_SOURCE_DESCRIPTOR, u'roleType_common'

    if client_common_skills is not None:
        try:
            commons = frozenset(_as_text(x).lower() for x in list(client_common_skills))
            if sid and sid in commons:
                return GROUP_GROUP, GROUP_SOURCE_CLIENT_CATALOG, u'COMMON_SKILLS'
        except Exception:
            pass

    if sid and sid in _CONFIRMED_COMMON_SKILLS:
        return GROUP_GROUP, GROUP_SOURCE_CONFIRMED_FALLBACK, u'COMMON_SKILLS_ORDERED'

    # getSkillRoleType returns commander|gunner|driver|radioman|loader for role skills
    if rt in _CREW_ROLE_TYPES:
        return GROUP_PERSONAL, GROUP_SOURCE_DESCRIPTOR, u'roleType_role'

    if client_role_skills is not None:
        try:
            roles = frozenset(_as_text(x).lower() for x in list(client_role_skills))
            if sid and sid in roles:
                return GROUP_PERSONAL, GROUP_SOURCE_CLIENT_CATALOG, u'role_skill_catalog'
        except Exception:
            pass

    if sid and sid in _CONFIRMED_ROLE_SKILLS:
        return GROUP_PERSONAL, GROUP_SOURCE_CONFIRMED_FALLBACK, u'role_skill_catalog'

    if not sid:
        return GROUP_UNKNOWN, GROUP_SOURCE_UNKNOWN, u'missing_skill_id'
    return GROUP_UNKNOWN, GROUP_SOURCE_UNKNOWN, u'unproven_skill_id'


def classify_special(is_zero=None):
    if is_zero is True:
        return SPECIAL_ZERO, u'isZero'
    if is_zero is False:
        return SPECIAL_REGULAR, u'not_zero'
    return SPECIAL_UNKNOWN, u'special_unknown'


def classify_skill_state(level, max_level=100, in_progress_names=None, skill_id=None):
    lv = normalize_skill_level(level, max_level)
    if lv is None:
        return SKILL_UNKNOWN, None, u'level_missing'
    mx = float(max_level) if max_level is not None else 100.0
    sid = _as_text(skill_id)
    if in_progress_names is not None and sid:
        try:
            if sid in list(in_progress_names):
                return SKILL_LEARNING, lv, u'skillsInProgress'
        except Exception:
            pass
    if lv < mx:
        return SKILL_LEARNING, lv, u'level_below_max'
    return SKILL_LEARNED, lv, u'level_at_max'


def build_skill_record(
    skill_id=None,
    state=SKILL_UNKNOWN,
    level=None,
    special_status=SPECIAL_UNKNOWN,
    group_status=GROUP_UNKNOWN,
    reason=u'',
    group_source=GROUP_SOURCE_UNKNOWN,
    group_reason=u'',
):
    return {
        u'skill_id': skill_id,
        u'state': state if state in (SKILL_LEARNED, SKILL_LEARNING, SKILL_UNKNOWN) else SKILL_UNKNOWN,
        u'level': level,
        u'special_status': special_status,
        u'group_status': group_status,
        u'group_source': group_source or GROUP_SOURCE_UNKNOWN,
        u'group_reason': group_reason or u'',
        u'reason': reason or u'',
    }


def build_member_record(
    ordinal,
    primary_role_id=None,
    additional_role_ids=None,
    qualification_level=None,
    vehicle_match_status=MATCH_UNKNOWN,
    skills=None,
    current_skill_id=None,
    current_skill_progress=None,
    free_skill_slot_status=FREE_UNKNOWN,
    slot_index=None,
    empty=False,
    reason=u'',
):
    add = list(additional_role_ids or [])
    add_sorted = sorted([_as_text(x) for x in add if x is not None])
    sk = list(skills or [])
    sk_sorted = sorted(sk, key=lambda s: (_as_text((s or {}).get(u'skill_id')),))
    return {
        u'ordinal': ordinal,
        u'slot_index': slot_index,
        u'empty': bool(empty),
        u'primary_role_id': primary_role_id,
        u'additional_role_ids': add_sorted,
        u'qualification_level': qualification_level,
        u'vehicle_match_status': vehicle_match_status,
        u'skills': sk_sorted,
        u'current_skill_id': current_skill_id,
        u'current_skill_progress': current_skill_progress,
        u'free_skill_slot_status': free_skill_slot_status,
        u'reason': reason or u'',
    }


def classify_member_scalars(data, ordinal, client_common_skills=None, client_role_skills=None):
    """
    Pure member build from extracted scalars (no client objects, no PII fields).
    Expected keys: empty, slot_index, primary_role_id, additional_role_ids,
    qualification_level, is_in_native, native_type_cd, current_type_cd,
    skills (list of skill scalar dicts), skills_in_progress (list of ids),
    has_new_skill, new_skills_count, member_error
    """
    if not isinstance(data, dict):
        return build_member_record(ordinal, empty=True, reason=u'bad_member_data')
    if data.get(u'member_error'):
        return build_member_record(
            ordinal,
            slot_index=data.get(u'slot_index'),
            reason=u'member_error:%s' % data[u'member_error'],
        )
    if data.get(u'empty') is True:
        return build_member_record(
            ordinal,
            slot_index=data.get(u'slot_index'),
            empty=True,
            reason=u'empty_slot',
        )

    match, match_reason = vehicle_match_status(
        is_in_native=data.get(u'is_in_native'),
        native_type_cd=data.get(u'native_type_cd'),
        current_type_cd=data.get(u'current_type_cd'),
    )
    in_progress = data.get(u'skills_in_progress')
    commons = client_common_skills
    if commons is None:
        commons = data.get(u'client_common_skills')
    roles = client_role_skills
    if roles is None:
        roles = data.get(u'client_role_skills')
    skills_out = []
    for sk in list(data.get(u'skills') or []):
        if not isinstance(sk, dict):
            continue
        sid = sk.get(u'skill_id')
        if sid is None or sid == u'':
            skills_out.append(build_skill_record(reason=u'missing_skill_id'))
            continue
        state, level, sreason = classify_skill_state(
            sk.get(u'level'),
            max_level=sk.get(u'max_level') or 100,
            in_progress_names=in_progress,
            skill_id=sid,
        )
        special, _ = classify_special(sk.get(u'is_zero'))
        group, gsrc, greason = classify_skill_group(
            sid,
            role_type=sk.get(u'role_type'),
            type_name=sk.get(u'type_name'),
            is_common_flag=sk.get(u'is_common'),
            client_common_skills=commons,
            client_role_skills=roles,
        )
        skills_out.append(build_skill_record(
            sid, state, level, special, group, sreason,
            group_source=gsrc, group_reason=greason,
        ))

    # current skill: prefer single skillsInProgress; else last learning skill
    current_id = None
    current_prog = None
    try:
        prog_list = list(in_progress) if in_progress is not None else []
    except Exception:
        prog_list = []
    if len(prog_list) == 1:
        current_id = prog_list[0]
    elif len(prog_list) > 1:
        current_id = prog_list[-1]
    else:
        for s in reversed(skills_out):
            if s.get(u'state') == SKILL_LEARNING:
                current_id = s.get(u'skill_id')
                break
    if current_id is not None:
        for s in skills_out:
            if s.get(u'skill_id') == current_id:
                current_prog = s.get(u'level')
                break

    free = FREE_UNKNOWN
    if data.get(u'has_new_skill') is True:
        free = FREE_YES
    elif data.get(u'has_new_skill') is False:
        free = FREE_NO
    else:
        nsc = data.get(u'new_skills_count')
        if nsc is not None:
            try:
                free = FREE_YES if int(nsc) > 0 else FREE_NO
            except Exception:
                free = FREE_UNKNOWN

    roles_add = data.get(u'additional_role_ids') or []
    return build_member_record(
        ordinal,
        primary_role_id=data.get(u'primary_role_id'),
        additional_role_ids=roles_add,
        qualification_level=normalize_skill_level(
            data.get(u'qualification_level'), 100,
        ),
        vehicle_match_status=match,
        skills=skills_out,
        current_skill_id=current_id,
        current_skill_progress=current_prog,
        free_skill_slot_status=free,
        slot_index=data.get(u'slot_index'),
        empty=False,
        reason=match_reason,
    )


def build_crew_model(
    member_datas,
    expected_slots=None,
    error=None,
    present=True,
    client_common_skills=None,
    client_role_skills=None,
    client_skills_by_role=None,
):
    if error:
        return {
            u'status': CREW_STATUS_ERROR,
            u'expected_slots': expected_slots,
            u'occupied_slots': 0,
            u'empty_slots': 0,
            u'members': [],
            u'reason': _as_text(error)[:96],
        }
    if not present:
        return {
            u'status': CREW_STATUS_UNAVAILABLE,
            u'expected_slots': expected_slots,
            u'occupied_slots': 0,
            u'empty_slots': 0,
            u'members': [],
            u'reason': u'crew_api_missing',
        }
    if member_datas is None:
        return {
            u'status': CREW_STATUS_PARTIAL,
            u'expected_slots': expected_slots,
            u'occupied_slots': 0,
            u'empty_slots': 0,
            u'members': [],
            u'reason': u'crew_unreadable',
        }

    members = []
    occupied = 0
    empty = 0
    any_err = False
    any_unknown = False
    for i, md in enumerate(list(member_datas)):
        ordinal = i + 1
        try:
            mem = classify_member_scalars(
                md if isinstance(md, dict) else {},
                ordinal,
                client_common_skills=client_common_skills,
                client_role_skills=client_role_skills,
            )
        except Exception as ex:
            any_err = True
            mem = build_member_record(ordinal, reason=u'classify_fail:%s' % ex)
        members.append(mem)
        if mem.get(u'empty'):
            empty += 1
        else:
            occupied += 1
        if mem.get(u'reason', u'').startswith(u'member_error') or mem.get(u'reason', u'').startswith(u'classify_fail'):
            any_err = True
        if mem.get(u'vehicle_match_status') == MATCH_UNKNOWN and not mem.get(u'empty'):
            any_unknown = True

    exp = expected_slots
    if exp is None:
        exp = len(members)

    if any_err:
        status, reason = CREW_STATUS_PARTIAL, u'partial_member_errors'
    elif any_unknown:
        status, reason = CREW_STATUS_PARTIAL, u'partial_unknown'
    else:
        status, reason = CREW_STATUS_OK, u'ok'

    out = {
        u'status': status,
        u'expected_slots': exp,
        u'occupied_slots': occupied,
        u'empty_slots': empty,
        u'members': members,
        u'reason': reason,
    }
    if client_common_skills is not None:
        out[u'client_common_skills'] = client_common_skills
    if client_role_skills is not None:
        out[u'client_role_skills'] = client_role_skills
    if client_skills_by_role is not None:
        out[u'client_skills_by_role'] = client_skills_by_role
    return out


def format_stage0f_log_lines(model):
    lines = []
    if not isinstance(model, dict):
        lines.append(u'crew_summary status=unavailable expected=0 occupied=0 empty=0 reason=no_model')
        return lines
    lines.append(
        u'crew_summary status=%s expected=%s occupied=%s empty=%s reason=%s' % (
            model.get(u'status') or u'unknown',
            model.get(u'expected_slots'),
            model.get(u'occupied_slots'),
            model.get(u'empty_slots'),
            _as_text(model.get(u'reason'))[:64],
        )
    )
    for m in model.get(u'members') or []:
        if not isinstance(m, dict):
            continue
        if m.get(u'empty'):
            lines.append(
                u'crew_member ordinal=%s empty=1 slot_index=%s reason=%s' % (
                    m.get(u'ordinal'),
                    m.get(u'slot_index'),
                    _as_text(m.get(u'reason'))[:48],
                )
            )
            continue
        add = u','.join([_as_text(x) for x in (m.get(u'additional_role_ids') or [])[:6]])
        lines.append(
            u'crew_member ordinal=%s primary_role=%s additional_roles=%s qualification=%s vehicle_match=%s skills_count=%s current_skill=%s current_progress=%s free_skill_slot=%s reason=%s' % (
                m.get(u'ordinal'),
                m.get(u'primary_role_id'),
                add,
                m.get(u'qualification_level'),
                m.get(u'vehicle_match_status'),
                len(m.get(u'skills') or []),
                m.get(u'current_skill_id'),
                m.get(u'current_skill_progress'),
                m.get(u'free_skill_slot_status'),
                _as_text(m.get(u'reason'))[:48],
            )
        )
        for si, sk in enumerate(m.get(u'skills') or []):
            if not isinstance(sk, dict):
                continue
            lines.append(
                u'crew_skill member=%s index=%s skill_id=%s state=%s level=%s special=%s group=%s group_source=%s group_reason=%s reason=%s' % (
                    m.get(u'ordinal'),
                    si + 1,
                    sk.get(u'skill_id'),
                    sk.get(u'state'),
                    sk.get(u'level'),
                    sk.get(u'special_status'),
                    sk.get(u'group_status'),
                    sk.get(u'group_source') or GROUP_SOURCE_UNKNOWN,
                    _as_text(sk.get(u'group_reason'))[:48],
                    _as_text(sk.get(u'reason'))[:32],
                )
            )
    return lines


def log_has_pii(text):
    t = _as_text(text).lower().replace(u'_', u'')
    for m in _PII_LOG_MARKERS:
        if m in t:
            return True
    return False


def is_forbidden_crew_mutator_name(name):
    n = _as_text(name).lower().replace(u'_', u'')
    if n.startswith(u'may') or n.startswith(u'is') or n.startswith(u'get') or n.startswith(u'has'):
        return False
    for b in _FORBIDDEN_CREW_MUTATORS:
        b2 = b.lower().replace(u'_', u'')
        if n == b2 or b2 in n:
            return True
    return False


# Availability matrix (documentation for reports/tests)
AVAILABILITY_MATRIX = (
    (u'expected_slots', u'Vehicle.descriptor.type.crewRoles|len(crew)', u'AVAILABLE'),
    (u'occupied_slots', u'crew slots non-None', u'AVAILABLE'),
    (u'empty_slots', u'crew slots None', u'AVAILABLE'),
    (u'local member ordinal', u'snapshot-local 1..N', u'AVAILABLE'),
    (u'primary_role_id', u'Tankman.role', u'AVAILABLE'),
    (u'additional_role_ids', u'Tankman.combinedRoles[1:]', u'AVAILABLE'),
    (u'qualification_level', u'Tankman.roleLevel', u'AVAILABLE'),
    (u'native_vehicle_id', u'vehicleNativeDescr.type.compactDescr', u'AVAILABLE'),
    (u'current_vehicle_id', u'vehicleDescr.type.compactDescr', u'AVAILABLE'),
    (u'vehicle_match_status', u'isInNativeTank', u'AVAILABLE'),
    (u'learned_skill_ids', u'Tankman.skills[].name', u'AVAILABLE'),
    (u'learned_skill_level', u'TankmanSkill.level', u'AVAILABLE'),
    (u'current_skill_id', u'skillsInProgress / incomplete last', u'PARTIAL'),
    (u'current_skill_progress', u'skill.level while learning', u'PARTIAL'),
    (u'free_skill_slot', u'hasNewSkill / newSkillsCount', u'AVAILABLE'),
    (u'special/zero skill flag', u'TankmanSkill.isZero', u'AVAILABLE'),
    (u'group skill flag', u'roleType/COMMON_SKILLS', u'PARTIAL'),
)
