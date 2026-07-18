# -*- coding: utf-8 -*-
"""MVP 0.2.3 — actionable personal advice (pure). Uses existing report fields only."""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

try:
    from core import advisor_delta as _delta
except Exception:
    try:
        import advisor_delta as _delta
    except Exception:
        _delta = None

try:
    from core.equipment import (
        normalize_equipment_item, STANDARD_REC_FAMILIES, is_special_equipment_id,
        FAMILY_LABEL_RU,
    )
except Exception:
    try:
        from equipment import (
            normalize_equipment_item, STANDARD_REC_FAMILIES, is_special_equipment_id,
            FAMILY_LABEL_RU,
        )
    except Exception:
        normalize_equipment_item = None
        STANDARD_REC_FAMILIES = frozenset()
        is_special_equipment_id = None
        FAMILY_LABEL_RU = {}

# Role-relevant metrics (order = preference for strengths)
_ROLE_METRICS = {
    u'scout_clip': (u'assist_avg', u'spotted_avg', u'survival_rate', u'damage_avg', u'frags_avg'),
    u'passive_scout_clip': (u'assist_avg', u'spotted_avg', u'survival_rate', u'damage_avg'),
    u'passive_scout': (u'assist_avg', u'spotted_avg', u'survival_rate', u'damage_avg'),
    u'active_scout': (u'spotted_avg', u'assist_avg', u'survival_rate', u'damage_avg'),
    u'clip_support': (u'assist_avg', u'frags_avg', u'damage_avg', u'survival_rate'),
    u'sniper_td': (u'damage_avg', u'hit_rate', u'frags_avg', u'survival_rate'),
    u'assault_td': (u'damage_avg', u'frags_avg', u'survival_rate', u'blocked_avg'),
    u'ht_front': (u'blocked_avg', u'damage_avg', u'survival_rate', u'frags_avg'),
    u'ht_support': (u'damage_avg', u'blocked_avg', u'survival_rate', u'assist_avg'),
    u'mobile_fire': (u'damage_avg', u'assist_avg', u'survival_rate', u'frags_avg'),
    u'universal_mt': (u'damage_avg', u'assist_avg', u'survival_rate', u'frags_avg'),
    u'spg': (u'damage_avg', u'assist_avg', u'survival_rate'),
}

_WEAKNESS_FIX = {
    u'damage_avg': (u'rammer', u'aiming_drives', u'improved_aiming', u'stabilizer', u'turbo'),
    u'frags_avg': (u'rammer', u'aiming_drives', u'stabilizer'),
    u'hit_rate': (u'aiming_drives', u'improved_aiming', u'stabilizer'),
    u'assist_avg': (u'optics', u'exhaust', u'commander_vision'),
    u'spotted_avg': (u'optics', u'commander_vision', u'exhaust'),
    u'survival_rate': (u'hardening', u'improved_configuration', u'turbo'),
    u'blocked_avg': (u'hardening',),
}

# Role default upgrade order when fit has no clear weakness yet.
_ROLE_GOALS = {
    u'active_scout': (u'optics', u'exhaust', u'commander_vision', u'stabilizer'),
    u'passive_scout': (u'exhaust', u'optics', u'commander_vision'),
    u'scout_clip': (u'optics', u'exhaust', u'commander_vision', u'stabilizer'),
    u'passive_scout_clip': (u'exhaust', u'optics', u'commander_vision'),
    u'clip_support': (u'aiming_drives', u'stabilizer', u'optics', u'turbo', u'ventilation'),
    u'sniper_td': (u'aiming_drives', u'improved_aiming', u'stabilizer', u'rammer'),
    u'assault_td': (u'rammer', u'hardening', u'stabilizer', u'ventilation'),
    u'ht_front': (u'hardening', u'rammer', u'ventilation', u'stabilizer'),
    u'ht_support': (u'rammer', u'stabilizer', u'ventilation', u'aiming_drives'),
    u'mobile_fire': (u'rammer', u'turbo', u'stabilizer', u'aiming_drives'),
    u'universal_mt': (u'rammer', u'stabilizer', u'aiming_drives', u'ventilation'),
    u'spg': (u'rammer', u'aiming_drives', u'ventilation'),
}

