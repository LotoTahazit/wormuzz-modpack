# -*- coding: utf-8 -*-
"""Smart Coach — генератор текстов по problem_id (v0.9.1)."""
from __future__ import print_function

from gui.mods.smart_guide import common
from gui.mods.smart_guide.smart_coach.rule_context import PHASE_BATTLE, PHASE_POST
from gui.mods.smart_guide.smart_coach.rule_result import RuleResult

# problem_id → hints_phrases.POOLS ключ (бридж к 250+ фразам)
_PROBLEM_TO_POOL = {
    'high_risk':              'spot',
    'stale_position':         'stale',
    'idle_too_long':          'no_dmg',
    'low_hp':                 'lowhp',
    'low_hp_alone':           'lowhp',
    'early_aggression':       'tac_early',
    'alone_on_flank':         'situ_alone',
    'passive_heavy':          'ht_nodmg',
    'aggressive_td':          'td_lit',
    'no_support':             'situ_blind',
    'blind_damage':           'situ_blind',
}

# (problem_id, tank_class) → пул (более специфичный override)
_PROBLEM_CLASS_POOL = {
    ('low_hp', 'spg'):         'spg_lowhp',
    ('low_hp', 'td'):          'td_lowhp',
    ('low_hp', 'ht'):          'ht_lowhp',
    ('low_hp_alone', 'lt'):    'situ_alone_lt',
    ('low_hp_alone', 'td'):    'situ_alone_td',
    ('stale_position', 'td'):  'td_static',
    ('stale_position', 'spg'): 'spg_static',
    ('idle_too_long', 'lt'):   'lt_nodmg',
    ('idle_too_long', 'ht'):   'ht_nodmg',
    ('idle_too_long', 'td'):   'td_nodmg',
    ('idle_too_long', 'spg'):  'spg_nodmg',
    ('high_risk', 'td'):       'td_lit',
    ('high_risk', 'ht'):       'ht_lit',
    ('high_risk', 'spg'):      'spg_lit',
    ('alone_on_flank', 'lt'):  'situ_alone_lt',
    ('alone_on_flank', 'td'):  'situ_alone_td',
    ('alone_on_flank', 'ht'):  'ht_alone',
    ('alone_on_flank', 'spg'): 'situ_alone_spg',
    ('no_support', 'ht'):      'ht_blind',
    ('no_support', 'lt'):      'situ_blind_lt',
    ('no_support', 'td'):      'situ_blind_td',
    ('no_support', 'spg'):     'situ_blind_spg',
    ('blind_damage', 'ht'):    'ht_blind',
    ('blind_damage', 'lt'):    'situ_blind_lt',
    ('blind_damage', 'td'):    'situ_blind_td',
    ('blind_damage', 'spg'):   'situ_blind_spg',
    ('passive_heavy', 'ht'):   'ht_nodmg',
    ('aggressive_td', 'td'):   'td_lit',
}

# Без засвета — пулы без «палят / просчитали / контрбатарея» (см. advice_consistency._UNLIT_POOL)

# Слова, недопустимые в совете, если игрок НЕ в засвете (fallback в advice_consistency)
_LIT_ONLY_WORDS = (
    u'палят', u'навод', u'просчит', u'вычисл', u'контрбатар',
    u'прицелил', u'считает', u'на мушке', u'нащупали', u'сожгли',
)

# problem_id → canonical (rule engine ids)
_ALIASES = {
    'low_hp_exposure': 'low_hp',
    'alone_push': 'low_hp_alone',
    'blind_damage': 'no_support',
    'spotted_exposed': 'high_risk',
    'reload_exposed': 'high_risk',
    'early_death_trend': 'postbattle_early_death',
    'low_damage_trend': 'postbattle_low_damage',
    'no_flank_change': 'idle_too_long',
    'low_accuracy_trend': 'low_accuracy',
    'progress_up': 'postbattle_progress_good',
    'progress_down': 'postbattle_progress_bad',
    'ctx_agg_td': 'aggressive_td',
    'ctx_passive_ht': 'passive_heavy',
    'ctx_mob_ht': 'alone_on_flank',
    'ctx_risk_td': 'high_risk',
}

