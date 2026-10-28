# -*- coding: utf-8 -*-
"""Smart Coach — вывод разбора (Hangar UI) через Engine."""
from __future__ import print_function

from gui.mods.smart_guide.smart_coach import api, coach_runtime, dna_profile, history

_DEATH_LABELS = {
    'no_support': u'Остались без поддержки',
    'repeek': u'Повторный выезд',
    'overextend': u'Переоценили позицию',
}

# Ступени раскрытия профиля (число сохранённых боёв)
_TIER_FIRST = 20      # первые выводы после боя
_TIER_BASIC = 50      # ДНК, рейтинг, динамика
_TIER_CONFIDENT = 100 # история по танку/карте
_TIER_FULL = 200      # полный профиль + глубокий совет по ДНК

_PROGRESS_LABELS = (
    ('damage', u'Урон'),
    ('survival', u'Выживание'),
    ('accuracy', u'Точность'),
    ('assist', u'Ассист'),
)


def _format_progress(progress):
    if not progress:
        return None
    parts = []
    for key, label in _PROGRESS_LABELS:
        v = progress.get(key)
        if v is None:
            continue
        if abs(v) >= 3.0:
            sign = u'+' if v >= 0 else u''
            parts.append(u'%s %s%.0f%%' % (label, sign, v))
    if not parts:
        return None
    return u'Динамика: ' + u', '.join(parts)


def _goal_feedback():
    try:
        from gui.mods.smart_guide.smart_coach import storage
        result = storage.get_meta('prev_goal_result')
        if not result:
            return None, None
        storage.set_meta('prev_goal_result', None)
        achieved = result.get('achieved', False)
        text = result.get('text', u'')
        if not text and not result.get('metric'):
            return None, None
        try:
            from gui.mods.smart_guide.smart_coach import voice
            fb = voice.goal_feedback(
                achieved, text,
                metric=result.get('metric'),
                battle_value=result.get('battle_value'),
                target=result.get('target'))
            return achieved, fb
        except Exception:
            if achieved:
                return True, u'Цель выполнена: ' + text
            return False, u'Цель не выполнена: ' + text
    except Exception:
        return None, None


def _tank_mismatch_note(dna, tank_class, n):
    if not dna or not tank_class or n < _TIER_BASIC:
        return None
    try:
        note = dna_profile.tank_mismatch(dna, tank_class)
    except Exception:
        return None
    return note or None


def _queue_hangar_card(goal_fb, prog_line, mismatch, n, goal_achieved=None):
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        if sc_cfg.hard_stabilize():
            return
    except Exception:
        pass
    parts = []
    if goal_fb:
        ok = bool(goal_achieved)
        parts.append((u'[+] ' if ok else u'[-] ') + goal_fb)
    if prog_line and n >= _TIER_BASIC:
        parts.append(prog_line)
    if mismatch:
        parts.append(u'Совет: ' + mismatch)
    if not parts:
        return
    try:
        from gui.mods.smart_guide.smart_coach import ui_delivery, storage
        from gui.mods.smart_guide import common
        bc = storage.battle_count()
        card = (u'Личный тренер [%d боёв]\n' % bc) + u'\n'.join(parts)

        def _do_queue():
            try:
                # 1. Только если игрок в ангаре
                if not common.in_lobby():
                    common.log_info('[SmartCoach][session] hangar card skipped reason=not_hangar')
                    return
                # 2. Стале-проверка: если сыграли ещё бой — карточка устарела
                try:
                    if storage.battle_count() != bc:
                        common.log_info('[SmartCoach][session] hangar card skipped reason=stale_battle')
                        return
                except Exception:
                    pass
                # 3. Настройки: если выключен анализ или мод вообще
                try:
                    from gui.mods.smart_guide.smart_coach import settings as sc_cfg
                    if not sc_cfg.enabled() or not sc_cfg.postbattle_analysis():
                        return
                except Exception:
                    pass
                ui_delivery.queue_hangar_notice(card)
                common.log_info('[SmartCoach][session] hangar card shown battles=%d' % bc)
            except Exception:
                pass

        # Показываем через 9с — после основного post-battle разбора (3с, задержка ~10с)
        try:
            import BigWorld
            BigWorld.callback(9.0, _do_queue)
            common.log_info('[SmartCoach][session] hangar card queued battles=%d' % bc)
        except Exception:
            _do_queue()
    except Exception:
        pass


def _death_breakdown(battles, n=30):
    chunk = [b for b in battles[-n:] if not b.get('alive')]
    if not chunk:
        return None
    causes = {}
    for b in chunk:
        c = b.get('deathCause') or 'unknown'
        causes[c] = causes.get(c, 0) + 1
    total = float(len(chunk))
    lines = []
    for key, label in _DEATH_LABELS.iteritems():
        if key in causes:
            lines.append(u'%d%% — %s' % (int(causes[key] * 100.0 / total), label))
    return lines[:3] if lines else None