# Short «why keep» for installed families (user-facing).
_KEEP_WHY = {
    u'optics': u'обзор для поддержки',
    u'ventilation': u'чуть быстрее перезарядка и сведение',
    u'stabilizer': u'стабильность при стрельбе с хода',
    u'exhaust': u'маскировка',
    u'commander_vision': u'обзор и засвет',
    u'rammer': u'быстрее перезарядка однозарядного орудия',
    u'aiming_drives': u'быстрее сведение',
    u'improved_aiming': u'лучше точность',
    u'turbo': u'мобильность',
    u'hardening': u'запас прочности',
}


def _gun_dict(report):
    gun = report.get(u'gun') if isinstance(report.get(u'gun'), dict) else {}
    # also accept flat raw-style fields on report
    out = dict(gun)
    for k, src in (
        (u'is_clip', u'gun_is_clip'),
        (u'clip_size', u'gun_clip_size'),
        (u'loading_system', u'gun_loading_system'),
        (u'intra_clip_reload', u'gun_intra_clip_reload'),
        (u'intra_clip_status', u'gun_intra_clip_status'),
    ):
        if out.get(k) is None and report.get(src) is not None:
            out[k] = report.get(src)
    return out


def _compat_row(report, family):
    for row in report.get(u'compatible_equipment') or []:
        if isinstance(row, dict) and row.get(u'category') == family:
            return row
    return None


def rammer_hard_veto(report):
    """
    Hard block for tankRammer recommendations.
    Magazine trait wins even if a mock/API row wrongly says compatible=True.
    Returns (veto: bool, reason: unicode|None, conflict: bool).
    conflict=True when magazine proven but compat row claims True.
    """
    gun = _gun_dict(report or {})
    loading = _t(gun.get(u'loading_system')).lower()
    clip_size = _i(gun.get(u'clip_size'))
    is_clip = bool(gun.get(u'is_clip'))
    intra = gun.get(u'intra_clip_reload')
    intra_st = _t(gun.get(u'intra_clip_status')).lower()
    autoreloader = loading == u'autoreloader' or bool(gun.get(u'is_autoreloader'))

    magazine = (
        is_clip
        or loading == u'magazine'
        or (clip_size is not None and clip_size > 1)
        or autoreloader
    )
    if not magazine and intra_st == u'ok' and intra is not None:
        magazine = True

    row = _compat_row(report, u'rammer')
    api_false = bool(row is not None and row.get(u'compatible') is False)
    api_true = bool(row is not None and row.get(u'compatible') is True)

    if magazine or api_false:
        conflict = bool(magazine and api_true)
        reason = u'magazine_trait' if magazine else u'rammer_compatible_false'
        if magazine and api_false:
            reason = u'magazine_and_api_false'
        elif conflict:
            reason = u'magazine_overrides_false_compatible_true'
        return True, reason, conflict
    return False, None, False


def family_allowed_for_install(report, family):
    """Allow install unless API says incompatible=False. Rammer also needs hard veto clear."""
    if family == u'rammer':
        veto, _, _ = rammer_hard_veto(report)
        if veto:
            return False
    row = _compat_row(report, family)
    if row is None:
        return True
    if row.get(u'compatible') is False:
        return False
    return True


_METRIC_TARGET = {
    u'damage_avg': u'урону',
    u'frags_avg': u'уничтожениям',
    u'assist_avg': u'помощи',
    u'blocked_avg': u'заблокированному урону',
    u'spotted_avg': u'обнаружению',
    u'hit_rate': u'точности',
    u'survival_rate': u'выживаемости',
}

_METRIC_LABEL = {
    u'damage_avg': u'средний урон',
    u'frags_avg': u'уничтоженных противников за бой',
    u'assist_avg': u'помощь союзникам',
    u'blocked_avg': u'заблокированный урон',
    u'spotted_avg': u'обнаруженные противники',
    u'hit_rate': u'точность стрельбы',
    u'survival_rate': u'выживаемость',
}

_METRIC_HUMAN_POS = {
    u'damage_avg': u'Вы хорошо наносите урон',
    u'frags_avg': u'Вы хорошо добиваете противников',
    u'assist_avg': u'Вы хорошо помогаете союзникам',
    u'spotted_avg': u'Вы хорошо обнаруживаете противников',
    u'survival_rate': u'Вы хорошо сохраняете машину',
    u'hit_rate': u'Вы стреляете точно',
    u'blocked_avg': u'Вы хорошо танковете урон',
}

_SCOUT_KEYS = frozenset((
    u'active_scout', u'passive_scout', u'scout_clip', u'passive_scout_clip',
))


