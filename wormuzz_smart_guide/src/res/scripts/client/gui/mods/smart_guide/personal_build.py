# -*- coding: utf-8 -*-
"""(3) Персональный совет по танку — досье + последние бои (не NIDIN/ПМ)."""
from __future__ import print_function

import BigWorld

from gui.mods.smart_guide import common

_inited = False
_poll_prev = False
_watch_cd = None
_debounce = 0
_pending_cd = None
_veh_hooked = False


def _sc_settings():
    try:
        from gui.mods.smart_guide.smart_coach import settings
        return settings
    except Exception:
        return None


def _personal_on():
    sc = _sc_settings()
    if sc is not None:
        return sc.enabled() and sc.tank_advice()
    return common.cfg('personal')


def _auto_on():
    sc = _sc_settings()
    if sc is not None:
        return sc.enabled() and sc.tank_advice() and sc.auto_tank_advice()
    return common.cfg('personal') and common.cfg('personal_auto')


def _veh_cd(veh):
    try:
        return veh.intCD if veh is not None else None
    except Exception:
        return None


def _hotkey_down():
    import Keys
    try:
        return (BigWorld.isKeyDown(getattr(Keys, 'KEY_P', 0))
                and (BigWorld.isKeyDown(getattr(Keys, 'KEY_LCONTROL', 0))
                     or BigWorld.isKeyDown(getattr(Keys, 'KEY_RCONTROL', 0)))
                and (BigWorld.isKeyDown(getattr(Keys, 'KEY_LSHIFT', 0))
                     or BigWorld.isKeyDown(getattr(Keys, 'KEY_RSHIFT', 0))))
    except Exception:
        return False


def _tier(veh):
    try:
        return int(getattr(veh, 'level', 0) or getattr(veh.type, 'level', 8))
    except Exception:
        return 8


def _tags(veh):
    if veh is None:
        return set()
    chunks = []
    try:
        td = veh.typeDescriptor
        chunks.append(getattr(td.type, 'tags', None))
        chunks.append(getattr(td, 'tags', None))
    except Exception:
        pass
    try:
        chunks.append(getattr(veh.type, 'tags', None))
    except Exception:
        pass
    out = set()
    for t in chunks:
        if t:
            out.update(t)
    return out


def _type_internal(veh):
    if veh is None:
        return u''
    for getter in (
        lambda: veh.typeDescriptor.type.name,
        lambda: veh.typeDescriptor.name,
        lambda: veh.type.name,
    ):
        try:
            n = getter()
            if n:
                return n if isinstance(n, unicode) else unicode(n)
        except Exception:
            pass
    return u''


def _class_from_internal(name):
    """Fallback по internal name — только явные суффиксы класса."""
    n = (name or u'').upper()
    if u'_AT-SPG' in n:
        return 'td'
    if u'_SPG' in n:
        return 'spg'
    if n.endswith(u'_HT') or u'_HT_' in n:
        return 'ht'
    if u'_HEAVY' in n or n.endswith(u'HEAVY'):
        return 'ht'
    if n.endswith(u'_MT') or u'_MT_' in n:
        return 'mt'
    if n.endswith(u'_LT') or u'_LT_' in n or n.endswith(u'_LTB'):
        return 'lt'
    return None


def _vehicle_class(veh):
    tags = _tags(veh)
    if tags:
        return _class_tags(tags)
    try:
        comp = common.veh_comp_from_vehicle(veh)
        if comp:
            from items import vehicles
            return _class_from_vt(vehicles.getVehicleType(comp))
    except Exception:
        pass
    by_name = _class_from_internal(_type_internal(veh))
    if by_name:
        return by_name
    return 'mt'


def _class_from_vt(vt):
    tags = set(getattr(vt, 'tags', None) or ())
    if tags:
        return _class_tags(tags)
    by_name = _class_from_internal(getattr(vt, 'name', u'') or u'')
    if by_name:
        return by_name
    return 'mt'


def _dossier_spot_ok(prof):
    """avg_spot из досье: на Lesta часто 0.0 при сотнях боёв — не ругать."""
    b = prof.get('battles', 0)
    if b < 10:
        return False
    return prof.get('avg_spot', 0) >= 0.05 or b < 15


def _is_spg_tags(tags):
    return 'SPG' in (tags or ())


def _is_lt_tags(tags):
    """ЛТ: lightTank, или wheeled без medium/heavy (не Саладин/колёсный СТ)."""
    t = tags or ()
    if 'mediumTank' in t or 'heavyTank' in t or 'AT-SPG' in t or 'SPG' in t:
        return False
    return 'lightTank' in t or 'wheeledVehicle' in t


def _is_mt_tags(tags):
    return 'mediumTank' in (tags or ())


def _is_td_tags(tags):
    return 'AT-SPG' in (tags or ())


def _is_ht_tags(tags):
    return 'heavyTank' in (tags or ())


def _class_tags(tags):
    """Class tags beat wheeledVehicle (Saladin = mt, not lt)."""
    t = tags or ()
    if 'SPG' in t:
        return 'spg'
    if 'AT-SPG' in t:
        return 'td'
    if 'heavyTank' in t:
        return 'ht'
    if 'mediumTank' in t:
        return 'mt'
    if 'lightTank' in t:
        return 'lt'
    if 'wheeledVehicle' in t:
        return 'lt'
    return 'mt'


def _tier_norm_dmg_mt(tier):
    return max(550, int(tier * 175))


def _tier_norm_dmg_lt(tier):
    return max(500, int(tier * 165))


def _lt_role(spec, recent=None, prof=None):
    """Разведывательный ЛТ vs огневой (игра от света союзников)."""
    view = spec.get('view', 0)
    speed = spec.get('speed', 0)
    alpha = spec.get('alpha', 0)
    if recent and recent.get('battles', 0) >= 4:
        rs = recent.get('avg_spotted', 0)
        ra = recent.get('avg_spot', 0)
        if ra >= 220 and rs < 1.0:
            return 'support'
        if rs >= 1.1 and ra < 180:
            return 'scout'
    if view >= 400 or (speed >= 65 and view >= 380):
        return 'scout'
    if alpha >= 170 or view < 365:
        return 'support'
    return 'flex'


