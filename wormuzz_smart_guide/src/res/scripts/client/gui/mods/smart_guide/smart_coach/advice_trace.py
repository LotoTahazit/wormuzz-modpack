# -*- coding: utf-8 -*-
"""Smart Coach — trace id и audit-счётчики за бой."""
from __future__ import print_function

from gui.mods.smart_guide import common

_counter = 0
_current = None
_stats = None


def _fresh_stats():
    return {
        'candidates_created': 0,
        'blocked_consistency': 0,
        'blocked_quality': 0,
        'selected': [],
        'no_advice_ticks': 0,
        'block_reasons': {},
    }


def _audit():
    try:
        from gui.mods.smart_guide.smart_coach import settings as sc_cfg
        return sc_cfg.battle_advice_audit() or sc_cfg.battle_trace_logging()
    except Exception:
        return False


def reset_battle():
    global _current, _stats
    emit_summary()
    _current = None
    _stats = _fresh_stats()


def trace_id():
    return _current


def trace_tag():
    if _current is None:
        return ''
    return 'trace=%s ' % _current


def begin_cycle(ctx):
    global _counter, _current, _stats
    if _stats is None:
        _stats = _fresh_stats()
    _counter += 1
    _current = _counter
    if _audit():
        live = (ctx.live if ctx else None) or {}
        bt = int(live.get('battle_elapsed', 0) or 0)
        cls = (live.get('class') or live.get('vehicle_class') or '?')
        common.log_info(
            '[SmartCoach][trace] id=%s start t=%s cls=%s' % (_current, bt, cls))
    return _current


def end_cycle(selected=None, reason='no_advice'):
    global _current
    if _audit() and _current is not None:
        if selected:
            common.log_info(
                '[SmartCoach][trace] id=%s selected=%s' % (_current, selected))
            record_selected(selected)
        else:
            common.log_info(
                '[SmartCoach][trace] id=%s no_advice reason=%s' % (
                    _current, reason))
            record_no_advice()
    _current = None


def record_candidates(n):
    if _stats is not None:
        _stats['candidates_created'] += int(n or 0)


def record_consistency_block(reason=None):
    if _stats is not None:
        _stats['blocked_consistency'] += 1
        if reason:
            _bump_reason(reason)


def record_quality_block(reason):
    if _stats is not None:
        _stats['blocked_quality'] += 1
        _bump_reason(reason or 'quality')


def record_selected(problem_id):
    if _stats is not None:
        _stats['selected'].append(problem_id or '?')


def record_no_advice():
    if _stats is not None:
        _stats['no_advice_ticks'] += 1
        _bump_reason('no_advice')


def _bump_reason(reason):
    if _stats is None or not reason:
        return
    br = _stats['block_reasons']
    br[reason] = br.get(reason, 0) + 1


def emit_summary():
    if not _audit() or _stats is None:
        return
    s = _stats
    if (s['candidates_created'] == 0 and s['no_advice_ticks'] == 0
            and not s['selected']):
        return
    common.log_info(
        '[SmartCoach][audit_summary] candidates_created=%d' % (
            s['candidates_created']))
    common.log_info(
        '[SmartCoach][audit_summary] blocked_consistency=%d' % (
            s['blocked_consistency']))
    common.log_info(
        '[SmartCoach][audit_summary] blocked_quality=%d' % (
            s['blocked_quality']))
    sel = u','.join(s['selected'][:12]) if s['selected'] else u'none'
    common.log_info('[SmartCoach][audit_summary] selected=%s' % sel)
    common.log_info(
        '[SmartCoach][audit_summary] no_advice_ticks=%d' % s['no_advice_ticks'])
    top = sorted(s['block_reasons'].iteritems(), key=lambda x: -x[1])[:5]
    parts = [u'%s:%d' % (k, v) for k, v in top]
    common.log_info(
        '[SmartCoach][audit_summary] top_block_reasons=%s' % (
            u','.join(parts) if parts else u'none'))
    top_sel = {}
    for pid in s['selected']:
        top_sel[pid] = top_sel.get(pid, 0) + 1
    top2 = sorted(top_sel.iteritems(), key=lambda x: -x[1])[:5]
    sparts = [u'%s:%d' % (k, v) for k, v in top2]
    common.log_info(
        '[SmartCoach][audit_summary] top_selected_ids=%s' % (
            u','.join(sparts) if sparts else u'none'))