def _t(v):
    if v is None:
        return u''
    try:
        return v if isinstance(v, unicode) else unicode(v)
    except Exception:
        return u'%s' % v


def _f(v):
    try:
        if v is None or isinstance(v, bool):
            return None
        return float(v)
    except Exception:
        return None


def _i(v):
    try:
        if v is None or isinstance(v, bool):
            return None
        return int(v)
    except Exception:
        return None


def _pct(v):
    try:
        if abs(v - round(v)) < 0.05:
            return u'%s' % int(round(v))
        return (u'%.1f' % v).replace(u'.', u',')
    except Exception:
        return u'?'


def _num(v, rate=False):
    x = _f(v)
    if x is None:
        return u'?'
    if rate:
        return _pct(x) + u'%'
    if abs(x) >= 100:
        return u'{:,}'.format(int(round(x))).replace(u',', u' ')
    return _pct(x)


def _class_ru(vclass):
    return {u'HT': u'ТТ', u'MT': u'СТ', u'LT': u'ЛТ', u'TD': u'ПТ', u'SPG': u'САУ'}.get(
        vclass, u'танков')


def _baseline_map(report):
    out = {}
    base = report.get(u'player_baseline') or {}
    for m in base.get(u'metrics') or []:
        if isinstance(m, dict) and m.get(u'metric'):
            out[m.get(u'metric')] = m
    return out


def _ev_list(fit, side):
    key = {u'pos': u'evidence_positive', u'neg': u'evidence_negative'}.get(side, side)
    rows = []
    for e in (fit or {}).get(key) or []:
        if not isinstance(e, dict):
            continue
        if e.get(u'metric') in (u'xp_avg', u'win_rate'):
            continue
        rows.append(e)
    return rows


def _role_prefs(role_key):
    return _ROLE_METRICS.get(role_key) or (
        u'damage_avg', u'assist_avg', u'survival_rate', u'frags_avg')


def _sort_by_role(rows, role_key, reverse_pct=True):
    prefs = list(_role_prefs(role_key))
    def key(e):
        m = e.get(u'metric')
        try:
            idx = prefs.index(m)
        except ValueError:
            idx = 99
        dp = abs(_f(e.get(u'delta_pct')) or 0)
        return (idx, -dp if reverse_pct else dp)
    return sorted(rows, key=key)


def build_fit_verdict(fit, role_key, vclass):
    """Return (fit_key, fit_text_ru)."""
    battles = _i((fit or {}).get(u'selected_battles')) or 0
    if battles < 20:
        return u'low_sample', u'Пока мало боёв для оценки — сыграно %s.' % battles

    pos = _sort_by_role(_ev_list(fit, u'pos'), role_key)
    neg = _sort_by_role(_ev_list(fit, u'neg'), role_key)
    prefs = set(_role_prefs(role_key)[:4])
    pos_core = [e for e in pos if e.get(u'metric') in prefs]
    neg_core = [e for e in neg if e.get(u'metric') in prefs]
    conf = _t((fit or {}).get(u'confidence'))
    cautious = battles < 50 or conf != u'reliable'

    strong_neg = [e for e in neg_core if abs(_f(e.get(u'delta_pct')) or 0) >= 12]
    strong_pos = [e for e in pos_core if abs(_f(e.get(u'delta_pct')) or 0) >= 10]

    if len(strong_neg) >= 2 and len(strong_pos) == 0:
        txt = u'Пока даётся тяжелее похожих танков.' if cautious else u'Пока даётся тяжелее похожих танков.'
        return u'harder', txt

    if len(strong_pos) >= 1 and len(neg_core) >= 1:
        # style fit
        if role_key in _SCOUT_KEYS or role_key == u'clip_support':
            style = u'активной поддержки' if role_key == u'clip_support' else u'разведки'
            if cautious:
                return u'style', u'Скорее подходит вам как танк %s.' % style
            return u'style', u'Подходит для определённого стиля — %s.' % style
        if cautious:
            return u'style', u'Скорее подходит вам для определённого стиля.'
        return u'style', u'Подходит для определённого стиля.'

    if len(pos_core) >= 2 and len(strong_neg) == 0:
        if cautious:
            return u'likely_yes', u'Скорее подходит вам.'
        return u'yes', u'Подходит вам.'

    if len(pos_core) >= 1 and len(neg_core) <= 1:
        if cautious:
            return u'likely_yes', u'Скорее подходит вам.'
        return u'yes', u'Подходит вам.'

    return u'mixed', u'Результаты неоднозначны.'


