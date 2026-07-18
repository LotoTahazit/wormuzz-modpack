# -*- coding: utf-8 -*-
"""MVP 0.2.2 — user-facing advisor (pure). Actions + proven deltas only."""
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
        normalize_equipment_item, is_special_equipment_id, STANDARD_REC_FAMILIES,
    )
except Exception:
    try:
        from equipment import (
            normalize_equipment_item, is_special_equipment_id, STANDARD_REC_FAMILIES,
        )
    except Exception:
        normalize_equipment_item = None
        is_special_equipment_id = None
        STANDARD_REC_FAMILIES = frozenset()

_ROLE_USER = {
    u'sniper_td': u'снайперская ПТ',
    u'assault_td': u'штурмовая ПТ',
    u'ht_front': u'тяжёлый танк первой линии',
    u'ht_support': u'тяжёлый танк поддержки',
    u'active_scout': u'активный разведчик',
    u'passive_scout': u'пассивный разведчик',
    u'scout_clip': u'разведчик с магазинным орудием',
    u'passive_scout_clip': u'пассивный разведчик с магазинным орудием',
    u'mobile_fire': u'мобильная огневая поддержка',
    u'universal_mt': u'универсальный средний танк',
    u'clip_support': u'магазинный танк поддержки',
    u'spg': u'артиллерийская поддержка',
}

_SCOUT_ROLE_KEYS = frozenset((
    u'active_scout', u'passive_scout', u'scout_clip', u'passive_scout_clip',
))

_CAT_NEED_RU = {
    u'rammer': u'ускоряет перезарядку',
    u'stabilizer': u'помогает точнее стрелять в движении',
    u'aiming_drives': u'ускоряет сведение',
    u'improved_aiming': u'улучшает точность',
    u'ventilation': u'слегка усиливает работу экипажа',
    u'optics': u'увеличивает обзор',
    u'hardening': u'повышает живучесть',
    u'turbo': u'улучшает подвижность',
    u'exhaust': u'усиливает незаметность',
    u'commander_vision': u'помогает раньше обнаруживать противника',
    u'rotation_mechanism': u'улучшает поворотливость',
    u'improved_configuration': u'укрепляет модули',
}

_METRIC_RU = {
    u'damage_avg': u'средний урон',
    u'frags_avg': u'уничтоженных противников за бой',
    u'assist_avg': u'средняя помощь союзникам',
    u'blocked_avg': u'заблокированный урон',
    u'spotted_avg': u'обнаруженные противники',
    u'hit_rate': u'точность стрельбы',
    u'survival_rate': u'выживаемость',
}

_STYLE_RU = {
    u'balanced': u'активной поддержки',
    u'role_focused': u'основной роли',
    u'sniper': u'стрельбы с дистанции',
    u'scout': u'разведки и маскировки',
    u'active': u'активной игры',
    u'mobility': u'активной поддержки',
    u'mobile': u'активной поддержки',
    u'assault': u'ближнего боя',
    u'gun_comfort': u'стрельбы с дистанции',
    u'active_scout_alt': u'активной разведки',
}

_ROLE_CREW = {
    u'commander': u'Командир', u'gunner': u'Наводчик',
    u'driver': u'Механик-водитель', u'radioman': u'Радист', u'loader': u'Заряжающий',
}

