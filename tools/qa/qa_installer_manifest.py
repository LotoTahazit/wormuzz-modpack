# -*- coding: utf-8 -*-
"""QA Department — installer manifest checks (Python 2.7)."""
from __future__ import print_function

import glob
import os
import re
import zipfile

from qa_utils import (
    QAResult, INSTALLER_DIR, SG_ROOT, SG_SRC, smart_guide_version,
    modpack_version, read_text, load_json, PROFILES_DIR,
)

_RUNTIME_FILES = (
    'tactical_map_planner.py',
    'minimap_tactics.py',
    'vehicle_subrole.py',
    'smart_coach/action_permissions.py',
    'smart_coach/situation_snapshot.py',
    'smart_coach/trigger_registry.py',
    'smart_coach/advice_consistency.py',
    'smart_coach/advice_arbiter.py',
    'smart_coach/coachbox.py',
    'smart_coach/settings.py',
    'common.py',
)
_CONFIG_FILES = ('tactical_maps.json',)
_SHARED_MACROS = (
    'shared/py_macro/wormuzz_pack_update.py',
    'shared/py_macro/wormuzz_reticle_preset.py',
)


def _iss_active_source(txt):
    lines = []
    for line in txt.splitlines():
        s = line.strip()
        if not s or s.startswith(';'):
            continue
        if s.lower().startswith('source:'):
            lines.append(s)
    return lines


def _check_shared_py_macro(res):
    for rel in _SHARED_MACROS:
        path = os.path.join(INSTALLER_DIR, rel.replace('/', os.sep))
        if not os.path.isfile(path):
            res.fail('shared py_macro missing: %s' % rel)
        elif re.search(r'\b(__import__|eval|execfile)\s*\(|^\s*(import|from)\s+(os|sys)\b',
                       read_text(path), re.M):
            res.fail('XVM PyMacro forbids __import__/eval/execfile/os/sys: %s' % rel)
    for iss in ('installer.iss', 'installer_mirtanks.iss'):
        path = os.path.join(INSTALLER_DIR, iss)
        if not os.path.isfile(path):
            continue
        for line in _iss_active_source(read_text(path)):
            m = re.search(r'Excludes:\s*"([^"]*)"', line)
            if m and ';' in m.group(1):
                res.fail('%s Excludes must use "," not ";": %s' % (iss, m.group(1)[:80]))
        active = '\n'.join(_iss_active_source(read_text(path)))
        for rel in _SHARED_MACROS:
            win = rel.replace('/', '\\')
            if win not in active and rel not in active:
                res.fail('%s missing shared macro: %s' % (iss, os.path.basename(rel)))
    wg = os.path.join(INSTALLER_DIR, 'installer.iss')
    if os.path.isfile(wg):
        gf = [l for l in _iss_active_source(read_text(wg)) if 'net.openwg.gameface_' in l]
        if len(gf) != 1:
            res.fail('WG installer must ship exactly one net.openwg.gameface (ModsListAPI 1.7.x), found %d' % len(gf))
        ver = re.search(r'#define\s+WotClientVersion\s+"([^"]+)"', read_text(wg))
        # gameface 1.2.x ведёт res_map нативно (без файла и перезапуска) — seed нужен только для 1.1.x
        if ver and gf and 'gameface_1.1.' in gf[0] and not os.path.isfile(os.path.join(INSTALLER_DIR, 'Gameface', 'res_map_%s.json' % ver.group(1))):
            res.fail('Gameface res_map_%s.json missing: client restarts on first launch' % ver.group(1))
        for line in _iss_active_source(read_text(wg)):
            low = line.lower()
            if 'mir_tanki_mods' in low and 'lesta' in low:
                res.fail('WG installer references Lesta staging: %s' % line[:100])


def _check_hit_colors_bc7(res):
    """WG decal atlas rejects non-BC7 ('wrong format ... should be BC7')."""
    for path in glob.glob(os.path.join(INSTALLER_DIR, '*', 'WG', 'mods', '*', 'wormuzz.hit_colors.wotmod')):
        with zipfile.ZipFile(path, 'r') as zf:
            for name in zf.namelist():
                if name.endswith('.dds'):
                    head = zf.read(name)[:132]
                    if head[84:88] != b'DX10' or head[128:132] != b'\x62\x00\x00\x00':
                        res.fail('hit_colors texture not BC7 (atlas rejects): %s' % name)
            prefabs = [n for n in zf.namelist() if n.endswith('.prefab')]
            if len(prefabs) != 4:
                res.fail('hit_colors must ship 4 ungated decal prefabs, found %d' % len(prefabs))
            for name in prefabs:
                if b'"variable/variableName": "system/particleQuality"' in zf.read(name):
                    res.fail('hit_colors prefab still gated by effects quality: %s' % name)


