# -*- coding: utf-8 -*-
"""tank_advisor.json contract — parse, migrate, validate (pure)."""
from __future__ import print_function

import json
import re

try:
    unicode
except NameError:
    unicode = str

CONFIG_VERSION = 1
PROGRESS_MIN_BATTLES_MIN = 1
PROGRESS_MIN_BATTLES_MAX = 50
PROGRESS_MIN_BATTLES_DEFAULT = 5

_DEFAULT_HOTKEY = {
    u'key': u'A',
    u'ctrl': True,
    u'shift': True,
    u'alt': False,
}

_DEFAULTS = {
    u'config_version': CONFIG_VERSION,
    u'enabled': True,
    u'debugLogging': False,
    u'showStartupHint': True,
    u'contextMenuEnabled': True,
    u'progressMinBattles': PROGRESS_MIN_BATTLES_DEFAULT,
    u'hotkey': dict(_DEFAULT_HOTKEY),
    u'includeFitAdvice': True,
    u'includeEquipmentAdvice': True,
    u'includeConsumablesAdvice': True,
    u'includeAmmoAdvice': True,
    u'includeFieldModsAdvice': True,
    u'includeCrewSummary': True,
}

_KNOWN_KEYS = frozenset(_DEFAULTS.keys()) | frozenset((
    u'showSessionHint',  # legacy alias
))

_KEY_NAME_RE = re.compile(u'^[A-Z0-9]$')


def default_config():
    return dict(_DEFAULTS)


def _as_bool(value, default):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, long)) and value in (0, 1):
        return bool(value)
    if isinstance(value, basestring):
        low = value.strip().lower()
        if low in (u'true', u'1', u'yes', u'on'):
            return True
        if low in (u'false', u'0', u'no', u'off'):
            return False
    return default


def clamp_progress_min_battles(value, default=PROGRESS_MIN_BATTLES_DEFAULT):
    try:
        n = int(value)
    except Exception:
        return default
    if n < PROGRESS_MIN_BATTLES_MIN:
        return PROGRESS_MIN_BATTLES_MIN
    if n > PROGRESS_MIN_BATTLES_MAX:
        return PROGRESS_MIN_BATTLES_MAX
    return n


def _hotkey_from_string(raw):
    text = unicode(raw or u'').upper().replace(u' ', u'')
    parts = [p for p in text.split(u'+') if p]
    if not parts:
        return None
    out = {u'key': u'A', u'ctrl': False, u'shift': False, u'alt': False}
    for p in parts:
        if p in (u'CTRL', u'CONTROL'):
            out[u'ctrl'] = True
        elif p == u'SHIFT':
            out[u'shift'] = True
        elif p == u'ALT':
            out[u'alt'] = True
        else:
            out[u'key'] = p
    return out


def normalize_hotkey(raw, log_fn=None):
    fallback = dict(_DEFAULT_HOTKEY)
    candidate = None
    if isinstance(raw, dict):
        candidate = {
            u'key': unicode(raw.get(u'key') or u'A').upper().strip(),
            u'ctrl': _as_bool(raw.get(u'ctrl'), False),
            u'shift': _as_bool(raw.get(u'shift'), False),
            u'alt': _as_bool(raw.get(u'alt'), False),
        }
    elif isinstance(raw, basestring):
        candidate = _hotkey_from_string(raw)
    if not candidate:
        if log_fn:
            log_fn(u'config hotkey invalid; fallback CTRL+SHIFT+A')
        return fallback, False
    key = candidate.get(u'key') or u'A'
    if not _KEY_NAME_RE.match(key):
        if log_fn:
            log_fn(u'config hotkey invalid; fallback CTRL+SHIFT+A')
        return fallback, False
    candidate[u'key'] = key
    return candidate, True


def hotkey_combo(cfg):
    hk = (cfg or {}).get(u'hotkey') or _DEFAULT_HOTKEY
    if isinstance(hk, basestring):
        hk, _ok = normalize_hotkey(hk)
    elif isinstance(hk, dict):
        hk, _ok = normalize_hotkey(hk)
    else:
        hk = dict(_DEFAULT_HOTKEY)
    return (
        bool(hk.get(u'ctrl')),
        bool(hk.get(u'shift')),
        bool(hk.get(u'alt')),
        unicode(hk.get(u'key') or u'A').upper(),
    )


def parse_json_text(text):
    try:
        data = json.loads(text)
    except Exception as ex:
        return None, ex
    if not isinstance(data, dict):
        return None, ValueError(u'root_not_object')
    return data, None


def normalize_config(raw, log_fn=None):
    """Merge user/legacy config with defaults; preserve unknown keys."""
    out = default_config()
    logs = []

    def _log(msg):
        logs.append(msg)
        if log_fn:
            log_fn(msg)

    if not isinstance(raw, dict):
        if raw is not None:
            _log(u'config invalid root; using defaults')
        return out, logs

    for key, val in raw.items():
        if key not in _KNOWN_KEYS:
            out[key] = val

    if u'enabled' in raw:
        out[u'enabled'] = _as_bool(raw[u'enabled'], out[u'enabled'])

    if u'debugLogging' in raw:
        out[u'debugLogging'] = _as_bool(raw[u'debugLogging'], out[u'debugLogging'])

    if u'contextMenuEnabled' in raw:
        out[u'contextMenuEnabled'] = _as_bool(
            raw[u'contextMenuEnabled'], out[u'contextMenuEnabled'])

    if u'showStartupHint' in raw:
        out[u'showStartupHint'] = _as_bool(raw[u'showStartupHint'], True)
    elif u'showSessionHint' in raw:
        out[u'showStartupHint'] = _as_bool(raw[u'showSessionHint'], True)

    if u'progressMinBattles' in raw:
        if isinstance(raw[u'progressMinBattles'], (int, long, float)):
            out[u'progressMinBattles'] = clamp_progress_min_battles(
                raw[u'progressMinBattles'])
        else:
            _log(u'config progressMinBattles invalid type; using default')

    for key in (
        u'includeFitAdvice', u'includeEquipmentAdvice', u'includeConsumablesAdvice',
        u'includeAmmoAdvice', u'includeFieldModsAdvice', u'includeCrewSummary',
    ):
        if key in raw:
            out[key] = _as_bool(raw[key], out[key])

    hk_src = raw[u'hotkey'] if u'hotkey' in raw else out[u'hotkey']
    out[u'hotkey'], _hk_ok = normalize_hotkey(hk_src, log_fn=_log)

    try:
        cv = int(raw.get(u'config_version', 0))
    except Exception:
        cv = 0
    if cv <= 0:
        out[u'config_version'] = CONFIG_VERSION
    else:
        out[u'config_version'] = cv

    return out, logs