_SKILL_RU = {
    # common
    u'brotherhood': u'Боевое братство',
    u'repair': u'Ремонт',
    u'camouflage': u'Маскировка',
    u'firefighting': u'Пожаротушение',
    u'armorpatching': u'Восстановление',
    # commander
    u'commander_sixthsense': u'Шестое чувство',
    u'commander_eagleeye': u'Орлиный глаз',
    u'commander_coordination': u'Координация',
    u'commander_emergency': u'Крайние меры',
    u'commander_enemyshotpredictor': u'Звуковая разведка',
    u'commander_holdline': u'Держать строй',
    u'commander_practical': u'Практичность',
    u'commander_staysharp': u'Стимуляторы',
    u'commander_tutor': u'Наставник',
    u'commander_universalist': u'Мастер на все руки',
    # gunner
    u'gunner_smoothturret': u'Плавный поворот башни',
    u'gunner_sniper': u'Снайпер',
    u'gunner_armorer': u'Мастер-оружейник',
    u'gunner_focus': u'Концентрация',
    u'gunner_lonewolf': u'Одинокий волк',
    u'gunner_pointblast': u'Дуэлянт',
    u'gunner_quickaiming': u'Быстрое сведение',
    u'gunner_rancorous': u'Злопамятный',
    # driver
    u'driver_smoothdriving': u'Плавный ход',
    u'driver_virtuoso': u'Виртуоз',
    u'driver_badroadsking': u'Король бездорожья',
    u'driver_bulletproof': u'Непробиваемый',
    u'driver_motorexpert': u'Инженер',
    u'driver_rammingmaster': u'Мастер тарана',
    u'driver_reliableplacement': u'Наладка агрегатов',
    u'driver_suspensionrepair': u'Поддержка в бою',
    u'driver_tidyperson': u'Чистота и порядок',
    # radioman
    u'radioman_finder': u'Радиоперехват',
    u'radioman_battletempered': u'Боевая закалка',
    u'radioman_expert': u'Связной',
    u'radioman_interference': u'Постановка помех',
    u'radioman_lasteffort': u'Из последних сил',
    u'radioman_sidebyside': u'Спина к спине',
    u'radioman_signalinterception': u'Перехват сигнала',
    u'radioman_threatsearch': u'Поиск угрозы',
    # loader
    u'loader_pedant': u'Бесконтактная боеукладка',
    u'loader_intuition': u'Интуиция',
    u'loader_melee': u'Ближний бой',
    u'loader_desperado': u'Отчаянный',
    u'loader_ammunitionimprove': u'Улучшенные боеприпасы',
    u'loader_magmastery': u'Знание механизмов',
    u'loader_perfectcharge': u'Идеальный выстрел',
    u'loader_secondchance': u'Второй шанс',
}


def _skill_display_name(skill_id, provided=None):
    """Prefer client RU; never show raw latin skill ids."""
    sid = _as_text(skill_id).strip()
    cand = _as_text(provided).strip() if provided else u''
    if cand.startswith(u'#'):
        cand = u''
    # reject unresolved / raw ids (ascii identifier without spaces)
    if cand:
        low = cand.lower().replace(u' ', u'')
        sid_l = sid.lower().replace(u'_', u'')
        if low == sid.lower() or low.replace(u'_', u'') == sid_l:
            cand = u''
        elif all(ord(c) < 128 for c in cand) and u' ' not in cand and u'_' in cand:
            cand = u''
    if cand:
        return cand
    if not sid:
        return None
    key = sid.lower().replace(u'-', u'_')
    hit = _SKILL_RU.get(key)
    if hit:
        return hit
    # camelCase → lower without separators
    compact = u''.join(ch for ch in key if ch.isalnum())
    for k, v in _SKILL_RU.items():
        if k.replace(u'_', u'') == compact:
            return v
    return None

_PP_UNIT = {
    u'aiming_time': u'сведение', u'dispersion': u'точность', u'reload': u'перезарядку',
    u'view_range': u'обзор', u'concealment': u'маскировку',
    u'engine_power': u'тягу', u'top_speed_forward': u'скорость',
    u'traverse_speed': u'поворотливость', u'durability': u'прочность',
}


def _as_text(v):
    if v is None:
        return u''
    try:
        if isinstance(v, unicode):
            return v
        return unicode(v)
    except Exception:
        return u'%s' % v


def _fv(fields, key):
    cell = (fields or {}).get(key)
    if isinstance(cell, dict) and cell.get(u'status') == u'ok':
        return cell.get(u'value')
    return None


def _clean_name(name):
    t = _as_text(name).strip()
    if not t:
        return None
    for mark in (u'(Класс', u'(класс'):
        cut = t.find(mark)
        if cut >= 0:
            t = t[:cut].strip()
    low = t.lower()
    if low in (u'другое оборудование', u'unknown', u'none') or t.isdigit():
        return None
    return t


def _fmt_pct(v):
    try:
        if abs(v - round(v)) < 0.05:
            return u'%s' % int(round(v))
        return (u'%.1f' % v).replace(u'.', u',')
    except Exception:
        return u'?'


def _class_ru(vclass):
    return {u'HT': u'ТТ', u'MT': u'СТ', u'LT': u'ЛТ', u'TD': u'ПТ', u'SPG': u'САУ'}.get(
        vclass, u'похожей технике')


