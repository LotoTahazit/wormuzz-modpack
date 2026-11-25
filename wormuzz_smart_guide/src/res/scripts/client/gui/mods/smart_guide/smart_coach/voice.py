# -*- coding: utf-8 -*-
"""Smart Coach — голос тренера «свой напарник».

Живой разбор боя собирается из вариативных кусков по фактам боя (не канон-фразы),
чтобы текст не повторялся и звучал как напарник из взвода, а не как отчёт.
Структура реплики: реакция на бой -> один совет -> подбадривание.
"""
from __future__ import print_function

_CLASS_WORD = {
    'ht': u'на ТТ',
    'mt': u'на СТ',
    'lt': u'на ЛТ',
    'td': u'на ПТ',
    'spg': u'на арте',
}

_CLASS_OWN = {
    'ht': u'ТТ',
    'mt': u'СТ',
    'lt': u'ЛТ',
    'td': u'ПТ',
    'spg': u'арта',
}


def _seed():
    """Меняется каждый бой — крутит варианты, чтобы реплики не повторялись."""
    try:
        from gui.mods.smart_guide.smart_coach import storage
        return int(storage.battle_count())
    except Exception:
        return 0


def _pick(variants, salt=0):
    if not variants:
        return u''
    return variants[(_seed() + salt) % len(variants)]


def read_memory():
    """Память тренера (read-only) — для приветствия в начале боя.

    Не пишет, только читает. Отражает ПРОШЛЫЙ бой (что напарник «помнит»,
    входя в этот бой): серия смертей, прошлый исход, налёт, стиль (ДНК).
    """
    ctx = {'death_streak': 0, 'prev_survived': None, 'prev_dmg': 0,
           'battle_count': 0, 'dna': {}}
    try:
        from gui.mods.smart_guide.smart_coach import storage
        mem = storage.get_meta('coach_mem') or {}
        ctx['death_streak'] = int(mem.get('death_streak', 0) or 0)
        ctx['prev_survived'] = mem.get('last_survived')
        ctx['prev_dmg'] = int(mem.get('last_dmg', 0) or 0)
        try:
            ctx['battle_count'] = int(storage.battle_count())
        except Exception:
            pass
    except Exception:
        pass
    try:
        from gui.mods.smart_guide.smart_coach import api
        ctx['dna'] = api.get_dna('last100') or {}
    except Exception:
        pass
    return ctx


def battle_greeting(ctx=None, cls=None):
    """Короткое приветствие напарника в начале боя — адаптируется к истории.

    Тот же голос, что и в разборе, но в одну строку (в бою длинно нельзя).
    """
    ctx = ctx or {}
    ds = int(ctx.get('death_streak', 0) or 0)
    prev_surv = ctx.get('prev_survived')
    bc = int(ctx.get('battle_count', 0) or 0)
    dna = ctx.get('dna') or {}
    aggression = int(dna.get('aggression', 50) or 50)
    caution = int(dna.get('caution', 50) or 50)
    if ds >= 2:
        bw = _plural(ds, u'бой', u'боя', u'боёв')
        return _pick([
            u'Так, последние бои рано гибли — сегодня без геройства, ок?',
            u'%d %s подряд ранняя смерть. Этот — доживаем до конца.' % (ds, bw),
        ], salt=9)
    if prev_surv is False:
        return _pick([
            u'В прошлый раз не дожил — на старте поаккуратнее.',
            u'Прошлый слили рано. Сейчас сначала осмотрись.',
        ], salt=9)
    if aggression >= 65:
        return _pick([
            u'Знаю, рвёшься вперёд — сначала осмотрись, потом дави.',
            u'Не лети в мясо первым, выбери момент.',
        ], salt=9)
    if caution >= 65:
        return _pick([
            u'Не зажимайся сегодня — играй активнее, ты можешь.',
            u'Похрабрее сегодня, но с головой.',
        ], salt=9)
    if bc >= 200:
        return _pick([
            u'Ну, ты знаешь. Работаем.',
            u'По классике. Погнали.',
        ], salt=9)
    if cls == 'spg':
        return _pick([
            u'Поехали. Встань и бей по чужому свету.',
            u'Начали. Позицию не свети, работай по засвету.',
            u'Удачи. Один залп — и сдвиг.',
        ], salt=9)
    pool = [
        u'Поехали. Осмотрись, выбери позицию.',
        u'Удачи. Голову включаем с первой минуты.',
    ]
    if cls == 'lt':
        pool.append(u'Начали. Не спеши, дай команде свет.')
    return _pick(pool, salt=9)