ADVICE_TEMPLATES = {
    'low_hp': {
        'battle': (
            u'Мало HP — hull down или откат, не держите линию.',
            u'Критично мало прочности — смените угол, не танкуйте.',
            u'Низкий запас HP — играйте от укрытия, не разменивайтесь.',
            u'Прочность на нуле — один выстрел решит исход, уйдите за угол.',
            u'Мало HP — не пикайте даже на перезарядке врага.',
        ),
        'class': {
            'spg': (
                u'Мало HP на арте — смените куст, контрбатарея.',
            ),
        },
    },
    'low_hp_alone': {
        'battle': (
            u'Мало HP и слабая поддержка — не принимайте размен.',
            u'Вы остались почти без союзников. Лучше сохранить HP.',
            u'Сейчас опасный момент: мало прочности и слабая поддержка.',
            u'Один на линии при низком HP — откат к стае.',
            u'Слабое HP, никого рядом — оставайтесь в тени, ждите союзников.',
            u'Без поддержки и без прочности — не ваш момент для пика.',
            u'Отступите: HP не хватит на размен, а союзников нет.',
            u'Последние HP ценнее одного выстрела — уйдите, живите дольше.',
        ),
        'class': {
            'lt': (
                u'ЛТ один и в свете — уходи, не дуэль.',
                u'Соло ЛТ — сбрось контакт, живи для света команды.',
                u'ЛТ с низким HP — не геройствуй, ты нужен живым для разведки.',
            ),
            'td': (
                u'ПТ один — куст без прикрытия опасен.',
                u'Соло ПТ — враг зайдёт с фланга, смени сектор.',
                u'ПТ с малым HP в одиночестве — меняй позицию, не стой.',
            ),
        },
    },
    'early_aggression': {
        'battle': (
            u'Первые минуты лучше сыграть осторожнее.',
            u'Начало боя — не пикай, займи позицию с обзором.',
            u'Старт — не лезь в лоб, ищи куст или холм.',
            u'Ранний этап — информация важнее урона.',
            u'Первые 90 секунд: разведайте расклад, потом атака.',
        ),
    },
    'alone_on_flank': {
        'battle': (
            u'Один на фланге — откат к массе союзников.',
            u'Без союзников рядом — не держите угол.',
            u'Соло на линии — сведитесь с командой.',
            u'Никого в радиусе — фланг опасен.',
            u'Один против нескольких — смените направление, не геройствуйте.',
            u'Фланг пустой — враги зайдут с двух сторон, уходите.',
        ),
        'class': {
            'mt': (
                u'СТ один — к линии своих, не соло-пуш.',
                u'Средний без поддержки — не ваша роль вести фланг в одиночку.',
            ),
            'ht': (
                u'Тяж один — не танкуй линию без поддержки.',
                u'Тяжёлый соло — без фокусировки союзников теряете HP впустую.',
            ),
        },
    },
    'stale_position': {
        'battle': (
            u'Долго на точке — смените угол для прострела.',
            u'Застой — сместитесь, даже на 20 м.',
            u'Одна позиция долго — ищите другой сектор обстрела.',
            u'Статика — позиция не даёт угол, смените его.',
            u'На одном месте слишком долго — бой ушёл, подтянитесь.',
            u'Смените позицию: 15 метров в сторону открывают новый прострел.',
        ),
    },
    'no_support': {
        'battle': (
            u'Урон без света — смените позицию, вас простреливают.',
            u'Бьют без засвета — смените сектор.',
            u'Слепой урон — враг нащупал ваш сектор.',
            u'Не светят, но попадают — уходите с линии.',
            u'Вас читают по звуку или сплеш — смените угол немедленно.',
            u'Урон без засвета означает: враг знает точку — покиньте её.',
        ),
    },
    'high_risk': {
        'battle': (
            u'Вас светят — уход за укрытие, не стойте на месте.',
            u'Перезарядка в свете — откат за укрытие.',
            u'Высокий риск на линии — играйте от сейфа.',
            u'ПТ на линии без куста — откат, не размен.',
            u'Вы в прямой видимости нескольких врагов — за укрытие сейчас.',
            u'Открыты со стороны нескольких угроз — откат приоритетнее выстрела.',
            u'Свет + перезарядка = верная смерть, уходите за угол.',
            u'Слишком много стволов смотрят в вашу сторону — прикройтесь.',
        ),
    },
    'passive_heavy': {
        'battle': (
            u'Слишком пассивно для тяжа — пушьте с союзниками.',
            u'Тяж может держать линию — поддержите атаку.',
            u'Тяжёлый танк — ваша броня создаёт давление, используйте это.',
            u'Тяж в позиции ожидания теряет ценность — давите фланг совместно.',
        ),
        'postbattle': (
            u'На тяже мало давления — ищите прострел с союзниками.',
            u'Тяжёлый слишком пассивен: ищите угол давления с поддержкой.',
        ),
    },
    'aggressive_td': {
        'battle': (
            u'Слишком агрессивно для ПТ — вторая линия и куст.',
            u'ПТ на линии — откат за укрытие, не размен.',
            u'ПТ выигрывает из куста, а не из открытого боя — назад.',
            u'Агрессивный ПТ теряет главное преимущество — скрытность.',
        ),
        'postbattle': (
            u'ПТ играет слишком рискованно — больше куста и отката.',
            u'Прострел из укрытия эффективнее для ПТ, чем открытый бой.',
        ),
    },
    'low_accuracy': {
        'battle': (
            u'Промахи подряд — смените дистанцию или цель.',
            u'Низкая точность в бою — цельтесь в слабые зоны.',
            u'Много промахов — подождите полного сведения перед выстрелом.',
            u'Точность падает — уменьшите дистанцию или бейте в корпус.',
        ),
        'postbattle': (
            u'Низкая точность — цельтесь в слабые зоны и не спешите.',
            u'Много промахов — стреляйте на сближении или в корпус.',
            u'Точность можно поднять одним правилом: сводитесь до конца.',
            u'Промахи дорого стоят — лишний секунд сведения часто окупается.',
        ),
    },
    'idle_too_long': {
        'battle': (
            u'Долго без урона — смените сектор или идите к свету.',
            u'Позиция мёртвая — бой ушёл, смените линию.',
            u'Нет активности — проверьте миникарту.',
            u'Бой ушёл в другую сторону — перебегайте, пока ещё не поздно.',
            u'Простой позиции — сигнал смотреть карту и менять направление.',
            u'Без выстрелов уже долго — позиция не работает, время двигаться.',
        ),
        'postbattle': (
            u'Мало перемещений по карте — смените направление в следующем бою.',
            u'Бой часто уходит без вас — следите за миникартой в начале.',
            u'Много простоя — попробуйте выбирать более активную позицию.',
        ),
    },
    'postbattle_early_death': {
        'postbattle': (
            u'Попробуйте первые 2 минуты играть осторожнее.',
            u'Частые ранние смерти — не пикайте без информации.',
            u'Сначала дождитесь расклада по флангам.',
            u'Ранняя гибель — сигнал: позиция или темп старта выбраны неверно.',
            u'Первые 90 сек: ваша цель — занять позицию, а не нанести урон.',
            u'Не торопитесь: большинство ранних смертей — это спешка на старте.',
        ),
    },
    'postbattle_low_damage': {
        'postbattle': (
            u'Мало урона — ищите прострел, не размен в ноль.',
            u'Низкий урон — поддержите свет или смените фланг.',
            u'Мало дамага — позиция не давала прострел.',
            u'Урон растёт, когда позиция даёт угол без ответного огня — ищите такое место.',
            u'Меньше размен, больше прострелов из укрытия — вот где урон.',
            u'Попробуйте следующий бой начать с поиска угла, а не с контакта.',
        ),
    },
    'postbattle_progress_good': {
        'postbattle': (
            u'Вы стали играть заметно лучше. Продолжайте в том же духе.',
            u'Прогресс по метрикам — хороший тренд, закрепите стиль.',
            u'Метрики идут вверх — значит что-то делаете правильно, не меняйте.',
            u'Хорошая динамика последних боёв — зафиксируйте подход.',
        ),
    },
    'postbattle_progress_bad': {
        'postbattle': (
            u'Метрики просели — вернитесь к более осторожной игре.',
            u'Стало хуже по статистике — смените подход в следующих боях.',
            u'Динамика вниз — попробуйте вернуться к стилю, который работал.',
            u'Несколько слабых боёв подряд — пауза и смена тактики помогут.',
        ),
    },
}