def _installed_slots(report):
    """Build occupied slot list from equipment_slots + equipment_items."""
    slots = []
    raw_slots = report.get(u'equipment_slots') or []
    items = report.get(u'equipment_items') or []
    by_id = {}
    for it in items:
        if isinstance(it, dict) and it.get(u'id'):
            by_id[_as_text(it.get(u'id'))] = it
    if raw_slots:
        for s in raw_slots:
            if not isinstance(s, dict):
                continue
            idx = s.get(u'index')
            if idx is None:
                idx = s.get(u'slot_index')
            installed_id = (
                s.get(u'installed')
                or s.get(u'installed_item_id')
                or s.get(u'installed_id')
                or s.get(u'item_id')
            )
            if installed_id in (None, u'', u'empty', False):
                slots.append({
                    u'slot_index': idx, u'occupied': False, u'empty': True,
                    u'family': u'empty', u'category': u'empty', u'name': u'',
                    u'special': False, u'id': None,
                })
                continue
            src = by_id.get(_as_text(installed_id)) or {
                u'id': installed_id, u'name': s.get(u'name'), u'slot_index': idx,
            }
            if normalize_equipment_item:
                n = normalize_equipment_item(src)
            else:
                n = dict(src)
                n[u'family'] = src.get(u'category') or u'unknown'
                n[u'occupied'] = True
            n[u'slot_index'] = idx
            n[u'occupied'] = True
            n[u'empty'] = False
            if not _clean_name(n.get(u'name')):
                n[u'name'] = _as_text(installed_id)
                if n.get(u'family') in (None, u'unknown'):
                    n[u'unrecognized'] = True
            slots.append(n)
        if any(s.get(u'occupied') for s in slots):
            return slots
    # fallback: items only
    for i, it in enumerate(items):
        if not isinstance(it, dict):
            continue
        if normalize_equipment_item:
            n = normalize_equipment_item(it)
        else:
            n = dict(it)
            n[u'family'] = it.get(u'category') or u'unknown'
        n[u'slot_index'] = it.get(u'slot_index', i)
        n[u'occupied'] = True
        n[u'empty'] = False
        slots.append(n)
    return slots


def _std_name(family, names, installed_slots=None):
    """Family → candidate/category display name only (never installed exact item title)."""
    # installed_slots kept for call-site compat; must not supply installed special names.
    _ = installed_slots
    return _clean_name((names or {}).get(family))


def _scout_equipment_evidence(report):
    """True when installed set looks like recon (optics + stealth/vision)."""
    cats = set(
        s.get(u'family') for s in _installed_slots(report) if s.get(u'occupied')
    )
    if u'optics' not in cats:
        return False
    return bool(cats & set((u'exhaust', u'commander_vision')))


def _resolve_role(setup, fields, report):
    arch = (setup or {}).get(u'archetype') or u'unknown'
    conf = (setup or {}).get(u'archetype_confidence') or u'unknown'
    vclass = _fv(fields, u'vehicle_class') or (report or {}).get(u'vehicle_class')
    gun = (report or {}).get(u'gun') or {}
    clip = bool(gun.get(u'is_clip') or gun.get(u'loading_system') == u'magazine'
                or _fv(fields, u'gun_is_clip'))
    if arch == u'unknown' and conf == u'unknown' and not clip:
        return None, u'Точную роль определить не удалось.'

    scout_arch = arch in (u'active_scout', u'passive_scout', u'scout')
    scout_eq = _scout_equipment_evidence(report)
    cats = set(s.get(u'family') for s in _installed_slots(report) if s.get(u'occupied'))
    key = None

    if vclass == u'SPG':
        key = u'spg'
    # Scout evidence beats magazine-as-role; magazine only qualifies the label.
    elif scout_arch or (scout_eq and vclass == u'LT'):
        if arch == u'passive_scout':
            key = u'passive_scout_clip' if clip else u'passive_scout'
        elif arch == u'active_scout' or u'turbo' in cats:
            key = u'scout_clip' if clip else u'active_scout'
        else:
            key = u'scout_clip' if clip else u'passive_scout'
    elif arch == u'clip_support' or (clip and vclass in (u'MT', u'TD')):
        key = u'clip_support'
    elif clip and vclass == u'LT':
        key = u'clip_support'
    elif vclass == u'TD' and arch == u'sniper':
        key = u'sniper_td'
    elif vclass == u'TD' and arch in (u'assault', u'brawler'):
        key = u'assault_td'
    elif vclass == u'TD' and arch == u'mobile_support':
        key = u'mobile_fire'
    elif vclass == u'TD':
        ev = (setup or {}).get(u'archetype_evidence') or []
        key = u'sniper_td' if any(
            u'slow_aim' in _as_text(e) or u'dispersion' in _as_text(e) for e in ev
        ) else u'assault_td'
    elif vclass == u'HT' and arch in (u'assault', u'brawler'):
        key = u'ht_front'
    elif vclass == u'HT':
        key = u'ht_support'
    elif arch == u'mobile_support':
        key = u'mobile_fire'
    elif arch == u'universal' or (vclass == u'MT' and arch in (u'support', u'unknown')):
        key = u'universal_mt'
    elif vclass == u'MT':
        key = u'universal_mt'
    else:
        return None, u'Точную роль определить не удалось.'

    label = _ROLE_USER.get(key)
    if not label:
        return None, u'Точную роль определить не удалось.'
    return key, u'Роль: %s.' % label


