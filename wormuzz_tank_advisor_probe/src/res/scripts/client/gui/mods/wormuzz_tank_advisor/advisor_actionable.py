# -*- coding: utf-8 -*-
"""MVP 0.2.25 — actionable personal advice (pure). Uses existing report fields only."""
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
    from core import advisor_mvp as _mvp_mod
except Exception:
    try:
        import advisor_mvp as _mvp_mod
    except Exception:
        _mvp_mod = None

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
    u'combat_scout': (u'damage_avg', u'spotted_avg', u'assist_avg', u'survival_rate', u'frags_avg'),
    u'wheeled_scout': (u'spotted_avg', u'assist_avg', u'survival_rate', u'damage_avg'),
    u'lt_universal': (u'spotted_avg', u'assist_avg', u'survival_rate', u'damage_avg'),
    u'clip_support': (u'assist_avg', u'frags_avg', u'damage_avg', u'survival_rate'),
    u'sniper_td': (u'damage_avg', u'hit_rate', u'frags_avg', u'survival_rate'),
    u'ambush_td': (u'damage_avg', u'hit_rate', u'survival_rate', u'assist_avg'),
    u'assault_td': (u'damage_avg', u'frags_avg', u'survival_rate', u'blocked_avg'),
    u'td_clip_support': (u'assist_avg', u'frags_avg', u'damage_avg', u'survival_rate'),
    u'td_universal': (u'damage_avg', u'hit_rate', u'survival_rate', u'frags_avg'),
    u'ht_front': (u'blocked_avg', u'damage_avg', u'survival_rate', u'frags_avg'),
    u'ht_support': (u'damage_avg', u'blocked_avg', u'survival_rate', u'assist_avg'),
    u'ht_assault': (u'blocked_avg', u'damage_avg', u'survival_rate', u'frags_avg'),
    u'ht_turret': (u'damage_avg', u'blocked_avg', u'survival_rate', u'hit_rate'),
    u'ht_fire_support': (u'damage_avg', u'hit_rate', u'assist_avg', u'survival_rate'),
    u'ht_clip_support': (u'assist_avg', u'frags_avg', u'damage_avg', u'survival_rate'),
    u'ht_superheavy': (u'blocked_avg', u'survival_rate', u'damage_avg', u'frags_avg'),
    u'ht_universal': (u'damage_avg', u'blocked_avg', u'survival_rate', u'frags_avg'),
    u'mobile_fire': (u'damage_avg', u'assist_avg', u'survival_rate', u'frags_avg'),
    u'mt_assault': (u'blocked_avg', u'damage_avg', u'survival_rate', u'frags_avg'),
    u'mt_flank': (u'damage_avg', u'assist_avg', u'survival_rate', u'frags_avg'),
    u'mt_fire_support': (u'damage_avg', u'hit_rate', u'assist_avg', u'survival_rate'),
    u'mt_scout_support': (u'spotted_avg', u'assist_avg', u'survival_rate', u'damage_avg'),
    u'universal_mt': (u'damage_avg', u'assist_avg', u'survival_rate', u'frags_avg'),
    u'spg': (u'damage_avg', u'assist_avg', u'survival_rate'),
    u'spg_stun': (u'assist_avg', u'damage_avg', u'survival_rate'),
    u'spg_alpha': (u'damage_avg', u'hit_rate', u'survival_rate'),
    u'spg_rapid': (u'damage_avg', u'assist_avg', u'hit_rate', u'survival_rate'),
    u'mobile_artillery': (u'damage_avg', u'survival_rate', u'assist_avg'),
    u'spg_clip': (u'damage_avg', u'assist_avg', u'survival_rate', u'frags_avg'),
    u'universal_spg': (u'damage_avg', u'assist_avg', u'survival_rate'),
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
    u'combat_scout': (u'stabilizer', u'optics', u'rammer', u'aiming_drives'),
    u'wheeled_scout': (u'turbo', u'optics', u'stabilizer', u'exhaust'),
    u'lt_universal': (u'optics', u'exhaust', u'stabilizer', u'commander_vision'),
    u'clip_support': (u'aiming_drives', u'stabilizer', u'optics', u'turbo', u'ventilation'),
    u'sniper_td': (u'aiming_drives', u'improved_aiming', u'stabilizer', u'rammer'),
    u'ambush_td': (u'exhaust', u'aiming_drives', u'improved_aiming', u'stabilizer'),
    u'assault_td': (u'rammer', u'hardening', u'stabilizer', u'ventilation'),
    u'td_clip_support': (u'aiming_drives', u'stabilizer', u'optics', u'turbo', u'ventilation'),
    u'td_universal': (u'rammer', u'aiming_drives', u'stabilizer', u'ventilation'),
    u'ht_front': (u'hardening', u'rammer', u'ventilation', u'stabilizer'),
    u'ht_support': (u'rammer', u'stabilizer', u'ventilation', u'aiming_drives'),
    u'ht_assault': (u'hardening', u'rammer', u'ventilation', u'stabilizer'),
    u'ht_turret': (u'aiming_drives', u'improved_aiming', u'rammer', u'stabilizer'),
    u'ht_fire_support': (u'rammer', u'aiming_drives', u'stabilizer', u'ventilation'),
    u'ht_clip_support': (u'aiming_drives', u'stabilizer', u'ventilation', u'optics'),
    u'ht_superheavy': (u'hardening', u'rammer', u'ventilation', u'stabilizer'),
    u'ht_universal': (u'rammer', u'stabilizer', u'ventilation', u'aiming_drives'),
    u'mobile_fire': (u'rammer', u'turbo', u'stabilizer', u'aiming_drives'),
    u'mt_assault': (u'hardening', u'rammer', u'stabilizer', u'ventilation'),
    u'mt_flank': (u'turbo', u'stabilizer', u'rammer', u'aiming_drives'),
    u'mt_fire_support': (u'aiming_drives', u'improved_aiming', u'stabilizer', u'rammer'),
    u'mt_scout_support': (u'optics', u'exhaust', u'commander_vision', u'stabilizer'),
    u'universal_mt': (u'rammer', u'stabilizer', u'aiming_drives', u'ventilation'),
    u'spg': (u'rammer', u'aiming_drives', u'ventilation'),
    u'spg_stun': (u'aiming_drives', u'rammer', u'ventilation'),
    u'spg_alpha': (u'aiming_drives', u'improved_aiming', u'rammer'),
    u'spg_rapid': (u'rammer', u'aiming_drives', u'ventilation'),
    u'mobile_artillery': (u'turbo', u'aiming_drives', u'rammer'),
    u'spg_clip': (u'aiming_drives', u'ventilation', u'turbo'),
    u'universal_spg': (u'rammer', u'aiming_drives', u'ventilation'),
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
    u'blocked_avg': u'Вы эффективно используете броню',
}

