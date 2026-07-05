# -*- coding: utf-8 -*-
"""Offline Smart Coach audit report from python.log (py2.7)."""
from __future__ import print_function

import os
import re
import sys
from collections import Counter, defaultdict

_REPORT_NAME = 'smart_coach_audit_report.txt'
_SC_MARKER = '[SmartCoach]'

_EVIDENCE_FIELDS = (
    'lit', 'ever_lit', 'has_fireline', 'allies_near', 'enemies_near',
    'team_spot', 'fired_recently', 'shots_from_same_position',
    'enemy_spg_alive', 'hp_percent',
)

_TIME_RE = re.compile(r'(\d{2}:\d{2}:\d{2})')


def _decode(raw):
    if not raw:
        return u''
    try:
        return raw.decode('utf-8')
    except Exception:
        try:
            return raw.decode('cp1251')
        except Exception:
            return raw.decode('utf-8', 'replace')


def _read_lines(path):
    with open(path, 'rb') as f:
        text = _decode(f.read())
    return text.splitlines()


def _line_time(line):
    m = _TIME_RE.search(line)
    return m.group(1) if m else '?'


def _grab(line, key):
    m = re.search(r'(?:^|\s)' + re.escape(key) + r'=([^\s]+)', line)
    return m.group(1) if m else None


def _grab_rest(line, key):
    m = re.search(re.escape(key) + r'=(.+)$', line)
    return m.group(1).strip() if m else None


def _trace_from_line(line):
    t = _grab(line, 'trace')
    if t:
        return t
    if '[trace]' in line:
        return _grab(line, 'id')
    return None


def _fresh_battle():
    return {
        'traces': set(),
        'selected_count': 0,
        'no_advice_count': 0,
        'candidates_created': 0,
        'candidates_skipped': 0,
        'consistency_blocked': 0,
        'quality_blocked': 0,
        'arbiter_skipped': 0,
        'selected_by_id': Counter(),
        'selected_by_intent': Counter(),
        'selected_by_class': Counter(),
        'consistency_block_reasons': Counter(),
        'trigger_skip_reasons': Counter(),
        'quality_block_reasons': Counter(),
        'arbiter_skip_reasons': Counter(),
        'evidence_quality': defaultdict(lambda: Counter()),
        'downgrades': 0,
        'no_concrete_action': 0,
        'last_selected': [],
        'trace_cls': {},
        'trace_intent': {},
    }


def _fresh_totals():
    b = _fresh_battle()
    b['battles'] = 0
    return b


def _add_selected(battle, time_s, trace, pid, intent, cls, score, text):
    battle['selected_count'] += 1
    if pid:
        battle['selected_by_id'][pid] += 1
    if intent:
        battle['selected_by_intent'][intent] += 1
    if cls:
        battle['selected_by_class'][cls] += 1
    battle['last_selected'].append({
        'time': time_s,
        'trace': trace or '?',
        'id': pid or '?',
        'intent': intent or '?',
        'class': cls or '?',
        'score': score or '?',
        'text': text or '',
    })


def _merge_counters(dst, src):
    for k, v in src.iteritems():
        dst[k] += v


def _merge_battle(totals, battle):
    totals['battles'] += 1
    totals['traces'].update(battle['traces'])
    totals['selected_count'] += battle['selected_count']
    totals['no_advice_count'] += battle['no_advice_count']
    totals['candidates_created'] += battle['candidates_created']
    totals['candidates_skipped'] += battle['candidates_skipped']
    totals['consistency_blocked'] += battle['consistency_blocked']
    totals['quality_blocked'] += battle['quality_blocked']
    totals['arbiter_skipped'] += battle['arbiter_skipped']
    totals['downgrades'] += battle['downgrades']
    totals['no_concrete_action'] += battle['no_concrete_action']
    _merge_counters(totals['selected_by_id'], battle['selected_by_id'])
    _merge_counters(totals['selected_by_intent'], battle['selected_by_intent'])
    _merge_counters(totals['selected_by_class'], battle['selected_by_class'])
    _merge_counters(totals['consistency_block_reasons'],
                     battle['consistency_block_reasons'])
    _merge_counters(totals['trigger_skip_reasons'], battle['trigger_skip_reasons'])
    _merge_counters(totals['quality_block_reasons'], battle['quality_block_reasons'])
    _merge_counters(totals['arbiter_skip_reasons'], battle['arbiter_skip_reasons'])
    for field, ctr in battle['evidence_quality'].iteritems():
        _merge_counters(totals['evidence_quality'][field], ctr)
    totals['last_selected'].extend(battle['last_selected'])