def _fit_block(fit, vclass, role_key, cfg):
    if not cfg.get(u'includeFitAdvice', True):
        return []
    if not isinstance(fit, dict):
        return [u'Пока мало боёв для уверенной оценки.']
    try:
        battles = int(fit.get(u'selected_battles') or 0)
    except Exception:
        battles = 0
    if battles < 20 or fit.get(u'signal') == u'unknown' or fit.get(u'status') == u'insufficient_data':
        if battles > 0:
            return [u'Ваши результаты — %s боёв. Пока мало боёв для уверенной оценки.' % battles]
        return [u'Пока мало боёв для уверенной оценки.']
    cohort = _class_ru(vclass)
    # Prefer role-relevant metrics; never XP as primary
    preferred = []
    if role_key in _SCOUT_ROLE_KEYS:
        preferred = [u'assist_avg', u'spotted_avg', u'survival_rate', u'damage_avg']
    elif role_key == u'clip_support':
        preferred = [u'damage_avg', u'assist_avg', u'frags_avg', u'survival_rate']
    elif role_key in (u'sniper_td',):
        preferred = [u'damage_avg', u'hit_rate', u'frags_avg', u'survival_rate']
    else:
        preferred = [u'damage_avg', u'assist_avg', u'survival_rate', u'frags_avg', u'blocked_avg']

    def _pick(side_key):
        rows = []
        bag = fit.get(side_key) or []
        for pref in preferred:
            for e in bag:
                if isinstance(e, dict) and e.get(u'metric') == pref and e.get(u'metric') != u'xp_avg':
                    rows.append(e)
                    break
            if len(rows) >= 3:
                break
        if len(rows) < 2:
            for e in bag:
                if not isinstance(e, dict) or e.get(u'metric') in (u'xp_avg', u'win_rate'):
                    continue
                if e not in rows:
                    rows.append(e)
                if len(rows) >= 3:
                    break
        return rows[:3]

    pos, neg = _pick(u'evidence_positive'), _pick(u'evidence_negative')
    bullets = []
    for e in pos:
        m = _METRIC_RU.get(e.get(u'metric'))
        if not m:
            continue
        try:
            dp = float(e.get(u'delta_pct')) if e.get(u'delta_pct') is not None else None
        except Exception:
            dp = None
        if e.get(u'metric') in (u'survival_rate', u'hit_rate') and dp is not None:
            bullets.append(u'%s выше на %s п.п. похожих %s' % (m, _fmt_pct(abs(dp)), cohort))
        elif dp is not None:
            bullets.append(u'%s на %s%% выше похожих %s' % (m, _fmt_pct(abs(dp)), cohort))
        else:
            bullets.append(u'%s выше, чем на похожих %s' % (m, cohort))
    for e in neg:
        if len(bullets) >= 3:
            break
        m = _METRIC_RU.get(e.get(u'metric'))
        if not m:
            continue
        try:
            dp = float(e.get(u'delta_pct')) if e.get(u'delta_pct') is not None else None
        except Exception:
            dp = None
        if e.get(u'metric') in (u'survival_rate', u'hit_rate') and dp is not None:
            bullets.append(u'%s ниже на %s п.п.' % (m, _fmt_pct(abs(dp))))
        elif dp is not None:
            bullets.append(u'%s на %s%% ниже похожих %s' % (m, _fmt_pct(abs(dp)), cohort))
        else:
            bullets.append(u'%s слабее похожих %s' % (m, cohort))

    signal = fit.get(u'signal') or u''
    cautious = battles < 50 or fit.get(u'confidence') != u'reliable'
    if signal in (u'strong_fit', u'possible_fit'):
        verdict = u'Танк вам подходит' if not cautious else u'вывод пока осторожный'
    elif signal in (u'strong_mismatch', u'possible_mismatch'):
        verdict = u'Танк даётся тяжелее похожей техники'
    else:
        verdict = u'Результаты неоднозначны'
    if cautious and signal in (u'strong_fit', u'possible_fit', u'mixed', u'neutral'):
        head = u'%s бой — %s.' % (battles, verdict if u'осторож' in verdict else u'вывод пока осторожный')
        # normalize battles word
        head = u'Ваши результаты — %s боёв. Вывод пока осторожный.' % battles
    else:
        head = u'Ваши результаты — %s боёв. %s.' % (battles, verdict)
    # Bourrasque-style synthesis
    if role_key == u'clip_support' and pos and neg:
        head = (
            u'Ваши результаты — %s боёв. Вывод пока осторожный.' % battles
            if cautious else
            u'Ваши результаты — %s боёв. Результаты неоднозначны.' % battles
        )
    lines = [head]
    for b in bullets[:3]:
        lines.append(u'• %s.' % b.rstrip(u'.'))
    if role_key == u'clip_support' and any(e.get(u'metric') == u'damage_avg' for e in neg) and any(
            e.get(u'metric') in (u'assist_avg', u'frags_avg') for e in pos):
        lines.append(
            u'Танк лучше получается при активной поддержке, чем при прямом размене уроном.'
        )
    return lines


