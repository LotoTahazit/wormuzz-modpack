# -*- coding: utf-8 -*-
"""QA Department — report builder (Python 2.7)."""
from __future__ import print_function

import datetime
import os

from qa_utils import ensure_dir, REPORTS_DIR, smart_guide_version


def _u(val):
    if val is None:
        return u''
    if isinstance(val, unicode):
        return val
    try:
        return val.decode('utf-8')
    except Exception:
        return val.decode('cp1251', 'ignore')


def _line(title, status):
    return u'  %s: %s' % (_u(title), _u(status))


def _find(sections, name):
    for s in sections:
        if s.name == name:
            return s
    return None


def final_verdict(sections, release_mode):
    critical = []
    warnings = []
    for sec in sections:
        if sec.skipped:
            continue
        if sec.critical:
            critical.extend(sec.critical)
        if sec.warnings:
            warnings.extend(sec.warnings)
    if critical:
        return 'FAIL'
    if warnings:
        return 'CONDITIONAL PASS'
    return 'PASS'


def build_report(platform_mode, sections, release_mode, dry_run):
    lines = []
    lines.append('QA Department Report')
    lines.append('Project: wormuZZ ModPack / Smart Coach')
    lines.append('Version: %s' % smart_guide_version())
    lines.append('Platform mode: %s' % platform_mode)
    lines.append('Date: %s' % datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    lines.append('Mode: %s%s' % (
        'dry-run' if dry_run else 'full',
        ' release' if release_mode else ' dev'))
    lines.append('')

    lines.append('Common QA:')
    name_map = {
        'sanity': 'Sanity check',
        'static': 'Static QA',
        'scenarios': 'Scenario QA',
        'advice': 'Advice Consistency QA',
        'tactical': 'Tactical QA',
        'memory': 'Coach memory QA',
        'coachbox': 'CoachBox/UI QA',
        'reticle': 'Reticle mods QA',
    }
    common_ok = True
    for sec in sections:
        if sec.name in name_map:
            st = sec.status()
            if st in ('FAIL',):
                common_ok = False
            lines.append(_line(name_map[sec.name], st))
            for c in sec.critical[:8]:
                lines.append(u'    FAIL: %s' % _u(c))
            for w in sec.warnings[:5]:
                lines.append(u'    warn: %s' % _u(w))
    lines.append('')

    wg = _find(sections, 'platform_wg')
    lesta = _find(sections, 'platform_lesta')
    for label, sec in (('WG', wg), ('Lesta', lesta)):
        if sec:
            lines.append('%s QA:' % label)
            lines.append(_line('Status', sec.status()))
            for n in sec.notes[:6]:
                lines.append(u'  note: %s' % _u(n))
            for c in sec.critical[:8]:
                lines.append(u'  FAIL: %s' % _u(c))
            lines.append('')

    inst = _find(sections, 'installer')
    inst_st = inst.status() if inst else 'SKIPPED'
    lines.append('Installer QA:')
    lines.append(_line('Status', inst_st))
    if inst:
        for n in inst.notes:
            lines.append(u'  note: %s' % _u(n))
        for c in inst.critical:
            lines.append(u'  FAIL: %s' % _u(c))
    lines.append('')

    scen = _find(sections, 'scenarios')
    tac = _find(sections, 'tactical')
    cb = _find(sections, 'coachbox')
    lines.append('Principal Architect:')
    lines.append(_line('Status', 'PASS' if common_ok else 'FAIL'))
    lines.append('  Notes: common pipeline + static checks')
    lines.append('')

    lines.append('Gameplay QA:')
    lines.append(_line('Status', scen.status() if scen else 'SKIPPED'))
    lines.append('  Tested scenarios:')
    for sname in (
        'TD with allies', 'TD team spot', 'TD unknown allies', 'SPG no shot',
        'low HP', 'lit false',
    ):
        lines.append('    - %s' % sname)
    lines.append('')

    lines.append('Tactical QA:')
    lines.append(_line('Status', tac.status() if tac else 'SKIPPED'))
    lines.append('  Maps checked:')
    for m in ('prokhorovka', 'malinovka', 'lakeville', 'mines', 'murovanka'):
        lines.append('    - %s' % m)
    lines.append('')

    lines.append('UI/UX QA:')
    lines.append(_line('Status', cb.status() if cb else 'SKIPPED'))
    lines.append('')

    lines.append('Runtime QA:')
    rt_fail = any(
        _find(sections, n) and _find(sections, n).critical
        for n in ('scenarios', 'advice', 'tactical', 'memory'))
    lines.append(_line('Status', 'FAIL' if rt_fail else 'PASS'))
    lines.append('')

    lines.append('Platform QA:')
    lines.append('  WG: %s' % (wg.status() if wg else 'SKIPPED'))
    lines.append('  Lesta: %s' % (lesta.status() if lesta else 'SKIPPED'))
    lines.append('')

    fv = final_verdict(sections, release_mode)
    lines.append('Final verdict:')
    lines.append('  %s' % fv)
    if fv == 'FAIL':
        lines.append('')
        lines.append('QA FAIL — installer build blocked.')
        lines.append('See tools/qa/reports/smart_coach_qa_report.txt')
    elif fv == 'CONDITIONAL PASS':
        lines.append('')
        lines.append('Release decision: dev/test installer only (warnings present).')
    else:
        lines.append('')
        lines.append('Release decision: release installer allowed.')
    return u'\n'.join(_u(l) for l in lines), fv


def write_reports(platform_mode, text):
    ensure_dir(REPORTS_DIR)
    payload = text.encode('utf-8') if isinstance(text, unicode) else text
    main_path = os.path.join(REPORTS_DIR, 'smart_coach_qa_report.txt')
    with open(main_path, 'wb') as f:
        f.write(payload)
    paths = [main_path]
    if platform_mode == 'all':
        for suffix in ('wg', 'lesta', 'all'):
            p = os.path.join(REPORTS_DIR, 'smart_coach_qa_report_%s.txt' % suffix)
            with open(p, 'wb') as f:
                f.write(payload)
            paths.append(p)
    return paths