_FALLBACK = u'Совет: оцените позицию и миникарту.'

_last_pick = {}
_repeat_counter = {}
_last_loaded = [False]
_templates_logged = False
_self_checked = False


def _ensure_loaded():
    if _last_loaded[0]:
        return
    _last_loaded[0] = True
    try:
        from gui.mods.smart_guide.smart_coach import storage
        saved_pick = storage.get_meta('last_pick') or {}
        _last_pick.update(saved_pick)
        saved_counts = storage.get_meta('repeat_counts') or {}
        _repeat_counter.update(saved_counts)
    except Exception:
        pass


def save_advice_state():
    try:
        from gui.mods.smart_guide.smart_coach import storage
        storage.set_meta('last_pick', dict(_last_pick))
        storage.set_meta('repeat_counts', dict(_repeat_counter))
    except Exception:
        pass


def _dna_suffix(problem_id, dna):
    if not dna:
        return u''
    agg = int(dna.get('aggression', 0))
    risk = int(dna.get('risk', 0))
    caut = int(dna.get('caution', 0))
    mob = int(dna.get('mobility', 0))
    acc = int(dna.get('accuracy', 0))
    team = int(dna.get('teamplay', 0))

    if problem_id in ('low_hp', 'low_hp_alone', 'high_risk'):
        if agg > 68:
            return u' [агрессия %d%% — сложнее остановиться, но сейчас это необходимо]' % agg
        if risk > 70:
            return u' [риск в ДНК %d%% — профиль тянет вперёд, сопротивляйтесь]' % risk
    if problem_id in ('stale_position', 'idle_too_long'):
        if caut > 68:
            return u' [осторожность %d%% — но статика здесь работает против вас]' % caut
        if mob < 35:
            return u' [мобильность %d%% — небольшой сдвиг на 15 м уже меняет угол]' % mob
    if problem_id in ('aggressive_td', 'ctx_agg_td', 'ctx_risk_td'):
        if agg > 60:
            return u' [агрессия %d%% — ПТ требует противоположного]' % agg
        if risk > 65:
            return u' [риск %d%% — ПТ это не средний танк, держитесь куста]' % risk
    if problem_id in ('passive_heavy', 'ctx_passive_ht'):
        if caut > 65:
            return u' [осторожность %d%% — тяж выигрывает именно от давления]' % caut
    if problem_id in ('low_accuracy', 'postbattle_low_damage'):
        if acc < 50:
            return u' [точность %d%% — лишняя секунда сведения часто окупается]' % acc
    if problem_id == 'alone_on_flank':
        if agg > 60 and mob > 55:
            return u' [агрессия %d%% + мобильность %d%% без поддержки — соло не окупается]' % (agg, mob)
    if problem_id == 'postbattle_early_death':
        if agg > 65 and risk > 60:
            return u' [агрессия %d%% + риск %d%% — системная причина, не случайность]' % (agg, risk)
    if problem_id == 'no_support':
        if team < 35:
            return u' [командность %d%% — держитесь ближе к союзникам, чтобы получать свет]' % team
    return u''