def pick_strengths(fit, role_key, max_n=2):
    rows = _sort_by_role(_ev_list(fit, u'pos'), role_key)[:max_n]
    out = []
    cohort = u'похожих'
    for e in rows:
        m = e.get(u'metric')
        label = _METRIC_LABEL.get(m)
        human = _METRIC_HUMAN_POS.get(m, u'Сильная сторона')
        dp = _f(e.get(u'delta_pct'))
        if not label:
            continue
        if m == u'survival_rate' and dp is not None:
            line = u'%s: %s выше на %s п.п. похожих танков' % (
                human, label, _pct(abs(dp)))
        elif dp is not None:
            line = u'%s: %s на %s%% выше похожих танков' % (
                human, label, _pct(abs(dp)))
        else:
            line = human
        out.append({u'metric': m, u'text': line, u'delta_pct': dp})
    return out


def pick_weakness(fit, role_key):
    rows = _sort_by_role(_ev_list(fit, u'neg'), role_key)
    if not rows:
        return None
    e = rows[0]
    m = e.get(u'metric')
    label = _METRIC_LABEL.get(m)
    dp = _f(e.get(u'delta_pct'))
    if not label:
        return None
    # human problem framing
    if m == u'damage_avg':
        tip = u'не полностью реализуете орудие'
    elif m == u'survival_rate':
        tip = u'слишком рано теряете машину'
    elif m == u'assist_avg' or m == u'spotted_avg':
        tip = u'не полностью используете разведку'
    elif m == u'hit_rate':
        tip = u'слишком много поспешных выстрелов'
    elif m == u'frags_avg':
        tip = u'реже доводите атаки до уничтожения'
    elif m == u'blocked_avg':
        tip = u'мало используете броню'
    else:
        tip = u'есть запас для роста'
    if m == u'survival_rate' and dp is not None:
        text = u'%s на %s п.п. ниже — %s' % (label, _pct(abs(dp)), tip)
    elif dp is not None:
        text = u'%s на %s%% ниже — %s' % (label, _pct(abs(dp)), tip)
    else:
        text = u'%s — %s' % (label, tip)
    return {u'metric': m, u'text': text, u'delta_pct': dp}


def build_playstyle(role_key, gun, strength_metrics, weak_metric, battles):
    clip = bool((gun or {}).get(u'is_clip') or (gun or {}).get(u'loading_system') == u'magazine')
    tips = []
    sm = set(strength_metrics or [])
    wm = weak_metric

    if battles is not None and battles < 20 and role_key in _SCOUT_KEYS:
        tips = [
            u'Сначала используйте обзор и маскировку для разведки.',
            u'Магазин реализуйте по изолированной цели, когда безопасно уйти на перезарядку.',
        ]
        return tips[:2]

    if role_key == u'clip_support' or (role_key in (u'universal_mt', u'mobile_fire') and clip):
        if u'assist_avg' in sm or u'spotted_avg' in sm:
            tips.append(u'Не идите в прямой размен — сильнее активная поддержка.')
        tips.append(u'Выходите после выстрела противника и разряжайте магазин в изолированную цель.')
        if wm == u'damage_avg':
            tips.append(u'Во время перезарядки не разменивайтесь — меняйте позицию.')
        elif wm == u'survival_rate':
            tips.append(u'Сохраняйте прочность до второй половины боя.')
        else:
            tips.append(u'Во время длинной перезарядки меняйте позицию и давайте разведданные.')
    elif role_key in _SCOUT_KEYS:
        tips.append(u'Сначала обеспечивайте разведку — это ваша сильная сторона.')
        if clip:
            tips.append(u'Магазин используйте для добивания или безопасной атаки, не ради первого урона.')
        elif wm in (u'assist_avg', u'spotted_avg'):
            tips.append(u'Раньше занимайте позиции первичного засвета и не стреляйте без нужды из куста.')
        else:
            tips.append(u'После засвета меняйте позицию, не теряйте танк в раннем размене.')
    elif role_key == u'sniper_td':
        tips.append(u'Занимайте позицию с прострелом и путём отхода.')
        if wm == u'hit_rate':
            tips.append(u'Стреляйте после полного сведения, реже — на ходу.')
        else:
            tips.append(u'Не вступайте в ранний ближний размен.')
    elif role_key in (u'ht_front', u'assault_td'):
        tips.append(u'Используйте броню на направлении, не выезжайте под несколько стволов.')
        if wm == u'survival_rate':
            tips.append(u'Разменивайте прочность только за гарантированный урон.')
        elif wm == u'damage_avg':
            tips.append(u'Раньше занимайте рабочую позицию и чаще реализуйте орудие.')
        else:
            tips.append(u'Не подставляйте слабые зоны корпуса.')
    elif role_key in (u'universal_mt', u'mobile_fire'):
        tips.append(u'Поддерживайте направление, где уже есть союзники.')
        if wm == u'damage_avg' and u'survival_rate' in sm:
            tips.append(u'Меньше осторожничайте — раньше занимайте позицию и реализуйте орудие.')
        elif wm == u'survival_rate':
            tips.append(u'Избегайте одиночного лобового размена.')
        else:
            tips.append(u'Используйте мобильность для смены фланга.')
    else:
        tips.append(u'Играйте в сильную сторону роли, не ломая стиль ради одной метрики.')

    # unique, max 2
    seen, out = set(), []
    for t in tips:
        if t not in seen:
            seen.add(t)
            out.append(t)
        if len(out) >= 2:
            break
    return out


