# -*- coding: utf-8 -*-
"""QA Department — main runner (Python 2.7)."""
from __future__ import print_function

import argparse
import os
import sys

QA_DIR = os.path.dirname(os.path.abspath(__file__))
if QA_DIR not in sys.path:
    sys.path.insert(0, QA_DIR)

from qa_static import run_static_qa
from qa_scenarios import run_scenarios_qa
from qa_advice_consistency import run_advice_qa
from qa_tactical_maps import run_tactical_qa
from qa_coach_memory import run_memory_qa
from qa_coachbox import run_coachbox_qa
from qa_reticle_mods import run_reticle_qa
from qa_platforms import run_platform_qa
from qa_installer_manifest import run_installer_qa
from qa_report import build_report, write_reports


def _parse_args(argv):
    p = argparse.ArgumentParser(description='Smart Coach QA Department')
    p.add_argument('--platform', choices=('wg', 'lesta', 'all'), default='all')
    p.add_argument('--dry-run', action='store_true', default=False)
    p.add_argument('--release', action='store_true', default=False)
    return p.parse_args(argv)


def _should_run_platform(mode, platform):
    if mode == 'all':
        return True
    return mode == platform


def main(argv=None):
    args = _parse_args(argv or sys.argv[1:])
    platform_mode = args.platform
    dry_run = args.dry_run
    release_mode = args.release

    sections = []
    sections.append(run_static_qa())
    import subprocess
    from qa_utils import QAResult
    san = QAResult('sanity')
    # sanity_check.py сам зовёт этот раннер (--dry-run) → без флага бесконечная рекурсия
    if os.environ.get('WORMUZZ_QA_IN_SANITY'):
        san.skip('nested run from sanity_check')
    else:
        env = dict(os.environ, WORMUZZ_QA_IN_SANITY='1', PYTHONIOENCODING='cp1251')
        rc = subprocess.call(
            [sys.executable, os.path.join(QA_DIR, '..', '..', 'wormuzz_smart_guide', 'sanity_check.py')],
            stdout=open(os.devnull, 'w'), stderr=subprocess.STDOUT, env=env)
        if rc:
            san.fail('sanity_check.py rc=%d' % rc)
    sections.append(san)
    sections.append(run_scenarios_qa())
    sections.append(run_advice_qa())
    sections.append(run_tactical_qa())
    sections.append(run_memory_qa())
    sections.append(run_coachbox_qa())
    sections.append(run_reticle_qa())

    if _should_run_platform(platform_mode, 'wg'):
        sections.append(run_platform_qa('wg', dry_run, release_mode))
    else:
        from qa_utils import QAResult
        s = QAResult('platform_wg')
        s.skip('not selected')
        sections.append(s)

    if _should_run_platform(platform_mode, 'lesta'):
        sections.append(run_platform_qa('lesta', dry_run, release_mode))
    else:
        from qa_utils import QAResult
        s = QAResult('platform_lesta')
        s.skip('not selected')
        sections.append(s)

    sections.append(run_installer_qa(platform_mode, dry_run, release_mode))

    text, verdict = build_report(platform_mode, sections, release_mode, dry_run)
    paths = write_reports(platform_mode, text)
    out = text.encode('utf-8') if isinstance(text, unicode) else text
    print(out)
    print('')
    print('Report saved: %s' % paths[0])
    if verdict == 'FAIL':
        return 1
    if verdict == 'CONDITIONAL PASS' and release_mode:
        print('')
        print('QA CONDITIONAL PASS — release installer blocked (dev only).')
        print('See tools/qa/reports/smart_coach_qa_report.txt')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