def _bump_repeat(pid):
    _repeat_counter[pid] = _repeat_counter.get(pid, 0) + 1
    for k in list(_repeat_counter.keys()):
        if k != pid:
            _repeat_counter[k] = 0
    return _repeat_counter[pid]


def _escalate_suffix(repeat):
    if repeat >= 5:
        return u' [%d-й раз подряд — нужна смена тактики, а не ситуации]' % repeat
    if repeat >= 3:
        return u' [%d-й раз подряд — попробуйте другой подход]' % repeat
    return u''


_POOL_REJECT_WORDS = (u'кбс', u'заглушка', u'placeholder', u'[debug', u'[todo', u'[test')


def _to_unicode_safe(text):
    """Python 2.7: безопасно приводит str/unicode к unicode, чтобы ord(c) работал правильно.

    Latin-1 fallback намеренно убран: не-UTF-8 байты — это мусор, они должны отклоняться.
    """
    if text is None:
        return None, 'empty'
    if isinstance(text, unicode):
        return text, None
    if isinstance(text, str):
        try:
            return text.decode('utf-8'), None
        except Exception:
            return None, 'decode_error'
    try:
        return unicode(text), None
    except Exception:
        return None, 'decode_error'


def _pool_reject_reason(text):
    """Возвращает строку-причину если фраза не прошла санитар, иначе None.

    Сначала безопасно приводит к unicode, затем проверяет содержимое.
    """
    u, err = _to_unicode_safe(text)
    if u is None:
        return err or 'empty'
    t = u.strip()
    if len(t) < 5:
        return 'too_short'
    if len(t) > 120:
        return 'too_long'
    tl = t.lower()
    if u'�' in tl:
        return 'bad_unicode'
    for bad in _POOL_REJECT_WORDS:
        if bad in tl:
            return 'forbidden_word'
    for c in t:
        o = ord(c)
        if o == 0:
            return 'null_byte'
        if o < 32 and o not in (9, 10, 13):  # allow tab, LF, CR
            return 'control_char'
        if o in (0x00FE, 0x00FF):
            return 'bad_latin1_marker'
        if 0x2600 <= o <= 0x27BF:
            return 'emoji'
        if o >= 0xD800:
            return 'emoji'
    return None


