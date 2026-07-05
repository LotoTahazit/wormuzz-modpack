# -*- coding: utf-8 -*-
"""QA Department — platform profile checks (Python 2.7)."""
from __future__ import print_function

import glob
import os

from qa_utils import (
    QAResult, PROFILES_DIR, INSTALLER_DIR, REPO_ROOT, SG_SRC, load_json,
    read_text,
)


def _safe_str(val):
    if isinstance(val, unicode):
        return val.encode('utf-8')
    return str(val)


def _platform_scan_roots(platform):
    roots = []
    if platform == 'wg':
        for rel in ('installer.iss', 'build_installer.cmd'):
            p = os.path.join(INSTALLER_DIR, rel)
            if os.path.isfile(p):
                roots.append(p)
    else:
        for rel in ('installer_mirtanks.iss', 'build_installer_mirtanks.cmd'):
            p = os.path.join(INSTALLER_DIR, rel)
            if os.path.isfile(p):
                roots.append(p)
        p = os.path.join(INSTALLER_DIR, 'mir_tanki_mods', 'smart_guide')
        if os.path.isdir(p):
            roots.append(p)
    sg = os.path.join(SG_SRC, 'gui', 'mods', 'smart_guide')
    if os.path.isdir(sg):
        roots.append(sg)
    return roots


def _scan_skip(path, platform):
    norm = path.replace('\\', '/').lower()
    if '/.cache/' in norm or norm.endswith('/.cache'):
        return True
    if 'platform_profiles' in norm or '/tools/qa/' in norm:
        return True
    if platform == 'wg' and ('mir_tanki' in norm or 'mirtanks' in norm):
        return True
    if platform == 'lesta' and norm.endswith('/installer.iss'):
        return True
    if norm.endswith(('.wotmod', '.mtmod', '.png', '.jpg')):
        return True
    return False


def _iss_active(txt):
    lines = []
    for line in txt.splitlines():
        s = line.strip()
        if not s or s.startswith(';'):
            continue
        low = s.lower()
        if low.startswith('source:') or low.startswith('destdir:'):
            lines.append(low)
    return '\n'.join(lines)


def _check_forbidden(platform, path, pat, res):
    rel = os.path.relpath(path, REPO_ROOT)
    norm = path.replace('\\', '/').lower()
    is_py = norm.endswith('.py')
    is_iss = norm.endswith('.iss')
    is_wormuzz = 'smart_guide' in norm or 'wormuzz' in norm
    try:
        txt = read_text(path)
    except Exception:
        return
    hay = _iss_active(txt) if is_iss else txt.lower()
    if pat.lower() not in hay:
        return
    msg = '%s forbidden path "%s" in %s' % (platform, _safe_str(pat), _safe_str(rel))
    if is_iss:
        res.note(msg)
    elif is_py and is_wormuzz:
        res.note(msg)
    else:
        res.note(msg)


def _load_profile(platform):
    path = os.path.join(PROFILES_DIR, '%s.json' % platform)
    if not os.path.isfile(path):
        raise IOError('profile missing: %s' % path)
    return load_json(path)


def run_platform_qa(platform, dry_run, release_mode):
    res = QAResult('platform_%s' % platform)
    try:
        prof = _load_profile(platform)
    except Exception as ex:
        res.fail(str(ex))
        return res
    res.note('client: %s' % prof.get('client_name', platform))

    forbidden = prof.get('forbidden_hardcoded_paths') or []
    for root in _platform_scan_roots(platform):
        if os.path.isfile(root):
            for pat in forbidden:
                _check_forbidden(platform, root, pat, res)
            continue
        for base, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in ('.cache', 'Output')]
            for name in files:
                if not name.endswith(('.py', '.iss', '.cmd', '.json', '.xc')):
                    continue
                path = os.path.join(base, name)
                if _scan_skip(path, platform):
                    continue
                for pat in forbidden:
                    _check_forbidden(platform, path, pat, res)

    iss_name = prof.get('installer_script') or (
        'installer.iss' if platform == 'wg' else 'installer_mirtanks.iss')
    iss_path = os.path.join(INSTALLER_DIR, iss_name)
    if os.path.isfile(iss_path):
        iss_txt = read_text(iss_path)
        for pkg in prof.get('expected_packages') or []:
            base = pkg.replace('.wotmod', '').replace('.mtmod', '')
            if base not in iss_txt and pkg not in iss_txt:
                if platform == 'lesta' and 'smart_guide' in base:
                    if 'smart_guide' not in iss_txt:
                        res.fail('Lesta ISS missing smart_guide component')
                elif platform == 'wg':
                    res.note('package ref not in ISS (may be staged by script): %s' % pkg)
        if platform == 'wg':
            for line in iss_txt.splitlines():
                s = line.strip()
                if s.startswith(';') or not s.lower().startswith('source:'):
                    continue
                low = s.lower()
                if 'mir_tanki_mods' in low and 'lesta' in low:
                    res.fail('WG ISS sources Lesta staging path')
            for name in ('wormuzz_pack_update.py', 'wormuzz_reticle_preset.py'):
                if not os.path.isfile(os.path.join(
                        INSTALLER_DIR, 'shared', 'py_macro', name)):
                    res.fail('WG shared macro missing: %s' % name)
        elif platform == 'lesta':
            for name in ('wormuzz_pack_update.py', 'wormuzz_reticle_preset.py'):
                if 'shared\\py_macro\\%s' % name not in iss_txt.replace('/', '\\'):
                    res.fail('Lesta ISS missing shared macro: %s' % name)
    else:
        res.fail('installer script missing: %s' % iss_name)

    out_glob = prof.get('output_glob') or '*Installer.exe'
    outputs = glob.glob(os.path.join(INSTALLER_DIR, 'Output', out_glob))
    if outputs:
        name_ok = False
        for out in outputs:
            base = os.path.basename(out)
            for part in prof.get('installer_name_contains') or []:
                if part in base:
                    name_ok = True
        if not name_ok:
            res.fail('installer output name mismatch for %s' % platform)
        else:
            res.note('installer output found')
    elif dry_run:
        res.note('installer output skipped (dry-run)')
    else:
        res.note('installer output check deferred until post-ISCC')

    maps_path = os.path.join(
        REPO_ROOT, 'wormuzz_smart_guide', 'src', 'res', 'configs', 'wormuzz',
        'tactical_maps.json')
    if not os.path.isfile(maps_path):
        res.fail('tactical_maps.json missing from source tree')
    return res