def _plural(n, one, few, many):
    """Русское согласование числительного: 1 фраг, 2 фрага, 5 фрагов."""
    n = abs(int(n))
    if n % 100 in (11, 12, 13, 14):
        return many
    d = n % 10
    if d == 1:
        return one
    if d in (2, 3, 4):
        return few
    return many


def _cls_word(cls):
    return _CLASS_WORD.get(cls, u'')


def _death_label(br):
    label = br.get('death_label')
    if label:
        return label
    try:
        from gui.mods.smart_guide.smart_coach import death_timing
        return death_timing.classify(br).get('death_label', 'unknown')
    except Exception:
        return 'unknown'


def _praise(br, cls, tier=8):
    """Самый заметный плюс боя — короткой похвалой. '' если хвалить нечем."""
    dmg = int(br.get('dmg', 0) or 0)
    frags = int(br.get('frags', 0) or 0)
    blocked = int(br.get('blocked', 0) or 0)
    assist = int(br.get('assist', 0) or 0)
    spotted = int(br.get('spotted', 0) or 0)
    tier = int(tier or br.get('tier', 8) or 8)
    cw = _cls_word(cls)
    if frags >= 3:
        fw = _plural(frags, u'фраг', u'фрага', u'фрагов')
        return _pick([
            u'%d %s нащёлкал — машина!' % (frags, fw),
            u'%d %s в карман забрал, по-боевому!' % (frags, fw),
            u'%d %s снял — хорош!' % (frags, fw),
        ])
    if cls == 'lt' and spotted >= 4:
        sw = _plural(spotted, u'цель', u'цели', u'целей')
        zw = _plural(spotted, u'засвет', u'засвета', u'засветов')
        return _pick([
            u'%d %s засветил — глаза команды!' % (spotted, sw),
            u'%d %s дал — вот это разведка!' % (spotted, zw),
        ])
    if cls == 'ht' and blocked >= 1000:
        return _pick([
            u'натанковал %d — стена, а не танк!' % blocked,
            u'%d заблокировал, броню держал крепко!' % blocked,
        ])
    if assist >= 600:
        if cls == 'lt':
            return _pick([
                u'%d насветил — глаза команды!' % assist,
                u'на %d насветил, разведка по-взрослому!' % assist,
            ])
        if cls == 'spg':
            return _pick([
                u'%d застанил — команде помог знатно!' % assist,
                u'на %d застанил, поддержка что надо!' % assist,
            ])
        return _pick([
            u'%d ассиста — команде помог знатно!' % assist,
            u'%d ассиста, хорошо поддержал!' % assist,
        ])
    if cls == 'spg' and dmg >= 1800:
        return _pick([
            u'%d урона на САУ — мощно, влияние было.' % dmg,
            u'%d урона на арте — серьёзный вклад в бой.' % dmg,
        ])
    if cls in ('mt', 'ht', 'td', 'lt') and dmg > 0:
        try:
            from gui.mods.smart_guide.personal_build import _dmg_rating
            rating = _dmg_rating(cls, tier, dmg)
        except Exception:
            rating = 'strong' if dmg >= 1500 else ('ok' if dmg >= 700 else 'weak')
        if rating == 'strong':
            return _pick([
                u'%d урона вкатил %s — мощно!' % (dmg, cw),
                u'%d урона нанёс %s, отлично поливал!' % (dmg, cw),
            ])
        if rating == 'ok':
            return _pick([
                u'%d урона накидал %s — норм отработал!' % (dmg, cw),
                u'%d урона нанёс %s, средний бой по урону.' % (dmg, cw),
            ])
    elif dmg >= 1500:
        return _pick([
            u'%d урона вкатил %s — мощно!' % (dmg, cw),
            u'%d урона нанёс %s, отлично поливал!' % (dmg, cw),
        ])
    if dmg >= 700:
        return _pick([
            u'%d урона накидал %s — норм отработал!' % (dmg, cw),
            u'%d урона нанёс %s, неплохо!' % (dmg, cw),
        ])
    return u''