def _class_label(cls, role=None):
    if cls == 'lt':
        if role == 'scout':
            return u'ЛТ·разведка'
        if role == 'support':
            return u'ЛТ·огневой'
        return u'ЛТ'
    return {u'ht': u'ТТ', u'mt': u'СТ', u'td': u'ПТ', u'spg': u'САУ'}.get(cls, u'?')


def _lt_role_for(veh, recent=None, prof=None):
    if _vehicle_class(veh) != 'lt':
        return None
    return _lt_role(_tank_spec(veh), recent, prof)


def _lt_role_meta(meta, recent=None, prof=None):
    if meta.get('class') != 'lt':
        return None
    return _lt_role(meta.get('spec') or {}, recent, prof)


def _tier_norm_dmg_td(tier):
    return max(650, int(tier * 195))


def _tier_norm_dmg_mt(tier):
    return max(900, int(tier * 200))


def _tier_norm_dmg_ht(tier):
    return max(700, int(tier * 210))


def _tier_norm_dmg_spg(tier):
    return max(400, int(tier * 130))


def _tank_spec(veh):
    try:
        td = veh.typeDescriptor
        gun = td.gun
        sh = gun.shot[0]
        alpha = int((sh.damage[0] + sh.damage[1]) / 2) if len(sh.damage) > 1 else int(sh.damage[0])
        pen = int(sh.piercingPower[0])
        reload = float(gun.reloadTime)
        view = int(getattr(td.turret, 'circularVisionRadius', 0) or 0)
        speed = int(td.physics.speedLimits[0] * 3.6)
        return {'alpha': alpha, 'pen': pen, 'reload': reload, 'view': view, 'speed': speed}
    except Exception:
        return {'alpha': 0, 'pen': 0, 'reload': 0.0, 'view': 0, 'speed': 0}


def _pct(v):
    return v * 100.0 if v <= 1.0 else float(v)


def _smart_tips_spg(veh):
    prof = common.vehicle_profile(veh)
    recent = common.recent_style(_veh_cd(veh))
    tier = _tier(veh)
    b, dmg = prof['battles'], prof['avg_dmg']
    scored = []
    if recent and recent['battles'] >= 3 and dmg > 0:
        rd = int(recent['avg_dmg'])
        if rd < dmg * 0.68:
            scored.append((85, u'Последние %d боёв: ~%d урона при норме %d — мало попаданий по свету.' % (
                recent['battles'], rd, dmg)))
        if recent['survival'] < 0.22 and recent['battles'] >= 4:
            scored.append((82, u'Часто погибаете на САУ — смена куста после каждого залпа.'))
        if recent.get('avg_spot', 0) >= dmg * 0.45 and recent['battles'] >= 4:
            scored.append((76, u'Много ассиста в серии — хорошо, но добивайте уроном по свету.'))
    if b >= 10 and dmg > 0:
        wr = _pct(prof['winrate'])
        if dmg >= _tier_norm_dmg_spg(tier) * 1.05 and wr < 48.0:
            scored.append((72, u'~%d урона на САУ, WR %.0f%% — урон без влияния на бой.' % (dmg, wr)))
        if prof.get('assist', 0) >= dmg * 0.55 and b >= 12:
            scored.append((70, u'По досье ассист сопоставим с уроном — добавьте залпы по засвеченным.'))
    scored.sort(key=lambda x: -x[0])
    return [t for _, t in scored[:2]]


def _smart_tips_lt(veh):
    prof = common.vehicle_profile(veh)
    recent = common.recent_style(_veh_cd(veh))
    tier, spec = _tier(veh), _tank_spec(veh)
    role = _lt_role(spec, recent, prof)
    b, dmg = prof['battles'], prof.get('avg_dmg', 0)
    scored = []
    if recent and recent['battles'] >= 3:
        rd = int(recent.get('avg_dmg', 0))
        if dmg > 0 and rd < dmg * 0.68:
            scored.append((84, u'Последние %d боёв: ~%d урона при норме %d — просадка.' % (
                recent['battles'], rd, dmg)))
        surv = recent.get('survival', 0)
        if surv < 0.25 and recent['battles'] >= 4:
            if role == 'scout':
                scored.append((80, u'Частые смерти — сбрасывайте свет, не держите контакт.'))
            else:
                scored.append((80, u'Частые смерти — огневой ЛТ играет второй волной, не первым.'))
        rs = recent.get('avg_spotted', 0)
        ra = recent.get('avg_spot', 0)
        if role == 'scout':
            if rs < 0.8 and rd < max(300, dmg * 0.75 if dmg else 300):
                scored.append((82, u'Мало своих засветов (~%.1f) — слабо для разведывательного ЛТ.' % rs))
        elif role == 'support':
            if rd >= max(400, dmg * 0.8 if dmg else 400) and ra >= 180:
                scored.append((82, u'Урон + ассист по свету — верный профиль огневого ЛТ.'))
            elif rd < max(350, dmg * 0.65 if dmg else 350):
                scored.append((78, u'Мало урона — бейте по чужому свету, не обязаны светить сами.'))
        elif dmg > 0 and rd < dmg * 0.7:
            scored.append((76, u'Просадка урона — ищите огонь по подсвеченным целям.'))
    if b >= 10:
        avg_spot = prof.get('avg_spot', 0)
        if role == 'scout' and avg_spot < 1.0 and b >= 15 and _dossier_spot_ok(prof):
            scored.append((72, u'~%.1f засвета в досье — для разведывательного ЛТ мало.' % avg_spot))
        if role == 'support' and dmg >= _tier_norm_dmg_lt(tier):
            scored.append((72, u'~%d урона — держите роль огневого ЛТ за светом команды.' % dmg))
        elif role == 'support' and prof.get('pierce_pct', 0) < 48 and b >= 12:
            scored.append((70, u'Пробития %d%% — стреляйте в момент, не разменивайте HP.' % int(prof['pierce_pct'])))
        surv = _pct(prof.get('survival', 0))
        if surv < 35.0 and b >= 12:
            scored.append((68, u'Выживание %.0f%% — ЛТ живёт за счёт позиции, не брони.' % surv))
    scored.sort(key=lambda x: -x[0])
    return [t for _, t in scored[:2]]


