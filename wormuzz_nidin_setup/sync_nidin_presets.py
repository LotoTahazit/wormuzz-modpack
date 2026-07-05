# -*- coding: utf-8 -*-
"""Скачивает пресеты nidin.ru → presets.json для wormuzz_nidin_setup (Lesta)."""
from __future__ import print_function

import json
import os
import sys
import time
import urllib2

BASE = 'https://nidin.ru'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'src', 'res', 'configs', 'wormuzz', 'nidin_presets.json')
TIMEOUT = 25
DELAY = 0.04


def _include_tank(t):
    """X–XI из ветки + любой прем/наградный; остальная элита 1–IX — не качаем."""
    if t.get('premium'):
        return True
    return (t.get('level') or 0) >= 10


def _out(msg):
    print(msg)
    sys.stdout.flush()


def _fetch(url):
    req = urllib2.Request(url, headers={'User-Agent': 'wormuzz-nidin-sync/1.0'})
    resp = urllib2.urlopen(req, timeout=TIMEOUT)
    return json.load(resp)


def _idx_map(items):
    m = {}
    for it in items or []:
        idx = it.get('index')
        if idx is not None:
            m[int(idx)] = it.get('id')
    return m


def _resolve_slots(slots, eq_map, cb_map):
    out = []
    for idx in slots or []:
        idx = int(idx)
        dev_id = eq_map.get(idx) or cb_map.get(idx)
        if dev_id:
            out.append(dev_id)
    return out


def _resolve_instruction(idx, eq_map, cb_map):
    if idx is None:
        return None
    idx = int(idx)
    return cb_map.get(idx) or eq_map.get(idx)


def main():
    _out('[nidin-sync] equipment…')
    eq_data = _fetch(BASE + '/table/data/equipment.json')
    eq_map = _idx_map(eq_data.get('equipment'))
    cb_map = _idx_map(eq_data.get('consumables'))

    _out('[nidin-sync] tanks…')
    tanks_all = _fetch(BASE + '/table/data/tanks.json').get('tanks') or []
    tanks = [t for t in tanks_all if _include_tank(t)]
    _out('[nidin-sync] filter: %d / %d (X–XI + premium)' % (len(tanks), len(tanks_all)))
    presets = {}
    ok = skip = err = filtered = len(tanks_all) - len(tanks)
    total = len(tanks)

    for i, t in enumerate(tanks, 1):
        tid = t.get('id')
        if not tid:
            skip += 1
            continue
        url = BASE + '/api/tanks/%s/configuration' % urllib2.quote(str(tid))
        try:
            cfg = _fetch(url)
        except urllib2.HTTPError as ex:
            if ex.code == 404:
                skip += 1
            else:
                err += 1
                _out('  ERR %s: HTTP %s' % (tid, ex.code))
            time.sleep(DELAY)
            continue
        except Exception as ex:
            err += 1
            _out('  ERR %s: %s' % (tid, ex))
            time.sleep(DELAY)
            continue

        eq = cfg.get('equipment') or {}
        sets = []
        for key in ('set_1', 'set_2'):
            s = eq.get(key)
            if not s:
                continue
            devices = _resolve_slots(s.get('slots'), eq_map, cb_map)
            if not devices:
                continue
            entry = {'devices': devices}
            instr = _resolve_instruction(s.get('instruction'), eq_map, cb_map)
            if instr:
                entry['instruction'] = instr
            sets.append(entry)

        pair_m = cfg.get('pair_m') or ''
        role = cfg.get('role_slot_2')
        if not sets and not pair_m:
            skip += 1
            time.sleep(DELAY)
            continue

        preset = {}
        if pair_m and pair_m != '00000':
            preset['pair_m'] = str(pair_m)
        if role:
            preset['role_slot_2'] = role
        if sets:
            preset['sets'] = sets
        presets[tid] = preset
        ok += 1
        if i % 50 == 0:
            _out('  … %d/%d (%d ok)' % (i, total, ok))
        time.sleep(DELAY)

    meta = {
        'source': 'nidin.ru',
        'version_ru': eq_data.get('version_ru', ''),
        'generated': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'filter': 'level>=10 or premium',
        'tanks_total': len(tanks_all),
        'tanks_filtered_out': filtered,
        'tanks': len(presets),
    }
    payload = {'meta': meta, 'presets': presets}
    out_dir = os.path.dirname(OUT)
    if not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    with open(OUT, 'wb') as f:
        f.write(json.dumps(payload, ensure_ascii=False, indent=1).encode('utf-8'))
    _out('[nidin-sync] OK: %s (%d presets, %d skip, %d err)' % (OUT, ok, skip, err))
    return 0 if err == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