def _debug_mode():
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        return sc_cfg.debug_rules()
    except Exception:
        return False


def _pick_from_pool(pool_key, dna, hp=30, n=1, t=30.0):
    """Выбирает фразу из hints_phrases.POOLS с DNA-смещением.

    Предпочитает фразы без format-спецификаторов.
    Возвращает None если пул пуст или все фразы не прошли санитар.
    """
    try:
        from gui.mods.smart_guide.hints_phrases import POOLS
        pool = POOLS.get(pool_key, ())
    except Exception:
        return None
    if not pool:
        return None
    cache_key = 'pool:' + pool_key
    last = _last_pick.get(cache_key)
    dbg = _debug_mode()
    clean = []
    all_ok = []
    for ph in pool:
        reason = _pool_reject_reason(ph)
        if reason is not None:
            if dbg:
                common.info('[SmartCoach][advice] phrase rejected pool=%s reason=%s text_len=%d' % (
                    pool_key, reason, len(ph) if ph else 0))
            continue
        ph_u, _ = _to_unicode_safe(ph)
        if ph_u is None:
            continue
        all_ok.append(ph_u)
        if u'%(' not in ph_u:
            clean.append(ph_u)
    candidates = clean if clean else all_ok
    if not candidates:
        if dbg:
            common.info('[SmartCoach][advice] pool=%s all phrases rejected, fallback to templates' % pool_key)
        return None
    if last and len(candidates) > 1:
        candidates = [ph for ph in candidates if ph != last] or candidates
    # ротация по счётчику показов, не фиксированный DNA-индекс (он всегда один)
    n_shown = int(_repeat_counter.get(cache_key, 0) or 0)
    idx = n_shown % len(candidates)
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        if not sc_cfg.hard_stabilize() and dna:
            agg = int(dna.get('aggression', 50) or 50)
            idx = (idx + agg // 17) % len(candidates)
    except Exception:
        pass
    raw = candidates[idx]
    _repeat_counter[cache_key] = n_shown + 1
    try:
        txt = raw % {'d': 0, 'n': n, 't': t, 'hp': hp}
    except Exception:
        txt = raw
    if _pool_reject_reason(txt) is not None:
        return None
    _last_pick[cache_key] = raw
    if dbg:
        common.info('[SmartCoach][advice] pool=%s selected phrase (dna_idx=%d)' % (pool_key, idx))
    return txt


def _resolve_pool_key(pid, tank_class, live):
    try:
        from gui.mods.smart_guide.smart_coach import advice_consistency
        return advice_consistency.resolve_pool_key(
            pid, tank_class, advice_consistency.snapshot_from_live(live, tank_class))
    except Exception:
        return _PROBLEM_CLASS_POOL.get((pid, tank_class)) or _PROBLEM_TO_POOL.get(pid)


def _lit_consistent(text, live, tank_class=None):
    try:
        from gui.mods.smart_guide.smart_coach import advice_consistency
        snap = advice_consistency.snapshot_from_live(live, tank_class)
        return advice_consistency.sanitize_text(text, snap)
    except Exception:
        return text


def _phase_key(ctx):
    if not ctx:
        return 'battle'
    if ctx.phase == PHASE_POST:
        return 'postbattle'
    return 'battle'


def _pool_for(problem_id, ctx):
    block = ADVICE_TEMPLATES.get(problem_id)
    if not block:
        return ()
    pk = _phase_key(ctx)
    pool = list(block.get(pk) or block.get('battle') or ())
    cls = ctx.tank_class if ctx else None
    if cls:
        cpool = (block.get('class') or {}).get(cls) or ()
        if cpool:
            pool = list(cpool) + pool
    return tuple(pool)


def _dna_index(pool, ctx):
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        if sc_cfg.hard_stabilize():
            return 0
    except Exception:
        pass
    dna = ctx.dna if ctx else {}
    if not dna:
        return 0
    agg = int(dna.get('aggression', 50))
    caution = int(dna.get('caution', 50))
    risk = int(dna.get('risk', 50))
    base = (agg + caution + risk) % max(len(pool), 1)
    if agg > 65:
        base = (base + 1) % len(pool)
    if caution > 65:
        base = (base + len(pool) - 1) % len(pool)
    return base


def get_advice(problem_id, context, recent_log=None):
    _ensure_loaded()
    pid = _ALIASES.get(problem_id, problem_id)
    dna = context.dna if context else {}
    tank_class = context.tank_class if context else None
    live = context.live if context else {}
    hp = int(live.get('hp_pct', live.get('hp_percent', 30)))
    n_spotted = int(live.get('spotted_enemies', 1))
    elapsed = float(live.get('battle_elapsed', 30.0))
    is_post = (context.phase == PHASE_POST) if context else False
    lit = bool(live.get('lit', False))

    # In-battle: сначала пробуем бридж к hints_phrases.POOLS (250+ фраз, DNA-смещение)
    msg = None
    if not is_post:
        pool_key = _resolve_pool_key(pid, tank_class, live)
        if pool_key:
            msg = _pick_from_pool(pool_key, dna, hp=hp, n=n_spotted, t=elapsed)
            msg = _lit_consistent(msg, live, tank_class)

    if not msg:
        pool = _pool_for(pid, context)
        if not pool:
            common.info('[SmartCoach][advice] missing template for problem_id=%s' % problem_id)
            return _FALLBACK
        last = _last_pick.get(pid)
        if recent_log and isinstance(recent_log, dict):
            last = recent_log.get(pid) or last
        candidates = list(pool)
        if last and len(candidates) > 1:
            filtered = [t for t in candidates if t != last]
            if filtered:
                candidates = filtered
        idx = _dna_index(candidates, context)
        msg = candidates[idx % len(candidates)]
        _last_pick[pid] = msg

    if not is_post:
        msg = _lit_consistent(msg, live, tank_class)
        if not msg:
            msg = _FALLBACK
        _bump_repeat(pid)
        return msg
    suffix = _dna_suffix(pid, dna)
    repeat = _bump_repeat(pid)
    esc = _escalate_suffix(repeat)
    return msg + suffix + esc


def _count_templates():
    n_ids = len(ADVICE_TEMPLATES)
    n_tpl = 0
    for block in ADVICE_TEMPLATES.values():
        for key in ('battle', 'postbattle'):
            n_tpl += len(block.get(key) or ())
        for cpool in (block.get('class') or {}).values():
            n_tpl += len(cpool)
    return n_ids, n_tpl


def log_templates_loaded():
    global _templates_logged
    if _templates_logged:
        return
    _templates_logged = True
    n_ids, n_tpl = _count_templates()
    common.info('[SmartCoach] v0.9.7 advice templates loaded: %d problem_ids, %d templates' % (
        n_ids, n_tpl))


def run_smoke_log():
    global _self_checked
    if _self_checked:
        return
    _self_checked = True
    from gui.mods.smart_guide.smart_coach.rule_context import RuleContext
    saved = dict(_last_pick)
    _last_pick.clear()
    ctx_b = RuleContext(phase=PHASE_BATTLE, tank_class='mt', dna={'aggression': 70})
    ctx_p = RuleContext(phase=PHASE_POST, dna={'caution': 55})
    a = get_advice('low_hp_alone', ctx_b)
    b = get_advice('low_hp_alone', ctx_b)
    c = get_advice('postbattle_early_death', ctx_p)
    d = get_advice('unknown_problem_xyz', ctx_b)
    if a and a != b:
        common.info('[SmartCoach][advice] smoke low_hp_alone ok')
    if c:
        common.info('[SmartCoach][advice] smoke postbattle_early_death ok')
    if d:
        common.info('[SmartCoach][advice] smoke fallback ok')
    _last_pick.clear()
    _last_pick.update(saved)


def generate(problem, ctx, confidence, reasons, score, rule_id, **opts):
    from gui.mods.smart_guide.smart_coach import advice_consistency
    snap = advice_consistency.snapshot(ctx)
    if ctx.phase == PHASE_BATTLE:
        ok, reason = advice_consistency.coherent(problem, rule_id, snap)
        if not ok:
            advice_consistency.log_consistency(rule_id, problem, snap, False, reason)
            return RuleResult(
                u'', 0, reasons=reasons, score=score, rule_id=rule_id,
                problem=problem, **opts)
        card = None
        try:
            from gui.mods.smart_guide.smart_coach import coach_cards
            card = coach_cards.build(rule_id, problem, ctx)
            msg = card['text']
            c = coach_cards.summary_ctx(ctx)
            common.log_info(
                '[SmartCoach][coach] id=%s reason=%s time=%s role=%s action=%s lit=%s' % (
                    rule_id or problem,
                    card['reason'],
                    c['battle_time'],
                    c['role'],
                    card['action'],
                    'true' if c.get('is_spotted') else 'false'))
        except Exception as ex:
            common.info('[SmartCoach][coach] card fallback id=%s error=%s' % (
                rule_id or problem, unicode(ex)))
            msg = get_advice(problem, ctx)
        msg = advice_consistency.finalize_battle_text(
            msg, problem, rule_id, snap, confidence=confidence,
            card_id=card.get('card_id') if card else None,
            action=card.get('action') if card else None)
    else:
        msg = get_advice(problem, ctx)
    return RuleResult(
        msg, confidence, reasons=reasons, score=score, rule_id=rule_id,
        problem=problem, **opts)