def _smart_tips_mt(veh):
    prof = common.vehicle_profile(veh)
    recent = common.recent_style(_veh_cd(veh))
    tier, spec = _tier(veh), _tank_spec(veh)
    b, dmg = prof['battles'], prof['avg_dmg']
    scored = []
    if recent and recent['battles'] >= 3 and dmg > 0:
        rd = int(recent['avg_dmg'])
        if rd < dmg * 0.68:
            scored.append((84, u'Последние %d боёв: ~%d урона при норме %d — просадка.' % (
                recent['battles'], rd, dmg)))
        if recent['hit_pct'] < 48 and recent['battles'] >= 4:
            scored.append((76, u'Пробития ~%d%% — угол или дистанция (pen %d).' % (
                int(recent['hit_pct']), spec['pen'])))
    if b >= 10 and dmg > 0:
        if prof.get('pierce_pct', 0) < 48 and b >= 12:
            scored.append((74, u'Пробития по досье %d%% — борт/корма, не лоб (pen %d).' % (
                int(prof['pierce_pct']), spec['pen'])))
        wr = _pct(prof['winrate'])
        if dmg >= _tier_norm_dmg_mt(tier) and wr < 48.0:
            scored.append((70, u'~%d урона, WR %.0f%% — фарм без влияния на линию.' % (dmg, wr)))
    scored.sort(key=lambda x: -x[0])
    return [t for _, t in scored[:2]]


def _smart_tips_td(veh):
    prof = common.vehicle_profile(veh)
    recent = common.recent_style(_veh_cd(veh))
    tier, spec = _tier(veh), _tank_spec(veh)
    b, dmg = prof['battles'], prof['avg_dmg']
    scored = []
    if recent and recent['battles'] >= 3 and dmg > 0:
        rd = int(recent['avg_dmg'])
        if rd < dmg * 0.65:
            scored.append((86, u'Последние %d боёв: ~%d урона при норме %d — мало отстрела из куста.' % (
                recent['battles'], rd, dmg)))
        if recent['hit_pct'] < 52 and recent['battles'] >= 4:
            scored.append((82, u'Пробития ~%d%% — ПТ играет углом, не лоб (pen %d).' % (
                int(recent['hit_pct']), spec['pen'])))
    if b >= 10 and dmg > 0:
        if prof.get('pierce_pct', 0) < 50 and b >= 12:
            scored.append((74, u'Пробития по досье %d%% — дистанция и bush, не размен.' % int(prof['pierce_pct'])))
        if dmg < _tier_norm_dmg_td(tier) * 0.75 and b >= 15:
            scored.append((72, u'~%d урона на ПТ — мало; играйте вслепую, один залп и откат.' % dmg))
    scored.sort(key=lambda x: -x[0])
    return [t for _, t in scored[:2]]


def _smart_tips_ht(veh):
    prof = common.vehicle_profile(veh)
    recent = common.recent_style(_veh_cd(veh))
    tier, spec = _tier(veh), _tank_spec(veh)
    b, dmg = prof['battles'], prof['avg_dmg']
    scored = []
    if recent and recent['battles'] >= 3 and dmg > 0:
        rd = int(recent['avg_dmg'])
        if rd < dmg * 0.68:
            scored.append((85, u'Последние %d боёв: ~%d урона при норме %d — слабый пуш/танкование.' % (
                recent['battles'], rd, dmg)))
        if recent['survival'] < 0.22 and recent['battles'] >= 4:
            scored.append((78, u'Часто погибаете — тяж должен держать линию, но не соло без поддержки.'))
    if b >= 10 and dmg > 0:
        wr = _pct(prof['winrate'])
        if dmg >= _tier_norm_dmg_ht(tier) and wr >= 50.0:
            scored.append((72, u'~%d урона и WR %.0f%% — хороший профиль тяжа.' % (dmg, wr)))
        elif dmg < _tier_norm_dmg_ht(tier) * 0.7 and b >= 12:
            scored.append((70, u'~%d урона — мало для тяжа: пушьте с союзниками, не кемпите.' % dmg))
    scored.sort(key=lambda x: -x[0])
    return [t for _, t in scored[:2]]


def _smart_tips(veh):
    tips = {
        'spg': _smart_tips_spg, 'lt': _smart_tips_lt, 'td': _smart_tips_td,
        'ht': _smart_tips_ht, 'mt': _smart_tips_mt,
    }
    return tips[_vehicle_class(veh)](veh)


def _tank_spec_vt(vt):
    try:
        gun = vt.gun
        sh = gun.shot[0]
        alpha = int((sh.damage[0] + sh.damage[1]) / 2) if len(sh.damage) > 1 else int(sh.damage[0])
        pen = int(sh.piercingPower[0])
        return {
            'alpha': alpha, 'pen': pen, 'reload': float(gun.reloadTime),
            'view': int(getattr(vt.turret, 'circularVisionRadius', 0) or 0),
            'speed': int(vt.physics.speedLimits[0] * 3.6),
        }
    except Exception:
        return {'alpha': 0, 'pen': 0, 'reload': 0.0, 'view': 0, 'speed': 0}


def _veh_meta_from_vehicle(veh):
    if veh is None:
        return None
    comp = common.veh_comp_from_vehicle(veh)
    return {
        'name': getattr(veh, 'userName', u'?'),
        'tier': _tier(veh),
        'tags': _tags(veh),
        'class': _vehicle_class(veh),
        'spec': _tank_spec(veh),
        'comp': comp,
    }


def _veh_meta(comp_descr):
    if not comp_descr:
        return None
    try:
        from items import vehicles
        vt = vehicles.getVehicleType(compactDescr=comp_descr)
    except Exception:
        try:
            from items import vehicles
            vt = vehicles.getVehicleType(comp_descr)
        except Exception:
            return None
    try:
        return {
            'name': vt.userString,
            'tier': int(vt.level),
            'tags': set(vt.tags or ()),
            'class': _class_from_vt(vt),
            'spec': _tank_spec_vt(vt),
            'comp': comp_descr,
        }
    except Exception:
        return None


