# -*- coding: utf-8 -*-
"""QA Department — shared helpers (Python 2.7)."""
from __future__ import print_function

import json
import os
import re
import sys

QA_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.normpath(os.path.join(QA_DIR, '..', '..'))
SG_ROOT = os.path.join(REPO_ROOT, 'wormuzz_smart_guide')
SG_SRC = os.path.join(SG_ROOT, 'src', 'res', 'scripts', 'client')
INSTALLER_DIR = os.path.join(REPO_ROOT, 'installer')
REPORTS_DIR = os.path.join(QA_DIR, 'reports')
SCENARIOS_DIR = os.path.join(QA_DIR, 'scenarios')
PROFILES_DIR = os.path.join(QA_DIR, 'platform_profiles')


class QAResult(object):
    def __init__(self, name):
        self.name = name
        self.critical = []
        self.warnings = []
        self.notes = []
        self.skipped = False

    def fail(self, msg):
        self.critical.append(msg)

    def warn(self, msg):
        self.warnings.append(msg)

    def note(self, msg):
        self.notes.append(msg)

    def skip(self, reason):
        self.skipped = True
        self.notes.append(reason)

    def status(self):
        if self.skipped:
            return 'SKIPPED'
        if self.critical:
            return 'FAIL'
        if self.warnings:
            return 'CONDITIONAL'
        return 'PASS'


def load_json(path):
    with open(path, 'rb') as f:
        return json.loads(f.read().decode('utf-8'))


def read_bytes(path):
    with open(path, 'rb') as f:
        return f.read()


def read_text(path):
    raw = read_bytes(path)
    try:
        return raw.decode('utf-8')
    except Exception:
        return raw.decode('cp1251', 'ignore')


def ensure_dir(path):
    if not os.path.isdir(path):
        os.makedirs(path)


def list_py_files(root):
    out = []
    for base, _, files in os.walk(root):
        for name in files:
            if name.endswith('.py'):
                out.append(os.path.join(base, name))
    return out


def smart_guide_version():
    path = os.path.join(
        SG_SRC, 'gui', 'mods', 'smart_guide', 'common.py')
    if not os.path.isfile(path):
        return '?'
    m = re.search(r"_VERSION = '([^']+)'", read_text(path))
    return m.group(1) if m else '?'


def modpack_version():
    for name in ('installer.iss', 'installer_mirtanks.iss'):
        path = os.path.join(INSTALLER_DIR, name)
        if not os.path.isfile(path):
            continue
        m = re.search(r'#define ModPackVersion "([^"]+)"', read_text(path))
        if m:
            return m.group(1)
    return '?'


def setup_import_stubs():
    """Minimal gui.* tree + BigWorld stub for imp.load_source (py2.7)."""
    import imp
    if SG_SRC not in sys.path:
        sys.path.insert(0, SG_SRC)
    if 'BigWorld' not in sys.modules:
        bw = imp.new_module('BigWorld')
        bw.time = lambda: 0.0
        bw.player = lambda: None
        sys.modules['BigWorld'] = bw
    for stub in ('gui', 'gui.mods', 'gui.mods.smart_guide',
                 'gui.mods.smart_guide.smart_coach'):
        parts = stub.split('.')
        if stub not in sys.modules:
            mod = imp.new_module(stub)
            mod.__path__ = [os.path.join(SG_SRC, *parts)]
            mod.__package__ = stub
            sys.modules[stub] = mod
        elif not hasattr(sys.modules[stub], '__path__'):
            sys.modules[stub].__path__ = [os.path.join(SG_SRC, *parts)]
        if len(parts) > 1:
            parent = sys.modules['.'.join(parts[:-1])]
            setattr(parent, parts[-1], sys.modules[stub])
    common_path = os.path.join(SG_SRC, 'gui', 'mods', 'smart_guide', 'common.py')
    if 'gui.mods.smart_guide.common' not in sys.modules:
        common = imp.load_source('gui.mods.smart_guide.common', common_path)
        common.log_info = lambda m: None
        common.info = lambda m: None
        sys.modules['gui.mods.smart_guide.common'] = common
        sys.modules['gui.mods.smart_guide'].common = common


def scenario_to_live(sc):
    """Map scenario JSON fields to live_features-style dict."""
    live = {}
    for k, v in sc.items():
        if k in ('name', 'expected', 'map', 'spawn', 'subrole', 'phase'):
            continue
        live[k] = v
    if 'vehicle_class' in sc and 'class' not in live:
        live['class'] = sc['vehicle_class']
    if 'hp_percent' in sc and 'hp_pct' not in live:
        live['hp_pct'] = sc['hp_percent']
        live['hp_percent'] = sc['hp_percent']
    if 'damage' in sc and 'damage_dealt' not in live:
        live['damage_dealt'] = sc['damage']
    if sc.get('subrole'):
        live['vehicle_subrole'] = sc['subrole']
        live['role'] = sc['subrole']
    if sc.get('role') and 'role' not in live:
        live['role'] = sc['role']
    if sc.get('map'):
        live['arena_name'] = sc['map']
    if sc.get('spawn'):
        live['spawn_side'] = sc['spawn']
    if sc.get('phase') == 'opening':
        live['battle_elapsed'] = live.get('battle_elapsed', 30)
    return live


def grep_files(root, patterns, extensions=('.py', '.iss', '.cmd', '.json')):
    hits = []
    if isinstance(patterns, basestring):
        patterns = [patterns]
    for base, _, files in os.walk(root):
        for name in files:
            if extensions and not name.endswith(extensions):
                continue
            path = os.path.join(base, name)
            try:
                txt = read_text(path).lower()
            except Exception:
                continue
            for pat in patterns:
                if pat.lower() in txt:
                    hits.append((path, pat))
    return hits