_SCOUT_KEYS = frozenset((
    u'active_scout', u'passive_scout', u'scout_clip', u'passive_scout_clip',
    u'combat_scout', u'wheeled_scout', u'lt_universal',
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


def _advisor_to_profile_role(role_key):
    try:
        from core.player_style_profile import ADVISOR_TO_PROFILE
    except Exception:
        try:
            from player_style_profile import ADVISOR_TO_PROFILE
        except Exception:
            ADVISOR_TO_PROFILE = {}
    return ADVISOR_TO_PROFILE.get(role_key)


def _profile_role_affinity(style_profile, role_key):
    """strong | weak | neutral | unknown — win_rate never consulted."""
    if not isinstance(style_profile, dict) or style_profile.get(u'status') != u'ok':
        return u'unknown'
    pr = _advisor_to_profile_role(role_key)
    if not pr:
        return u'unknown'
    strong = style_profile.get(u'strong') or []
    weak = style_profile.get(u'weak')
    if pr in strong:
        return u'strong'
    if weak is not None and pr == weak:
        return u'weak'
    return u'neutral'


def _fit_results_signal(fit, role_key):
    """
    good | weak | mixed from role-relevant evidence only.
    win_rate / xp already stripped in _ev_list.
    """
    pos = _sort_by_role(_ev_list(fit, u'pos'), role_key)
    neg = _sort_by_role(_ev_list(fit, u'neg'), role_key)
    prefs = set(_role_prefs(role_key)[:4])
    pos_core = [e for e in pos if e.get(u'metric') in prefs]
    neg_core = [e for e in neg if e.get(u'metric') in prefs]
    strong_neg = [e for e in neg_core if abs(_f(e.get(u'delta_pct')) or 0) >= 12]
    strong_pos = [e for e in pos_core if abs(_f(e.get(u'delta_pct')) or 0) >= 10]
    if len(strong_pos) >= 1 and len(strong_neg) == 0:
        return u'good', strong_pos[0] if strong_pos else (pos_core[0] if pos_core else None)
    if len(pos_core) >= 2 and len(strong_neg) == 0:
        return u'good', pos_core[0]
    if len(strong_neg) >= 1 and len(strong_pos) == 0:
        return u'weak', strong_neg[0]
    if len(neg_core) >= 2 and len(strong_pos) == 0:
        return u'weak', neg_core[0]
    return u'mixed', (strong_pos or strong_neg or pos_core or neg_core or [None])[0]


def _legacy_fit_verdict(fit, role_key, vclass):
    """Previous fit wording when profile affinity/results are inconclusive."""
    battles = _i((fit or {}).get(u'selected_battles')) or 0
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
        return u'harder', u'Пока даётся тяжелее похожих танков.'

    if len(strong_pos) >= 1 and len(neg_core) >= 1:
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


def build_fit_verdict(fit, role_key, vclass, style_profile=None):
    """Return (fit_key, fit_text_ru). Uses personal style profile when available."""
    battles = _i((fit or {}).get(u'selected_battles')) or 0
    affinity = _profile_role_affinity(style_profile, role_key)

    if battles < 20:
        if affinity == u'strong':
            return u'low_sample_strong_role', (
                u'Пока мало боёв, но эта роль обычно вам подходит'
            )
        if affinity == u'weak':
            return u'low_sample_weak_role', (
                u'Пока мало боёв; эта роль обычно даётся вам сложнее'
            )
        return u'low_sample', u'Пока мало боёв для оценки — сыграно %s.' % battles

    results, _evidence = _fit_results_signal(fit, role_key)

    if affinity == u'strong' and results == u'good':
        return u'profile_strong_good', (
            u'Танк вам подходит: его роль совпадает с вашим сильным стилем, '
            u'а результаты выше обычных'
        )
    if affinity == u'strong' and results == u'weak':
        return u'profile_strong_weak', (
            u'Роль этого танка вам подходит, но именно эту машину вы пока '
            u'реализуете хуже похожей техники'
        )
    if affinity == u'weak' and results == u'good':
        return u'profile_weak_good', (
            u'Этот стиль обычно даётся вам сложнее, однако именно на этом '
            u'танке результаты хорошие'
        )
    if affinity == u'weak' and results == u'weak':
        return u'profile_weak_weak', (
            u'Танк пока даётся вам тяжелее: его роль не относится к вашим '
            u'сильным стилям, а основные показатели ниже'
        )

    return _legacy_fit_verdict(fit, role_key, vclass)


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
        elif m == u'blocked_avg' and dp is not None:
            line = u'%s: %s на %s%% выше, чем на похожих танках' % (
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

    if role_key == u'clip_support' or (role_key in (u'universal_mt', u'mobile_fire') and clip):
        tips.append(u'Разряжайте магазин по изолированной цели, когда есть путь отхода.')
        tips.append(u'Используйте обзор для подсвета; на перезарядке не разменивайтесь.')
    elif role_key == u'active_scout':
        tips.append(u'Ведите маршруты активного засвета и не теряйте скорость без нужды.')
        tips.append(u'После засвета сразу меняйте путь — не стойте под ответным огнём.')
    elif role_key == u'passive_scout' or role_key == u'passive_scout_clip':
        tips.append(u'Занимайте куст с хорошим обзором и держите незаметность.')
        tips.append(u'Меняйте позицию осторожно, только когда куст уже «засвечен».')
    elif role_key == u'combat_scout':
        tips.append(u'В начале боя работайте разведкой и раскрытием карты.')
        tips.append(u'Когда карта открыта — реализуйте урон, не забывая про отход.')
    elif role_key == u'scout_clip':
        tips.append(u'Сначала обеспечивайте засвет, магазин держите для безопасного окна.')
        tips.append(u'Разряжайте магазин по изолированной цели и сразу уходите на перезарядку.')
    elif role_key == u'wheeled_scout':
        tips.append(u'Делайте динамический засвет на ходу — не останавливайтесь под огнём.')
        tips.append(u'Используйте скорость для смены ракурса; статичный куст — не ваш стиль.')
    elif role_key == u'lt_universal':
        tips.append(u'Держитесь с союзниками и давайте засвет без лишнего риска.')
        tips.append(u'Не лезьте в ранний лобовой размен без пути отхода.')
    elif role_key == u'sniper_td':
        tips.append(u'Занимайте позицию с прострелом и путём отхода.')
        tips.append(u'Стреляйте после полного сведения; не лезьте в ближний размен.')
    elif role_key == u'ambush_td':
        tips.append(u'Занимайте куст или складку с хорошей незаметностью и не двигайтесь без нужды.')
        tips.append(u'После выстрела смените позицию или ждите, пока снова скроетесь.')
    elif role_key == u'td_clip_support':
        tips.append(u'Разряжайте магазин по изолированной цели, когда есть путь отхода.')
        tips.append(u'На полной перезарядке не разменивайтесь — сразу меняйте позицию.')
    elif role_key == u'td_universal':
        tips.append(u'Держитесь с союзниками на выбранном направлении.')
        tips.append(u'Избегайте одиночного лобового размена без поддержки.')
    elif role_key == u'ht_turret':
        tips.append(u'Играйте от башни: прячьте корпус за рельефом, показывайте только башню.')
        tips.append(u'После выстрела уходите за гребень — не выезжайте корпусом под огонь.')
    elif role_key == u'ht_assault':
        tips.append(u'Давите ближнюю дистанцию и продавливайте направление вместе с союзниками.')
        tips.append(u'В клинче используйте броню корпуса; не стойте в дальней перестрелке.')
    elif role_key == u'ht_superheavy':
        tips.append(u'Принимайте урон на направлении и удерживайте прорыв.')
        tips.append(u'Не гонитесь по флангам — закрепляйте фронт и закрывайте союзников.')
    elif role_key == u'ht_fire_support':
        tips.append(u'Держитесь за первой линией и реализуйте орудие по подставленным целям.')
        tips.append(u'Не лезьте в первый размен — работайте со второй линии.')
    elif role_key == u'ht_clip_support':
        tips.append(u'Поддерживайте союзников и разряжайте магазин, когда есть путь отхода.')
        tips.append(u'На перезарядке не разменивайтесь — сразу меняйте позицию.')
    elif role_key == u'ht_universal':
        tips.append(u'Держитесь с союзниками на выбранном направлении.')
        tips.append(u'Избегайте одиночного лобового размена без поддержки.')
    elif role_key == u'assault_td':
        tips.append(u'Используйте броню на ближней дистанции и продавливайте с союзниками.')
        tips.append(u'Не стойте в дальней перестрелке — ваше орудие сильнее в клинче.')
    elif role_key in (u'ht_front',):
        tips.append(u'Используйте броню на направлении, не выезжайте под несколько стволов.')
        if wm == u'survival_rate':
            tips.append(u'Разменивайте прочность только за гарантированный урон.')
        elif wm == u'damage_avg':
            tips.append(u'Раньше занимайте рабочую позицию и чаще реализуйте орудие.')
        else:
            tips.append(u'Не подставляйте слабые зоны корпуса.')
    elif role_key == u'ht_support':
        tips.append(u'Держитесь за первой линией и реализуйте орудие по подставленным целям.')
        tips.append(u'Не лезьте в первый размен — работайте со второй линии.')
    elif role_key == u'mobile_fire':
        tips.append(u'Работайте мобильной огневой поддержкой: смена фланга и удар по подставленным.')
        tips.append(u'Не вставайте в статичный куст как классическая ПТ — используйте башню и скорость.')
    elif role_key == u'mt_assault':
        tips.append(u'Давите ближнюю дистанцию и продавливайте с союзниками.')
        tips.append(u'Используйте броню в клинче; не стойте в дальней перестрелке.')
    elif role_key == u'mt_flank':
        tips.append(u'Обходите фланг на скорости и бейте по подставленным бортам.')
        tips.append(u'Не застревайте в лобовом размене — смените сторону и снова зайдите.')
    elif role_key == u'mt_fire_support':
        tips.append(u'Работайте со второй линии: точные выстрелы с дистанции и смена позиции.')
        tips.append(u'Не лезьте в первый размен — реализуйте орудие по подсвеченным целям.')
    elif role_key == u'mt_scout_support':
        tips.append(u'Раньше занимайте позиции с обзором и давайте засвет союзникам.')
        tips.append(u'Стреляйте только когда безопасно уйти; не теряйте танк в раннем размене.')
    elif role_key in (u'universal_mt',):
        tips.append(u'Держитесь с союзниками на выбранном направлении.')
        tips.append(u'Избегайте одиночного лобового размена без поддержки.')
    elif role_key in (
        u'spg_stun', u'spg_alpha', u'spg_rapid',
        u'mobile_artillery', u'spg_clip', u'universal_spg', u'spg',
    ):
        try:
            from core import spg_combat_profile as _spg
        except Exception:
            try:
                import spg_combat_profile as _spg
            except Exception:
                _spg = None
        if _spg is not None:
            tips.extend(_spg.playstyle_for_spg(
                role_key if role_key != u'spg' else u'universal_spg'
            ) or [])
        if not tips:
            tips.append(u'Держитесь с командой и бейте по подсвеченным целям.')
            tips.append(u'После выстрела оценивайте риск контрзасвета.')
    else:
        # Fallback only for unknown roles — HT/TD/MT/LT/SPG subroles handled above.
        if role_key not in (
            u'ht_turret', u'ht_assault', u'ht_superheavy', u'ht_fire_support',
            u'ht_clip_support', u'ht_universal', u'ht_front', u'ht_support',
            u'sniper_td', u'ambush_td', u'assault_td', u'td_clip_support',
            u'td_universal', u'mobile_fire',
            u'mt_assault', u'mt_flank', u'mt_fire_support', u'mt_scout_support',
            u'clip_support', u'universal_mt',
            u'active_scout', u'passive_scout', u'combat_scout', u'scout_clip',
            u'wheeled_scout', u'lt_universal', u'passive_scout_clip',
            u'spg_stun', u'spg_alpha', u'spg_rapid', u'mobile_artillery',
            u'spg_clip', u'universal_spg', u'spg',
        ):
            tips.append(u'Держитесь с союзниками на выбранном направлении.')
            tips.append(u'Избегайте одиночного лобового размена без поддержки.')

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


def _role_aligned_install(role_key, install_fam):
    """Compromise swaps only when install family is a native role goal."""
    return install_fam in (_ROLE_GOALS.get(role_key) or ())


_KEEP_SET_MSG = u'Текущий комплект подходит этой роли. Менять оборудование не нужно'

# Accusative labels for «Заменить … на …» (standard families only).
_REPLACE_ON_RU = {
    u'optics': u'Просветлённую оптику',
    u'stabilizer': u'Стабилизатор вертикальной наводки',
    u'aiming_drives': u'Усиленные приводы наводки',
    u'rammer': u'Орудийный досылатель',
    u'ventilation': u'Улучшенную вентиляцию',
    u'exhaust': u'Малошумную систему выхлопа',
    u'commander_vision': u'Командирский обзорный прибор',
}


def _replace_on_label(entry):
    fam = _t((entry or {}).get(u'family'))
    if fam in _REPLACE_ON_RU:
        return _REPLACE_ON_RU[fam]
    return (entry or {}).get(u'name')


def _set_module_name(report, assignment_item):
    if not isinstance(assignment_item, dict):
        return None
    eid = _t(assignment_item.get(u'id'))
    fam = _t(assignment_item.get(u'family'))
    for it in report.get(u'equipment_items') or []:
        if isinstance(it, dict) and eid and _t(it.get(u'id')) == eid:
            nm = _clean_eq_name(it.get(u'name'))
            if nm:
                return nm
    names_map = report.get(u'equipment_name_map') or {}
    exact = report.get(u'equipment_exact_names') or {}
    if fam and fam in exact:
        nm = _clean_eq_name(exact.get(fam))
        if nm:
            return nm
    if fam and fam in names_map:
        nm = _clean_eq_name(names_map.get(fam))
        if nm:
            return nm
    if fam and FAMILY_LABEL_RU.get(fam):
        return FAMILY_LABEL_RU[fam]
    return fam or None


def _set_three_names(report, set_row):
    names = []
    for a in (set_row or {}).get(u'slot_assignment') or []:
        nm = _set_module_name(report, a)
        if nm:
            names.append(nm)
    return names if len(names) >= 3 else None


def _sets_differ(a, b):
    if not isinstance(a, dict) or not isinstance(b, dict):
        return False
    if tuple(a.get(u'categories') or []) != tuple(b.get(u'categories') or []):
        return True
    aa = a.get(u'slot_assignment') or []
    bb = b.get(u'slot_assignment') or []
    if len(aa) != len(bb):
        return True
    for x, y in zip(aa, bb):
        if _t(x.get(u'id')) != _t(y.get(u'id')):
            return True
        if _t(x.get(u'family')) != _t(y.get(u'family')):
            return True
    return False


def _equip_entry_from_installed(report, slot):
    fam = _t(slot.get(u'family'))
    eid = _t(slot.get(u'id'))
    return {
        u'slot_index': _i(slot.get(u'slot_index')),
        u'id': eid,
        u'family': fam,
        u'name': (
            _clean_eq_name(slot.get(u'name'))
            or FAMILY_LABEL_RU.get(fam)
            or eid
        ),
    }


def _equip_entry_from_assignment(report, assign):
    fam = _t(assign.get(u'family'))
    eid = _t(assign.get(u'id'))
    return {
        u'slot_index': _i(assign.get(u'slot_index')),
        u'id': eid,
        u'family': fam,
        u'name': _set_module_name(report, assign) or FAMILY_LABEL_RU.get(fam) or fam,
    }


def _match_equip_entries(cur_list, tgt_list, key):
    """Pair and remove entries where key(id|family) matches; return matched pairs."""
    matched = []
    for t in list(tgt_list):
        tval = _t(t.get(key))
        if not tval:
            continue
        for c in list(cur_list):
            cval = _t(c.get(key))
            if cval and cval == tval:
                matched.append((c, t))
                cur_list.remove(c)
                tgt_list.remove(t)
                break
    return matched


def _slot_display_no(slot_index):
    idx = _i(slot_index)
    if idx is None:
        return u'?'
    return unicode(idx + 1)


def _set_replacement_parts(report, set_row):
    """Diff current vs target: real swaps only; optional move with proven gains."""
    cur_list = [
        _equip_entry_from_installed(report, s)
        for s in _installed_slots(report) if s.get(u'occupied')
    ]
    tgt_list = [
        _equip_entry_from_assignment(report, a)
        for a in ((set_row or {}).get(u'slot_assignment') or [])
    ]
    if not cur_list or not tgt_list:
        return []

    matched = []
    matched.extend(_match_equip_entries(cur_list, tgt_list, u'id'))
    matched.extend(_match_equip_entries(cur_list, tgt_list, u'family'))

    parts = []
    has_proven = bool((set_row or {}).get(u'gains'))
    has_category_change = bool(cur_list or tgt_list)
    removed = list(cur_list)
    added = list(tgt_list)
    while removed and added:
        old = removed.pop(0)
        new = added.pop(0)
        old_nm = old.get(u'name')
        new_nm = new.get(u'name')
        if old_nm and new_nm and old_nm != new_nm:
            parts.append(u'Заменить %s на %s' % (old_nm, _replace_on_label(new)))

    if has_proven and not has_category_change:
        for c, t in matched:
            if _i(c.get(u'slot_index')) == _i(t.get(u'slot_index')):
                continue
            nm = t.get(u'name') or c.get(u'name')
            if nm:
                parts.append(
                    u'Переставить %s в слот №%s' % (nm, _slot_display_no(t.get(u'slot_index'))))
    return parts


def _ordered_set_gains(set_row, priorities):
    pri = set(priorities or ())
    gains = list((set_row or {}).get(u'gains') or [])
    pri_g = [g for g in gains if g.get(u'param') in pri]
    rest = [g for g in gains if g.get(u'param') not in pri]
    return (pri_g + rest)[:2]


def _format_set_recommendation(report, set_row, priorities, alt_safe=None):
    """Up to 5 UI lines for one complete set (best or safe-as-primary)."""
    names = _set_three_names(report, set_row)
    if not names:
        return []
    losses = (set_row or {}).get(u'losses') or []
    header = (
        u'Компромиссный вариант: %s, %s, %s' % (names[0], names[1], names[2])
        if losses else
        u'Рекомендуемый комплект: %s, %s, %s' % (names[0], names[1], names[2])
    )
    lines = [header]
    repl = _set_replacement_parts(report, set_row)
    if repl:
        lines.append(u'Замены: %s' % u'; '.join(repl))
    if _delta is not None:
        for g in _ordered_set_gains(set_row, priorities):
            b = _delta.format_signed_delta_bullet(g)
            if b:
                lines.append(b)
        if losses:
            b = _delta.format_signed_delta_bullet(losses[0])
            if b:
                lines.append(b)
    if alt_safe and _sets_differ(set_row, alt_safe) and len(lines) < 5:
        alt_names = _set_three_names(report, alt_safe)
        if alt_names:
            lines.append(
                u'Более сбалансированный вариант: %s, %s, %s' % (
                    alt_names[0], alt_names[1], alt_names[2]))
    return lines[:5]


def build_equipment_set_advice(report, role_key=None, weakness=None):
    """UI lines from equipment_set_optimizer (complete sets only)."""
    model = report.get(u'equipment_set_optimizer')
    if not isinstance(model, dict) or model.get(u'status') not in (u'ok',):
        try:
            from core import equipment_set_optimizer as eso
        except Exception:
            try:
                import equipment_set_optimizer as eso
            except Exception:
                eso = None
        if eso is None:
            return []
        weak_metric = (weakness or {}).get(u'metric') if isinstance(weakness, dict) else None
        try:
            model = eso.build_equipment_set_optimizer(
                report, role_key=role_key, weak_metric=weak_metric)
        except Exception:
            return []
    if not isinstance(model, dict) or model.get(u'status') != u'ok':
        return []

    keep = model.get(u'keep_current')
    best = model.get(u'best_role_set')
    safe = model.get(u'safe_balanced_set')
    priorities = model.get(u'priority_params') or []

    if best and (best.get(u'critical_loss') or best.get(u'protected_loss')):
        best = None

    recommend = None
    alt_safe = None
    if best and best.get(u'calculation_status') == u'complete':
        recommend = best
        alt_safe = safe if (
            safe and safe.get(u'calculation_status') == u'complete'
            and not safe.get(u'critical_loss')
            and not safe.get(u'protected_loss')
        ) else None
    elif safe and safe.get(u'calculation_status') == u'complete' and not safe.get(u'critical_loss') and not safe.get(u'protected_loss'):
        recommend = safe
        alt_safe = None

    if recommend is not None:
        return _format_set_recommendation(report, recommend, priorities, alt_safe=alt_safe)

    if keep and keep.get(u'calculation_status') == u'complete':
        return [_KEEP_SET_MSG]
    return []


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
        # Re-validate side from numbers (never trust a stale/wrong side mark).
        gains, losses = [], []
        for e in signed:
            if not isinstance(e, dict):
                continue
            side = _delta.classify_param_delta(
                e.get(u'param'), e.get(u'current_value'), e.get(u'projected_value'))
            if side is None:
                continue
            e = dict(e)
            e[u'side'] = side
            if side == u'gain':
                gains.append(e)
            else:
                losses.append(e)
        # No proven improvement → do not recommend this swap (incl. no calc).
        if not gains:
            continue

        # Direct «поставить» only for pure gain (zero confirmed losses).
        if not losses:
            lines = [u'Вместо «%s» поставить «%s»:' % (rem_name, inst_name)]
            for e in gains[:2]:
                b = _delta.format_signed_delta_bullet(e)
                if b:
                    lines.append(b)
            if len(lines) < 2:
                continue
            return lines

        # Gain + loss: compromise only when install matches role; never «поставить».
        if not _role_aligned_install(role_key, install_fam):
            continue
        try:
            from core import equipment_optimizer as eopt
        except Exception:
            try:
                import equipment_optimizer as eopt
            except Exception:
                eopt = None
        if eopt is not None and eopt.find_protected_loss(role_key, losses):
            continue
        lines = [u'Компромиссный вариант: «%s» → «%s»:' % (rem_name, inst_name)]
        for e in gains[:1]:
            b = _delta.format_signed_delta_bullet(e)
            if b:
                lines.append(b)
        for e in losses[:1]:
            b = _delta.format_signed_delta_bullet(e)
            if b:
                lines.append(b)
        if len(lines) < 3:
            continue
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


_CREW_OTHER_MATCH = frozenset((
    u'trained_for_other', u'mismatch', u'other', u'foreign',
))
# Full major qualification in client is 100. Below = actionable.
_CREW_QUAL_FULL = 100.0
_CREW_DATIVE = {
    u'командир': u'командиру',
    u'наводчик': u'наводчику',
    u'механик-водитель': u'механику-водителю',
    u'водитель': u'водителю',
    u'радист': u'радисту',
    u'заряжающий': u'заряжающему',
}


def _crew_role_label(member):
    role = _t(member.get(u'primary_role_ru') or member.get(u'primary_role_id') or u'')
    return role or u'танкист'


def _crew_role_dative(role):
    key = _t(role).strip().lower()
    if key in _CREW_DATIVE:
        return _CREW_DATIVE[key]
    # already dative / unknown — keep as-is lowercase
    return key or u'танкисту'


def _crew_join_dative(roles):
    """«командиру и наводчику» / «командиру, наводчику и радисту»."""
    parts = [_crew_role_dative(r) for r in roles if _t(r)]
    if not parts:
        return u''
    if len(parts) == 1:
        return parts[0]
    if len(parts) == 2:
        return u'%s и %s' % (parts[0], parts[1])
    return u'%s и %s' % (u', '.join(parts[:-1]), parts[-1])


_CREW_ID_RU = {
    u'commander': u'Командир',
    u'gunner': u'Наводчик',
    u'driver': u'Механик-водитель',
    u'radioman': u'Радист',
    u'loader': u'Заряжающий',
}
_CREW_ORDER = (u'commander', u'gunner', u'driver', u'loader', u'radioman')

_SCOUT_ROLE_KEYS = frozenset((
    u'active_scout', u'passive_scout', u'passive_scout_clip', u'scout_clip',
    u'combat_scout', u'wheeled_scout', u'lt_universal', u'mt_scout_support',
))
_SNIPER_ROLE_KEYS = frozenset((
    u'sniper_td', u'ambush_td', u'mt_fire_support', u'td_universal',
))
_SPG_ROLE_KEYS = frozenset((
    u'spg', u'spg_stun', u'spg_alpha', u'spg_rapid', u'spg_clip',
    u'universal_spg', u'mobile_artillery',
))
_CLIP_ROLE_KEYS = frozenset((
    u'clip_support', u'td_clip_support', u'ht_clip_support', u'spg_clip',
))
_HEAVY_ROLE_KEYS = frozenset((
    u'ht_front', u'ht_assault', u'ht_superheavy', u'ht_turret', u'ht_universal',
    u'ht_support', u'ht_fire_support', u'assault_td', u'mt_assault',
))
_MOBILE_ROLE_KEYS = frozenset((u'mt_flank', u'mobile_fire', u'mobile_artillery'))

_CREW_SKILL_BENEFIT = {
    u'commander_sixthsense': u'раньше узнаете об обнаружении',
    u'commander_eagleeye': u'лучше видите дальние цели',
    u'camouflage': u'сложнее засветят танк',
    u'repair': u'быстрее восстановите повреждённые модули',
    u'gunner_smoothturret': u'улучшит стрельбу при движении',
    u'gunner_sniper': u'точнее стрельба на дистанции',
    u'gunner_quickaiming': u'быстрее сведение после поворота башни',
    u'driver_smoothdriving': u'точнее стрельба на ходу',
    u'loader_intuition': u'быстрее перезарядка при смене типа снаряда',
    u'firefighting': u'меньше урона от пожара',
    u'brotherhood': u'слаженнее работает весь экипаж',
}

def _crew_skill_chain(skill_ids):
    return [(sid, _CREW_SKILL_BENEFIT[sid]) for sid in skill_ids if sid in _CREW_SKILL_BENEFIT]

_SCOUT_SKILL_PLAN = {
    u'commander': _crew_skill_chain((
        u'commander_sixthsense', u'camouflage', u'repair')),
    u'gunner': _crew_skill_chain((u'camouflage', u'repair')),
    u'driver': _crew_skill_chain((u'camouflage', u'driver_smoothdriving', u'repair')),
    u'radioman': _crew_skill_chain((u'camouflage', u'firefighting', u'repair')),
    u'loader': _crew_skill_chain((u'repair', u'camouflage')),
}
_SNIPER_SKILL_PLAN = {
    u'commander': _crew_skill_chain((
        u'commander_sixthsense', u'commander_eagleeye', u'repair')),
    u'gunner': _crew_skill_chain((
        u'gunner_smoothturret', u'gunner_sniper', u'repair')),
    u'driver': _crew_skill_chain((u'driver_smoothdriving', u'repair')),
    u'radioman': _crew_skill_chain((u'firefighting', u'repair')),
    u'loader': _crew_skill_chain((u'repair', u'loader_intuition')),
}
_CLIP_SKILL_PLAN = {
    u'commander': _crew_skill_chain((
        u'commander_sixthsense', u'repair', u'camouflage')),
    u'gunner': _crew_skill_chain((
        u'gunner_smoothturret', u'repair', u'gunner_quickaiming')),
    u'driver': _crew_skill_chain((u'driver_smoothdriving', u'repair')),
    u'radioman': _crew_skill_chain((u'firefighting', u'repair')),
    u'loader': _crew_skill_chain((u'loader_intuition', u'repair')),
}
_SPG_SKILL_PLAN = {
    u'commander': _crew_skill_chain((
        u'commander_eagleeye', u'commander_sixthsense', u'repair')),
    u'gunner': _crew_skill_chain((
        u'gunner_quickaiming', u'gunner_sniper', u'repair')),
    u'driver': _crew_skill_chain((u'driver_smoothdriving', u'repair')),
    u'radioman': _crew_skill_chain((u'firefighting', u'repair')),
    u'loader': _crew_skill_chain((u'loader_intuition', u'repair')),
}
_HEAVY_SKILL_PLAN = {
    u'commander': _crew_skill_chain((u'repair', u'brotherhood')),
    u'gunner': _crew_skill_chain((u'repair', u'gunner_smoothturret')),
    u'driver': _crew_skill_chain((u'repair', u'driver_smoothdriving')),
    u'radioman': _crew_skill_chain((u'firefighting', u'repair')),
    u'loader': _crew_skill_chain((u'repair', u'loader_intuition')),
}
_DEFAULT_SKILL_PLAN = {
    u'commander': _crew_skill_chain((u'repair', u'commander_sixthsense')),
    u'gunner': _crew_skill_chain((u'repair', u'gunner_smoothturret')),
    u'driver': _crew_skill_chain((u'repair', u'driver_smoothdriving')),
    u'radioman': _crew_skill_chain((u'repair', u'firefighting')),
    u'loader': _crew_skill_chain((u'repair', u'loader_intuition')),
}


def _crew_skill_plan(role_key):
    rk = _t(role_key).lower()
    if rk in _CLIP_ROLE_KEYS:
        return _CLIP_SKILL_PLAN
    if rk in _SCOUT_ROLE_KEYS:
        return _SCOUT_SKILL_PLAN
    if rk in _SNIPER_ROLE_KEYS:
        return _SNIPER_SKILL_PLAN
    if rk in _SPG_ROLE_KEYS:
        return _SPG_SKILL_PLAN
    if rk in _HEAVY_ROLE_KEYS:
        return _HEAVY_SKILL_PLAN
    if rk in _MOBILE_ROLE_KEYS:
        return _CLIP_SKILL_PLAN
    if rk == u'universal_mt':
        return _DEFAULT_SKILL_PLAN
    return _DEFAULT_SKILL_PLAN


def _skill_display(skill_id, provided=None):
    if _mvp_mod is not None:
        try:
            return _mvp_mod._skill_display_name(skill_id, provided)
        except Exception:
            pass
    return _t(skill_id) or None


def _member_role_ids(member):
    out = []
    primary = _t(member.get(u'primary_role_id')).lower()
    if primary:
        out.append(primary)
    for rid in member.get(u'additional_role_ids') or []:
        r = _t(rid).lower()
        if r and r not in out:
            out.append(r)
    return out


def _member_role_ru(member, role_id):
    if _t(member.get(u'primary_role_id')).lower() == role_id:
        return _crew_role_label(member)
    return _CREW_ID_RU.get(role_id, role_id)


_CREW_PAGE_CONTENT_MAX = 9
_CREW_NOMINATIVE_PLURAL = {
    u'командир': u'Командиры',
    u'наводчик': u'Наводчики',
    u'механик-водитель': u'Механики-водители',
    u'водитель': u'Водители',
    u'радист': u'Радисты',
    u'заряжающий': u'Заряжающие',
}
_SKILL_ROLE_PREFIX = (
    (u'commander_', u'commander'),
    (u'gunner_', u'gunner'),
    (u'driver_', u'driver'),
    (u'radioman_', u'radioman'),
    (u'loader_', u'loader'),
)


def _crew_catalog_sets(report, crew):
    client_common = None
    client_roles_flat = None
    client_by_role = None
    for src in (crew, report):
        if not isinstance(src, dict):
            continue
        if client_common is None and src.get(u'client_common_skills') is not None:
            client_common = src.get(u'client_common_skills')
        if client_roles_flat is None and src.get(u'client_role_skills') is not None:
            client_roles_flat = src.get(u'client_role_skills')
        if client_by_role is None and src.get(u'client_skills_by_role') is not None:
            client_by_role = src.get(u'client_skills_by_role')
    try:
        from core import stage0f as s0f
    except Exception:
        try:
            import stage0f as s0f
        except Exception:
            s0f = None
    if s0f is not None:
        return s0f.resolve_skill_catalogs(
            client_common, client_roles_flat, client_by_role)
    commons = frozenset(_t(x).lower() for x in list(client_common or ()))
    by_role = {}
    all_valid = commons
    return commons, by_role, all_valid


def _skill_role_owner(skill_id):
    sid = _t(skill_id).lower()
    if sid == u'firefighting':
        return u'radioman'
    for prefix, role in _SKILL_ROLE_PREFIX:
        if sid.startswith(prefix):
            return role
    return None


def _skill_available_for_member(member, skill_id, commons, skills_by_role):
    try:
        from core import stage0f as s0f
    except Exception:
        try:
            import stage0f as s0f
        except Exception:
            s0f = None
    if s0f is not None:
        return s0f.member_skill_allowed(member, skill_id, commons, skills_by_role)
    sid = _t(skill_id).lower()
    if not sid:
        return False, u'missing_skill_id'
    owner = _skill_role_owner(sid)
    roles = _member_role_ids(member)
    if owner is None:
        if sid in commons:
            return True, u'common_catalog'
        return False, u'not_in_common_catalog'
    if owner not in roles:
        return False, u'role_mismatch'
    catalog = (skills_by_role or {}).get(owner) or frozenset()
    if sid in catalog:
        return True, u'role_catalog'
    return False, u'not_in_role_catalog'


def _crew_nominative_plural_label(roles_ru, member_count=None):
    roles = [_t(r) for r in roles_ru if _t(r)]
    if not roles:
        return u'Экипаж'
    count = member_count if member_count is not None else len(roles)
    if count <= 1:
        return roles[0]
    key = roles[0].lower()
    same = all(_t(r).lower() == key for r in roles)
    if count > 1 and (len(roles) == 1 or same):
        hit = _CREW_NOMINATIVE_PLURAL.get(key)
        if hit:
            return hit
    if len(roles) == 1:
        return roles[0]
    return u', '.join(roles)


def _member_learning_info(member):
    if not isinstance(member, dict) or member.get(u'empty'):
        return None
    cid = _t(member.get(u'current_skill_id')).lower()
    prog = _f(member.get(u'current_skill_progress'))
    if cid and prog is not None and prog < _CREW_QUAL_FULL:
        name = _skill_display(cid)
        if name:
            try:
                pct = int(round(float(prog)))
            except Exception:
                pct = None
            if pct is not None:
                return {u'skill_id': cid, u'skill_name': name, u'pct': pct}
    for sk in member.get(u'skills') or []:
        if not isinstance(sk, dict) or sk.get(u'state') != u'learning':
            continue
        sid = _t(sk.get(u'skill_id')).lower()
        name = _skill_display(sid, sk.get(u'skill_ru'))
        try:
            pct = int(round(float(sk.get(u'level'))))
        except Exception:
            continue
        if sid and name and pct < 100:
            return {u'skill_id': sid, u'skill_name': name, u'pct': pct}
    return None


def _member_learned_skill_ids(member):
    learned = set()
    for sk in member.get(u'skills') or []:
        if not isinstance(sk, dict):
            continue
        special = _t(sk.get(u'special_status')).lower()
        if special == u'zero':
            continue
        sid = _t(sk.get(u'skill_id')).lower()
        if not sid:
            continue
        if sk.get(u'state') == u'learned':
            learned.add(sid)
            continue
        lv = _f(sk.get(u'level'))
        if lv is not None and lv >= 100.0:
            learned.add(sid)
    return learned


def _member_is_learning(member):
    return _member_learning_info(member) is not None


def _member_zero_skill_ids(member):
    zeros = set()
    for sk in member.get(u'skills') or []:
        if not isinstance(sk, dict):
            continue
        if _t(sk.get(u'special_status')).lower() != u'zero':
            continue
        sid = _t(sk.get(u'skill_id')).lower()
        if sid:
            zeros.add(sid)
    return zeros


def _member_next_skills(member, role_key, commons, skills_by_role, limit=2):
    if not isinstance(member, dict) or member.get(u'empty'):
        return [], []
    learned = _member_learned_skill_ids(member)
    learning = _member_learning_info(member)
    learning_id = (learning or {}).get(u'skill_id')
    current = _t(member.get(u'current_skill_id')).lower()
    skip_ids = set(learned)
    skip_ids |= _member_zero_skill_ids(member)
    if learning_id:
        skip_ids.add(learning_id)
    elif current:
        skip_ids.add(current)
    plan = _crew_skill_plan(role_key)
    out = []
    skipped = []
    for rid in _member_role_ids(member):
        chain = plan.get(rid) or _DEFAULT_SKILL_PLAN.get(rid) or ()
        for sid, benefit in chain:
            key = _t(sid).lower()
            if not key:
                continue
            if key in skip_ids:
                skipped.append({u'skill_id': sid, u'reason': u'learned_or_current'})
                continue
            ok, evidence = _skill_available_for_member(
                member, sid, commons, skills_by_role)
            if not ok:
                skipped.append({u'skill_id': sid, u'reason': evidence})
                continue
            name = _skill_display(sid)
            if not name:
                skipped.append({u'skill_id': sid, u'reason': u'no_display_name'})
                continue
            out.append({
                u'role_id': rid,
                u'skill_id': sid,
                u'skill_name': name,
                u'benefit': benefit,
                u'reason': benefit,
                u'evidence': evidence,
            })
            skip_ids.add(key)
            if len(out) >= limit:
                return out, skipped
    return out, skipped


def _format_crew_plan_line(roles_ru, learning, next_skills, member_count=None):
    label = _crew_nominative_plural_label(roles_ru, member_count)
    body_parts = []
    if learning:
        body_parts.append(
            u'изучает «%s» — %s%%' % (learning[u'skill_name'], learning[u'pct']))
    if next_skills:
        names = [ns[u'skill_name'] for ns in next_skills if ns.get(u'skill_name')]
        if names:
            if learning:
                if len(names) == 1:
                    body_parts.append(u'далее «%s»' % names[0])
                else:
                    body_parts.append(
                        u'далее «%s», «%s»' % (names[0], names[1]))
            else:
                if len(names) == 1:
                    benefit = next_skills[0].get(u'benefit')
                    if benefit:
                        body_parts.append(
                            u'далее «%s» — %s' % (names[0], benefit))
                    else:
                        body_parts.append(u'далее «%s»' % names[0])
                else:
                    benefit = next_skills[0].get(u'benefit')
                    if benefit:
                        body_parts.append(
                            u'далее «%s» — %s; «%s»' % (names[0], benefit, names[1]))
                    else:
                        body_parts.append(
                            u'далее «%s», «%s»' % (names[0], names[1]))
    if not body_parts:
        return None
    return u'• %s: %s.' % (label, u'; '.join(body_parts))


def _member_plan_entry(member, role_key, commons, skills_by_role):
    learning = _member_learning_info(member)
    next_skills, skipped = _member_next_skills(
        member, role_key, commons, skills_by_role, limit=2)
    role_ru = _crew_role_label(member)
    line = _format_crew_plan_line([role_ru], learning, next_skills)
    if not line and not learning and not next_skills:
        return None
    return {
        u'ordinal': member.get(u'ordinal'),
        u'role_id': _t(member.get(u'primary_role_id')).lower(),
        u'role_ru': role_ru,
        u'roles': _member_role_ids(member),
        u'learning': learning,
        u'next': next_skills,
        u'skipped': skipped,
        u'line': line,
    }


def build_crew_skill_plan(crew, report=None, role_key=None):
    """Crew page 2/3 lines + debug crew_skill_plan (reason/evidence)."""
    debug = {
        u'role_key': _t(role_key),
        u'members': [],
        u'merged': [],
        u'reason': u'ok',
    }
    if not isinstance(crew, dict) or crew.get(u'status') not in (u'ok', u'partial'):
        debug[u'reason'] = u'crew_unavailable'
        return {u'lines': [], u'debug': debug}

    commons, skills_by_role, _all_valid = _crew_catalog_sets(report, crew)
    lines = []
    problem = _crew_problem_line(crew)
    if problem:
        lines.append(problem)

    members = [m for m in (crew.get(u'members') or []) if isinstance(m, dict)]
    members.sort(key=lambda m: (
        _CREW_ORDER.index(_t(m.get(u'primary_role_id')).lower())
        if _t(m.get(u'primary_role_id')).lower() in _CREW_ORDER else 99,
        _i(m.get(u'ordinal')) or 0,
    ))

    entries = []
    for m in members:
        if m.get(u'empty'):
            continue
        entry = _member_plan_entry(m, role_key, commons, skills_by_role)
        if entry is None:
            continue
        debug[u'members'].append({
            u'ordinal': entry.get(u'ordinal'),
            u'roles': entry.get(u'roles'),
            u'learning': entry.get(u'learning'),
            u'next': entry.get(u'next'),
            u'skipped': entry.get(u'skipped'),
            u'line': entry.get(u'line'),
        })
        if not entry.get(u'line'):
            continue
        entries.append(entry)

    grouped = {}
    group_order = []
    for entry in entries:
        learning = entry.get(u'learning') or {}
        nxt = entry.get(u'next') or []
        gkey = (
            (learning.get(u'skill_id'), learning.get(u'pct')),
            tuple((_t(x.get(u'skill_id')).lower(), x.get(u'benefit')) for x in nxt),
        )
        if gkey not in grouped:
            grouped[gkey] = {
                u'roles': [], u'count': 0,
                u'learning': entry.get(u'learning'), u'next': nxt,
            }
            group_order.append(gkey)
        grouped[gkey][u'count'] = grouped[gkey].get(u'count', 0) + 1
        role_ru = entry.get(u'role_ru')
        if role_ru and role_ru not in grouped[gkey][u'roles']:
            grouped[gkey][u'roles'].append(role_ru)

    max_lines = max(0, _CREW_PAGE_CONTENT_MAX - len(lines))
    for gkey in group_order[:max_lines]:
        grp = grouped.get(gkey) or {}
        line = _format_crew_plan_line(
            grp.get(u'roles') or [], grp.get(u'learning'), grp.get(u'next') or [],
            member_count=grp.get(u'count'))
        if line:
            lines.append(line)
            debug[u'merged'].append({
                u'roles': grp.get(u'roles'),
                u'learning': grp.get(u'learning'),
                u'next': grp.get(u'next'),
                u'line': line,
            })

    if len(lines) <= (1 if problem else 0):
        lines.append(u'Экипаж подготовлен хорошо; срочных изменений нет.')
        debug[u'reason'] = u'all_clear'

    return {u'lines': lines[:_CREW_PAGE_CONTENT_MAX], u'debug': debug}


def _member_next_skill(member, role_key):
    """Legacy helper — first planned skill only."""
    commons, skills_by_role, _all_valid = _crew_catalog_sets(None, {})
    nxt, _ = _member_next_skills(member, role_key, commons, skills_by_role, limit=1)
    if not nxt:
        return None
    ns = nxt[0]
    return {
        u'role_id': ns.get(u'role_id'),
        u'role_ru': _member_role_ru(member, ns.get(u'role_id')),
        u'skill_id': ns.get(u'skill_id'),
        u'skill_name': ns.get(u'skill_name'),
        u'benefit': ns.get(u'benefit'),
    }


def _crew_skill_recommendation_lines(crew, role_key):
    return build_crew_skill_plan(crew, None, role_key).get(u'lines') or []


def _crew_problem_line(crew):
    """
    Actionable crew only: empty seat, low qualification, proven wrong-tank penalty.
    """
    if not isinstance(crew, dict):
        return None
    empty_roles = []
    retrain_roles = []
    low_qual_roles = []
    seen_retrain = set()
    seen_low = set()
    seen_empty = set()

    for m in crew.get(u'members') or []:
        if not isinstance(m, dict):
            continue
        role = _crew_role_label(m)
        role_key = role.lower()
        if m.get(u'empty'):
            if role_key not in seen_empty:
                seen_empty.add(role_key)
                empty_roles.append(role)
            continue

        qual = _f(m.get(u'qualification_level'))
        match = _t(m.get(u'vehicle_match_status')).lower()
        other = match in _CREW_OTHER_MATCH

        # Proven wrong-tank penalty only when client reports qual below full.
        if other and qual is not None and qual < _CREW_QUAL_FULL:
            if role_key not in seen_retrain:
                seen_retrain.add(role_key)
                retrain_roles.append(role)
            continue
        # other without confirmed drop (typical premium/reward) — ignore
        if other:
            continue

        if qual is not None and qual < _CREW_QUAL_FULL:
            if role_key not in seen_low:
                seen_low.add(role_key)
                low_qual_roles.append(role)

    if empty_roles:
        if len(empty_roles) == 1:
            return u'Экипаж: пустует место %s.' % empty_roles[0].lower()
        return u'Экипаж: пустуют места (%s).' % u', '.join(
            r.lower() for r in empty_roles)

    if retrain_roles:
        return u'Переобучение требуется: %s.' % _crew_join_dative(retrain_roles)

    if low_qual_roles:
        return u'Квалификация ниже нормы: %s.' % _crew_join_dative(low_qual_roles)

    return None


def build_crew_advice_lines(crew, report=None, role_key=None):
    """Crew page 2/3: per-member learning + next skills (max 9 content lines)."""
    result = build_crew_skill_plan(crew, report, role_key)
    if isinstance(report, dict) and isinstance(result.get(u'debug'), dict):
        report[u'crew_skill_plan'] = result[u'debug']
    return list(result.get(u'lines') or [])


def _crew_one_line(crew, report=None):
    """Legacy single-line API: problems only (tests / gate)."""
    _ = report
    return _crew_problem_line(crew)


def _consumables_items(report):
    model = report.get(u'consumables') if isinstance(report, dict) else None
    if isinstance(model, dict):
        return list(model.get(u'items') or [])
    return []


def _consumables_advice_model(report):
    cadv = report.get(u'consumables_advice') if isinstance(report, dict) else None
    if isinstance(cadv, dict) and cadv.get(u'current_profile'):
        return cadv
    try:
        from core import stage0k_advice as s0ka
    except Exception:
        try:
            import stage0k_advice as s0ka
        except Exception:
            return None
    if s0ka is None:
        return None
    try:
        return s0ka.build_consumables_advice({
            u'consumables': report.get(u'consumables'),
            u'crew_model': report.get(u'crew_model'),
        })
    except Exception:
        return None


_CONSUMABLE_NAME_RU = {
    u'smallRepairkit': u'Малый ремонтный комплект',
    u'largeRepairkit': u'Большой ремонтный комплект',
    u'smallMedkit': u'Малый аптечный комплект',
    u'largeMedkit': u'Большой аптечный комплект',
    u'handExtinguishers': u'Огнетушитель',
    u'autoExtinguishers': u'Автоматический огнетушитель',
    u'builtinRepairkit': u'Встроенный комплект восстановления',
    u'chocolate': u'Шоколад',
    u'cocacola': u'Газировка',
    u'hotCoffee': u'Горячий кофе',
    u'ration': u'Провиант',
    u'ration_china': u'Специальный бутерброд',
    u'ration_czech': u'Консервы',
    u'ration_italy': u'Спагетти',
    u'ration_japan': u'Онигири',
    u'ration_poland': u'Пироги',
    u'ration_sweden': u'Кофе с пирогами',
    u'ration_uk': u'Пудинг и чай',
    u'qualityFuel': u'Качественное топливо',
    u'excellentFuel': u'Превосходное топливо',
}


def _consumable_display_name(item):
    if not isinstance(item, dict):
        return None
    for key in (u'user_name', u'name_ru', u'display_name', u'name'):
        nm = _clean_eq_name(item.get(key))
        if nm and not all(ord(c) < 128 for c in nm.replace(u' ', u'')):
            return nm
    eid = _t(item.get(u'internal_id') or item.get(u'id'))
    return _CONSUMABLE_NAME_RU.get(eid)


def _consumable_by_category(items, category):
    for it in items or []:
        if isinstance(it, dict) and it.get(u'category') == category:
            return it
    return None


def _has_builtin_repair(items):
    it = _consumable_by_category(items, u'repair_kit')
    return bool(it and it.get(u'variant') == u'builtin')


def _specialization_proven(item):
    if not isinstance(item, dict):
        return False
    cat = item.get(u'category')
    if cat not in (u'food', u'fuel'):
        return False
    if item.get(u'category') == u'unknown':
        return False
    compat = _t(item.get(u'compatibility_status')).lower()
    if compat == u'incompatible':
        return False
    if compat == u'unknown' and item.get(u'confidence') not in (u'confirmed', u'partial'):
        return False
    eid = _t(item.get(u'internal_id') or item.get(u'id'))
    if eid in _CONSUMABLE_NAME_RU:
        return True
    if item.get(u'confidence') == u'confirmed':
        return True
    return item.get(u'source') == u'equipments_xml_name'


def _consumables_problem_lines(cadv, items):
    lines = []
    missing = set(cadv.get(u'missing_needs') or [])
    need_map = {}
    for n in cadv.get(u'needs') or []:
        if isinstance(n, dict) and n.get(u'need'):
            need_map[n[u'need']] = n

    med_missing = (
        u'crew_recovery' in missing
        or need_map.get(u'crew_recovery', {}).get(u'status') == u'missing'
    )
    repair_missing = (
        u'repair_coverage' in missing
        or need_map.get(u'repair_coverage', {}).get(u'status') == u'missing'
    )
    if med_missing:
        lines.append(
            u'Добавить аптечку — сейчас восстановление экипажа не предусмотрено.')
    if repair_missing and not _has_builtin_repair(items):
        lines.append(
            u'Добавить ремонтный комплект — сейчас восстановление модулей не предусмотрено.')
    try:
        empty = int(cadv.get(u'empty') or 0)
    except Exception:
        empty = 0
    if empty > 0 or u'empty_slot_fill' in missing:
        lines.append(u'Заполнить пустой слот автоматическим огнетушителем.')
    return lines


def build_consumables_advice_lines(report):
    """UI lines from Stage 0K-B (max 3)."""
    if not isinstance(report, dict):
        return []
    cadv = _consumables_advice_model(report)
    if not isinstance(cadv, dict):
        return []
    if cadv.get(u'status') in (u'error', u'insufficient_data'):
        return []
    items = _consumables_items(report)
    lines = list(_consumables_problem_lines(cadv, items))
    if len(lines) >= 3:
        return lines[:3]

    profile = _t(cadv.get(u'current_profile'))
    missing = set(cadv.get(u'missing_needs') or [])
    core_ok = (
        u'repair_coverage' not in missing
        and u'crew_recovery' not in missing
        and profile not in (u'incomplete', u'insufficient_data')
    )

    if core_ok and profile == u'balanced_safe':
        lines.append(
            u'Расходники подобраны нормально: ремонт, лечение и огнетушитель.')
    elif core_ok and profile in (u'specialized_performance', u'builtin_supported'):
        food = _consumable_by_category(items, u'food')
        if food and _specialization_proven(food):
            nm = _consumable_display_name(food)
            if nm:
                lines.append(
                    u'Комплект настроен на характеристики: оставить %s, '
                    u'если готовы играть без огнетушителя.' % nm)
    elif core_ok and profile == u'specialized_mobility':
        fuel = _consumable_by_category(items, u'fuel')
        if fuel and _specialization_proven(fuel):
            nm = _consumable_display_name(fuel)
            if nm:
                lines.append(
                    u'Комплект настроен на характеристики: оставить %s, '
                    u'если готовы играть без огнетушителя.' % nm)

    return lines[:3]


def _consumables_one_line(report):
    lines = build_consumables_advice_lines(
        report if isinstance(report, dict) and u'consumables_advice' in report
        else {u'consumables_advice': report})
    return lines[0] if lines else None


def _style_profile_block(report):
    """Personal style lines from session-cache profile (built once per session)."""
    try:
        from core import player_style_profile as psp
    except Exception:
        try:
            import player_style_profile as psp
        except Exception:
            return [], None
    model = report.get(u'style_profile') if isinstance(report.get(u'style_profile'), dict) else None
    if model is None:
        peers = report.get(u'owned_vehicle_snaps')
        if not isinstance(peers, (list, tuple)):
            peers = []
        sel = report.get(u'compactDescr')
        fields = report.get(u'fields') if isinstance(report.get(u'fields'), dict) else {}
        if sel is None and isinstance(fields.get(u'compactDescr'), dict):
            sel = fields.get(u'compactDescr', {}).get(u'value')
        model = psp.build_style_profile(peers, selected_int_cd=sel)
    lines = list(model.get(u'lines') or [])
    return lines, model


def _tank_recommendation_block(report, role_key, style_model):
    try:
        from core import tank_recommendations as tr
    except Exception:
        try:
            import tank_recommendations as tr
        except Exception:
            return []
    peers = report.get(u'owned_vehicle_snaps')
    if not isinstance(peers, (list, tuple)):
        peers = []
    sel = report.get(u'compactDescr')
    fields = report.get(u'fields') if isinstance(report.get(u'fields'), dict) else {}
    if sel is None and isinstance(fields.get(u'compactDescr'), dict):
        sel = fields.get(u'compactDescr', {}).get(u'value')
    sel_snap = None
    sel_i = None
    try:
        sel_i = int(sel) if sel is not None else None
    except Exception:
        sel_i = None
    if sel_i is not None:
        for s in peers:
            if isinstance(s, dict):
                try:
                    if int(s.get(u'int_cd')) == sel_i:
                        sel_snap = s
                        break
                except Exception:
                    pass
    if sel_snap is None:
        sel_snap = {
            u'int_cd': sel_i,
            u'vehicle_class': report.get(u'vehicle_class'),
            u'level': None,
            u'gun_loading': (report.get(u'gun') or {}).get(u'loading_system'),
            u'is_clip': (report.get(u'gun') or {}).get(u'is_clip'),
            u'profile_role': None,
            u'role_status': u'known' if role_key else u'unknown',
        }
        # level from fields
        if isinstance(fields.get(u'level'), dict):
            sel_snap[u'level'] = fields.get(u'level', {}).get(u'value')
        elif report.get(u'level') is not None:
            sel_snap[u'level'] = report.get(u'level')
    return tr.build_tank_recommendation_lines(
        peers, style_model, selected_int_cd=sel_i, selected_snap=sel_snap,
        selected_role_key=role_key,
    )


_BODY_MAX = 24
_TANK_REC_HEADERS = (u'Лучше вам подходят:', u'Похожие по стилю:')


def _filter_body_line(line):
    t = _t(line)
    if not t:
        return None
    if any(x in t for x in (u'raw_id', u'confidence=', u'archetype=', u'status=', u'family=')):
        return None
    return t


def _ammo_block_indices(lines):
    idxs = set()
    for i, ln in enumerate(lines or []):
        if not ln.startswith(u'Боекомплект:'):
            continue
        idxs.add(i)
        for j in range(i + 1, min(i + 4, len(lines))):
            if lines[j].startswith((u'Основные:', u'Специальные:', u'Фугасные:')):
                idxs.add(j)
            else:
                break
        break
    return idxs


def _tank_rec_trim_order(lines):
    """Drop similar bullets/headers before better-fit lines."""
    similar_bullets = []
    better_bullets = []
    similar_hdr = None
    better_hdr = None
    in_similar = False
    in_better = False
    for i, ln in enumerate(lines or []):
        if ln == u'Похожие по стилю:':
            in_similar = True
            in_better = False
            similar_hdr = i
            continue
        if ln == u'Лучше вам подходят:':
            in_better = True
            in_similar = False
            better_hdr = i
            continue
        if ln.startswith(u'• '):
            if in_similar:
                similar_bullets.append(i)
            elif in_better:
                better_bullets.append(i)
            continue
        if ln.endswith(u':') and ln not in _TANK_REC_HEADERS:
            in_similar = in_better = False
    order = []
    order.extend(reversed(similar_bullets))
    if similar_hdr is not None:
        order.append(similar_hdr)
    order.extend(reversed(better_bullets))
    if better_hdr is not None:
        order.append(better_hdr)
    return order


def _finalize_body_lines(body, max_n=_BODY_MAX):
    lines = []
    for line in body or []:
        t = _filter_body_line(line)
        if t:
            lines.append(t)
    if len(lines) <= max_n:
        return lines

    protected = _ammo_block_indices(lines)
    trim_order = [i for i in _tank_rec_trim_order(lines) if i not in protected]
    for idx in trim_order:
        if len(lines) <= max_n:
            break
        if idx < 0 or idx >= len(lines) or idx in protected:
            continue
        lines.pop(idx)
        protected = {i if i < idx else i - 1 for i in protected if i != idx}

    while len(lines) > max_n:
        drop = None
        for i, ln in enumerate(lines):
            if i in protected:
                continue
            if ln in _TANK_REC_HEADERS or ln.startswith(u'• '):
                continue
            if ln.endswith(u':') and any(
                    ln.startswith(h) for h in (
                        u'Подходит ли вам', u'Что получается', u'Что улучшить',
                        u'Как играть', u'Оборудование',
                    )):
                continue
            if ln.startswith((u'Ориентир', u'Экипаж', u'Расходники', u'Добавить', u'Комплект')):
                continue
            drop = i
            break
        if drop is None:
            break
        lines.pop(drop)
        protected = {i if i < drop else i - 1 for i in protected if i != drop}

    return lines[:max_n]


def _field_mod_lines(report, config=None):
    """Debug substrate only (field_mod_summary); not shown in user dialog (0.2.23)."""
    cfg = dict(config or {})
    if not cfg.get(u'includeFieldModsAdvice', True):
        return []
    try:
        from core import advisor_mvp as mvp
    except Exception:
        try:
            import advisor_mvp as mvp
        except Exception:
            return []
    lines = mvp._pp_lines(
        report.get(u'pp_effects'),
        report.get(u'setup_advice'),
        cfg,
    ) or []
    # Only decisive advice — skip neutral «явного преимущества нет».
    out = []
    for ln in lines:
        t = _t(ln)
        if t.startswith(u'ПМ, пара'):
            out.append(t)
        if len(out) >= 2:
            break
    return out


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

    style_lines, style_model = _style_profile_block(report)
    fit_key, fit_text = build_fit_verdict(
        fit, role_key, vclass, style_profile=style_model)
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

    eq_lines = (
        build_equipment_set_advice(report, role_key, weakness)
        if cfg.get(u'includeEquipmentAdvice', True) else []
    )
    target = build_target(fit, report, role_key, weakness)
    rec_lines = _tank_recommendation_block(report, role_key, style_model)
    pp_lines = _field_mod_lines(report, cfg)
    ammo_ui_lines = []
    consumables_ui_lines = []
    crew_ui_lines = []

    body = []
    if role_line:
        body.append(role_line)
    body.append(u'Подходит ли вам: %s' % fit_text)
    for line in style_lines[:2]:
        body.append(line)
    for line in rec_lines:
        body.append(line)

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

    if cfg.get(u'includeAmmoAdvice', True):
        ammo_report = dict(report)
        ammo_report[u'role_key'] = role_key
        try:
            from core import ammo_advice as amadv
        except Exception:
            try:
                import ammo_advice as amadv
            except Exception:
                amadv = None
        ammo_ui_lines = []
        if amadv is not None:
            if not isinstance(ammo_report.get(u'ammo_advice'), dict):
                ammo_report[u'ammo_advice'] = amadv.build_ammo_advice({
                    u'shells': ammo_report.get(u'shells'),
                    u'vehicle_class': vclass,
                    u'role_key': role_key,
                    u'gun': gun,
                })
            ammo_ui_lines = amadv.build_ammo_advice_ui_lines(ammo_report)
            for line in ammo_ui_lines:
                body.append(line)

    if target:
        if target.startswith(u'Ориентир') or target.startswith(u'Персональный'):
            body.append(target if u'Ориентир' in target or u'ориентир' in target else u'Ориентир: %s' % target)
        else:
            body.append(u'Ориентир: %s' % target)

    consumables_ui_lines = []
    if cfg.get(u'includeConsumablesAdvice', True):
        consumables_ui_lines = build_consumables_advice_lines(report)
        for line in consumables_ui_lines:
            body.append(line)
    crew_ui_lines = []
    if cfg.get(u'includeCrewSummary', True):
        crew_ui_lines = build_crew_advice_lines(
                report.get(u'crew_model'), report, role_key)
        for line in crew_ui_lines:
            body.append(line)

    cleaned = _finalize_body_lines(body)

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
        u'style_profile': style_model,
        u'tank_recommendations': rec_lines,
        u'field_mod_lines': pp_lines,
        u'ammo_ui_lines': ammo_ui_lines,
        u'consumables_ui_lines': consumables_ui_lines,
        u'crew_ui_lines': crew_ui_lines,
        u'crew_skill_plan': report.get(u'crew_skill_plan') if isinstance(report, dict) else None,
        u'progress_lines': list(report.get(u'tank_progress_lines') or []) if isinstance(report, dict) else [],
    }