def _tips_after_battle_spg(meta, prof, br, recent):
    name = meta['name']
    avg = prof.get('avg_dmg', 0)
    b = prof.get('battles', 0)
    dmg = br['dmg']
    shots = br['shots']
    assist = br['assist']
    frags = br['frags']
    scored = []

    if shots == 0 and dmg == 0 and assist == 0:
        scored.append((95, u'0 залпов — в бою не участвовали.'))
    elif shots >= 3 and dmg == 0:
        scored.append((92, u'%d выстрелов, 0 урона — нет целей в засвете или промахи.' % shots))
    elif shots >= 4 and dmg < max(300, shots * 70):
        scored.append((88, u'%d выстр., %d урона — мало попаданий: сектор или цели в свете.' % (shots, dmg)))

    if b >= 2 and avg > 0:
        delta = dmg - avg
        if delta <= -avg * 0.28:
            scored.append((86, u'%d урона — на %d ниже ваших %d на %s.' % (
                dmg, abs(delta), avg, name)))
        elif delta >= avg * 0.35:
            scored.append((74, u'%d урона — +%d к вашему среднему %d.' % (dmg, delta, avg)))

    if assist >= 400 and dmg <= assist:
        scored.append((80, u'Ассист %d при уроне %d — сильная поддержка станом/сплешем.' % (assist, dmg)))
    elif assist >= 250 and dmg < assist * 0.35:
        scored.append((77, u'Ассист %d, урон %d — помогали команде, но мало добиваний.' % (assist, dmg)))

    if not br['survived']:
        try:
            from gui.mods.smart_guide.smart_coach import death_timing
            dl = death_timing.classify(br).get('death_label', 'unknown')
        except Exception:
            dl = 'unknown'
        if dl == 'early_death' and br['received'] >= 700:
            scored.append((87, u'Погибли после %d полученного — контрбатарея или свет, смена куста.' % br['received']))
        elif dl == 'early_death' and shots >= 2 and dmg <= max(350, shots * 90):
            scored.append((82, u'Погибли: %d урона за %d залпов — слишком долго на одной точке.' % (dmg, shots)))
        elif dl in ('late_death', 'mid_late_death') and dmg >= 1800:
            scored.append((88, u'Сохранить урон и чаще менять позицию после выстрела.'))
        elif dl in ('late_death', 'mid_late_death'):
            scored.append((80, u'После выстрела менять позицию — не сидеть на точке 60–90 сек.'))

    if frags >= 1 and dmg < frags * 320:
        scored.append((76, u'%d фраг при %d урона — в основном добивания по свету.' % (frags, dmg)))

    if recent and recent['battles'] >= 4 and avg > 0:
        rd = int(recent['avg_dmg'])
        if rd < avg * 0.68 and dmg < avg * 0.8:
            scored.append((84, u'Серия: ~%d урона в последних %d боях (норма %d).' % (
                rd, recent['battles'], avg)))

    scored.sort(key=lambda x: -x[0])
    return [t for _, t in scored[:3]]


def _tips_after_battle_lt(meta, prof, br, recent):
    spec = meta.get('spec') or {}
    role = _lt_role_meta(meta, recent, prof)
    spotted = br.get('spotted', 0)
    spot_assist = br.get('spot_assist', 0)
    assist = br.get('assist', 0)
    dmg = br['dmg']
    frags = br['frags']
    avg = prof.get('avg_dmg', 0)
    ally_light = spot_assist >= 200 or assist >= 300
    scored = []

    if role == 'support' or (role == 'flex' and ally_light and spotted <= 1):
        if dmg >= max(450, int(avg * 0.5) if avg else 450):
            scored.append((90, u'%d урона по чужому свету (радио %d) — роль огневого ЛТ.' % (
                dmg, spot_assist)))
        elif dmg < 280 and not ally_light:
            scored.append((86, u'Мало урона и нет чужого света — играйте за разведкой, не в лоб.'))
        elif frags >= 2 and dmg >= 500:
            scored.append((84, u'%d фрага, %d урона — огневой ЛТ отработал бой.' % (frags, dmg)))
        if not br['survived'] and dmg >= max(spec.get('alpha', 150), 250):
            scored.append((76, u'Погибли, но %d урона — приемлемый размен огневого ЛТ.' % dmg))
    elif role == 'scout':
        if spotted >= 3:
            scored.append((90, u'Засветили %d врагов — сильная разведка.' % spotted))
        elif spotted == 0 and spot_assist < 120 and dmg < 250:
            scored.append((88, u'Нет своего света и мало вклада — разведка не сработала.'))
        elif spotted >= 2 and dmg >= 300:
            scored.append((84, u'Свет %d + %d урона — полный разведывательный ЛТ.' % (spotted, dmg)))
        elif spotted >= 1 and spot_assist >= 300:
            scored.append((80, u'Засвет %d, радио %d — хороший свет для команды.' % (spotted, spot_assist)))
    else:
        if dmg >= max(500, int(avg * 0.55) if avg else 500):
            scored.append((88, u'%d урона — главный вклад ЛТ в бою.' % dmg))
        elif spotted >= 2 and dmg < 220:
            scored.append((80, u'%d засветов при %d урона — чистая разведка, ок если команда добила.' % (
                spotted, dmg)))
        elif spotted == 0 and dmg < 300 and not ally_light:
            scored.append((82, u'Мало урона и нет света — подтянитесь к линии контакта.'))

    if recent and recent['battles'] >= 4 and role == 'scout':
        rs = recent.get('avg_spotted', 0)
        if rs < 0.9 and spotted <= 1 and dmg < max(350, avg * 0.6 if avg else 350):
            scored.append((78, u'Серия: мало засветов (~%.1f) — просадка разведки.' % rs))

    scored.sort(key=lambda x: -x[0])
    return [t for _, t in scored[:3]]