def _slot_installed_id(slot):
    """Runtime Stage0D uses installed_item_id; fixtures may use installed."""
    if not isinstance(slot, dict):
        return None
    for k in (u'installed', u'installed_item_id', u'installed_id', u'item_id'):
        v = slot.get(k)
        if v not in (None, u'', u'empty', False):
            return v
    return None


def _installed_slots(report):
    slots = []
    raw_slots = report.get(u'equipment_slots') or []
    items = report.get(u'equipment_items') or []
    exact = report.get(u'equipment_exact_names') or {}
    by_id = {}
    for it in items:
        if isinstance(it, dict) and it.get(u'id'):
            by_id[_t(it.get(u'id'))] = it
    if raw_slots:
        for s in raw_slots:
            if not isinstance(s, dict):
                continue
            idx = s.get(u'index')
            if idx is None:
                idx = s.get(u'slot_index')
            installed_id = _slot_installed_id(s)
            if installed_id is None:
                slots.append({u'slot_index': idx, u'occupied': False, u'family': u'empty', u'name': u''})
                continue
            src = by_id.get(_t(installed_id)) or {
                u'id': installed_id,
                u'name': s.get(u'name') or exact.get(_t(installed_id)),
            }
            if not src.get(u'name') and exact.get(_t(installed_id)):
                src = dict(src)
                src[u'name'] = exact.get(_t(installed_id))
            n = normalize_equipment_item(src) if normalize_equipment_item else dict(src)
            n[u'slot_index'] = idx
            n[u'occupied'] = True
            if not n.get(u'name'):
                n[u'name'] = exact.get(_t(installed_id)) or _t(installed_id)
            slots.append(n)
        if any(s.get(u'occupied') for s in slots):
            return slots
        # slots present but all empty / unreadable ids — fall through to items
    for i, it in enumerate(items):
        if not isinstance(it, dict):
            continue
        n = normalize_equipment_item(it) if normalize_equipment_item else dict(it)
        n[u'slot_index'] = it.get(u'slot_index', i)
        n[u'occupied'] = True
        slots.append(n)
    return slots


def _clean_eq_name(name):
    t = _t(name).strip()
    if not t:
        return None
    for mark in (u'(Класс', u'(класс'):
        cut = t.find(mark)
        if cut >= 0:
            t = t[:cut].strip()
    return t or None


def _setup_matches_strength(role_key, families, strength_metrics):
    fams = set(families or [])
    sm = set(strength_metrics or [])
    if role_key in _SCOUT_KEYS:
        return bool(fams & set((u'optics', u'exhaust', u'commander_vision'))) and (
            u'assist_avg' in sm or u'spotted_avg' in sm or not sm)
    if role_key == u'clip_support':
        gun_fams = fams & set((u'rammer', u'stabilizer', u'ventilation', u'optics'))
        return len(gun_fams) >= 2
    return len(fams) >= 2


def _keep_lines(slots, veto_rammer):
    """Current build with why. Never the empty «менять не нужно» cop-out."""
    lines = []
    for s in slots[:3]:
        nm = _clean_eq_name(s.get(u'name')) or _t(s.get(u'id'))
        if not nm:
            continue
        why = _KEEP_WHY.get(s.get(u'family')) or u'соответствует роли'
        lines.append(u'%s — оставить: %s' % (nm, why))
    if not lines:
        lines.append(u'Слоты оборудования не прочитаны — откройте танк в ангаре ещё раз')
    _ = veto_rammer
    return lines