def analyze_lines(lines):
    totals = _fresh_totals()
    totals['traces'] = set()
    totals['selected_by_id'] = Counter()
    totals['selected_by_intent'] = Counter()
    totals['selected_by_class'] = Counter()
    totals['consistency_block_reasons'] = Counter()
    totals['trigger_skip_reasons'] = Counter()
    totals['quality_block_reasons'] = Counter()
    totals['arbiter_skip_reasons'] = Counter()
    totals['evidence_quality'] = defaultdict(lambda: Counter())
    totals['last_selected'] = []

    battle = _fresh_battle()
    battles = []
    pending_trace = {}
    pending_card = {}

    for line in lines:
        if _SC_MARKER not in line:
            continue
        t = _line_time(line)
        trace = _trace_from_line(line)

        if '[audit_summary]' in line:
            _merge_battle(totals, battle)
            battles.append(battle)
            battle = _fresh_battle()
            pending_trace = {}
            pending_card = {}
            continue

        if '[trace]' in line:
            if ' start ' in line or line.rstrip().endswith('start'):
                tid = _grab(line, 'id')
                if tid:
                    battle['traces'].add(tid)
                    cls = _grab(line, 'cls')
                    if cls:
                        battle['trace_cls'][tid] = cls
            elif 'selected=' in line:
                tid = _grab(line, 'id')
                pid = _grab(line, 'selected')
                if not pid:
                    pid = _grab_rest(line, 'selected')
                intent = battle['trace_intent'].get(tid, '')
                cls = battle['trace_cls'].get(tid, '')
                score = pending_trace.get(tid, {}).get('score', '?')
                text = pending_card.get(tid, {}).get('text', '')
                _add_selected(battle, t, tid, pid, intent, cls, score, text)
            elif 'no_advice' in line:
                battle['no_advice_count'] += 1
                tid = _grab(line, 'id')
                reason = _grab_rest(line, 'reason') or 'no_advice'
                battle['arbiter_skip_reasons'][reason] += 1
            continue

        if '[snapshot]' in line:
            tid = trace or _grab(line, 'trace')
            cls = _grab(line, 'cls')
            if tid and cls:
                battle['trace_cls'][tid] = cls.lower()
            continue

        if '[evidence]' in line:
            field = _grab(line, 'field')
            quality = _grab(line, 'quality')
            if field and quality:
                battle['evidence_quality'][field][quality] += 1
            continue

        if '[trigger]' in line:
            result = _grab(line, 'result')
            if result == 'created':
                battle['candidates_created'] += 1
            elif result == 'skip':
                battle['candidates_skipped'] += 1
                reason = _grab_rest(line, 'reason') or 'skip'
                battle['trigger_skip_reasons'][reason] += 1
            continue

        if '[consistency]' in line:
            if 'downgraded' in line:
                battle['downgrades'] += 1
                if 'confirmed_danger' in line and 'positional_risk' in line:
                    battle['consistency_block_reasons']['downgrade_confirmed_danger'] += 1
            else:
                ok = _grab(line, 'ok')
                if ok == 'false':
                    battle['consistency_blocked'] += 1
                    reason = _grab_rest(line, 'reason') or 'blocked'
                    battle['consistency_block_reasons'][reason] += 1
            continue

        if '[quality]' in line:
            ok = _grab(line, 'ok')
            if ok == 'false':
                battle['quality_blocked'] += 1
                reason = _grab_rest(line, 'reason') or 'blocked'
                battle['quality_block_reasons'][reason] += 1
                if reason == 'no_concrete_action':
                    battle['no_concrete_action'] += 1
            continue

        if '[arbiter]' in line:
            if 'skipped' in line:
                battle['arbiter_skipped'] += 1
                reason = _grab_rest(line, 'reason') or 'skipped'
                if reason.startswith('quality_'):
                    reason = reason.replace('quality_', '')
                battle['arbiter_skip_reasons'][reason] += 1
            elif 'selected' in line:
                tid = trace or _grab(line, 'trace')
                pid = _grab(line, 'id')
                if pid == 'selected':
                    pid = None
                if not pid:
                    m = re.search(r'selected=(\S+)', line)
                    if m:
                        pid = m.group(1)
                intent = _grab(line, 'intent')
                score = _grab(line, 'score')
                cls = battle['trace_cls'].get(tid, '')
                if tid:
                    battle['trace_intent'][tid] = intent or battle['trace_intent'].get(tid, '')
                    pending_trace[tid] = {'score': score, 'id': pid, 'intent': intent}
            continue

        if '[card]' in line:
            tid = trace or _grab(line, 'trace')
            intent = _grab(line, 'intent')
            card = _grab(line, 'card')
            if tid:
                if intent:
                    battle['trace_intent'][tid] = intent
                pending_card[tid] = {
                    'text': card or '',
                    'intent': intent or '',
                }
            continue

    if battle['traces'] or battle['selected_count'] or battle['candidates_created']:
        _merge_battle(totals, battle)
        battles.append(battle)

    totals['battle_list'] = battles
    return totals