def _issue(br, cls):
    """Главное «но» боя. '' если претензий нет."""
    survived = br.get('survived')
    dmg = int(br.get('dmg', 0) or 0)
    blocked = int(br.get('blocked', 0) or 0)
    spotted = int(br.get('spotted', 0) or 0)
    if not survived:
        label = _death_label(br)
        if label == 'late_death':
            return _pick([
                u'По выживаемости нормально: дожил почти до конца, это не ранний слив.',
                u'До конца дожил почти максимально — по выживаемости нормально.',
                u'Жаль, что танк не сохранил, но это не ранний слив.',
            ], salt=1)
        if label == 'mid_late_death':
            return _pick([
                u'Дожил достаточно долго, но в концовке танк всё же потеряли.',
            ], salt=1)
        if label == 'unknown':
            return _pick([
                u'Танк потерян, но без точного тайминга смерти не оцениваю, рано это или нет.',
            ], salt=1)
        if label == 'early_death' and cls == 'ht' and blocked < 500:
            return _pick([
                u'Но танк слил рано, и броню толком не подставил — блок всего %d.' % blocked,
                u'Жаль только, погиб рано — броня почти простояла зря (блок %d).' % blocked,
            ], salt=1)
        if label == 'early_death':
            return _pick([
                u'Но танк-то слил рано, обидно.',
                u'Жаль только, рано выбили из боя.',
                u'Одно «но» — погиб раньше времени.',
            ], salt=1)
        return u''
    if dmg < 400:
        return _pick([
            u'Но по урону пустовато — недокрутил.',
            u'Только урона маловато вышло.',
        ], salt=1)
    if cls == 'lt' and spotted == 0:
        return _pick([
            u'Но света команде не дал — а это твоя работа.',
        ], salt=1)
    return u''


def _continuity(br, ctx):
    """Связь с прошлыми боями — то, что помнит напарник. '' если нечего вспомнить."""
    if not ctx:
        return u''
    this_died = not br.get('survived')
    ds = int(ctx.get('death_streak', 0) or 0)        # серия смертей ДО этого боя
    prev_surv = ctx.get('prev_survived')
    prev_dmg = int(ctx.get('prev_dmg', 0) or 0)
    dmg = int(br.get('dmg', 0) or 0)
    if this_died and ds >= 2 and _death_label(br) == 'early_death':
        n = ds + 1
        return _pick([
            u'И это уже %d-й бой подряд гибнешь рано — давай разберём всерьёз.' % n,
            u'Слушай, %d боёв подряд ранняя смерть. Это уже система, надо ломать.' % n,
        ], salt=7)
    if (not this_died) and prev_surv is False:
        return _pick([
            u'И главное — в прошлый раз слил, а тут выжил. Вот это рост!',
            u'А ведь прошлый бой был слит — сейчас уже дожил. Красава!',
        ], salt=7)
    if prev_dmg and dmg >= int(prev_dmg * 1.4) and dmg >= 800:
        return _pick([
            u'И урона нанёс заметно больше прошлого — видна работа.',
            u'Урон растёт против прошлого боя, так держать.',
        ], salt=7)
    return u''