def _delta_lines(main_change, report):
    if not main_change or main_change.get(u'action') not in (u'replace', u'install'):
        return []
    projections = report.get(u'equipment_projections') or {}
    effects = projections.get(u'primary')
    if not effects and _delta is not None:
        effects = _delta.project_swap_formula(
            report.get(u'effective_params') or {},
            main_change.get(u'remove_category'),
            main_change.get(u'install_category'),
        )
    out = []
    for eff in effects or []:
        if not isinstance(eff, dict):
            continue
        try:
            if abs(float(eff.get(u'delta') or 0)) < 1e-9:
                continue
        except Exception:
            continue
        approx = eff.get(u'confidence') != u'client'
        if _delta is not None:
            line = _delta.format_delta_line(
                eff.get(u'param'), eff.get(u'current_value'),
                eff.get(u'projected_value'), approx=approx, unit=eff.get(u'unit'),
            )
            if line:
                out.append(line)
        if len(out) >= 2:
            break
    return out


def _build_action(setup, names, report, cfg):
    """Return (keep_lines, main_change, sets_line, unrecognized_notes)."""
    keep_lines, notes = [], []
    if not cfg.get(u'includeEquipmentAdvice', True):
        return keep_lines, None, None, notes
    slots = _installed_slots(report)
    occupied = [s for s in slots if s.get(u'occupied')]
    empty_slots = [s for s in slots if not s.get(u'occupied')]
    inst_fams = set(
        s.get(u'family') for s in occupied
        if s.get(u'family') not in (None, u'unknown', u'empty')
    )
    for s in occupied:
        if s.get(u'family') == u'unknown' or s.get(u'unrecognized'):
            notes.append(
                u'Модуль в слоте №%s не удалось распознать.' % (
                    (s.get(u'slot_index') if s.get(u'slot_index') is not None else u'?'),
                )
            )
            continue
        nm = _clean_name(s.get(u'name'))
        if not nm:
            notes.append(
                u'Модуль в слоте №%s не удалось распознать.' % (
                    (s.get(u'slot_index') if s.get(u'slot_index') is not None else u'?'),
                )
            )
            continue
        why = _CAT_NEED_RU.get(s.get(u'family'), u'соответствует текущей сборке')
        if s.get(u'special'):
            keep_lines.append(
                u'%s — оставить: заменять обычным аналогом нет смысла' % nm
            )
        else:
            keep_lines.append(u'%s — оставить: %s' % (nm, why))

    cur = (setup or {}).get(u'current_setup') or {}
    status = cur.get(u'status') or u''
    presets = (setup or {}).get(u'presets') or []

    def _named_preset(p):
        named = []
        for c in (p.get(u'categories') or [])[:3]:
            if c not in STANDARD_REC_FAMILIES and c not in inst_fams:
                return None
            # new install must be standard family
            nm = _std_name(c, names, occupied)
            if not nm:
                return None
            # block recommending special display names for non-installed families
            if c not in inst_fams:
                # ensure name doesn't come from experimental-only map without install
                pass
            named.append((c, nm))
        if len(named) != 3:
            return None
        return named

    main_p = alt_p = None
    for p in presets:
        if not isinstance(p, dict) or p.get(u'compatible') is not True:
            continue
        cats = p.get(u'categories') or []
        # skip presets that introduce experimental/special-only families not installed
        bad = False
        for c in cats:
            if c.startswith(u'experimental_') and c not in inst_fams:
                bad = True
                break
        if bad:
            continue
        named = _named_preset(p)
        if not named:
            continue
        p = dict(p)
        p[u'_named'] = named
        # strip changes that are already installed families
        p[u'changes_categories'] = [
            c for c in (p.get(u'changes_categories') or []) if c not in inst_fams
        ]
        if main_p is None:
            main_p = p
        elif set(x[0] for x in named) != set(x[0] for x in main_p[u'_named']):
            alt_p = p
            break

    def _no_change_text(role_hint=None):
        if role_hint in _SCOUT_ROLE_KEYS:
            return (
                u'Текущая сборка соответствует разведывательной роли. '
                u'Менять оборудование не обязательно.'
            )
        return u'Текущая сборка подходит танку. Менять оборудование не обязательно.'

    # role_hint attached later via compose; default generic here
    role_hint = (report or {}).get(u'_role_key')

    main_change = None
    # Prefer honest no_change
    if status in (u'well_matched', u'specialized') or (
            main_p and not main_p.get(u'changes_categories') and set(
                x[0] for x in (main_p.get(u'_named') or [])) == inst_fams):
        main_change = {
            u'action': u'no_change',
            u'text': _no_change_text(role_hint),
        }
    elif main_p and main_p.get(u'changes_categories'):
        new_cat = None
        for c in main_p[u'changes_categories']:
            if c in STANDARD_REC_FAMILIES and c not in inst_fams:
                new_cat = c
                break
        if new_cat:
            new_name = None
            for c, nm in main_p[u'_named']:
                if c == new_cat:
                    new_name = nm
                    break
            # replace: occupied non-special not in target set
            target = set(x[0] for x in main_p[u'_named'])
            old = None
            for s in occupied:
                fam = s.get(u'family')
                if fam in (u'unknown', None) or s.get(u'special'):
                    continue
                if fam not in target:
                    old = s
                    break
            if old and new_name:
                main_change = {
                    u'action': u'replace',
                    u'remove_category': old.get(u'family'),
                    u'install_category': new_cat,
                    u'remove_name': _clean_name(old.get(u'name')),
                    u'install_name': new_name,
                    u'text': u'Вместо «%s» поставить «%s»: %s' % (
                        _clean_name(old.get(u'name')), new_name,
                        _CAT_NEED_RU.get(new_cat, u'лучше поддерживает роль')),
                }
            elif empty_slots and new_name:
                # only real empty slots from optDevices
                main_change = {
                    u'action': u'install',
                    u'install_category': new_cat,
                    u'install_name': new_name,
                    u'text': u'Установить %s в свободный слот — %s' % (
                        new_name, _CAT_NEED_RU.get(new_cat, u'полезно для роли')),
                }
    if main_change is None:
        main_change = {
            u'action': u'no_change',
            u'text': _no_change_text(role_hint),
        }

    # If replace/install but no delta — demote to no_change
    if main_change.get(u'action') in (u'replace', u'install'):
        # delta checked later in compose; mark needs_delta
        main_change[u'needs_delta'] = True

    sets_line = None
    if main_p and main_p.get(u'_named'):
        # only show set if differs from installed
        if set(x[0] for x in main_p[u'_named']) != inst_fams:
            style = _STYLE_RU.get(main_p.get(u'style'), u'основной роли')
            names_s = u', '.join(nm for _, nm in main_p[u'_named'])
            sets_line = u'Для %s: %s.' % (style, names_s)
            if alt_p and alt_p.get(u'_named'):
                if set(x[0] for x in alt_p[u'_named']) != set(x[0] for x in main_p[u'_named']):
                    style2 = _STYLE_RU.get(alt_p.get(u'style'), u'другого стиля')
                    sets_line += u'\nДля %s: %s.' % (
                        style2, u', '.join(nm for _, nm in alt_p[u'_named']))

    return keep_lines[:3], main_change, sets_line, notes