def _tips_after_battle_mt(meta, prof, br, recent):
    name, spec = meta['name'], meta['spec']
    tier = meta.get('tier', 8)
    avg, b = prof.get('avg_dmg', 0), prof.get('battles', 0)
    dmg, shots, pierced = br['dmg'], br['shots'], br['pierced']
    frags = br['frags']
    pierce_b = pierced * 100.0 / max(shots, 1) if shots else 0
    norm = _tier_norm_dmg_mt(tier)
    strong_bar = max(norm, int(avg * 0.58) if avg else norm)
    scored = []

    if shots == 0 and dmg == 0:
        scored.append((95, u'0 активности — СТ не участвовал в бою.'))
    elif dmg >= strong_bar:
        scored.append((88, u'%d урона — сильный бой, выше нормы для %d уровня.' % (dmg, tier)))
    elif dmg < 350 and shots < 4:
        scored.append((86, u'Мало урона (%d) — ищите крестовый огонь и слабые цели.' % dmg))

    if b >= 2 and avg > 0:
        delta = dmg - avg
        if delta <= -avg * 0.28:
            scored.append((84, u'%d урона — на %d ниже ваших %d.' % (dmg, abs(delta), avg)))
        elif delta >= avg * 0.35:
            scored.append((74, u'%d урона — +%d к среднему %d.' % (dmg, delta, avg)))

    if shots >= 4 and pierce_b < 40:
        scored.append((80, u'%d/%d пробитий: проблема в выборе зоны. Не стреляйте в лоб - ждите борт, каток или слабые места.' % (
            pierced, shots)))
    if dmg >= 800 and frags >= 2 and pierce_b >= 55:
        scored.append((76, u'%d урона, %d фрага — хороший размен для СТ.' % (dmg, frags)))
    if not br['survived'] and dmg < max(spec['alpha'], 300):
        scored.append((78, u'Погибли с малым уроном — СТ не лезет первым без информации.'))

    scored.sort(key=lambda x: -x[0])
    return [t for _, t in scored[:3]]


def _tips_after_battle_td(meta, prof, br, recent):
    name, spec = meta['name'], meta['spec']
    avg, b = prof.get('avg_dmg', 0), prof.get('battles', 0)
    dmg, shots, pierced = br['dmg'], br['shots'], br['pierced']
    frags, recv = br['frags'], br['received']
    pierce_b = pierced * 100.0 / max(shots, 1) if shots else 0
    scored = []

    if shots == 0 and dmg == 0:
        scored.append((95, u'0 выстрелов — ПТ не стрелял из укрытия.'))
    elif shots >= 4 and dmg == 0:
        scored.append((92, u'%d выстрелов, 0 урона — мимо или светились на линии.' % shots))
    elif shots >= 3 and pierce_b < 42:
        scored.append((88, u'%d/%d пробитий: проблема в выборе зоны. Не стреляйте в лоб - ждите борт, каток или слабые зоны.' % (
            pierced, shots)))

    if b >= 2 and avg > 0:
        delta = dmg - avg
        if delta <= -avg * 0.28:
            scored.append((86, u'%d урона — на %d ниже ваших %d на ПТ.' % (dmg, abs(delta), avg)))
        elif delta >= avg * 0.35:
            scored.append((74, u'%d урона — +%d к среднему %d.' % (dmg, delta, avg)))

    if recv >= 700 and dmg < recv * 0.3:
        scored.append((87, u'Получили %d, урон %d — светились; ПТ играет вслепую.' % (recv, dmg)))
    elif recv < 450 and dmg >= 1000:
        scored.append((82, u'%d урона при %d полученного — отстрел из куста.' % (dmg, recv)))
    elif shots >= 2 and dmg <= spec['alpha'] and recv > 400:
        scored.append((80, u'Мало урона за %d выстр. — остались на линии после залпа.' % shots))

    if frags >= 2 and dmg < frags * max(spec['alpha'], 350) * 0.5:
        scored.append((76, u'%d фрага при %d урона — в основном добивания.' % (frags, dmg)))

    if recent and recent['battles'] >= 4 and avg > 0:
        rd = int(recent['avg_dmg'])
        if rd < avg * 0.65 and dmg < avg * 0.75:
            scored.append((83, u'Серия слабого урона (~%d) — играйте из куста, не на линии.' % rd))

    scored.sort(key=lambda x: -x[0])
    return [t for _, t in scored[:3]]


def _tips_after_battle_ht(meta, prof, br, recent):
    name, spec = meta['name'], meta['spec']
    avg, b = prof.get('avg_dmg', 0), prof.get('battles', 0)
    dmg, shots, pierced = br['dmg'], br['shots'], br['pierced']
    blocked, recv, frags = br['blocked'], br['received'], br['frags']
    pierce_b = pierced * 100.0 / max(shots, 1) if shots else 0
    scored = []

    if shots == 0 and dmg == 0 and blocked < 200:
        scored.append((95, u'0 активности — тяж не держал линию.'))
    elif blocked >= 1200 and dmg >= blocked * 0.35:
        scored.append((90, u'Танкование %d HP и %d урона — профиль тяжа.' % (blocked, dmg)))
    elif blocked >= 900 and dmg < blocked * 0.25:
        scored.append((86, u'Заблок. %d HP, урон %d — танковали, но мало отдали.' % (blocked, dmg)))

    if b >= 2 and avg > 0:
        delta = dmg - avg
        if delta <= -avg * 0.28:
            scored.append((84, u'%d урона — на %d ниже ваших %d.' % (dmg, abs(delta), avg)))
        elif delta >= avg * 0.35:
            scored.append((74, u'%d урона — +%d к среднему %d.' % (dmg, delta, avg)))

    if shots >= 3 and pierce_b < 38:
        scored.append((80, u'%d/%d пробитий: проблема в выборе зоны. Не стреляйте в лоб - ждите борт, каток или слабые места.' % (
            pierced, shots)))
    if recv >= 1500 and dmg >= 600:
        scored.append((78, u'Приняли %d, отдали %d - пуш линии.' % (recv, dmg)))
    if not br['survived'] and blocked < 400 and dmg < 400:
        scored.append((85, u'Для %s бой получился слишком коротким: мало урона и мало танкования.' % name))
        scored.append((84, u'Не выходите первым без поддержки. Играйте от угла, ромбуйте и принимайте размен только когда рядом есть союзные стволы.'))
    if frags >= 2 and blocked < 300:
        scored.append((76, u'%d фрага, мало блока — фарм, а не удержание линии.' % frags))

    if recent and recent['battles'] >= 4 and avg > 0:
        rd = int(recent['avg_dmg'])
        if rd < avg * 0.68 and dmg < avg * 0.8:
            scored.append((83, u'Серия: ~%d урона (норма %d) — слабый пуш.' % (rd, avg)))

    scored.sort(key=lambda x: -x[0])
    return [t for _, t in scored[:3]]


_GENERIC_NOTE = (
    u' (пока общий совет по классу — станет персональным после нескольких боёв на танке)')