def _dna_aside(br, ctx):
    """Реплика, опирающаяся на стиль игрока (ДНК) — 'я тебя знаю'. '' если не к месту."""
    if not ctx:
        return u''
    dna = ctx.get('dna') or {}
    if not dna:
        return u''
    this_died = not br.get('survived')
    caution = int(dna.get('caution', 50) or 50)
    aggression = int(dna.get('aggression', 50) or 50)
    if this_died and aggression >= 65 and _death_label(br) == 'early_death':
        return _pick([
            u'Знаю, любишь подавить — но тут передавил.',
            u'Твой стиль — давление, только в этот раз слишком рано.',
        ], salt=8)
    if this_died and caution >= 62 and _death_label(br) == 'early_death':
        return _pick([
            u'На тебя не похоже — ты обычно аккуратный.',
            u'Ты же обычно осторожный, а тут полез — бывает.',
        ], salt=8)
    return u''


def _result_beat(ctx):
    """Короткая эмоция на исход боя (победа/поражение). '' если исход неизвестен."""
    win = (ctx or {}).get('win')
    if win is True:
        return _pick([u'Победа!', u'Затащили!', u'Есть победа!'], salt=13)
    if win is False:
        return _pick([u'Эх, слили катку.', u'Поражение — бывает.'], salt=13)
    return u''


def _recognition(br, ctx):
    """Признание роста: личный рекорд урона или серия выживаний. '' если нечего."""
    if not ctx:
        return u''
    if ctx.get('is_record'):
        return _pick([
            u'И это твой лучший урон на этом танке — рекорд!',
            u'Личный рекорд по урону на этой машине, забирай!',
        ], salt=14)
    if br.get('survived'):
        ss = int(ctx.get('survive_streak', 0) or 0)   # серия ДО этого боя
        if ss >= 2:
            n = ss + 1
            bw = _plural(n, u'бой', u'боя', u'боёв')
            return _pick([
                u'И %d-й бой подряд доживаешь — стабильность пошла!' % n,
                u'Уже %d %s живой подряд, вот это дисциплина!' % (n, bw),
            ], salt=14)
    return u''


def opener(br, cls=None, ctx=None):
    """Первая реплика: исход + реакция на бой (похвала + память/рост + 'но')."""
    tier = int((ctx or {}).get('tier', br.get('tier', 8)) or 8)
    praise = _praise(br, cls, tier=tier)
    issue = _issue(br, cls)
    beat = _result_beat(ctx)
    recognition = _recognition(br, ctx)
    # признание роста приоритетнее памяти и «но» — хвалим за прогресс, не пилим
    link = recognition or _continuity(br, ctx) or _dna_aside(br, ctx)
    parts = []
    if beat:
        parts.append(beat)
    if praise:
        hi = _pick([u'О, ', u'Так, ', u'Ну что, '], salt=3)
        parts.append(hi + praise)
    if link:
        parts.append(link)
    if issue and not recognition:
        parts.append(issue)
    if not parts:
        parts.append(_pick([
            u'Бой был ровный, без ярких моментов.',
            u'Спокойный бой вышел.',
        ], salt=4))
    return u' '.join(parts)


def tip_lead():
    """Связка перед советом — вместо казённого 'Что сделать лучше:'."""
    return _pick([
        u'Давай на будущее:',
        u'Что подкрутить:',
        u'На следующий бой:',
        u'Смотри:',
    ], salt=5)