def _pp_lines(pp, setup, cfg):
    if not cfg.get(u'includeFieldModsAdvice', True) or not isinstance(pp, dict):
        return []
    arch = (setup or {}).get(u'archetype') or u'support'
    pref = {
        u'sniper': (u'aiming_time', u'dispersion', u'view_range'),
        u'scout': (u'view_range', u'concealment'),
        u'passive_scout': (u'concealment', u'view_range'),
        u'active_scout': (u'view_range', u'top_speed_forward'),
        u'clip_support': (u'reload', u'aiming_time', u'top_speed_forward'),
        u'mobile_support': (u'engine_power', u'top_speed_forward', u'reload'),
        u'support': (u'reload', u'aiming_time'),
        u'assault': (u'reload', u'durability'),
    }.get(arch, (u'reload', u'aiming_time'))
    useful, any_pair = [], False
    for p in (pp.get(u'pairs') or [])[:8]:
        if not isinstance(p, dict) or (p.get(u'unlock_state') or u'') in (u'locked', u'restricted'):
            continue
        any_pair = True
        left, right = p.get(u'left') or {}, p.get(u'right') or {}

        def score(side):
            s, usable = 0, False
            for eff in side.get(u'effects') or []:
                if not isinstance(eff, dict):
                    continue
                param, direction = eff.get(u'parameter'), eff.get(u'direction')
                if param in (None, u'unknown') or direction in (None, u'unknown', u'context_dependent'):
                    continue
                usable = True
                w = 2 if param in pref else 1
                if direction == u'improves' and param in pref:
                    s += w
                elif direction == u'worsens' and param in pref:
                    s -= w
            return s if usable else None

        ls, rs = score(left), score(right)
        if ls is None or rs is None or abs(ls - rs) <= 1:
            continue
        better = u'левая' if ls > rs else u'правая'
        need = _PP_UNIT.get(pref[0], u'роль') if pref else u'роль'
        try:
            pair_no = int(p.get(u'pair_index'))
        except Exception:
            pair_no = u'?'
        useful.append(
            u'ПМ, пара %s: %s сторона предпочтительнее — лучше поддерживает %s.' % (
                pair_no, better, need)
        )
        if len(useful) >= 2:
            break
    if useful:
        return useful
    if any_pair:
        return [u'По полевой модернизации явного преимущества одной стороны нет.']
    return []