def _find_wotmod(platform):
    if platform == 'lesta':
        for pat in ('*smart_guide*.mtmod', 'wormuzz.smart_guide*.mtmod'):
            paths = glob.glob(os.path.join(
                INSTALLER_DIR, 'mir_tanki_mods', 'smart_guide', 'mods', 'payload', pat))
            if paths:
                return paths[0]
    for p in (
        os.path.join(INSTALLER_DIR, 'wormuzz.smart_guide.wotmod'),
        os.path.join(SG_ROOT, 'output', 'wormuzz.smart_guide.wotmod'),
    ):
        if os.path.isfile(p):
            return p
    return None


def _pack_list(path):
    names = set()
    try:
        with zipfile.ZipFile(path, 'r') as zf:
            for info in zf.infolist():
                names.add(info.filename.replace('\\', '/').lower())
    except Exception:
        return None
    return names


def run_installer_qa(platform, dry_run, release_mode):
    res = QAResult('installer')
    base = os.path.join(SG_SRC, 'gui', 'mods', 'smart_guide')
    for rel in _RUNTIME_FILES:
        path = os.path.join(base, rel.replace('/', os.sep))
        if not os.path.isfile(path):
            res.fail('runtime source missing: %s' % rel)
    cfg = os.path.join(SG_ROOT, 'src', 'res', 'configs', 'wormuzz', 'tactical_maps.json')
    if not os.path.isfile(cfg):
        res.fail('tactical_maps.json missing in src')
    ver = smart_guide_version()
    mp_ver = modpack_version()
    res.note('Smart Coach %s / ModPack %s' % (ver, mp_ver))

    prof_path = os.path.join(PROFILES_DIR, '%s.json' % ('wg' if platform == 'all' else platform))
    if platform == 'all':
        for p in ('wg', 'lesta'):
            pp = os.path.join(PROFILES_DIR, '%s.json' % p)
            if not os.path.isfile(pp):
                res.fail('profile missing: %s' % p)
    elif not os.path.isfile(prof_path):
        res.fail('profile missing: %s' % prof_path)

    _check_shared_py_macro(res)
    _check_hit_colors_bc7(res)

    wotmod = _find_wotmod(platform if platform != 'all' else 'wg')
    if wotmod:
        res.note('pack found: %s' % os.path.basename(wotmod))
        names = _pack_list(wotmod)
        if names:
            for rel in _RUNTIME_FILES:
                stem = os.path.basename(rel).replace('.py', '.pyc')
                if not any(stem in n for n in names):
                    res.note('packed artifact maybe missing: %s' % stem)
            if not any('tactical_maps.json' in n for n in names):
                res.note('tactical_maps.json ships via res/configs (outside wotmod)')
    elif dry_run:
        res.note('pack skipped (dry-run)')
    elif release_mode:
        res.fail('smart_guide pack not built (release mode)')
    else:
        res.warn('smart_guide pack not built yet (dev mode)')

    iss = 'installer.iss' if platform in ('wg', 'all') else 'installer_mirtanks.iss'
    if platform == 'all':
        for iss in ('installer.iss', 'installer_mirtanks.iss'):
            _check_iss_version(res, iss, mp_ver, release_mode, dry_run)
    else:
        prof = load_json(os.path.join(PROFILES_DIR, '%s.json' % platform))
        iss = prof.get('installer_script', iss)
        _check_iss_version(res, iss, mp_ver, release_mode, dry_run)
    if res.critical and dry_run and not release_mode:
        res.note('installer QA softened in dry-run dev mode')
    return res


def _check_iss_version(res, iss_name, mp_ver, release_mode, dry_run):
    path = os.path.join(INSTALLER_DIR, iss_name)
    if not os.path.isfile(path):
        res.fail('missing %s' % iss_name)
        return
    txt = read_text(path)
    m = re.search(r'#define ModPackVersion "([^"]+)"', txt)
    if m and m.group(1) != mp_ver:
        res.fail('%s version mismatch' % iss_name)
    out_dir = os.path.join(INSTALLER_DIR, 'Output')
    if release_mode and not dry_run and os.path.isdir(out_dir):
        exes = glob.glob(os.path.join(out_dir, '*Installer.exe'))
        if not exes:
            res.warn('no installer exe in Output/ yet (%s)' % iss_name)