def closer(br, ctx=None):
    """Завершающая реплика. Тильт -> забота; большой налёт -> по-свойски короче."""
    survived = br.get('survived')
    c = ctx or {}
    bc = int(c.get('battle_count', 0) or 0)
    # тильт: серия поражений -> живая забота, а не совет
    if c.get('win') is False and int(c.get('loss_streak', 0) or 0) >= 2:
        return _pick([
            u'Что-то не идёт сегодня. Может, перекур? Вернёшься — раскатаем.',
            u'Тяжёлая серия. Передохни пару минут — на свежую голову пойдёт лучше.',
        ], salt=6)
    if survived and int(br.get('dmg', 0) or 0) >= 1500:
        return _pick([
            u'Так и держи — красиво играешь!',
            u'Вот это уровень, продолжай!',
        ], salt=6)
    if bc >= 200:  # давно вместе — меньше слов, больше «своего»
        return _pick([
            u'Ну ты понял. Погнали дальше.',
            u'Сам знаешь, что делать. Вперёд.',
            u'Без нытья, просто исправляем. Поехали.',
        ], salt=6)
    return _pick([
        u'Прорвёмся, ты на верном пути.',
        u'В следующем поправим — я верю.',
        u'Дальше будет лучше, поехали.',
        u'Терпение — и попрёт.',
    ], salt=6)


def frag_cheer(frags=1):
    """Короткая реакция напарника на фраг прямо в бою (с эскалацией по числу)."""
    f = int(frags or 1)
    if f >= 4:
        fw = _plural(f, u'фраг', u'фрага', u'фрагов')
        return _pick([
            u'%d %s! Ты сегодня машина!' % (f, fw),
            u'Уже %d! Не остановить!' % f,
        ], salt=10)
    if f == 3:
        return _pick([u'Третий! Ты горишь!', u'Хет-трик — красава!'], salt=10)
    if f == 2:
        return _pick([u'Двойной! Красиво.', u'И второй готов!'], salt=10)
    return _pick([
        u'Есть! Красиво.',
        u'Готов! Минус один.',
        u'Снял! Чётко.',
        u'Забрал! Так и надо.',
    ], salt=10)


def shot_cheer(dmg=0):
    """Реакция напарника на крупный выстрел/урон. Без 'занёс' (его не говорят про урон)."""
    return _pick([
        u'Вот это выстрел!',
        u'Красиво нанёс!',
        u'Смачно прилетело врагу!',
        u'Отличный заход — так и бей!',
        u'Хороший дамаг, продолжай!',
    ], salt=11)


def death_reaction(ctx=None, early=False, dmg=0):
    """Реакция напарника на смерть. Поддерживающая, не добивает — но честная.

    Адаптируется: серия смертей подряд, ранняя смерть, смерть почти без урона.
    """
    ctx = ctx or {}
    ds = int(ctx.get('death_streak', 0) or 0)   # серия ДО этого боя
    if ds >= 2:
        n = ds + 1
        return _pick([
            u'Опять рано... уже %d-й бой подряд. Соберись — в разборе разложим.' % n,
            u'Снова не дожил, %d-й подряд. Без паники, найдём причину.' % n,
        ], salt=12)
    if early and int(dmg or 0) < 200:
        return _pick([
            u'Эх, и урона толком не успел. В следующем сначала отстреляйся.',
            u'Рано и без урона — давай в следующем поживём подольше.',
        ], salt=12)
    if early:
        return _pick([
            u'Рановато слили. Бывает — в разборе глянем, что пошло не так.',
            u'Рано вышел из боя. Не парься, разберём после.',
        ], salt=12)
    return _pick([
        u'Всё, отвоевались. Нормально отыграл, глянем итоги.',
        u'Готов. Ничего — фокус на следующий бой.',
        u'Слили. Бывает, идём дальше.',
    ], salt=12)