def _crew_lines(crew, cfg):
    if not cfg.get(u'includeCrewSummary', True) or not isinstance(crew, dict):
        return []
    learning = []  # (role, skill, pct)
    other = []
    for m in crew.get(u'members') or []:
        if not isinstance(m, dict):
            continue
        role_id = _as_text(m.get(u'primary_role_id')).lower()
        role = m.get(u'primary_role_ru') or _ROLE_CREW.get(role_id) or u'Танкист'
        if m.get(u'empty'):
            other.append(u'Место %s пустует.' % role.lower())
            continue
        if m.get(u'vehicle_match_status') in (u'trained_for_other', u'mismatch', u'other', u'foreign'):
            other.append(u'%s обучен на другую машину.' % role)
        sid = m.get(u'current_skill_id')
        prog = m.get(u'current_skill_progress')
        sk_name = _skill_display_name(sid, m.get(u'current_skill_ru'))
        if sid and sk_name and prog is not None:
            try:
                pct = int(round(float(prog)))
            except Exception:
                pct = None
            if pct is not None and pct < 100:
                learning.append((role, sk_name, pct))
                continue
        for sk in m.get(u'skills') or []:
            if not isinstance(sk, dict) or sk.get(u'state') != u'learning':
                continue
            sid = sk.get(u'skill_id')
            name = _skill_display_name(sid, sk.get(u'skill_ru'))
            try:
                pct = int(round(float(sk.get(u'level'))))
            except Exception:
                continue
            if name and pct < 100:
                learning.append((role, name, pct))
                break
    # aggregate same skill+pct
    lines = list(other[:1])
    groups = {}
    for role, skill, pct in learning:
        key = (skill, pct)
        groups.setdefault(key, []).append(role)
    for (skill, pct), roles in list(groups.items())[:2]:
        if len(roles) == 1:
            lines.append(u'%s изучает «%s» — %s%%.' % (roles[0], skill, pct))
        elif len(roles) == 2:
            lines.append(u'%s и %s изучают «%s» — %s%%.' % (roles[0], roles[1], skill, pct))
        else:
            lines.append(u'%s члена экипажа изучают «%s» — %s%%.' % (len(roles), skill, pct))
    if not lines:
        return [u'Экипаж: критичных проблем не найдено.']
    return lines[:2]