def _generic_outcome_tip(cls, name, br, meta=None, recent=None):
    """Реальный совет по классу+исходу, когда данных мало и ни одно правило не сработало.

    Возвращает осмысленную рекомендацию (не повтор статистики) + честную пометку,
    что совет общий. Формулировки без слов-триггеров 'погиб/пробит/не держал',
    чтобы строка попала в раздел 'Что сделать лучше', а не 'Главная ошибка'.
    """
    dmg = br.get('dmg', 0)
    blocked = br.get('blocked', 0)
    survived = br.get('survived')
    if cls == 'ht':
        if blocked < 400:
            base = (u'Для ТТ броня — ресурс: держи угол и ромбуй корпус, '
                    u'не подставляй прямой борт под фокус (блок всего %d).' % blocked)
        else:
            base = (u'Танкование есть (блок %d) — конвертируй его в урон: '
                    u'дотанковал, доехал, отдал залп.' % blocked)
    elif cls == 'td':
        base = (u'Для ПТ — позиция из глубины и куста: бей в борт/корму с дистанции '
                u'и меняй точку после выстрела.')
    elif cls == 'lt':
        role = _lt_role_meta(meta or {}, recent) if meta else 'flex'
        if role == 'scout':
            base = (u'Разведывательный ЛТ: свет и информация, сброс контакта важнее фрага.')
        elif role == 'support':
            base = (u'Огневой ЛТ: бейте по целям в чужом свете, не обязаны светить сами.')
        else:
            base = (u'ЛТ: урон по подсвеченным или разведка — по ситуации на карте.')
    elif cls == 'spg':
        base = (u'САУ: залп по свету, сразу смена позиции — не сидите на точке.')
    else:  # mt и неизвестные классы
        base = (u'Для СТ — мобильность и крестовый огонь: бей по слабым целям '
                u'с выгодного угла, без лобовых дуэлей.')
    if not survived and cls in ('ht', 'mt', 'td'):
        base = base + u' Не выезжай первым без поддержки.'
    return base + _GENERIC_NOTE


def _tips_after_battle(meta, prof, br, recent):
    if meta is None:
        return []
    cls = meta.get('class') or _class_tags(meta.get('tags'))
    if cls == 'spg':
        tips = _tips_after_battle_spg(meta, prof, br, recent)
    elif cls == 'lt':
        tips = _tips_after_battle_lt(meta, prof, br, recent)
    elif cls == 'td':
        tips = _tips_after_battle_td(meta, prof, br, recent)
    elif cls == 'ht':
        tips = _tips_after_battle_ht(meta, prof, br, recent)
    else:
        tips = _tips_after_battle_mt(meta, prof, br, recent)
    if not tips:
        tips = [_generic_outcome_tip(cls, meta['name'], br, meta=meta, recent=recent)]
    return tips


def post_battle_fallback_review(results_blob=None):
    """Минимальный разбор, если серверные итоги не пришли."""
    if not (common.cfg('personal') or common.cfg('coach')):
        return False
    full = None
    if results_blob is not None:
        full = common.unwrap_battle_results(results_blob) or results_blob
    if full is None:
        full = common.cached_battle_results()
    if full is None:
        full = common.stashed_snapshot() or common.live_snapshot_blob()
    try:
        from gui.mods.smart_guide.smart_coach import ui_delivery, postbattle_text
    except Exception:
        return False
    if full is None:
        common.log_info('[SmartCoach][postbattle] results unavailable, no local data')
        return False
    common.log_info('[SmartCoach][postbattle] results unavailable, using local fallback')
    br = common.parse_battle_results(full)
    meta = _meta_from_battle(full)
    if meta is None and not common.in_lobby():
        return False
    if post_battle_review(full):
        return True
    name = meta['name'] if meta else u'танк'
    tier = meta['tier'] if meta else 0
    status = u'выжил' if br.get('survived') else u'уничтожен'
    if br['dmg'] == 0:
        tip = u'Мало урона — ищите позицию с прострелом.'
    elif not br.get('survived'):
        tip = u'Не выезжайте без поддержки.'
    else:
        tip = u'Неплохо — закрепите такой темп.'
    text = postbattle_text.sanitize(u'\n'.join([
        u'Разбор · %s · %d урона, %d фраг, %s' % (
            name, br['dmg'], br['frags'], status),
        u'',
        u'Что подкрутить:',
        tip,
    ]))
    ui_delivery.queue_postbattle(text)
    common.log_info('[SmartCoach][postbattle] fallback queued')
    return True


def _meta_from_battle(full):
    """Мета танка из боя. Ангар не трогаем — иначе арту после СТ."""
    comp = common.battle_veh_comp(full)
    meta = _veh_meta(comp) if comp else None
    if meta:
        common.stash_battle_vehicle(
            comp=meta.get('comp') or comp,
            tank_class=meta.get('class'),
            name=meta.get('name'),
            tier=meta.get('tier'))
        return meta
    lb = common.last_battle_vehicle() or {}
    if not lb.get('name') and not lb.get('class'):
        return None
    return {
        'name': lb.get('name') or u'?',
        'tier': int(lb.get('tier') or 0),
        'tags': set(),
        'class': lb.get('class') or 'mt',
        'spec': {'alpha': 0, 'pen': 0, 'reload': 0.0, 'view': 0, 'speed': 0},
        'comp': lb.get('comp'),
    }


