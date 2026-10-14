# -*- coding: utf-8 -*-
"""Post-battle dossier refresh (pure). WG 2.3.1 event: g_playerEvents.onDossiersResync."""
from __future__ import print_function

try:
    unicode
except NameError:
    unicode = str

try:
    long
except NameError:
    long = int

# Static audit (C:\\Games\\World_of_Tanks_EU\\res\\packages\\scripts.pkg):
# account_helpers/DossierCache.__onSyncComplete → events.onDossiersResync()
# CALL_FUNCTION 0 — no vehicle IDs in the public event payload (WG 2.3.1).
# gui/shared/items_cache.__pe_onDossiersResync → _onResync(DOSSIER_RESYNC)
# PlayerEvents.pyc defines onDossiersResync
WG_DOSSIER_RESYNC_EVENT = u'onDossiersResync'

SOURCE_RESYNC_PAYLOAD = u'resync_payload'
SOURCE_BATTLE_CAPTURE = u'battle_capture'
SOURCE_CURRENT_VEHICLE = u'current_vehicle'
SOURCE_NONE = u'none'

_PAYLOAD_KEYS = (
    u'intCD', u'int_cd', u'compactDescr', u'vehicleCD', u'vehicle_cd',
    u'vehicleIntCD', u'vehicle_int_cd', u'cd',
)
_PAYLOAD_LIST_KEYS = (u'vehicles', u'dossiers', u'ids', u'list', u'payload')


def coerce_int_cd(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        n = int(value)
    except Exception:
        return None
    if n <= 0:
        return None
    return n


def _collect_resync_ids(obj, out, depth=0):
    if obj is None or depth > 5:
        return
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, long)):
        cd = coerce_int_cd(obj)
        if cd is not None:
            out.append(cd)
        return
    if isinstance(obj, (list, tuple)):
        # DossierCache row shape: (ownerID, changeTime, dossierCompDescr)
        if (
            len(obj) == 3
            and isinstance(obj[0], (int, long))
            and not isinstance(obj[0], bool)
        ):
            cd = coerce_int_cd(obj[0])
            if cd is not None:
                out.append(cd)
            return
        for item in obj:
            _collect_resync_ids(item, out, depth + 1)
        return
    if isinstance(obj, dict):
        for key in _PAYLOAD_KEYS:
            if key in obj:
                _collect_resync_ids(obj[key], out, depth + 1)
        for key in _PAYLOAD_LIST_KEYS:
            if key in obj:
                _collect_resync_ids(obj[key], out, depth + 1)


def extract_resync_vehicle_ids(*args, **kwargs):
    """
    Best-effort intCD extraction from onDossiersResync args.
    WG 2.3.1 fires with zero args; still accept future/payload shapes for tests.
    """
    found = []
    for arg in args:
        _collect_resync_ids(arg, found)
    for key, val in kwargs.items():
        kl = unicode(key).lower().replace(u'-', u'_')
        if kl in (
            u'intcd', u'int_cd', u'compactdescr', u'vehiclecd', u'vehicle_cd',
            u'vehicleintcd', u'vehicle_int_cd', u'cd',
            u'vehicles', u'dossiers', u'ids', u'list', u'payload',
        ):
            _collect_resync_ids(val, found)
    out = []
    seen = set()
    for cd in found:
        if cd in seen:
            continue
        seen.add(cd)
        out.append(cd)
    return out


def merge_resync_payload_ids(existing, new_ids):
    """Accumulate payload IDs across debounced resync bursts."""
    out = list(existing or [])
    seen = set(out)
    for cd in new_ids or []:
        n = coerce_int_cd(cd)
        if n is None or n in seen:
            continue
        seen.add(n)
        out.append(n)
    return out


def resolve_post_battle_vehicle_id(payload_ids, battle_capture, current_vehicle_cd):
    """
    Priority: resync_payload → battle_capture → current_vehicle.
    Returns (int_cd_or_None, source, conflict_note_or_None).
    """
    payload = None
    for raw in payload_ids or []:
        payload = coerce_int_cd(raw)
        if payload is not None:
            break
    capture = coerce_int_cd(battle_capture)
    current = coerce_int_cd(current_vehicle_cd)

    if payload is not None:
        conflict = None
        if capture is not None and capture != payload:
            conflict = u'payload_vs_capture:%s!=%s' % (payload, capture)
        elif current is not None and current != payload:
            conflict = u'payload_vs_current:%s!=%s' % (payload, current)
        return payload, SOURCE_RESYNC_PAYLOAD, conflict
    if capture is not None:
        conflict = None
        if current is not None and current != capture:
            conflict = u'capture_vs_current:%s!=%s' % (capture, current)
        return capture, SOURCE_BATTLE_CAPTURE, conflict
    if current is not None:
        return current, SOURCE_CURRENT_VEHICLE, None
    return None, SOURCE_NONE, None


class ResyncDebounce(object):
    """Coalesce rapid onDossiersResync callbacks into one refresh."""

    def __init__(self, debounce_sec=0.45):
        self.debounce_sec = float(debounce_sec)
        self.pending = None
        self.coalesced = 0
        self.refresh_runs = 0

    def schedule(self, schedule_cb, cancel_cb, fire_cb):
        if self.pending is not None:
            try:
                cancel_cb(self.pending)
            except Exception:
                pass
            self.coalesced += 1
        token = [None]

        def _fire():
            self.pending = None
            self.refresh_runs += 1
            try:
                fire_cb()
            except Exception:
                pass

        token[0] = schedule_cb(self.debounce_sec, _fire)
        self.pending = token[0]
        return token[0]

    def cancel(self, cancel_cb):
        if self.pending is None:
            return
        try:
            cancel_cb(self.pending)
        except Exception:
            pass
        self.pending = None


def apply_single_vehicle_cache_refresh(cache, int_cd, snap, dossier_reads=1):
    """
    Mark stale → update one row → drop style profile cache.
    Returns perf counters for debug logging.
    """
    if cache is None or snap is None:
        return {
            u'status': u'error',
            u'dossier_reads': 0,
            u'inventory_scans': 0,
            u'int_cd': int_cd,
        }
    cache.begin_query()
    cache.mark_entry_stale(int_cd)
    cache.update_entry(int_cd, snap, dossier_reads=dossier_reads)
    cache.invalidate_style_profile()
    perf = cache.perf_dict() if hasattr(cache, u'perf_dict') else {}
    return {
        u'status': u'ok',
        u'dossier_reads': int(perf.get(u'dossiers_read') or dossier_reads or 0),
        u'inventory_scans': int(perf.get(u'inventory_scans') or 0),
        u'int_cd': int_cd,
    }


def peers_unchanged_except(entries_before, entries_after, selected_cd):
    """True when only selected_cd row differs (post-battle scope guard)."""
    if not isinstance(entries_before, dict) or not isinstance(entries_after, dict):
        return False
    sel = None
    try:
        sel = int(selected_cd)
    except Exception:
        return False
    keys = set(entries_before.keys()) | set(entries_after.keys())
    for k in keys:
        if k == sel:
            continue
        if entries_before.get(k) != entries_after.get(k):
            return False
    return True


def progress_after_resync(store, int_cd, snap, role=None):
    """Reuse post-battle snap (no extra dossier read) for local progress."""
    try:
        from core import tank_progress as tp
    except Exception:
        try:
            import tank_progress as tp
        except Exception:
            return store, None, [], False, False
    return tp.apply_after_resync(store, int_cd, snap, role=role)