def _pct(num, den):
    if den <= 0:
        return 0
    return int(round(100.0 * num / den))


def _top_counter(ctr, n=8):
    return ctr.most_common(n)


def _suspicious(totals, battles):
    items = []
    eq = totals['evidence_quality']
    for field in _EVIDENCE_FIELDS:
        ctr = eq.get(field, Counter())
        total = sum(ctr.values())
        unk = ctr.get('unknown', 0)
        if total > 0 and _pct(unk, total) > 50:
            items.append(
                '%s unknown %d%% - field data too weak' % (field, _pct(unk, total)))

    for b in battles:
        for pid, cnt in b['selected_by_id'].iteritems():
            if cnt > 3:
                items.append(
                    '%s selected %d times in battle - may be repetitive' % (pid, cnt))
        for intent, cnt in b['selected_by_intent'].iteritems():
            if cnt > 5:
                items.append(
                    '%s intent selected %d times - may be too repetitive' % (
                        intent, cnt))

    traces_n = len(totals['traces'])
    if traces_n > 0 and totals['no_advice_count'] > max(10, traces_n // 2):
        items.append(
            'no_advice %d ticks - triggers may be too strict' % (
                totals['no_advice_count']))

    if totals['candidates_created'] > 5 and totals['selected_count'] == 0:
        items.append(
            'candidates_created=%d but selected=0 - pipeline may be over-blocking' % (
                totals['candidates_created']))

    if totals['candidates_created'] > totals['selected_count'] * 4 and totals['selected_count'] > 0:
        items.append(
            'many candidates (%d) vs few selected (%d)' % (
                totals['candidates_created'], totals['selected_count']))

    if totals['no_concrete_action'] >= 3:
        items.append(
            'blocked reason=no_concrete_action x%d - check card actions' % (
                totals['no_concrete_action']))

    down = totals['consistency_block_reasons'].get('downgrade_confirmed_danger', 0)
    down += totals.get('downgrades', 0)
    if down >= 3:
        items.append(
            'downgraded confirmed_danger -> positional_risk x%d' % down)

    seen = set()
    out = []
    for it in items:
        if it not in seen:
            seen.add(it)
            out.append(it)
    return out


def _verdict(totals, suspicious):
    if not totals['traces']:
        return 'No data - no SmartCoach trace lines found.'
    if suspicious:
        msg = suspicious[0].lower()
        if 'fireline' in msg or 'unknown' in msg:
            return 'Needs tuning - too many unknown evidence fields.'
        if 'repetitive' in msg or 'selected' in msg and 'times' in msg:
            return 'Too repetitive - same advice selected too often.'
        if 'strict' in msg or 'no_advice' in msg:
            return 'Too strict - many no_advice traces.'
        if 'over-blocking' in msg or 'no_concrete_action' in msg:
            return 'Needs tuning - pipeline blocks too many candidates.'
        return 'Needs tuning - see suspicious section.'
    if totals['selected_count'] > 0:
        return 'OK - advice pipeline healthy.'
    return 'Low activity - no advice selected in log.'


def format_report(totals):
    lines = []
    lines.append('=== Smart Coach Audit Report ===')
    lines.append('')

    lines.append('--- Overview ---')
    lines.append('total_traces: %d' % len(totals['traces']))
    lines.append('selected_count: %d' % totals['selected_count'])
    lines.append('no_advice_count: %d' % totals['no_advice_count'])
    lines.append('candidates_created: %d' % totals['candidates_created'])
    lines.append('candidates_skipped: %d' % totals['candidates_skipped'])
    lines.append('consistency_blocked: %d' % totals['consistency_blocked'])
    lines.append('quality_blocked: %d' % totals['quality_blocked'])
    lines.append('arbiter_skipped: %d' % totals['arbiter_skipped'])
    lines.append('battles_in_log: %d' % totals.get('battles', 0))
    lines.append('')

    lines.append('--- Selected advice ---')
    lines.append('by id:')
    for k, v in _top_counter(totals['selected_by_id']):
        lines.append('  %s: %d' % (k, v))
    lines.append('by intent:')
    for k, v in _top_counter(totals['selected_by_intent']):
        lines.append('  %s: %d' % (k, v))
    lines.append('by class:')
    for k, v in _top_counter(totals['selected_by_class']):
        lines.append('  %s: %d' % (k, v))
    lines.append('')

    lines.append('--- Blocked reasons ---')
    lines.append('consistency:')
    for k, v in _top_counter(totals['consistency_block_reasons']):
        lines.append('  %s: %d' % (k, v))
    lines.append('trigger skip:')
    for k, v in _top_counter(totals['trigger_skip_reasons']):
        lines.append('  %s: %d' % (k, v))
    lines.append('quality:')
    for k, v in _top_counter(totals['quality_block_reasons']):
        lines.append('  %s: %d' % (k, v))
    lines.append('arbiter skip:')
    for k, v in _top_counter(totals['arbiter_skip_reasons']):
        lines.append('  %s: %d' % (k, v))
    lines.append('')

    lines.append('--- Evidence quality ---')
    for field in _EVIDENCE_FIELDS:
        ctr = totals['evidence_quality'].get(field, Counter())
        if not ctr:
            continue
        lines.append(
            '  %s: reliable=%d inferred=%d unknown=%d' % (
                field,
                ctr.get('reliable', 0),
                ctr.get('inferred', 0),
                ctr.get('unknown', 0)))
    lines.append('')

    suspicious = _suspicious(totals, totals.get('battle_list', []))
    lines.append('--- Suspicious ---')
    if suspicious:
        for s in suspicious:
            lines.append('  ' + s)
    else:
        lines.append('  (none)')
    lines.append('')

    lines.append('--- Last 10 selected ---')
    last = totals['last_selected'][-10:]
    if not last:
        lines.append('  (none)')
    else:
        for row in last:
            text = row.get('text') or row.get('id', '')
            if len(text) > 72:
                text = text[:69] + '...'
            lines.append(
                '  %s trace=%s id=%s intent=%s cls=%s score=%s text="%s"' % (
                    row.get('time', '?'),
                    row.get('trace', '?'),
                    row.get('id', '?'),
                    row.get('intent', '?'),
                    row.get('class', '?'),
                    row.get('score', '?'),
                    text))
    lines.append('')

    lines.append('Verdict: %s' % _verdict(totals, suspicious))
    lines.append('')
    return '\n'.join(lines)


def run_audit(log_path, out_path=None):
    """Parse log, write report. Returns report text."""
    log_path = os.path.abspath(log_path)
    if out_path is None:
        out_path = os.path.join(os.path.dirname(log_path), _REPORT_NAME)
    lines = _read_lines(log_path)
    totals = analyze_lines(lines)
    report = format_report(totals)
    with open(out_path, 'wb') as f:
        f.write(report.encode('utf-8'))
    return report


def main(argv=None):
    argv = argv if argv is not None else sys.argv
    if len(argv) < 2:
        print('Usage: python smart_coach_audit_report.py <path-to-python.log>')
        return 2
    path = argv[1]
    if not os.path.isfile(path):
        print('File not found: %s' % path)
        return 1
    report = run_audit(path)
    out = os.path.join(os.path.dirname(os.path.abspath(path)), _REPORT_NAME)
    print('Report written: %s' % out)
    print('')
    print(report.encode('utf-8', 'replace') if isinstance(report, unicode) else report)
    return 0


if __name__ == '__main__':
    sys.exit(main())