def tank_intro(name, cls=None, prof=None):
    """Знакомство с танком в ангаре голосом напарника — без сухой статистики.

    Сознательно НЕ зачитывает WR/выживание (часто бьются на спец-танках и звучат
    как робот). Только то, что осмысленно: класс, налёт, средний урон.
    """
    prof = prof or {}
    b = int(prof.get('battles', 0) or 0)
    dmg = int(prof.get('avg_dmg', 0) or 0)
    if b == 0:
        return _pick([
            u'О, %s — ещё не катали вместе. Покажешь, на что он способен?' % name,
            u'%s — новенький. Поехали обкатывать, присмотрюсь в бою.' % name,
        ], salt=18)
    co = _CLASS_OWN.get(cls, u'танк')
    bw = _plural(b, u'бой', u'боя', u'боёв')
    if b < 10:
        return _pick([
            u'%s, твой %s — пока мало боёв (%d), ещё приглядываемся.' % (name, co, b),
            u'%s — только знакомимся, %d %s. Рано судить, катаем.' % (name, b, bw),
        ], salt=18)
    if dmg > 0:
        return _pick([
            u'%s — твой %s, уже %d %s вместе. Держишь ~%d урона за бой.' % (name, co, b, bw, dmg),
            u'О, опять %s. %d %s на нём, средний урон ~%d — знакомая машина.' % (name, b, bw, dmg),
        ], salt=18)
    return u'%s — твой %s, %d %s. Поехали.' % (name, co, b, bw)


def tank_tip_lead():
    """Связка перед советом по танку — по-свойски."""
    return _pick([
        u'Из важного:',
        u'На что глянуть:',
        u'Один момент:',
        u'Смотри:',
    ], salt=19)


# класс → (1 против N, 1 на 1)
_CLUTCH_CLS = {
    'lt': (u'ЛТ: уходи на захват их базы \u2014 потянешь их назад по одному.',
           u'ЛТ: не стой \u2014 крутись за укрытиями, бери на скорости.'),
    'spg': (u'Арта: встань за укрытие у края, бей тех, кто подставился.',
            u'Арта: он едет к тебе \u2014 встань за дом или камень, бей на подъезде.'),
    'td': (u'ПТ: куст у узкого прохода \u2014 бей по одному с дистанции.',
           u'ПТ: стой в кусте, первый выстрел за тобой \u2014 не выезжай.'),
    'ht': (u'ТТ: угол, где выходят по одному, \u2014 к ним бронёй.',
           u'ТТ: играй от угла, прими его выстрел бронёй и отвечай.'),
    'mt': (u'СТ: не стой против двоих \u2014 выстрел и сразу смена позиции.',
           u'СТ: стреляй после его выстрела, пока он на перезарядке.'),
}


def clutch(snap):
    """Остался последним: 3 строки — ситуация, что делать классом, таймер/темп."""
    from gui.mods.smart_guide.tactical_map_planner import _normalize_cls
    n = int(snap.get('enemies_alive') or 1)
    cls = _normalize_cls(snap.get('vehicle_class') or snap.get('class'))
    my_hp, en_hp = snap.get('my_hp'), snap.get('last_enemy_hp')
    if n > 1:
        head = u'Ты один против %d \u2014 не в открытую.' % n
    elif en_hp is None or my_hp is None:
        head = u'Один на один \u2014 найди его первым, не светись.'
    elif my_hp > en_hp:
        head = u'Один на один, HP у тебя больше \u2014 размен в твою пользу.'
    else:
        head = u'Один на один, HP у него больше \u2014 бей после его выстрела.'
    how = _CLUTCH_CLS.get(cls, (u'Бери по одному из-за укрытия.',) * 2)[0 if n > 1 else 1]
    left = snap.get('time_left')
    if snap.get('enemy_base_capturing'):
        tail = u'Базу захватывают \u2014 сбей захват из куста сбоку, не в лоб.'
    elif left is not None and 0 < left <= 150:
        tail = u'До конца %d с \u2014 доживёшь, будет ничья.' % left
    elif n >= 3:
        tail = u'Не меняй HP на урон \u2014 забирай по одному.'
    else:
        tail = u'Спокойно, без спешки \u2014 ошибётся первым он.'
    return u'\n'.join((head, how, tail))