def _consumables_line(cadv, cfg):
    if not cfg.get(u'includeConsumablesAdvice', True) or not isinstance(cadv, dict):
        return None
    profile = cadv.get(u'current_profile') or u''
    missing = cadv.get(u'missing_needs') or []
    if profile in (u'balanced_safe',) and not missing:
        return None  # omit when fine
    if profile == u'incomplete' or missing:
        for m in missing[:3]:
            t = _as_text(m)
            if u'med' in t or u'health' in t:
                return u'Есть пустой слот — отсутствует аптечка.'
            if u'repair' in t:
                return u'Есть пустой слот — отсутствует ремонт.'
            if u'fire' in t:
                return u'Есть пустой слот — отсутствует огнетушитель.'
        return u'Есть пустой слот в расходниках.'
    if profile == u'specialized_performance':
        return (
            u'Установлена еда вместо огнетушителя: это сборка с упором на '
            u'характеристики, а не ошибка.'
        )
    if profile == u'builtin_supported':
        return (
            u'Встроенный ремкомплект уже закрывает ремонт — обычный дополнительно '
            u'не требуется.'
        )
    return None


def compose_advisor_mvp(report, config=None):
    """Compose actionable user-facing advisor model (0.2.3)."""
    cfg = dict(config or {})
    for k in (
        u'includeFitAdvice', u'includeEquipmentAdvice', u'includeConsumablesAdvice',
        u'includeFieldModsAdvice', u'includeCrewSummary',
    ):
        cfg.setdefault(k, True)

    if not isinstance(report, dict) or report.get(u'event') == u'vehicle_empty':
        return {
            u'title': u'Советник: нет танка',
            u'role': u'Выберите танк в ангаре.',
            u'body_lines': [u'Выберите танк в ангаре и откройте советник.'],
            u'confidence': u'insufficient',
            u'generated_for_int_cd': None,
            u'fit_text_ru': u'Пока мало боёв для оценки.',
        }

    fields = report.get(u'fields') if isinstance(report.get(u'fields'), dict) else {}
    user_name = _fv(fields, u'user_name') or report.get(u'user_name') or u'танк'
    int_cd = _fv(fields, u'compactDescr') or report.get(u'compactDescr')
    setup = report.get(u'setup_advice')
    role_key, role_line = _resolve_role(setup, fields, report)

    try:
        from core import advisor_actionable as aa
    except Exception:
        try:
            import advisor_actionable as aa
        except Exception:
            aa = None

    if aa is not None:
        model = aa.compose(report, role_key, role_line, cfg)
    else:
        model = {
            u'body_lines': [role_line or u'Роль не определена.'],
            u'fit_text_ru': u'Результаты неоднозначны.',
            u'role_key': role_key,
            u'strengths': [],
            u'weakness': None,
            u'playstyle': [],
            u'equipment_lines': [],
            u'target_line': None,
        }

    return {
        u'title': u'Советник: %s' % _as_text(user_name),
        u'role': role_line,
        u'role_key': role_key or model.get(u'role_key'),
        u'fit_text_ru': model.get(u'fit_text_ru'),
        u'fit_summary': model.get(u'fit_text_ru'),
        u'strengths': [s.get(u'text') for s in (model.get(u'strengths') or [])],
        u'review_points': (
            [(model.get(u'weakness') or {}).get(u'text')]
            if model.get(u'weakness') else []
        ),
        u'equipment_summary': u' '.join(model.get(u'equipment_lines') or []),
        u'consumables_summary': None,
        u'field_mod_summary': [],
        u'crew_summary': None,
        u'limitations': [],
        u'confidence': u'partial',
        u'generated_for_int_cd': int_cd,
        u'body_lines': model.get(u'body_lines') or [],
        u'main_change': None,
        u'playstyle': model.get(u'playstyle'),
        u'target_line': model.get(u'target_line'),
    }


def format_dialog_message(model):
    if not isinstance(model, dict):
        return u'Советник временно недоступен.'
    lines = model.get(u'body_lines') or []
    if not lines:
        return _as_text(model.get(u'role')) or u'Нет данных.'
    return u'\n'.join([_as_text(x) for x in lines if _as_text(x)])