def _goal_families(report, role_key, weakness):
    """Ordered families to try installing: weakness → soft baseline → role → preset."""
    weak_m = (weakness or {}).get(u'metric')
    goals = []
    if weak_m and weak_m in _WEAKNESS_FIX:
        goals.extend(_WEAKNESS_FIX[weak_m])
    else:
        for f in _ROLE_GOALS.get(role_key) or ():
            if f not in goals:
                goals.append(f)
    # soft: metrics below peer median (skip if clear weakness already set goals)
    if not goals:
        for m, row in (_baseline_map(report) or {}).items():
            if not isinstance(row, dict) or row.get(u'status') != u'ok':
                continue
            sel, med = _f(row.get(u'selected')), _f(row.get(u'peer_median'))
            if sel is None or med is None or sel >= med:
                continue
            for f in _WEAKNESS_FIX.get(m) or ():
                if f not in goals:
                    goals.append(f)
    elif weak_m:
        # append other below-median fixes, but not role mobility noise
        for m, row in (_baseline_map(report) or {}).items():
            if m == weak_m or not isinstance(row, dict) or row.get(u'status') != u'ok':
                continue
            sel, med = _f(row.get(u'selected')), _f(row.get(u'peer_median'))
            if sel is None or med is None or sel >= med:
                continue
            for f in _WEAKNESS_FIX.get(m) or ():
                if f not in goals:
                    goals.append(f)
    else:
        for f in _ROLE_GOALS.get(role_key) or ():
            if f not in goals:
                goals.append(f)
    setup = report.get(u'setup_advice') if isinstance(report.get(u'setup_advice'), dict) else {}
    for p in setup.get(u'presets') or []:
        if not isinstance(p, dict) or p.get(u'compatible') is False:
            continue
        for c in p.get(u'changes_categories') or []:
            if c not in goals:
                goals.append(c)
        break
    # role goals last (only if still thin)
    if len(goals) < 2:
        for f in _ROLE_GOALS.get(role_key) or ():
            if f not in goals:
                goals.append(f)
    veto, _, _ = rammer_hard_veto(report)
    if veto:
        goals = [f for f in goals if f != u'rammer']
    return [f for f in goals if f in STANDARD_REC_FAMILIES]


def _pick_remove_slot(slots, install_fam, protect_fams):
    """Remove a non-special slot that is not a higher-priority goal."""
    for s in slots:
        if s.get(u'special') or (is_special_equipment_id and is_special_equipment_id(s.get(u'id'))):
            continue
        fam = s.get(u'family')
        if fam in (None, u'unknown', u'empty', install_fam):
            continue
        if fam in protect_fams:
            continue
        return s
    return None