def post_battle_review(results, allow_empty=False):
    if not (common.cfg('personal') or common.cfg('coach')):
        return False
    full = common.unwrap_battle_results(results) or results
    if full is None:
        full = common.cached_battle_results()
    if full is None:
        full = common.live_snapshot_blob()
    if full is None:
        return False
    personal = common.personal_battle_blob(full)
    br = common.parse_battle_results(full)
    try:
        from gui.mods.smart_guide.smart_coach import death_timing
        death_timing.attach_to_br(br, full)
        death_timing.log_postbattle(br)
    except Exception:
        pass
    meta = _meta_from_battle(full)
    if meta is None:
        meta = {
            'name': u'танк', 'tier': 0, 'tags': set(), 'class': 'mt',
            'spec': {'alpha': 0, 'pen': 0, 'reload': 0.0, 'view': 0, 'speed': 0},
            'comp': None,
        }
        common.log_info('post_battle: meta missing, minimal review')
    comp = (meta or {}).get('comp') or common.battle_veh_comp(full)
    prof = common.vehicle_profile_by_comp(comp) if comp else {}
    recent = common.recent_style(comp) if comp else None
    if comp:
        common.record_battle_style(comp, personal or full)
    empty = (br['dmg'] == 0 and br['shots'] == 0 and br['frags'] == 0
             and br['assist'] == 0)
    # пустой snap — ждём сервер; серверные нули (реально 0 урона) — разбираем
    if empty and not allow_empty:
        return False
    name = meta['name']
    tier = meta['tier']
    cls = meta.get('class')
    avg = prof.get('avg_dmg', 0)
    tips = _tips_after_battle(meta, prof, br, recent) if meta.get('comp') else []
    common.log_info('post_battle %s cls=%s dmg=%d avg=%d' % (
        name, cls, br['dmg'], avg))
    coach2 = u''
    try:
        from gui.mods.smart_guide import smart_coach
        coach2 = smart_coach.process_battle_end(full) or u''
    except Exception as ex:
        common.log_info('coach2: %s' % ex)
    adapt_ctx = _coach_adapt_ctx(
        br, win=_parse_win(results, full), tank_key=(name or u''), tank_comp=comp)
    try:
        from gui.mods.smart_guide.smart_coach import postbattle_text, ui_delivery
        combined = postbattle_text.build(
            name, tier, br, tips, coach2, empty=empty, cls=cls, ctx=adapt_ctx)
        ui_delivery.queue_postbattle(combined)
    except Exception as ex:
        common.log_info('ui_delivery: %s' % ex)
        return False
    return True


def _parse_win(results_root, veh_blob):
    """Best-effort: победа(True)/поражение(False)/ничья или неизвестно(None).

    winnerTeam лежит в корне results (до распаковки), команда игрока — в его блоке.
    """
    try:
        common_blk = results_root.get('common') if isinstance(results_root, dict) else None
        winner = common_blk.get('winnerTeam') if isinstance(common_blk, dict) else None
        my_team = veh_blob.get('team') if isinstance(veh_blob, dict) else None
        if winner is not None and my_team is not None:
            w, t = int(winner), int(my_team)
            if w == 0:
                return None  # ничья
            return w == t
    except Exception:
        pass
    return None


def _dossier_max_dmg(comp):
    """Макс. урон за бой по досье WG/Lesta (как в карточке танка). 0 если недоступно."""
    if not comp:
        return 0
    try:
        from helpers import dependency
        from skeletons.gui.shared import IItemsCache
        dossier = dependency.instance(IItemsCache).items.getVehicleDossier(comp)
        if dossier is None:
            return 0
        rec = dossier.getRandomStats()
        if rec is None:
            return 0
        return int(rec.getMaxDamage() or 0)
    except Exception:
        return 0


def _is_damage_record(dmg, prev_best, official_max):
    """Рекорд только если не ниже досье WG. Без досье — молчим (лучше тишина, чем враньё).

    dmg < official → в досье уже есть выше (кейс 3885 vs 5865).
    dmg > official → обогнали устаревшее досье.
    dmg == official → новый max только если строго выше локальной памяти.
    """
    dmg = int(dmg or 0)
    prev_best = int(prev_best or 0)
    official = int(official_max or 0)
    if dmg < 500 or official <= 0:
        return False
    if dmg < official:
        return False
    if dmg > official:
        return True
    return prev_best > 0 and dmg > prev_best


def _coach_adapt_ctx(br, win=None, tank_key=None, tank_comp=None):
    """Память тренера: серии (смерти/выживание/поражения), исход, рекорд, стиль, налёт.

    Возвращает контекст по ПРОШЛЫМ боям (чтобы напарник «помнил»), затем
    записывает текущий бой в память. Хранится в storage-мете 'coach_mem'.
    """
    ctx = {'death_streak': 0, 'survive_streak': 0, 'loss_streak': 0,
           'prev_survived': None, 'prev_dmg': 0, 'battle_count': 0,
           'dna': {}, 'win': win, 'is_record': False}
    survived = bool(br.get('survived'))
    dmg = int(br.get('dmg', 0) or 0)
    official = _dossier_max_dmg(tank_comp)
    try:
        from gui.mods.smart_guide.smart_coach import storage
        mem = storage.get_meta('coach_mem') or {}
        ctx['death_streak'] = int(mem.get('death_streak', 0) or 0)
        ctx['survive_streak'] = int(mem.get('survive_streak', 0) or 0)
        ctx['loss_streak'] = int(mem.get('loss_streak', 0) or 0)
        ctx['prev_survived'] = mem.get('last_survived')
        ctx['prev_dmg'] = int(mem.get('last_dmg', 0) or 0)
        try:
            ctx['battle_count'] = int(storage.battle_count())
        except Exception:
            pass
        # рекорд = сверка с досье WG, не с урезанной локальной памятью
        bests = dict(mem.get('best_dmg') or {})
        comp_key = str(int(tank_comp)) if tank_comp else u''
        name_key = tank_key or u''
        mem_key = comp_key or name_key
        if mem_key:
            prev_best = max(
                int(bests.get(mem_key, 0) or 0),
                int(bests.get(name_key, 0) or 0) if name_key else 0,
                int(bests.get(comp_key, 0) or 0) if comp_key else 0,
            )
            ctx['is_record'] = _is_damage_record(dmg, prev_best, official)
            if (not ctx['is_record'] and official > 0 and dmg < official
                    and dmg > prev_best and dmg >= 500):
                common.log_info(
                    '[SmartCoach][record] blocked dmg=%d < dossier_max=%d'
                    % (dmg, official))
            stored = max(dmg, prev_best, official)
            bests[mem_key] = stored
            if name_key and name_key != mem_key:
                bests[name_key] = stored
        # обновляем серии (ранняя смерть — только death_label early_death)
        death_label = br.get('death_label', 'unknown')
        if survived:
            new_death = 0
        elif death_label == 'early_death':
            new_death = ctx['death_streak'] + 1
        else:
            new_death = 0
        new_surv = ctx['survive_streak'] + 1 if survived else 0
        if win is True:
            new_loss = 0
        elif win is False:
            new_loss = ctx['loss_streak'] + 1
        else:
            new_loss = ctx['loss_streak']
        storage.set_meta('coach_mem', {
            'death_streak': new_death,
            'survive_streak': new_surv,
            'loss_streak': new_loss,
            'last_survived': survived,
            'last_dmg': dmg,
            'last_win': win,
            'best_dmg': bests,
        })
    except Exception:
        pass
    try:
        from gui.mods.smart_guide.smart_coach import api
        ctx['dna'] = api.get_dna('last100') or {}
    except Exception:
        pass
    return ctx


