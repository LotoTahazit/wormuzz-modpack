# -*- coding: utf-8 -*-
"""Smart Coach — полировка post-battle текста для UI (без emoji, CP1251-safe)."""
from __future__ import print_function

from gui.mods.smart_guide import common
from gui.mods.smart_guide.smart_coach import voice

_TIER_ROMAN = (
    u'I', u'II', u'III', u'IV', u'V', u'VI', u'VII', u'VIII', u'IX', u'X', u'XI',
)
_STRIP_CHARS = (
    u'\ufeff', u'\ufffd', u'\u2022', u'\u2713', u'\u2714',
)
_MAX_UI = 900
_MAX_DEBUG = 1800
_polish_logged = False


def _log_polish_once():
    global _polish_logged
    if _polish_logged:
        return
    _polish_logged = True
    common.log_info('[SmartCoach] postbattle text polish enabled')


def tier_roman(tier):
    try:
        t = int(tier)
        if 1 <= t <= len(_TIER_ROMAN):
            return _TIER_ROMAN[t - 1]
    except Exception:
        pass
    return u'%d ур.' % tier


def sanitize(text):
    if not text:
        return u''
    s = text
    for ch in _STRIP_CHARS:
        s = s.replace(ch, u'')
    for bad in (u'\U0001f4ca', u'\U0001f9ec', u'\u26a1', u'\U0001f4a1'):
        s = s.replace(bad, u'')
    out = []
    for ch in s:
        o = ord(ch)
        if o > 0xFFFF:
            continue
        if 0x1F300 <= o <= 0x1FAFF or 0x2600 <= o <= 0x27BF:
            continue
        out.append(ch)
    return u''.join(out).strip()


def _debug_mode():
    try:
        from gui.mods.smart_guide.smart_coach import settings
        return settings.debug_rules()
    except Exception:
        return False


def _status(br):
    if br.get('survived'):
        return u'выжил'
    return u'уничтожен'


def _header(name, tier, br, empty=False):
    if empty:
        return u'Разбор · %s %s · бой завершён (цифры подтянутся в ангаре)' % (
            name, tier_roman(tier))
    return u'Разбор · %s %s · %d урона, %d фраг, %s' % (
        name, tier_roman(tier), br.get('dmg', 0), br.get('frags', 0), _status(br))


def _tip_kind(text):
    low = text.lower()
    if u'пробит' in low:
        return 'pierce'
    if any(x in low for x in (
            u'погиб', u'коротк', u'0 актив', u'не держал', u'не участв',
            u'не стрелял', u'мало урона и мало', u'слишком коротк')):
        return 'main'
    return 'action'


def _split_coach2(coach2):
    coach2 = sanitize(coach2 or u'')
    if not coach2:
        return u'', u''
    lines = [ln.strip() for ln in coach2.split(u'\n') if ln.strip()]
    footer = []
    body = []
    for ln in lines:
        # профиль/ДНК/рейтинг/цели — всегда в UI; остальное (debug-цифры) в body
        if (u'Smart Coach обучается' in ln or u'Личный тренер:' in ln
                or u'базовый разбор' in ln or u'ДНК' in ln
                or u'Профиль:' in ln or u'до первых выводов' in ln
                or u'боёв до' in ln or ln.startswith(u'Цель ')
                or u'Рейтинг' in ln or u'Динамика:' in ln
                or u'Совет по классу:' in ln or u'История:' in ln
                or ln.startswith(u'- ') or u'[' in ln and u']' in ln
                or u'Тактика ' in ln or u'Следующая цель' in ln
                or u'Причина смерти:' in ln):
            footer.append(ln)
        else:
            body.append(ln)
    return u'\n'.join(body), u'\n'.join(footer)


def _trim(text, limit):
    if len(text) <= limit:
        return text, False
    blocks = text.split(u'\n\n')
    out = [blocks[0]]
    used = len(blocks[0])
    for blk in blocks[1:]:
        if used + len(blk) + 2 > limit:
            break
        out.append(blk)
        used += len(blk) + 2
    if len(out) < len(blocks):
        out.append(u'Подробности — в python.log.')
    return u'\n\n'.join(out), True


def build(name, tier, br, tips, coach2=None, empty=False, cls=None, ctx=None):
    _log_polish_once()
    debug = _debug_mode()
    tips = [sanitize(t) for t in (tips or []) if t and t.strip()]
    coach_body, coach_footer = _split_coach2(coach2)

    # классифицируем советы, берём ОДИН главный
    main = pierce = action = None
    rest = []
    for t in tips:
        k = _tip_kind(t)
        if k == 'main' and main is None:
            main = t
        elif k == 'pierce' and pierce is None:
            pierce = t
        elif k == 'action' and action is None:
            action = t
        else:
            rest.append(t)
    # opener уже проговаривает «что случилось» -> в совет берём action (что делать),
    # потом main, потом остальное
    top_tip = action or main or (rest[0] if rest else None) or pierce

    lines = []
    if empty:
        lines.append(_header(name, tier, br, empty=True))
    else:
        # 1) живая реакция напарника на бой (с памятью о прошлых боях)
        lines.append(voice.opener(br, cls, ctx))
        # 2) один совет — что подкрутить
        if top_tip:
            lines.extend([u'', voice.tip_lead(), top_tip])
        # 3) подбадривание
        lines.extend([u'', voice.closer(br, ctx)])

    # профиль/ДНК/рейтинг после 50+ боёв — всегда (раньше уходило только в debug)
    if coach_footer:
        lines.extend([u'', coach_footer])
    if coach_body:
        lines.extend([u'', coach_body])

    # пробития — только в debug
    if debug and pierce and pierce is not top_tip:
        lines.extend([u'', u'Пробития:', pierce])

    text = sanitize(u'\n'.join(lines))
    limit = _MAX_DEBUG if debug else _MAX_UI
    text, trimmed = _trim(text, limit)
    if trimmed:
        common.log_info('[SmartCoach] postbattle text trimmed for UI')
    common.log_info('[SmartCoach] postbattle text len=%d' % len(text))
    return text