def build_equipment_advice(report, role_key, weakness, strengths, names):
    """Prefer concrete replace + ±digits; keep-with-why only if no honest swap."""
    slots = [s for s in _installed_slots(report) if s.get(u'occupied')]
    fams = [s.get(u'family') for s in slots if s.get(u'family') not in (None, u'unknown', u'empty')]
    names_map = names or report.get(u'equipment_name_map') or {}
    veto_rammer, _, _ = rammer_hard_veto(report)
    goals = _goal_families(report, role_key, weakness)
    params = report.get(u'effective_params') or {}
    soft_hint = None

    for install_fam in goals:
        if install_fam in fams:
            continue
        if not family_allowed_for_install(report, install_fam):
            continue
        try:
            gi = goals.index(install_fam)
        except ValueError:
            gi = 0
        protect = set(goals[:gi + 1])
        remove = _pick_remove_slot(slots, install_fam, protect)
        inst_name = (
            _clean_eq_name(names_map.get(install_fam))
            or FAMILY_LABEL_RU.get(install_fam)
            or install_fam
        )
        if remove is None:
            if soft_hint is None:
                soft_hint = [
                    u'Текущие модули по роли оставляем.',
                    u'Следующий шаг: «%s» — %s.' % (
                        inst_name, _KEEP_WHY.get(install_fam) or u'усиление роли'),
                ]
            continue

        rem_name = _clean_eq_name(remove.get(u'name')) or _t(remove.get(u'id')) or u'модуль'
        signed = []
        if _delta is not None:
            signed = _delta.project_swap_signed(params, remove.get(u'family'), install_fam) or []
        gains = [e for e in signed if e.get(u'side') == u'gain']
        losses = [e for e in signed if e.get(u'side') == u'loss']
        weak_m = (weakness or {}).get(u'metric')
        recon_fix = (
            weak_m in (u'assist_avg', u'spotted_avg')
            and install_fam in (u'optics', u'exhaust', u'commander_vision')
        )
        # skip pure-loss swaps unless this is the recon fix for assist/spot
        if signed and not gains and not recon_fix:
            continue

        lines = [u'Вместо «%s» поставить «%s»:' % (rem_name, inst_name)]
        if gains or losses:
            for e in gains[:1]:
                b = _delta.format_signed_delta_bullet(e) if _delta else None
                if b:
                    lines.append(b)
            for e in losses[:1]:
                b = _delta.format_signed_delta_bullet(e) if _delta else None
                if b:
                    lines.append(b)
            if recon_fix and not gains:
                lines.append(u'Зачем: %s' % (
                    _KEEP_WHY.get(install_fam) or u'усиление разведки'))
            return lines

        why = _KEEP_WHY.get(install_fam) or u'лучше закрывает слабое место роли'
        lines.append(u'Зачем: %s (точный расчёт недоступен)' % why)
        return lines

    if soft_hint:
        soft_hint.extend(_keep_lines(slots, veto_rammer)[:2])
        return soft_hint[:4]
    return _keep_lines(slots, veto_rammer)


def build_target(fit, report, role_key, weakness):
    battles = _i((fit or {}).get(u'selected_battles')) or 0
    if battles < 20:
        return u'Персональный ориентир появится после 20 боёв.'
    bmap = _baseline_map(report)
    metric = (weakness or {}).get(u'metric')
    if not metric:
        # strongest near-median opportunity from prefs
        for m in _role_prefs(role_key):
            row = bmap.get(m)
            if row and row.get(u'status') == u'ok' and row.get(u'peer_median') is not None:
                if (_f(row.get(u'selected')) or 0) < (_f(row.get(u'peer_median')) or 0):
                    metric = m
                    break
    if not metric:
        return None
    row = bmap.get(metric)
    if not row or row.get(u'status') != u'ok':
        return None
    if row.get(u'status') == u'tier_mixed_not_comparable' or _t(row.get(u'reason')) == u'absolute_metric_mixed_tier':
        return None
    pc = _i(row.get(u'peer_count')) or 0
    if pc < 2:
        return None
    sel = _f(row.get(u'selected'))
    med = _f(row.get(u'peer_median'))
    if sel is None or med is None:
        return None
    # also block absolute metrics if cohort mixed — check fit cohort
    cohort = _t((fit or {}).get(u'cohort'))
    if cohort == u'fallback_tier_band' and metric in (u'damage_avg', u'assist_avg', u'blocked_avg'):
        return None
    vclass = _t((report.get(u'fields') or {}).get(u'vehicle_class', {}).get(u'value')
                if isinstance((report.get(u'fields') or {}).get(u'vehicle_class'), dict)
                else report.get(u'vehicle_class'))
    label = _METRIC_TARGET.get(metric) or _METRIC_LABEL.get(metric, metric)
    rate = metric in (u'survival_rate', u'hit_rate', u'win_rate')
    return u'Ориентир по %s: сейчас %s, уровень похожих %s — %s.' % (
        label, _num(sel, rate=rate), _class_ru(vclass), _num(med, rate=rate))


def _crew_one_line(crew):
    if not isinstance(crew, dict):
        return None
    # only empty / other tank / clearly unfinished (<80%)
    other = None
    learning = None
    for m in crew.get(u'members') or []:
        if not isinstance(m, dict):
            continue
        role = m.get(u'primary_role_ru') or m.get(u'primary_role_id') or u'Танкист'
        if m.get(u'empty'):
            return u'Экипаж: пустует место %s.' % _t(role).lower()
        if m.get(u'vehicle_match_status') in (u'trained_for_other', u'mismatch', u'other', u'foreign'):
            other = u'%s обучен на другую машину.' % role
        sid = m.get(u'current_skill_id')
        prog = _f(m.get(u'current_skill_progress'))
        if sid and prog is not None and prog < 80:
            # localize via simple known map fallback in caller
            learning = (role, sid, int(round(prog)))
    if other:
        return other
    if learning:
        return u'%s изучает навык — %s%%.' % (learning[0], learning[2])
    return None