def _emit_tank_hint(text, name, b, dmg, wr, surv, auto=False):
    tag = 'auto' if auto else 'manual'
    common.log_info('[SmartCoach][tank] %s %s b=%d dmg=%d wr=%.0f surv=%.0f' % (
        tag, name, b, dmg, wr, surv))
    if not common.in_lobby():
        common.msg(text, chat=True)
        return
    try:
        from gui.mods.smart_guide.smart_coach import ui_delivery
        ui_delivery.ensure_hangar_ready()
    except Exception:
        pass
    ok, err = common.show_user_message(text)
    if ok:
        common.log_info('[SmartCoach][tank] shown via SystemMessages')
        return
    common.log_info('[SmartCoach][tank] SystemMessages failed error=%s' % (err or '?'))
    try:
        from gui.mods.smart_guide.smart_coach import ui_delivery
        ui_delivery.queue_hangar_notice(text)
    except Exception as ex:
        common.log_info('[SmartCoach][tank] queue failed: %s' % ex)


def show_personal_hint(force=False, auto=False):
    if not _personal_on() or not common.in_lobby():
        if force and not common.in_lobby():
            common.msg(u'Совет по танку: только в ангаре', False)
        return
    veh = common.current_vehicle()
    if veh is None:
        if force:
            common.msg(u'Совет по танку: выберите танк в ангаре', False)
        return
    name = getattr(veh, 'userName', u'?')
    tier = _tier(veh)
    prof = common.vehicle_profile(veh)
    b, dmg = prof['battles'], prof['avg_dmg']
    wr, surv = _pct(prof['winrate']), _pct(prof['survival'])
    cls = _vehicle_class(veh)
    spec = _tank_spec(veh)
    recent = common.recent_style(_veh_cd(veh))
    role = _lt_role(spec, recent, prof) if cls == 'lt' else None
    label = _class_label(cls, role)
    tips = _smart_tips(veh)
    # выкидываем явно битые советы (нулевые пробития/pen из-за досье спец-танков)
    tips = [t for t in tips if u'0%' not in t and u'pen 0' not in t]
    try:
        from gui.mods.smart_guide.smart_coach import voice
        intro = voice.tank_intro(name, cls, prof)
        top = tips[0] if tips else u''
        if top:
            text = u'%s\n%s %s' % (intro, voice.tank_tip_lead(), top)
        else:
            text = intro
    except Exception:
        # запасной путь — старый формат, если голос недоступен
        if b == 0:
            text = u'Разбор танка · %s (%d ур., %s): досье ещё грузится.' % (name, tier, label)
        else:
            head = (u'Разбор танка · %s (%d ур., %s): %d боёв, ~%d урона.' % (
                name, tier, label, b, dmg))
            text = u'%s\n%s' % (head, u'\n'.join([u'• ' + t for t in tips])) if tips else head
    _emit_tank_hint(text, name, b, dmg, wr, surv, auto=auto)


def _on_vehicle_changed(*_a, **_k):
    if not _auto_on():
        return
    if not common.in_lobby():
        return
    cd = _veh_cd(common.current_vehicle())
    if cd is None:
        return
    if cd == _watch_cd or cd == _pending_cd:
        return
    common.log_info('[SmartCoach][tank] vehicle changed cd=%s' % cd)
    _schedule_auto(cd)


def _hook_vehicle_changed():
    global _veh_hooked
    if _veh_hooked:
        return
    try:
        from CurrentVehicle import g_currentVehicle
        g_currentVehicle.onChanged += _on_vehicle_changed
        _veh_hooked = True
        common.log_info('tank_advice: onChanged OK')
    except Exception as ex:
        common.log_info('tank_advice onChanged: %s' % ex)


def _schedule_auto(cd):
    global _debounce, _pending_cd
    _debounce += 1
    token = _debounce
    _pending_cd = cd

    def _fire():
        global _watch_cd, _pending_cd
        if token != _debounce:
            return
        if not _auto_on() or not common.in_lobby():
            _pending_cd = None
            return
        veh = common.current_vehicle()
        if _veh_cd(veh) != cd:
            _pending_cd = None
            return
        _pending_cd = None
        if cd == _watch_cd:
            return
        _watch_cd = cd
        common.log_info('[SmartCoach][tank] auto fire cd=%s' % cd)
        show_personal_hint(auto=True)
        veh = common.current_vehicle()
        if veh is not None and common.vehicle_profile(veh)['battles'] == 0:
            try:
                BigWorld.callback(2.5, _retry_if_stats_loaded)
            except Exception:
                pass

    try:
        BigWorld.callback(0.45, _fire)
    except Exception:
        pass


def _retry_if_stats_loaded():
    if not _auto_on() or not common.in_lobby():
        return
    veh = common.current_vehicle()
    if veh is None or common.vehicle_profile(veh)['battles'] == 0:
        return
    show_personal_hint(auto=True)


def _vehicle_watch():
    if _auto_on() and common.in_lobby():
        cd = _veh_cd(common.current_vehicle())
        if cd is not None and cd != _watch_cd and cd != _pending_cd:
            _schedule_auto(cd)
    try:
        BigWorld.callback(0.35, _vehicle_watch)
    except Exception:
        pass


def _poll_hotkey():
    global _poll_prev
    down = _hotkey_down()
    if down and not _poll_prev and common.in_lobby():
        show_personal_hint(force=True)
    _poll_prev = down
    try:
        BigWorld.callback(0.1, _poll_hotkey)
    except Exception:
        pass


def init():
    global _inited
    if _inited:
        return
    _inited = True
    try:
        from gui.mods.smart_guide.smart_coach import ui_delivery
        BigWorld.callback(1.5, ui_delivery.ensure_hangar_ready)
        BigWorld.callback(0.1, _poll_hotkey)
        BigWorld.callback(1.0, _vehicle_watch)
        _hook_vehicle_changed()
        mode = 'auto+ПКМ' if _auto_on() else 'ПКМ'
        common.log_info('[SmartCoach][tank] init %s (Ctrl+Shift+P)' % mode)
    except Exception as ex:
        common.log_info('tank_advice init: %s' % ex)


def fini():
    pass