def _profile_progress(n):
    """Лестница уверенности: 20 → 50 → 100 → 200 боёв."""
    if n < _TIER_FIRST:
        return None
    if n < _TIER_BASIC:
        return u'Профиль: первые выводы · до базового %d боёв (50).' % (_TIER_BASIC - n)
    if n < _TIER_CONFIDENT:
        return u'Профиль: базовый · до уверенного %d боёв (100).' % (_TIER_CONFIDENT - n)
    if n < _TIER_FULL:
        return u'Профиль: уверенный · до полного %d боёв (200).' % (_TIER_FULL - n)
    return u'Профиль: полный (200+ боёв).'


def _dna_title(n):
    if n < _TIER_BASIC:
        return None
    if n < _TIER_CONFIDENT:
        return u'ДНК игрока (предварительно, %d боёв):' % n
    if n < _TIER_FULL:
        return u'ДНК игрока (уверенный профиль, %d боёв):' % n
    return u'ДНК игрока (полный профиль, 200+ боёв):'


def _metrics_window(n):
    if n < _TIER_BASIC:
        return None
    if n < _TIER_CONFIDENT:
        return 'last50'
    if n < _TIER_FULL:
        return 'last100'
    return 'overall'


def _max_rule_results(n):
    return 2 if n < _TIER_BASIC else 3


def post_battle_narrative(battles, last_battle):
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        if sc_cfg.hard_stabilize():
            return u''
    except Exception:
        pass
    lines = []
    n = len(battles)
    if n < _TIER_FIRST:
        lines.append(u'Личный тренер: %d/%d боёв до первых выводов.' % (n, _TIER_FIRST))
        lines.append(u'Дальше: %d -> %d -> %d -> %d боёв.' % (
            _TIER_FIRST, _TIER_BASIC, _TIER_CONFIDENT, _TIER_FULL))
        return u'\n'.join(lines)

    prog_status = _profile_progress(n)
    if prog_status:
        lines.append(prog_status)
        lines.append(u'')

    coach_runtime._check_prev_goal(last_battle)
    goal_achieved, goal_fb = _goal_feedback()
    if goal_fb:
        lines.append(goal_fb)
        lines.append(u'')

    results = coach_runtime.run_postbattle(last_battle, skip_prev_goal_check=True)
    for r in results[:_max_rule_results(n)]:
        lines.append(r.format_text())

    dna = None
    win = _metrics_window(n)
    if win and n >= _TIER_BASIC and api.is_cap_enabled('dna'):
        m = api.get_metrics(win)
        dna = dna_profile.compute(m)
        if dna:
            lines.append(u'')
            lines.extend(dna_profile.format_bars(dna, title=_dna_title(n)))

    mismatch = _tank_mismatch_note(dna, last_battle.get('class'), n)
    if mismatch:
        lines.append(u'')
        lines.append(u'Совет по классу: ' + mismatch)

    if n >= _TIER_BASIC:
        ratings = api.get_ratings(win or 'last50')
        if ratings:
            label = {u'last50': u'50', u'last100': u'100', u'overall': u'все'}.get(win, u'50')
            lines.append(u'')
            lines.append(u'Рейтинг wormuZZ (%s боёв):' % label)
            lines.append(u'Тактика %d · Выживание %d · Точность %d · Команда %d · Стабильность %d' % (
                ratings['tactics'], ratings['survival'], ratings['accuracy'],
                ratings['teamplay'], ratings['stability']))

    progress = api.get_progress()
    prog_line = _format_progress(progress)
    if prog_line and n >= _TIER_BASIC:
        lines.append(u'')
        lines.append(prog_line)

    if n >= _TIER_CONFIDENT and api.is_cap_enabled('tankHistory'):
        tline = history.format_tank_line(battles, last_battle.get('tank'))
        mline = history.format_map_line(battles, last_battle.get('map'))
        if tline or mline:
            lines.append(u'')
            lines.append(u'История:')
            if tline:
                lines.append(u'- ' + tline)
            if mline:
                lines.append(u'- ' + mline)

    if n >= _TIER_CONFIDENT:
        death = _death_breakdown(battles)
        if death and not last_battle.get('alive'):
            lines.append(u'')
            lines.append(u'Причина смерти:')
            lines.extend(death)

    if n >= _TIER_FULL and dna:
        deep = dna_profile.advice(dna)
        if deep:
            lines.append(u'')
            lines.append(deep)

    if results:
        lines.append(u'')
        lines.append(u'Следующая цель — %s.' % results[0].message.lower().rstrip(u'.'))

    _queue_hangar_card(goal_fb, prog_line, mismatch, n, goal_achieved)

    return u'\n'.join(lines)