def _consumables_one_line(cadv):
    if not isinstance(cadv, dict):
        return None
    profile = cadv.get(u'current_profile') or u''
    missing = cadv.get(u'missing_needs') or []
    if missing or profile == u'incomplete':
        return u'Расходники: есть пустой слот — доберите аптечку/ремонт/огнетушитель.'
    if profile == u'specialized_performance':
        return u'Расходники: еда усиливает характеристики, но оставляет танк без огнетушителя.'
    return None


def compose(report, role_key, role_line, config=None):
    """Build actionable advisor model dict with body_lines."""
    cfg = dict(config or {})
    fit = report.get(u'vehicle_fit') if isinstance(report.get(u'vehicle_fit'), dict) else {}
    gun = report.get(u'gun') or {}
    vclass = report.get(u'vehicle_class')
    fields = report.get(u'fields') if isinstance(report.get(u'fields'), dict) else {}
    if not vclass and isinstance(fields.get(u'vehicle_class'), dict):
        vclass = fields.get(u'vehicle_class', {}).get(u'value')
    battles = _i(fit.get(u'selected_battles')) or 0

    fit_key, fit_text = build_fit_verdict(fit, role_key, vclass)
    strengths = pick_strengths(fit, role_key, 2) if battles >= 20 else []
    weakness = pick_weakness(fit, role_key) if battles >= 20 else None
    play = build_playstyle(
        role_key, gun,
        [s.get(u'metric') for s in strengths],
        (weakness or {}).get(u'metric'),
        battles,
    )
    # low sample: characteristic playstyle still allowed
    if battles < 20 and not play:
        play = build_playstyle(role_key, gun, [], None, battles)

    eq_lines = build_equipment_advice(
        report, role_key, weakness, strengths, report.get(u'equipment_name_map'))
    target = build_target(fit, report, role_key, weakness)

    body = []
    if role_line:
        body.append(role_line)
    body.append(u'Подходит ли вам: %s' % fit_text)

    if strengths:
        body.append(u'Что получается:')
        for s in strengths[:2]:
            body.append(u'• %s.' % s[u'text'].rstrip(u'.'))
    if weakness:
        body.append(u'Что улучшить:')
        body.append(u'• %s.' % weakness[u'text'].rstrip(u'.'))
    elif battles >= 20 and strengths:
        body.append(u'Что улучшить:')
        body.append(u'• Явного слабого показателя не найдено. Сохраняйте текущий стиль.')

    if play:
        body.append(u'Как играть:')
        for p in play[:2]:
            body.append(u'• %s.' % p.rstrip(u'.'))

    if eq_lines:
        body.append(u'Оборудование:')
        for line in eq_lines[:5]:
            body.append(u'• %s' % line.rstrip(u'.') + (u'' if line.endswith(u':') else u'.'))

    if target:
        if target.startswith(u'Ориентир') or target.startswith(u'Персональный'):
            body.append(target if u'Ориентир' in target or u'ориентир' in target else u'Ориентир: %s' % target)
        else:
            body.append(u'Ориентир: %s' % target)

    # secondary only if real issue
    if cfg.get(u'includeConsumablesAdvice', True):
        cons = _consumables_one_line(report.get(u'consumables_advice'))
        if cons and (weakness or battles < 20):
            # show specialized food only when relevant to survival weakness
            if u'огнетушителя' in cons and (weakness or {}).get(u'metric') != u'survival_rate':
                if battles >= 20:
                    cons = None
        if cons:
            body.append(cons)
    if cfg.get(u'includeCrewSummary', True):
        crew_line = _crew_one_line(report.get(u'crew_model'))
        if crew_line and u'99%' not in crew_line:
            body.append(crew_line)

    # trim
    cleaned = []
    for line in body:
        t = _t(line)
        if not t:
            continue
        if any(x in t for x in (u'raw_id', u'confidence=', u'archetype=', u'status=', u'family=')):
            continue
        cleaned.append(t)
    cleaned = cleaned[:16]

    return {
        u'fit_key': fit_key,
        u'fit_text_ru': fit_text,
        u'strengths': strengths,
        u'weakness': weakness,
        u'playstyle': play,
        u'equipment_lines': eq_lines,
        u'target_line': target,
        u'body_lines': cleaned,
        u'role_key': role_key,
        u'role': role_line,
    }