def goal_reminder(goal):
    """Напоминание о цели боя голосом напарника (в бою, ~25с)."""
    metric = (goal or {}).get('metric')
    if metric == 'survival':
        return _pick([
            u'Помнишь, договорились дожить до конца? Сегодня держим.',
            u'Главное на сегодня — не умереть рано. Не лезь первым.',
        ], salt=15)
    if metric == 'accuracy':
        return _pick([
            u'Сегодня цель — точность. Не торопись с выстрелом.',
            u'Договаривались бить точнее — целься спокойно.',
        ], salt=15)
    if metric == 'damage':
        return _pick([
            u'Сегодня качаем урон. Ищи моменты отдать.',
            u'Цель — побольше урона. Не зажимайся в углу.',
        ], salt=15)
    return (goal or {}).get('text', u'') or u''


def accuracy_goal_status(actual, target=None):
    """met | near | missed — raw сначала, затем округление для UI."""
    target = float(target if target is not None else 55.0)
    if actual is None:
        return 'missed'
    actual = float(actual)
    if actual >= target:
        return 'met'
    ra, rt = int(round(actual)), int(round(target))
    if ra >= rt:
        return 'near'
    if ra >= rt - 1:
        return 'near'
    return 'missed'


def format_accuracy_goal_detail(actual, target=None):
    dt = int(round(float(target if target is not None else 55.0)))
    da = int(round(float(actual or 0)))
    return u'точность %d%% / план %d%%' % (da, dt)


def goal_feedback(achieved, text, metric=None, battle_value=None, target=None):
    """Фидбэк по цели прошлого боя."""
    detail = text or u''
    if metric == 'accuracy' and battle_value is not None:
        status = accuracy_goal_status(battle_value, target)
        detail = format_accuracy_goal_detail(battle_value, target)
        if status == 'met':
            return _pick([
                u'Цель выполнена: %s' % detail,
                u'Цель взял — красава! (%s)' % detail,
            ], salt=16)
        if status == 'near':
            return _pick([
                u'Почти выполнено: %s' % detail,
                u'Почти попал в план: %s' % detail,
            ], salt=16)
        return _pick([
            u'Цель не выполнена: %s' % detail,
            u'План пока не взят (%s), в следующем возьмём.' % detail,
        ], salt=16)
    elif metric == 'damage' and battle_value is not None:
        detail = u'урон %.0f / план %.0f+' % (
            battle_value, float(target or 0))
    elif metric == 'survival' and battle_value is not None:
        detail = u'в бою %.0f сек' % battle_value
    if achieved:
        return _pick([
            u'Цель выполнена — горжусь! (%s)' % detail,
            u'Цель взял — красава! (%s)' % detail,
        ], salt=16)
    return _pick([
        u'Цель не взял в этот раз (%s) — но мы её добьём.' % detail,
        u'План пока не взят (%s), в следующем возьмём.' % detail,
    ], salt=16)


def sanity_run_goal_tests():
    tests = []
    tests.append((accuracy_goal_status(55, 55) != 'met', 'accuracy_goal_equal'))
    fb = goal_feedback(False, '', metric='accuracy', battle_value=55, target=55)
    tests.append((u'мимо' in fb.lower(), 'equal_no_mimo'))
    tests.append((accuracy_goal_status(56, 55) != 'met', 'accuracy_goal_above'))
    tests.append((accuracy_goal_status(54, 55) not in ('near', 'missed'), 'accuracy_goal_below'))
    tests.append((accuracy_goal_status(54.6, 55.0) != 'near', 'rounded_equal_near'))
    fb2 = goal_feedback(False, '', metric='accuracy', battle_value=54.6, target=55.0)
    tests.append((u'мимо' in fb2.lower(), 'rounded_546_no_mimo'))
    tests.append((u'Почти выполнено' not in fb2 and u'Почти попал' not in fb2,
                  'rounded_546_near_wording'))
    return tests
