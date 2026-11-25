# -*- coding: utf-8 -*-
"""
wormuZZ Tank Advisor MVP 0.2.47 — hangar advisor (WG 2.3.x / 2.4.x).
Read-only. Context menu + Ctrl+Shift+A. No XVM / OpenWG / Gameface. No mutations.
Log: [wormuzz.tank_advisor]
"""
from __future__ import print_function

import json
import logging
import os

_LOG = logging.getLogger('wormuzz.tank_advisor')
_PREFIX = '[wormuzz.tank_advisor]'
_enabled = False
_hooked = False
_last_cd = None
_emitted_once = False
_pending = None
_DEBOUNCE = 0.45
_session_cache = None
_MAX_BASELINE_VEHICLES = 1500
_BASELINE_FRAME_BUDGET = 0.012
_baseline_build_token = 0
_config = {}
_last_report = None
_dialog_open = False
_dialog_session = None
_dialog_reopen_pending = False
_dialog_reopen_cb = None
_dialog_reopen_token = 0
_key_cb = None
_poll_prev = False
_session_hint_shown = False
_post_battle_hooked = False
_post_battle_pending = None
_post_battle_debounce = None
_POST_BATTLE_DEBOUNCE = 0.45
_progress_store = None
_progress_store_path = None
_progress_corrupt_logged = False

try:
    from gui.mods.wormuzz_tank_advisor import snapshot as _snap
except Exception:
    _snap = None

try:
    from gui.mods.wormuzz_tank_advisor import advisor as _adv
except Exception:
    _adv = None

try:
    from gui.mods.wormuzz_tank_advisor import advisor_mvp as _mvp
except Exception:
    _mvp = None


def _info(msg):
    try:
        _LOG.info(msg)
    except Exception:
        pass


def _debug(msg):
    if not _config.get('debugLogging'):
        return
    _info(u'debug %s' % msg)


def _in_lobby():
    try:
        import BigWorld
        from Avatar import PlayerAvatar
        p = BigWorld.player()
        return p is not None and not isinstance(p, PlayerAvatar)
    except Exception:
        return False


def _read_json_file(path):
    with open(path, 'rb') as f:
        raw = f.read()
    if raw.startswith('\xef\xbb\xbf'):
        raw = raw[3:]
    return json.loads(raw.decode('utf-8'))


def _config_disk_paths(names):
    out = []
    try:
        cwd = os.getcwd()
        if cwd:
            for name in names:
                out.append(os.path.join(cwd, 'res_mods', 'configs', 'wormuzz', name))
            parent = os.path.dirname(cwd)
            if parent:
                for name in names:
                    out.append(os.path.join(parent, 'res_mods', 'configs', 'wormuzz', name))
    except Exception:
        pass
    seen = set()
    uniq = []
    for p in out:
        n = os.path.normpath(p)
        if n not in seen:
            seen.add(n)
            uniq.append(n)
    return uniq


def _canonical_config_disk_paths():
    return _config_disk_paths(('tank_advisor.json',))


def _legacy_config_disk_paths():
    return _config_disk_paths(('tank_advisor_probe.json',))


def _tank_progress_paths():
    out = []
    try:
        cwd = os.getcwd()
        if cwd:
            out.append(os.path.join(cwd, 'res_mods', 'configs', 'wormuzz', 'tank_progress.json'))
            parent = os.path.dirname(cwd)
            if parent:
                out.append(os.path.join(parent, 'res_mods', 'configs', 'wormuzz', 'tank_progress.json'))
    except Exception:
        pass
    seen = set()
    uniq = []
    for p in out:
        n = os.path.normpath(p)
        if n not in seen:
            seen.add(n)
            uniq.append(n)
    return uniq


def _get_progress_store():
    global _progress_store, _progress_store_path, _progress_corrupt_logged
    if _progress_store is not None:
        return _progress_store
    try:
        from gui.mods.wormuzz_tank_advisor import tank_progress as tp
    except Exception:
        return None
    path = _progress_store_path
    if not path:
        for cand in _tank_progress_paths():
            path = cand
            break
    _progress_store_path = path

    def _log_corrupt(msg):
        global _progress_corrupt_logged
        if _progress_corrupt_logged:
            return
        _progress_corrupt_logged = True
        _info(msg)

    _progress_store = tp.load_store(path, log_callback=_log_corrupt) if path else tp.empty_store()
    return _progress_store


def _persist_progress_store(store):
    global _progress_store, _progress_store_path
    _progress_store = store
    if not _progress_store_path:
        paths = _tank_progress_paths()
        if paths:
            _progress_store_path = paths[0]
    if not _progress_store_path:
        return
    try:
        from gui.mods.wormuzz_tank_advisor import tank_progress as tp
        tp.save_store_atomic(_progress_store_path, store)
    except Exception:
        pass


def _peer_snap_for_progress(raw, int_cd):
    if int_cd is None:
        return None
    try:
        cd = int(int_cd)
    except Exception:
        return None
    for snap in raw.get(u'owned_vehicle_snaps') or []:
        if isinstance(snap, dict):
            try:
                if int(snap.get(u'int_cd')) == cd:
                    return snap
            except Exception:
                pass
    s0h = _stage0h_mod()
    stats = raw.get(u'vehicle_stats')
    if s0h is None or not isinstance(stats, dict):
        return None
    metrics = s0h.metrics_from_stats_model(stats) or {}
    snap = {
        u'int_cd': cd,
        u'vehicle_class': raw.get(u'vehicle_class'),
        u'level': raw.get(u'level'),
        u'battles': metrics.get(u'battles'),
        u'mode': metrics.get(u'mode') or u'random',
        u'dossier_ok': stats.get(u'status') in (u'ok', u'partial'),
        u'win_rate': metrics.get(u'win_rate'),
        u'damage_avg': metrics.get(u'damage_avg'),
        u'frags_avg': metrics.get(u'frags_avg'),
        u'survival_rate': metrics.get(u'survival_rate'),
        u'spotted_avg': metrics.get(u'spotted_avg'),
        u'assist_avg': metrics.get(u'assist_avg'),
        u'blocked_avg': metrics.get(u'blocked_avg'),
        u'hit_rate': metrics.get(u'hit_rate'),
        u'profile_role': None,
    }
    try:
        from gui.mods.wormuzz_tank_advisor import player_style_profile as psp
        setup = raw.get(u'setup_advice') or {}
        psp.attach_role_traits(
            snap,
            vehicle_class=raw.get(u'vehicle_class'),
            gun={u'loading_system': raw.get(u'gun_loading_system'), u'is_clip': raw.get(u'gun_is_clip')},
            installed_categories=raw.get(u'installed_categories') or [],
        )
    except Exception:
        pass
    return snap


def _extract_tank_progress(raw):
    try:
        from gui.mods.wormuzz_tank_advisor import tank_progress as tp
    except Exception:
        return []
    store = _get_progress_store()
    if store is None:
        return []
    int_cd = raw.get(u'compactDescr')
    snap = _peer_snap_for_progress(raw, int_cd)
    if snap is None:
        return []
    role = snap.get(u'profile_role')
    store, _model, lines, created, dirty = tp.apply_after_resync(store, int_cd, snap, role=role)
    if created or dirty:
        _persist_progress_store(store)
    else:
        global _progress_store
        _progress_store = store
    return lines


def _vehicle_display_name(veh, int_cd):
    try:
        un = getattr(veh, 'userName', None)
        if un:
            return unicode(un)
    except Exception:
        pass
    try:
        return u'танк %s' % int(int_cd)
    except Exception:
        return u'танк'


def _progress_reset_snap(veh, int_cd):
    """Session cache first; at most one dossier read. No inventory scan."""
    dossier_reads = 0
    snap = None
    try:
        cd = int(int_cd)
    except Exception:
        return None, 0
    cache = _get_session_cache()
    if cache is not None and isinstance(getattr(cache, 'entries', None), dict):
        row = cache.entries.get(cd)
        if isinstance(row, dict) and row.get(u'dossier_ok') is not False:
            snap = dict(row)
    if snap is not None:
        return snap, dossier_reads
    if veh is None:
        return None, 0
    try:
        from helpers import dependency
        from skeletons.gui.shared import IItemsCache
        items = dependency.instance(IItemsCache).items
    except Exception:
        return None, 0
    stats = _read_random_stats_model_by_cd(items, cd)
    dossier_reads = 1 if stats is not None else 0
    if stats is None:
        return None, dossier_reads
    vclass = _vehicle_class_from_veh(veh)
    try:
        level = int(getattr(veh, 'level', None))
    except Exception:
        level = None
    flags = _veh_ownership_flags(veh)
    clip_flag = _veh_is_clip(veh)
    if clip_flag is not None:
        flags[u'is_clip'] = clip_flag
    snap = _min_snap_from_stats(cd, vclass, level, stats, flags)
    try:
        un = getattr(veh, 'userName', None)
        if un:
            snap[u'user_name'] = unicode(un)
    except Exception:
        pass
    try:
        from gui.mods.wormuzz_tank_advisor import player_style_profile as psp
        psp.attach_role_traits(
            snap,
            vehicle_class=vclass,
            gun=_peer_gun_dict(veh),
            installed_categories=_peer_installed_categories(veh),
            combat_traits=_peer_combat_traits(veh),
        )
    except Exception:
        pass
    return snap, dossier_reads


def _execute_progress_reset(int_cd, inv_id=None):
    global _last_report, _progress_store
    try:
        from gui.mods.wormuzz_tank_advisor import tank_progress as tp
    except Exception as ex:
        _info(u'progress_reset fail: no module %s' % ex)
        return False
    veh = _vehicle_by_inv_or_cd(inv_id=inv_id, int_cd=int_cd)
    snap, dossier_reads = _progress_reset_snap(veh, int_cd)
    if snap is None:
        _info(u'progress_reset fail: no snap cd=%s' % int_cd)
        return False
    store = _get_progress_store()
    if store is None:
        store = tp.empty_store()
    store, ok = tp.reset_baseline(store, int_cd, snap)
    if not ok:
        _info(u'progress_reset fail: baseline cd=%s' % int_cd)
        return False
    _persist_progress_store(store)
    _info(u'progress_reset ok cd=%s dossier_reads=%s inventory_scans=0' % (
        int_cd, dossier_reads))
    try:
        cur = _current_vehicle()
        cur_cd = int(getattr(cur, 'intCD', None) or getattr(cur, 'compactDescr', None))
    except Exception:
        cur_cd = None
    try:
        if cur_cd == int(int_cd):
            report = _build_report_for_vehicle(cur)
            if report is not None:
                _last_report = report
                _refresh_open_dialog()
    except Exception as ex:
        _info(u'progress_reset refresh fail: %s' % ex)
    return True


def _map_progress_reset_result(result):
    if result is True:
        return u'confirm'
    if result is False:
        return u'cancel'
    if result is None:
        return u'cancel'
    try:
        rs = unicode(result)
    except Exception:
        return u'cancel'
    if rs == _PROGRESS_RESET_CONFIRM:
        return u'confirm'
    if rs in (u'submit', u'SUBMIT'):
        return u'confirm'
    return u'cancel'


def _show_progress_reset_confirm(veh, int_cd, inv_id=None):
    name = _vehicle_display_name(veh, int_cd)
    title = u'Новый отсчёт прогресса'
    message = (
        u'Начать новый отсчёт прогресса для «%s»?\n'
        u'Текущие показатели dossier станут новой точкой отсчёта.'
    ) % name
    ctx = {u'int_cd': int_cd, u'inv_id': inv_id}

    def _closed(result):
        if _map_progress_reset_result(result) != u'confirm':
            _info(u'progress_reset cancelled cd=%s' % ctx.get(u'int_cd'))
            return
        _execute_progress_reset(ctx.get(u'int_cd'), inv_id=ctx.get(u'inv_id'))

    try:
        from gui import DialogsInterface
        from gui.Scaleform.daapi.view.dialogs import SimpleDialogMeta, ISimpleDialogButtonsMeta
    except Exception as ex:
        _info(u'progress_reset dialog fail: %s' % ex)
        return

    class _ResetButtons(ISimpleDialogButtonsMeta):
        def getLabels(self):
            return [
                {u'id': _PROGRESS_RESET_CONFIRM, u'label': u'Начать', u'focused': True},
                {u'id': _PROGRESS_RESET_CANCEL, u'label': u'Отмена', u'focused': False},
            ]

    try:
        meta = SimpleDialogMeta(title, message, _ResetButtons())
        DialogsInterface.showDialog(meta, _closed)
    except Exception as ex:
        _info(u'progress_reset show fail: %s' % ex)


def _default_config():
    return {
        'enabled': True,
        'hotkey': 'CTRL+SHIFT+A',
        'showSessionHint': True,
        'includeFitAdvice': True,
        'includeEquipmentAdvice': True,
        'includeConsumablesAdvice': True,
        'includeAmmoAdvice': True,
        'includeFieldModsAdvice': True,
        'includeCrewSummary': True,
        'debugLogging': False,
    }


def _load_config():
    cfg = _default_config()
    for path in _canonical_config_disk_paths():
        try:
            if not os.path.isfile(path):
                continue
            data = _read_json_file(path)
            if isinstance(data, dict):
                cfg.update(data)
                _info(u'config disk ok')
                return cfg
        except Exception as ex:
            _info(u'config read fail: %s' % ex)
    for path in _legacy_config_disk_paths():
        try:
            if not os.path.isfile(path):
                continue
            data = _read_json_file(path)
            if isinstance(data, dict):
                cfg.update(data)
                _info(u'config disk legacy ok')
                return cfg
        except Exception as ex:
            _info(u'config legacy read fail: %s' % ex)
    try:
        import ResMgr
        for vfs in (
            'configs/wormuzz/tank_advisor.json',
            'res/configs/wormuzz/tank_advisor.json',
        ):
            try:
                if ResMgr.isFile(vfs):
                    sec = ResMgr.openSection(vfs)
                    if sec is not None:
                        data = json.loads(str(sec.asBinary).decode('utf-8'))
                        if isinstance(data, dict):
                            cfg.update(data)
                            return cfg
            except Exception:
                pass
    except Exception:
        pass
    return cfg


def _load_enabled():
    return bool(_config.get('enabled', True))


def _current_vehicle():
    try:
        from CurrentVehicle import g_currentVehicle
        if g_currentVehicle.isPresent():
            return g_currentVehicle.item
    except Exception:
        pass
    try:
        from helpers import dependency
        from skeletons.gui.shared import IItemsCache
        ic = dependency.instance(IItemsCache)
        inv_id = getattr(ic.items, 'selectedVehicleInvID', None)
        if inv_id:
            return ic.items.getVehicle(inv_id)
    except Exception:
        pass
    return None


def _safe_int(v):
    try:
        if v is None:
            return None
        return int(v)
    except Exception:
        return None


def _safe_float(v):
    try:
        if v is None:
            return None
        return float(v)
    except Exception:
        return None


def _vehicle_descriptor(veh):
    """Hangar Vehicle: prefer .descriptor (fitted), then typeDescriptor."""
    for attr in ('descriptor', 'typeDescriptor'):
        try:
            td = getattr(veh, attr, None)
            if td is None:
                continue
            if getattr(td, 'gun', None) is not None:
                return td, attr
            # descriptor may exist without eager gun; still return
            return td, attr
        except Exception:
            continue
    for meth in ('getDescriptor', 'getTypeDescriptor'):
        fn = getattr(veh, meth, None)
        if not callable(fn):
            continue
        try:
            td = fn()
            if td is not None:
                return td, meth
        except Exception:
            continue
    return None, None


def _fill_gun_from_td(raw, td, source):
    gun = getattr(td, 'gun', None)
    if gun is None:
        return False
    raw[u'gun_present'] = True
    raw[u'gun_source'] = source
    shot = None
    try:
        shots = getattr(gun, 'shots', None)
        if shots:
            shot = shots[0]
    except Exception:
        shot = None
    if shot is None:
        try:
            shot = gun.shot[0]
        except Exception:
            shot = None

    # piercing lives on Shot (runtime 0.1.3 confirmed)
    if shot is not None:
        try:
            pp = shot.piercingPower
            raw[u'gun_piercing'] = int(pp[0] if hasattr(pp, '__getitem__') else pp)
        except Exception:
            raw[u'gun_piercing'] = None

    shell = None
    shell_src = None
    if _snap is not None:
        shell, shell_src = _snap.resolve_shell_from_shot(shot)
    else:
        try:
            shell = getattr(shot, 'shell', None)
            shell_src = u'shot.shell' if shell is not None else None
        except Exception:
            shell = None
    raw[u'gun_shell_source'] = shell_src

    if _snap is not None:
        dmg = _snap.parse_shell_damage(shell)
        raw[u'gun_avg_damage'] = dmg.get(u'value')
        raw[u'gun_damage_status'] = dmg.get(u'status')
        raw[u'gun_damage_attr'] = dmg.get(u'attr')
        raw[u'gun_damage_shape'] = dmg.get(u'shape')
        kind = _snap.read_shell_kind(shell)
        raw[u'gun_shell_kind'] = kind.get(u'value')
        raw[u'gun_shell_kind_raw'] = kind.get(u'raw')
        raw[u'gun_shell_kind_field'] = kind.get(u'source_field')
        raw[u'gun_shell_kind_status'] = kind.get(u'status')
    else:
        raw[u'gun_avg_damage'] = None
        raw[u'gun_damage_status'] = u'missing'
        raw[u'gun_shell_kind'] = None
        raw[u'gun_shell_kind_status'] = u'missing'

    # SPG splash / stun from the same shell pass (no second inventory scan).
    splash = None
    stun = None
    if shell is not None:
        for attr in (u'explosionRadius', u'explosionRadiusMax', u'splashRadius'):
            try:
                v = getattr(shell, attr, None)
                if v is None:
                    st = getattr(shell, 'type', None)
                    v = getattr(st, attr, None) if st is not None else None
                v = _safe_float(v)
                if v is not None and v > 0:
                    splash = v
                    break
            except Exception:
                pass
        for attr in (u'stunDuration', u'stun_duration', u'stunTime'):
            try:
                v = getattr(shell, attr, None)
                if v is None:
                    st = getattr(shell, 'type', None)
                    v = getattr(st, attr, None) if st is not None else None
                v = _safe_float(v)
                if v is not None and v > 0:
                    stun = v
                    break
            except Exception:
                pass
    raw[u'gun_splash_radius'] = splash
    raw[u'gun_stun_duration'] = stun

    # Elevation from pitch limits when available (same gun object).
    elev = None
    try:
        pl = getattr(gun, 'pitchLimits', None)
        if pl is None:
            pl = getattr(gun, 'staticPitchLimits', None)
        if pl is not None and hasattr(pl, '__getitem__') and len(pl) > 1:
            hi = _safe_float(pl[1])
            if hi is not None:
                if abs(hi) <= 1.5:
                    try:
                        import math
                        hi = hi * 180.0 / math.pi
                    except Exception:
                        pass
                elev = abs(hi)
    except Exception:
        elev = None
    raw[u'gun_elevation'] = elev

    raw[u'gun_reload_time'] = _safe_float(getattr(gun, 'reloadTime', None))
    try:
        raw[u'gun_aiming_time'] = _safe_float(getattr(gun, 'aimingTime', None))
    except Exception:
        pass

    # Dispersion: shotDispersionAngle (rad) → m/100m via client *100 formula.
    if _snap is not None:
        disp = _snap.read_gun_dispersion(gun)
        raw[u'gun_dispersion_angle'] = disp.get(u'angle')
        raw[u'gun_dispersion'] = disp.get(u'at_100m')
        raw[u'gun_dispersion_at_100m'] = disp.get(u'at_100m')
        raw[u'gun_dispersion_unit'] = disp.get(u'unit')
        raw[u'gun_dispersion_status'] = disp.get(u'status')
        raw[u'gun_dispersion_source'] = disp.get(u'source')
        raw[u'gun_dispersion_formula'] = disp.get(u'formula')
    else:
        raw[u'gun_dispersion'] = None
        raw[u'gun_dispersion_angle'] = None
        raw[u'gun_dispersion_at_100m'] = None
        raw[u'gun_dispersion_unit'] = None
        raw[u'gun_dispersion_status'] = u'missing'
        raw[u'gun_dispersion_source'] = None
        raw[u'gun_dispersion_formula'] = None

    clip_size = None
    is_clip = False
    intra = None
    intra_status = u'missing'
    if _snap is not None:
        clip_info = _snap.read_clip_pair(gun)
        clip_size = clip_info.get(u'clip_size')
        intra = clip_info.get(u'intra_clip_reload')
        intra_status = clip_info.get(u'intra_clip_status') or u'missing'
        is_clip = clip_size is not None and clip_size > 1
    else:
        try:
            clip = getattr(gun, 'clip', None)
            if clip is not None:
                clip_size = int(clip[0]) if hasattr(clip, '__getitem__') else int(clip)
                is_clip = clip_size is not None and clip_size > 1
        except Exception:
            pass

    burst_count = None
    if _snap is not None:
        burst_count = _snap.read_burst_count(gun)
    autoreload_proven = False
    if _snap is not None:
        autoreload_proven = _snap.read_autoreload_proven(gun)

    if _snap is not None:
        loading = _snap.classify_loading_system(clip_size, burst_count, autoreload_proven)
        reload_kind = _snap.classify_reload_kind(loading)
    else:
        loading = u'magazine' if is_clip else (u'single_shot' if clip_size == 1 else u'unknown')
        reload_kind = u'magazine_reload' if loading == u'magazine' else (
            u'single_shot' if loading == u'single_shot' else u'unknown'
        )

    raw[u'gun_clip_size'] = clip_size
    raw[u'gun_is_clip'] = is_clip
    raw[u'gun_intra_clip_reload'] = intra
    raw[u'gun_intra_clip_status'] = intra_status
    raw[u'gun_loading_system'] = loading
    raw[u'gun_reload_kind'] = reload_kind
    return True


def _fill_gun_stock(raw, cd):
    """Stock gun from VehicleDescr — mark source=stock (may differ from fitted)."""
    try:
        from items import vehicles
        _it, nation_id, innation_id = vehicles.parseIntCompactDescr(int(cd))
        try:
            vd = vehicles.VehicleDescr(typeID=(nation_id, innation_id))
        except Exception:
            vt = vehicles.g_cache.vehicle(nation_id, innation_id)
            vd = vehicles.VehicleDescr(typeName=vt.name)
        return _fill_gun_from_td(raw, vd, u'stock')
    except Exception:
        return False


def _item_by_cd(cd):
    try:
        from helpers import dependency
        from skeletons.gui.shared import IItemsCache
        return dependency.instance(IItemsCache).items.getItemByCD(int(cd))
    except Exception:
        return None


def _i18n_artefact_name(eq_id):
    """Exact-id client localization (#artefacts:<id>/name). Never family-level."""
    if not eq_id:
        return None
    try:
        from helpers import i18n
        key = '#artefacts:%s/name' % eq_id
        s = i18n.makeString(key)
        if s and s != key and not str(s).startswith('#'):
            return unicode(s)
    except Exception:
        pass
    return None


def _eq_record(item):
    """Return {id, name} without inventing ids. Prefer localized name for display."""
    if item is None:
        return None
    try:
        _ints = (int, long)
    except NameError:
        _ints = (int,)
    if isinstance(item, _ints):
        gui = _item_by_cd(item)
        if gui is not None:
            return _eq_record(gui)
        return {u'id': None, u'name': str(item)}

    name = None
    for attr in ('userName', 'userString'):
        try:
            v = getattr(item, attr, None)
            if v:
                name = str(v)
                break
        except Exception:
            continue
    if not name:
        try:
            d = getattr(item, 'descriptor', None)
            for attr in ('userName', 'userString'):
                us = getattr(d, attr, None) if d is not None else None
                if us:
                    name = str(us)
                    break
        except Exception:
            pass

    eq_id = None
    try:
        d = getattr(item, 'descriptor', None)
        n = getattr(d, 'name', None) if d is not None else None
        if n:
            eq_id = str(n)
    except Exception:
        pass
    if eq_id is None:
        try:
            v = getattr(item, 'name', None)
            if v:
                vs = str(v)
                # internal ids are ascii identifiers; localized names have spaces / Cyrillic
                if u' ' not in vs and all(ord(c) < 128 for c in vs):
                    eq_id = vs
        except Exception:
            pass
    if not name and eq_id:
        name = _i18n_artefact_name(eq_id) or eq_id
    if not name:
        try:
            cd = getattr(item, 'intCD', None)
            if cd is not None:
                name = str(cd)
        except Exception:
            pass
    if not name:
        return None
    return {u'id': eq_id, u'name': name}


def _eq_label(item):
    rec = _eq_record(item)
    if rec is None:
        return None
    return rec.get(u'name')


def _eq_collect(seq):
    items = []
    try:
        for it in seq:
            if it is None:
                continue
            rec = _eq_record(it)
            if rec:
                items.append(rec)
    except Exception:
        return None
    return items


def _extract_equipment(veh):
    """Return (present, items_or_None). present=True only if a real container was found."""
    od = getattr(veh, 'optDevices', None)
    if od is not None:
        for attr in ('installed', 'getInstalled'):
            try:
                val = getattr(od, attr, None)
                seq = val() if callable(val) else val
                if seq is None:
                    continue
                items = _eq_collect(seq)
                return True, items
            except Exception:
                continue
        try:
            items = _eq_collect(od)
            return True, items
        except Exception:
            return True, None

    td, _src = _vehicle_descriptor(veh)
    if td is not None:
        opt = getattr(td, 'optionalDevices', None)
        if opt is not None:
            try:
                return True, _eq_collect(opt)
            except Exception:
                return True, None

    for attr in ('optionalDevices', 'eqs'):
        seq = getattr(veh, attr, None)
        if seq is None:
            continue
        try:
            return True, _eq_collect(seq)
        except Exception:
            return True, None
    return False, None


def _stage0e_mod():
    try:
        from gui.mods.wormuzz_tank_advisor import stage0e as s0e
        return s0e
    except Exception:
        return None


def _pp_action_child_ids(action):
    """Return (left_id, right_id) from modifications[0]/[1] if present."""
    left_id = right_id = None
    try:
        mods = action.modifications
    except Exception:
        return None, None
    try:
        if mods is None:
            return None, None
        if len(mods) > 0:
            left_id = getattr(mods[0], 'actionID', None)
        if len(mods) > 1:
            right_id = getattr(mods[1], 'actionID', None)
    except Exception:
        return left_id, right_id
    return left_id, right_id


def _pp_op_token(op):
    """Normalize MODIFIER_TYPE enum / str → mul|add|set|unknown."""
    if op is None:
        return u'unknown'
    name = getattr(op, 'name', None)
    if name is not None:
        s = unicode(name).lower()
        if s in (u'mul', u'mult', u'multiply'):
            return u'mul'
        if s in (u'add',):
            return u'add'
        if s in (u'set',):
            return u'set'
        return s
    try:
        s = unicode(op).lower()
    except Exception:
        return u'unknown'
    # Enum str may be 'MODIFIER_TYPE.MUL' or 'mul'
    if u'mul' in s and u'add' not in s:
        return u'mul'
    if s.endswith(u'add') or s == u'add' or u'.add' in s:
        return u'add'
    if s in (u'mul', u'mult', u'add', u'set', u'*', u'+'):
        return {u'*': u'mul', u'+': u'add'}.get(s, s)
    return s


def _pp_coerce_modifier_entry(entry, source=u'descriptor_modifiers'):
    """
    Normalize one client modifier entry → dict.
    Proven WG format (attributes_helpers.readModifiers):
      (opType, attrType, attrName, value, filterName)
    """
    if entry is None:
        return None
    if isinstance(entry, dict):
        return {
            u'op': _pp_op_token(
                entry.get(u'op') or entry.get(u'opType') or entry.get('opType')
            ),
            u'attr_type': entry.get(u'attr_type') or entry.get(u'attrType') or entry.get('attrType'),
            u'attr_name': entry.get(u'attr_name') or entry.get(u'attrName') or entry.get('attrName')
            or entry.get(u'name') or entry.get('name'),
            u'value': entry.get(u'value') if u'value' in entry else entry.get('value'),
            u'filter': entry.get(u'filter') or entry.get(u'filterName') or entry.get('filterName'),
            u'source': source,
        }
    try:
        if isinstance(entry, (list, tuple)) and len(entry) >= 4:
            # Proven: (op, attrType, attrName, value[, filter])
            op, attr_type, attr_name, value = entry[0], entry[1], entry[2], entry[3]
            filt = entry[4] if len(entry) >= 5 else None
            return {
                u'op': _pp_op_token(op),
                u'attr_type': attr_type,
                u'attr_name': attr_name,
                u'value': value,
                u'filter': filt,
                u'source': source,
            }
    except Exception:
        return None
    try:
        return {
            u'op': _pp_op_token(
                getattr(entry, 'opType', None) or getattr(entry, 'op', None)
            ),
            u'attr_type': getattr(entry, 'attrType', None),
            u'attr_name': getattr(entry, 'attrName', None) or getattr(entry, 'name', None),
            u'value': getattr(entry, 'value', None),
            u'filter': getattr(entry, 'filterName', None) or getattr(entry, 'filter', None),
            u'source': source,
        }
    except Exception:
        return None


def _pp_flatten_modifiers(raw_mods, source=u'descriptor_modifiers'):
    """Flatten client modifiers container → list of raw dicts. Never mutates."""
    out = []
    if raw_mods is None:
        return out
    if isinstance(raw_mods, dict):
        for k, v in raw_mods.iteritems() if hasattr(raw_mods, 'iteritems') else raw_mods.items():
            if isinstance(v, (list, tuple)):
                for item in v:
                    if isinstance(item, (list, tuple)) and len(item) >= 3:
                        coerced = _pp_coerce_modifier_entry(
                            (item[0], k, item[1], item[2]), source=source,
                        )
                    else:
                        coerced = _pp_coerce_modifier_entry(item, source=source)
                        if coerced is not None and not coerced.get(u'attr_type'):
                            coerced[u'attr_type'] = k
                    if coerced is not None:
                        out.append(coerced)
            else:
                coerced = _pp_coerce_modifier_entry(v, source=source)
                if coerced is not None:
                    if not coerced.get(u'attr_type'):
                        coerced[u'attr_type'] = k
                    out.append(coerced)
        return out
    try:
        iterable = list(raw_mods)
    except Exception:
        coerced = _pp_coerce_modifier_entry(raw_mods, source=source)
        return [coerced] if coerced is not None else out
    for item in iterable:
        if isinstance(item, (list, tuple)) and len(item) == 2 and isinstance(item[1], (list, tuple)):
            attr_type = item[0]
            for sub in item[1]:
                if isinstance(sub, (list, tuple)) and len(sub) >= 3:
                    coerced = _pp_coerce_modifier_entry(
                        (sub[0], attr_type, sub[1], sub[2]), source=source,
                    )
                else:
                    coerced = _pp_coerce_modifier_entry(sub, source=source)
                    if coerced is not None and not coerced.get(u'attr_type'):
                        coerced[u'attr_type'] = attr_type
                if coerced is not None:
                    out.append(coerced)
            continue
        coerced = _pp_coerce_modifier_entry(item, source=source)
        if coerced is not None:
            out.append(coerced)
    return out


# Session dedupe for pp_effect_source_inventory (action_id → logged once)
_PP_EFFECT_INV_SEEN = set()
_PP_EFFECT_SRC_STATS = {
    u'lookups': 0, u'found': 0, u'empty': 0, u'errors': 0,
    u'cache_available': u'unknown', u'cache_type': u'none',
}


def _pp_class_name(obj):
    if obj is None:
        return u'None'
    try:
        return unicode(obj.__class__.__name__)
    except Exception:
        return u'unknown'


def _pp_try_get_post_progression_cache():
    """
    Proven: vehicles.g_cache.postProgression() → PostProgressionCache.
    Read-only catalog; no mutation.
    """
    try:
        from items import vehicles
        g_cache = getattr(vehicles, 'g_cache', None)
        if g_cache is None:
            return None, u'g_cache_missing'
        pp = getattr(g_cache, 'postProgression', None)
        if pp is None:
            return None, u'postProgression_attr_missing'
        # bytecode: CALL_FUNCTION 0 on postProgression
        if callable(pp):
            cache = pp()
        else:
            cache = pp
        if cache is None:
            return None, u'postProgression_none'
        return cache, None
    except Exception as ex:
        return None, u'cache_lookup_error:%s' % ex


def _pp_modifiers_len(raw):
    if raw is None:
        return 0
    try:
        return len(raw)
    except Exception:
        return -1


def _pp_source_attempt(source_name, action_id, side, raw_payload, lookup, reason, obj=None):
    """Build inventory row; never logs full dir/repr."""
    flat = []
    flatten_err = None
    if raw_payload is not None and lookup == u'found':
        try:
            flat = _pp_flatten_modifiers(raw_payload, source=source_name)
        except Exception as ex:
            flatten_err = u'flatten_error:%s' % ex
            lookup = u'error'
            reason = flatten_err
    modifiers_seen = len(flat)
    if lookup == u'found' and modifiers_seen == 0 and flatten_err is None:
        lookup = u'empty'
        if not reason:
            reason = u'modifiers_payload_empty'
    row = {
        u'source': source_name,
        u'lookup': lookup,
        u'object_type': _pp_class_name(obj),
        u'action_id': action_id,
        u'side': side,
        u'descriptors': 1 if obj is not None else 0,
        u'modifiers': modifiers_seen,
        u'reason': reason or lookup,
        u'raw': flat,
    }
    return row


def _pp_read_modifiers_from_mod(mod_item, action_id=None, side=u'unknown'):
    """
    Multi-source read-only lookup (WG 2.3.1 proven order):
    1. simple_mod_underscore_descriptor — SimpleModItem._descriptor.modifiers
    2. g_cache_post_progression_modifications — cache.modifications[action_id].modifiers
    3. gui_wrapper_legacy — old .modifiers / .descriptor.modifiers / getModifiers (fallback)
    """
    attempts = []
    aid = action_id
    if aid is None and mod_item is not None:
        try:
            aid = getattr(mod_item, 'actionID', None)
        except Exception:
            aid = None

    # --- Source 1: _descriptor.modifiers (proven SimpleModItem path) ---
    try:
        desc = None
        if mod_item is not None:
            desc = getattr(mod_item, '_descriptor', None)
        if desc is None:
            attempts.append(_pp_source_attempt(
                u'simple_mod_underscore_descriptor', aid, side, None,
                u'missing', u'_descriptor_absent', obj=mod_item,
            ))
        else:
            raw = getattr(desc, 'modifiers', None)
            if raw is None:
                attempts.append(_pp_source_attempt(
                    u'simple_mod_underscore_descriptor', aid, side, None,
                    u'missing', u'_descriptor_modifiers_absent', obj=desc,
                ))
            else:
                attempts.append(_pp_source_attempt(
                    u'simple_mod_underscore_descriptor', aid, side, raw,
                    u'found', u'cache_descriptor_found', obj=desc,
                ))
    except Exception as ex:
        attempts.append(_pp_source_attempt(
            u'simple_mod_underscore_descriptor', aid, side, None,
            u'error', u'source_lookup_error:%s' % ex, obj=mod_item,
        ))

    # --- Source 2: global PostProgressionCache.modifications[action_id] ---
    try:
        cache, cache_err = _pp_try_get_post_progression_cache()
        if cache is None:
            _PP_EFFECT_SRC_STATS[u'cache_available'] = u'no'
            _PP_EFFECT_SRC_STATS[u'cache_type'] = u'none'
            attempts.append(_pp_source_attempt(
                u'g_cache_post_progression_modifications', aid, side, None,
                u'missing', cache_err or u'cache_descriptor_missing',
            ))
        else:
            _PP_EFFECT_SRC_STATS[u'cache_available'] = u'yes'
            _PP_EFFECT_SRC_STATS[u'cache_type'] = _pp_class_name(cache)
            mods_map = getattr(cache, 'modifications', None)
            if mods_map is None:
                attempts.append(_pp_source_attempt(
                    u'g_cache_post_progression_modifications', aid, side, None,
                    u'missing', u'cache_modifications_attr_missing', obj=cache,
                ))
            elif aid is None:
                attempts.append(_pp_source_attempt(
                    u'g_cache_post_progression_modifications', aid, side, None,
                    u'missing', u'action_id_missing', obj=cache,
                ))
            else:
                try:
                    # may KeyError
                    common_mod = mods_map[aid]
                except Exception:
                    common_mod = None
                    try:
                        common_mod = mods_map.get(aid) if hasattr(mods_map, 'get') else None
                    except Exception:
                        common_mod = None
                if common_mod is None:
                    attempts.append(_pp_source_attempt(
                        u'g_cache_post_progression_modifications', aid, side, None,
                        u'missing', u'cache_descriptor_missing', obj=cache,
                    ))
                else:
                    raw = getattr(common_mod, 'modifiers', None)
                    if raw is None:
                        attempts.append(_pp_source_attempt(
                            u'g_cache_post_progression_modifications', aid, side, None,
                            u'missing', u'cache_modifiers_absent', obj=common_mod,
                        ))
                    else:
                        attempts.append(_pp_source_attempt(
                            u'g_cache_post_progression_modifications', aid, side, raw,
                            u'found', u'cache_descriptor_found', obj=common_mod,
                        ))
    except Exception as ex:
        attempts.append(_pp_source_attempt(
            u'g_cache_post_progression_modifications', aid, side, None,
            u'error', u'source_lookup_error:%s' % ex,
        ))

    # --- Source 3: legacy GUI wrapper (known empty on 0.1.24; keep as fallback) ---
    try:
        raw = None
        reason = u'gui_wrapper_modifiers_empty'
        lookup = u'empty'
        obj = mod_item
        if mod_item is not None:
            if hasattr(mod_item, 'modifiers'):
                try:
                    raw = getattr(mod_item, 'modifiers')
                except Exception as ex:
                    lookup = u'error'
                    reason = u'source_lookup_error:%s' % ex
            if raw is None:
                try:
                    d = getattr(mod_item, 'descriptor', None)
                    if d is not None and hasattr(d, 'modifiers'):
                        raw = getattr(d, 'modifiers')
                        obj = d
                except Exception as ex:
                    lookup = u'error'
                    reason = u'source_lookup_error:%s' % ex
            if raw is None and hasattr(mod_item, 'getModifiers'):
                try:
                    raw = mod_item.getModifiers()
                except Exception as ex:
                    lookup = u'error'
                    reason = u'source_lookup_error:%s' % ex
        if raw is not None and lookup != u'error':
            lookup = u'found'
            reason = u'gui_wrapper_legacy'
        elif lookup != u'error':
            lookup = u'empty'
            reason = u'gui_wrapper_modifiers_empty'
        attempts.append(_pp_source_attempt(
            u'gui_wrapper_legacy', aid, side, raw if lookup == u'found' else None,
            lookup, reason, obj=obj,
        ))
    except Exception as ex:
        attempts.append(_pp_source_attempt(
            u'gui_wrapper_legacy', aid, side, None,
            u'error', u'source_lookup_error:%s' % ex, obj=mod_item,
        ))

    # Pick first successful non-empty flatten
    chosen = None
    for att in attempts:
        _PP_EFFECT_SRC_STATS[u'lookups'] += 1
        if att[u'lookup'] == u'found' and att[u'modifiers'] > 0:
            _PP_EFFECT_SRC_STATS[u'found'] += 1
            chosen = att
            break
        if att[u'lookup'] == u'empty':
            _PP_EFFECT_SRC_STATS[u'empty'] += 1
        elif att[u'lookup'] == u'error':
            _PP_EFFECT_SRC_STATS[u'errors'] += 1

    inventory = attempts
    if chosen is not None:
        return chosen[u'raw'], None, inventory, u'descriptor_modifiers_resolved'
    # all empty / missing
    reasons = [a[u'reason'] for a in attempts]
    return [], u'all_effect_sources_empty', inventory, u','.join(reasons)[:96]


def _pp_inventory_log_lines(side, action_id, inventory):
    """Deduped inventory lines for one action_id (once per session)."""
    lines = []
    key = action_id
    if key in _PP_EFFECT_INV_SEEN:
        return lines
    _PP_EFFECT_INV_SEEN.add(key)
    for att in inventory or []:
        lines.append(
            u'pp_effect_source_inventory action_id=%s side=%s source=%s lookup=%s '
            u'object_type=%s descriptors=%s modifiers=%s reason=%s' % (
                att.get(u'action_id'),
                side,
                att.get(u'source'),
                att.get(u'lookup'),
                att.get(u'object_type'),
                att.get(u'descriptors'),
                att.get(u'modifiers'),
                unicode(att.get(u'reason') or u'')[:64],
            )
        )
    return lines


def _pp_source_summary_line():
    return (
        u'pp_effect_source_summary cache_available=%s cache_type=%s lookups=%s '
        u'found=%s empty=%s errors=%s' % (
            _PP_EFFECT_SRC_STATS.get(u'cache_available'),
            _PP_EFFECT_SRC_STATS.get(u'cache_type'),
            _PP_EFFECT_SRC_STATS.get(u'lookups'),
            _PP_EFFECT_SRC_STATS.get(u'found'),
            _PP_EFFECT_SRC_STATS.get(u'empty'),
            _PP_EFFECT_SRC_STATS.get(u'errors'),
        )
    )


def _pp_read_modifiers_from_mod_legacy_compat(mod_item):
    """Back-compat 2-tuple API used only if needed."""
    raw, err, _inv, _reason = _pp_read_modifiers_from_mod(mod_item)
    return raw, err


def _pp_action_child_mods(action):
    """Return (left_mod, right_mod) objects from modifications[0]/[1]."""
    left = right = None
    try:
        mods = action.modifications
        if mods is None:
            return None, None
        if len(mods) > 0:
            left = mods[0]
        if len(mods) > 1:
            right = mods[1]
    except Exception:
        return left, right
    return left, right


def _pp_active_action_ids(pp):
    """Read-only active modification action IDs if API present."""
    ids = []
    if pp is None:
        return ids
    try:
        if hasattr(pp, 'getActiveModifications'):
            for m in pp.getActiveModifications() or []:
                try:
                    aid = getattr(m, 'actionID', None)
                    if aid is not None:
                        ids.append(aid)
                except Exception:
                    continue
    except Exception:
        return ids
    return ids


def _pp_step_state_name(step):
    try:
        st = step.getState()
    except Exception:
        return None
    if st is None:
        return None
    name = getattr(st, 'name', None)
    if name is not None:
        return name
    try:
        return unicode(st)
    except Exception:
        return None


def _pp_read_step_scalars(step, step_index):
    """Read-only scalar extraction from PostProgressionStepItem — no mutators."""
    data = {u'step_index': step_index, u'purchased_known': False}
    try:
        data[u'step_id'] = getattr(step, 'stepID', None)
    except Exception as ex:
        data[u'step_error'] = u'stepID:%s' % ex
        return data
    try:
        data[u'is_locked'] = bool(step.isLocked()) if hasattr(step, 'isLocked') else None
    except Exception:
        data[u'is_locked'] = None
    try:
        data[u'is_unlocked'] = bool(step.isUnlocked()) if hasattr(step, 'isUnlocked') else None
    except Exception:
        data[u'is_unlocked'] = None
    try:
        data[u'is_received'] = bool(step.isReceived()) if hasattr(step, 'isReceived') else None
    except Exception:
        data[u'is_received'] = None
    try:
        data[u'is_restricted'] = bool(step.isRestricted()) if hasattr(step, 'isRestricted') else None
    except Exception:
        data[u'is_restricted'] = None
    data[u'state_name'] = _pp_step_state_name(step)
    try:
        action = step.action
    except Exception as ex:
        data[u'step_error'] = u'action:%s' % ex
        return data
    try:
        data[u'is_multi'] = bool(action.isMultiAction())
    except Exception:
        data[u'is_multi'] = None
    try:
        data[u'action_id'] = getattr(action, 'actionID', None)
    except Exception:
        data[u'action_id'] = None
    if data.get(u'is_multi') is True:
        left_id, right_id = _pp_action_child_ids(action)
        data[u'left_action_id'] = left_id
        data[u'right_action_id'] = right_id
        purchased = None
        purchased_idx = None
        try:
            if hasattr(action, 'getPurchasedID'):
                purchased = action.getPurchasedID()
                data[u'purchased_known'] = True
            elif hasattr(action, 'getActiveID'):
                purchased = action.getActiveID()
                data[u'purchased_known'] = True
        except Exception as ex:
            data[u'step_error'] = (data.get(u'step_error') or u'') + u'|purchased:%s' % ex
        data[u'purchased_id'] = purchased
        try:
            if hasattr(action, 'getPurchasedIdx'):
                purchased_idx = action.getPurchasedIdx()
        except Exception:
            purchased_idx = None
        data[u'purchased_idx'] = purchased_idx
        pair_type = None
        if purchased is not None and hasattr(action, 'getInnerPairType'):
            try:
                pair_type = action.getInnerPairType(purchased)
            except Exception:
                pair_type = None
        data[u'pair_type'] = pair_type
        # Stage 0L-A — read-only modifiers for both sides (no mutation)
        left_mod, right_mod = _pp_action_child_mods(action)
        inv_lines = []
        try:
            left_raw, left_err, left_inv, left_reason = _pp_read_modifiers_from_mod(
                left_mod, action_id=left_id, side=u'left',
            )
            data[u'left_modifiers'] = left_raw
            data[u'left_source_reason'] = left_reason
            if left_err:
                data[u'left_error'] = left_err
            inv_lines.extend(_pp_inventory_log_lines(u'left', left_id, left_inv))
        except Exception as ex:
            data[u'left_modifiers'] = []
            data[u'left_error'] = u'left_mod_fail:%s' % ex
        try:
            right_raw, right_err, right_inv, right_reason = _pp_read_modifiers_from_mod(
                right_mod, action_id=right_id, side=u'right',
            )
            data[u'right_modifiers'] = right_raw
            data[u'right_source_reason'] = right_reason
            if right_err:
                data[u'right_error'] = right_err
            inv_lines.extend(_pp_inventory_log_lines(u'right', right_id, right_inv))
        except Exception as ex:
            data[u'right_modifiers'] = []
            data[u'right_error'] = u'right_mod_fail:%s' % ex
        if inv_lines:
            data[u'source_inventory_lines'] = inv_lines
    return data


def _stage0l_mod():
    try:
        from gui.mods.wormuzz_tank_advisor import stage0l as s0l
        return s0l
    except Exception:
        return None


def _pp_effects_rows_from_step_datas(step_datas, pp_model, active_ids=None):
    """Merge Stage 0E pair records with modifier payloads (pairs only)."""
    rows = []
    if not isinstance(pp_model, dict):
        return rows
    # index step_datas by step_id / step_index
    by_id = {}
    by_idx = {}
    for sd in step_datas or []:
        if not isinstance(sd, dict):
            continue
        if sd.get(u'step_id') is not None:
            by_id[sd.get(u'step_id')] = sd
        if sd.get(u'step_index') is not None:
            by_idx[sd.get(u'step_index')] = sd
    for p in pp_model.get(u'pairs') or []:
        if not isinstance(p, dict):
            continue
        sd = by_id.get(p.get(u'pair_id'))
        if sd is None:
            sd = by_idx.get(p.get(u'pair_index'))
        if sd is None:
            sd = {}
        # skip if underlying step was single (should not appear in pairs)
        if sd.get(u'is_multi') is False:
            continue
        rows.append({
            u'pair_index': p.get(u'pair_index'),
            u'pair_id': p.get(u'pair_id'),
            u'unlock_state': p.get(u'unlock_state'),
            u'selected_side': p.get(u'selected_side'),
            u'selected_action_id': p.get(u'selected_action_id'),
            u'left_action_id': p.get(u'left_action_id'),
            u'right_action_id': p.get(u'right_action_id'),
            u'left_modifiers': sd.get(u'left_modifiers') or [],
            u'right_modifiers': sd.get(u'right_modifiers') or [],
            u'left_error': sd.get(u'left_error') or sd.get(u'left_source_reason'),
            u'right_error': sd.get(u'right_error') or sd.get(u'right_source_reason'),
            u'active_action_ids': active_ids,
            u'source': u'simple_mod_underscore_descriptor',
            u'reason': p.get(u'reason'),
            u'pair_type_proof': p.get(u'pair_type_proof'),
        })
    return rows


def _pp_selected_pairs(pp):
    """Legacy pair list + Stage 0E model + Stage 0L-A effects (read-only)."""
    s0e = _stage0e_mod()
    s0l = _stage0l_mod()
    step_datas = []
    effects_model = None
    try:
        steps = list(pp.iterOrderedSteps())
    except Exception as ex:
        if s0e is not None:
            model = s0e.build_post_progression_model(None, present=True, error=u'iterOrderedSteps:%s' % ex)
            if s0l is not None:
                effects_model = s0l.build_post_progression_effects(
                    None, present=True, error=u'iterOrderedSteps:%s' % ex,
                )
            return s0e.legacy_selected_pairs(model), model, effects_model
        return [], None, None
    for i, step in enumerate(steps):
        try:
            step_datas.append(_pp_read_step_scalars(step, i))
        except Exception as ex:
            step_datas.append({
                u'step_index': i,
                u'step_error': u'%s' % ex,
            })
    model = None
    if s0e is not None:
        model = s0e.build_post_progression_model(step_datas, present=True)
        legacy = s0e.legacy_selected_pairs(model)
    else:
        legacy = []
        pair_i = 0
        for step in steps:
            try:
                if not step.action.isMultiAction():
                    continue
            except Exception:
                continue
            pair_i += 1
            if _snap is not None:
                legacy.append(_snap.classify_pp_pair(step, pair_i))
            else:
                legacy.append({
                    u'idx': pair_i, u'state': u'unknown', u'choice': None,
                    u'mod_id': None, u'reason': u'no_snap',
                })
    if s0l is not None and model is not None:
        try:
            active_ids = _pp_active_action_ids(pp)
            rows = _pp_effects_rows_from_step_datas(step_datas, model, active_ids=active_ids)
            effects_model = s0l.build_post_progression_effects(rows, present=True)
            inv = []
            for sd in step_datas:
                if isinstance(sd, dict):
                    inv.extend(sd.get(u'source_inventory_lines') or [])
            if isinstance(effects_model, dict):
                effects_model[u'source_inventory_lines'] = inv
                effects_model[u'source_summary_line'] = _pp_source_summary_line()
        except Exception as ex:
            effects_model = s0l.build_post_progression_effects(
                None, present=True, error=u'effects_build:%s' % ex,
            )
    return legacy, model, effects_model


def _extract_raw(veh, preloaded_vehicle_stats=None):
    raw = {u'has_vehicle': False}
    if veh is None:
        return raw
    raw[u'has_vehicle'] = True

    cd = getattr(veh, 'intCD', None)
    if cd is None:
        cd = getattr(veh, 'compactDescr', None)
    if cd is not None:
        raw[u'compactDescr'] = _safe_int(cd)

    name = None
    try:
        t = getattr(veh, 'type', None)
        name = getattr(t, 'name', None) if t is not None else None
    except Exception:
        name = None
    if not name:
        try:
            from items import vehicles
            if raw.get(u'compactDescr') is not None:
                vt = vehicles.getVehicleType(raw[u'compactDescr'])
                name = getattr(vt, 'name', None)
        except Exception:
            name = None
    if name is not None:
        raw[u'internal_name'] = name
        try:
            if u':' in unicode(name):
                raw[u'nation_name'] = unicode(name).split(u':', 1)[0]
        except Exception:
            pass

    un = getattr(veh, 'userName', None)
    if un is not None:
        raw[u'user_name'] = un

    # nation_id: parseIntCompactDescr → (itemType, nationId, innationId)
    try:
        from items import vehicles
        cd_val = raw.get(u'compactDescr')
        if cd_val is not None:
            try:
                _item_type, nation_id, _inn = vehicles.parseIntCompactDescr(int(cd_val))
                raw[u'nation_id'] = int(nation_id)
            except Exception:
                pass
            try:
                vt = vehicles.getVehicleType(cd_val)
                raw[u'level'] = int(vt.level)
                raw[u'tags'] = list(vt.tags)
            except Exception:
                pass
    except Exception:
        pass

    if u'level' not in raw:
        try:
            raw[u'level'] = int(veh.level)
        except Exception:
            pass

    if u'tags' not in raw:
        try:
            td, _ = _vehicle_descriptor(veh)
            t = getattr(td, 'type', None) if td is not None else None
            tags = getattr(t, 'tags', None) if t is not None else None
            if tags is not None:
                raw[u'tags'] = list(tags)
        except Exception:
            pass

    # class for Stage 0J / consumers (snapshot also derives from tags)
    try:
        raw[u'vehicle_class'] = _vehicle_class_from_veh(veh)
    except Exception:
        raw[u'vehicle_class'] = None

    # Combat traits for TD/HT/MT/LT/SPG profiles
    try:
        td_ct, _ = _vehicle_descriptor(veh)
        traits = {}
        if raw.get(u'vehicle_class') == u'SPG':
            from gui.mods.wormuzz_tank_advisor import spg_combat_profile as spgcp
            traits = spgcp.extract_spg_traits_from_descr(td_ct) if td_ct is not None else {}
        if not traits:
            from gui.mods.wormuzz_tank_advisor import lt_combat_profile as ltcp
            traits = ltcp.extract_lt_traits_from_descr(td_ct) if td_ct is not None else {}
        if not traits:
            from gui.mods.wormuzz_tank_advisor import mt_combat_profile as mtcp
            traits = mtcp.extract_mt_traits_from_descr(td_ct) if td_ct is not None else {}
        if not traits:
            from gui.mods.wormuzz_tank_advisor import ht_combat_profile as htcp
            traits = htcp.extract_ht_traits_from_descr(td_ct) if td_ct is not None else {}
        if not traits:
            from gui.mods.wormuzz_tank_advisor import td_combat_profile as tcp
            traits = tcp.extract_combat_traits_from_descr(td_ct) if td_ct is not None else {}
        if raw.get(u'gun_splash_radius') is not None and traits.get(u'splash_radius') is None:
            traits[u'splash_radius'] = raw.get(u'gun_splash_radius')
        if raw.get(u'gun_stun_duration') is not None and traits.get(u'stun_duration') is None:
            traits[u'stun_duration'] = raw.get(u'gun_stun_duration')
        if raw.get(u'gun_elevation') is not None and traits.get(u'gun_elevation') is None:
            traits[u'gun_elevation'] = raw.get(u'gun_elevation')
        if traits.get(u'hp') is not None:
            raw[u'max_health'] = traits.get(u'hp')
            raw[u'hp'] = traits.get(u'hp')
        if traits.get(u'speed') is not None:
            raw[u'max_speed'] = traits.get(u'speed')
        if traits.get(u'armor_front') is not None:
            raw[u'armor_front'] = traits.get(u'armor_front')
        if traits.get(u'armor_turret') is not None:
            raw[u'armor_turret'] = traits.get(u'armor_turret')
        if traits.get(u'gun_depression') is not None:
            raw[u'gun_depression'] = traits.get(u'gun_depression')
        if u'has_turret' in traits:
            raw[u'has_turret'] = traits.get(u'has_turret')
        if traits.get(u'camouflage') is not None:
            raw[u'camouflage'] = traits.get(u'camouflage')
        if traits.get(u'camouflage_still') is not None:
            raw[u'camouflage_still'] = traits.get(u'camouflage_still')
        if traits.get(u'camouflage_moving') is not None:
            raw[u'camouflage_moving'] = traits.get(u'camouflage_moving')
        if traits.get(u'siege_mode') is not None:
            raw[u'siege_mode'] = traits.get(u'siege_mode')
        if traits.get(u'specific_power') is not None:
            raw[u'specific_power'] = traits.get(u'specific_power')
        if traits.get(u'engine_power') is not None:
            raw[u'engine_power'] = traits.get(u'engine_power')
        if traits.get(u'view_range') is not None:
            raw[u'view_range'] = traits.get(u'view_range')
            raw[u'circular_vision_radius'] = traits.get(u'view_range')
        if traits.get(u'wheeled') is not None:
            raw[u'wheeled'] = traits.get(u'wheeled')
        if traits.get(u'stabilization') is not None:
            raw[u'stabilization'] = traits.get(u'stabilization')
        if traits.get(u'tags') is not None:
            raw[u'tags'] = traits.get(u'tags')
        raw[u'combat_traits'] = traits
    except Exception:
        try:
            from gui.mods.wormuzz_tank_advisor import mt_combat_profile as mtcp
            td_ct, _ = _vehicle_descriptor(veh)
            traits = mtcp.extract_mt_traits_from_descr(td_ct) if td_ct is not None else {}
            if traits.get(u'hp') is not None:
                raw[u'max_health'] = traits.get(u'hp')
                raw[u'hp'] = traits.get(u'hp')
            if traits.get(u'speed') is not None:
                raw[u'max_speed'] = traits.get(u'speed')
            if traits.get(u'armor_front') is not None:
                raw[u'armor_front'] = traits.get(u'armor_front')
            if traits.get(u'view_range') is not None:
                raw[u'view_range'] = traits.get(u'view_range')
            raw[u'combat_traits'] = traits
        except Exception:
            try:
                from gui.mods.wormuzz_tank_advisor import ht_combat_profile as htcp
                td_ct, _ = _vehicle_descriptor(veh)
                traits = htcp.extract_ht_traits_from_descr(td_ct) if td_ct is not None else {}
                if traits.get(u'hp') is not None:
                    raw[u'max_health'] = traits.get(u'hp')
                    raw[u'hp'] = traits.get(u'hp')
                if traits.get(u'speed') is not None:
                    raw[u'max_speed'] = traits.get(u'speed')
                if traits.get(u'armor_front') is not None:
                    raw[u'armor_front'] = traits.get(u'armor_front')
                raw[u'combat_traits'] = traits
            except Exception:
                pass

    # gun
    td, src = _vehicle_descriptor(veh)
    gun_ok = False
    if td is not None:
        try:
            gun_ok = _fill_gun_from_td(raw, td, unicode(src) if src else u'fitted')
        except Exception as ex:
            raw[u'gun_probe_note'] = u'td_fail:%s' % ex
    if not gun_ok and raw.get(u'compactDescr') is not None:
        if _fill_gun_stock(raw, raw[u'compactDescr']):
            gun_ok = True
            raw[u'gun_probe_note'] = u'stock_fallback'
        elif u'gun_probe_note' not in raw:
            raw[u'gun_probe_note'] = u'no_gun'

    # equipment
    eq_present, eq_items = _extract_equipment(veh)
    if eq_present:
        raw[u'equipment_present'] = True
        raw[u'equipment_items'] = eq_items

    # Stage 0K-A — installed consumables (read-only; no advice)
    try:
        raw[u'consumables'] = _extract_consumables_model(veh)
    except Exception as ex:
        raw[u'consumables_note'] = u'consumables_fail:%s' % ex
        s0k = _stage0k_mod()
        if s0k is not None:
            raw[u'consumables'] = s0k.build_consumables_model(None, present=False, error=u'extract_exception')
        else:
            raw[u'consumables'] = {
                u'status': u'error', u'slots_count': 0, u'occupied_count': 0,
                u'empty_count': 0, u'items': [], u'slot_signature': u'',
                u'reason': u'extract_exception',
            }

    # Stage 0A-S — installed shells / ammo layout (read-only)
    try:
        raw[u'shells'] = _extract_shells_model(veh, raw)
    except Exception as ex:
        raw[u'shells_note'] = u'shells_fail:%s' % ex
        s0sh = _stage0_shells_mod()
        if s0sh is not None:
            raw[u'shells'] = s0sh.build_shells_model(None, present=False, error=u'extract_exception')
        else:
            raw[u'shells'] = {u'status': u'error', u'items': [], u'reason': u'extract_exception'}

    # post progression (Stage 0E choice + Stage 0L-A effects — read-only)
    try:
        pp = getattr(veh, 'postProgression', None)
        if pp is not None:
            raw[u'post_progression_present'] = True
            pairs, model, effects = _pp_selected_pairs(pp)
            raw[u'pp_pair_step_count'] = len(pairs)
            raw[u'pp_selected_pairs'] = pairs
            if model is not None:
                raw[u'post_progression_model'] = model
                raw[u'pp_step_count'] = model.get(u'steps_count')
            else:
                steps = 0
                try:
                    for _s in pp.iterOrderedSteps():
                        steps += 1
                except Exception:
                    steps = None
                raw[u'pp_step_count'] = steps
            if effects is not None:
                raw[u'pp_effects'] = effects
            else:
                s0l = _stage0l_mod()
                if s0l is not None:
                    raw[u'pp_effects'] = s0l.build_post_progression_effects([], present=True)
        else:
            s0e = _stage0e_mod()
            if s0e is not None:
                raw[u'post_progression_model'] = s0e.build_post_progression_model(
                    None, present=False,
                )
            s0l = _stage0l_mod()
            if s0l is not None:
                raw[u'pp_effects'] = s0l.build_post_progression_effects(
                    None, present=False,
                )
    except Exception as ex:
        raw[u'pp_note'] = u'pp_fail:%s' % ex
        s0e = _stage0e_mod()
        if s0e is not None:
            raw[u'post_progression_model'] = s0e.build_post_progression_model(
                None, present=True, error=u'%s' % ex,
            )
        s0l = _stage0l_mod()
        if s0l is not None:
            raw[u'pp_effects'] = s0l.build_post_progression_effects(
                None, present=True, error=u'%s' % ex,
            )

    # Stage 0D — parameter sources, slots, compatibility (read-only; no install/buy)
    try:
        _fill_stage0d(raw, veh, td if td is not None else None)
    except Exception as ex:
        raw[u'stage0d_note'] = u'stage0d_fail:%s' % ex

    # Stage 0F — crew / skills (read-only; no PII; no mutators)
    try:
        raw[u'crew_model'] = _extract_crew(veh)
    except Exception as ex:
        raw[u'crew_note'] = u'crew_fail:%s' % ex
        s0f = _stage0f_mod()
        if s0f is not None:
            raw[u'crew_model'] = s0f.build_crew_model(None, present=True, error=u'%s' % ex)

    # Stage 0G — vehicle random stats (local dossier only; no network/request)
    try:
        if preloaded_vehicle_stats is not None:
            raw[u'vehicle_stats'] = preloaded_vehicle_stats
        else:
            raw[u'vehicle_stats'] = _extract_vehicle_stats(veh)
    except Exception as ex:
        raw[u'stats_note'] = u'stats_fail:%s' % ex
        s0g = _stage0g_mod()
        if s0g is not None:
            raw[u'vehicle_stats'] = s0g.build_vehicle_stats_model({}, error=u'%s' % ex)

    # Stage 0H — own-vehicle comparative baseline (session cache; no network)
    try:
        raw[u'player_baseline'] = _extract_player_baseline(veh, raw.get(u'vehicle_stats'))
    except Exception as ex:
        raw[u'baseline_note'] = u'baseline_fail:%s' % ex
        s0h = _stage0h_mod()
        if s0h is not None:
            raw[u'player_baseline'] = s0h.build_player_baseline(
                {u'mode': u'random', u'battles': 0}, [],
            )
            raw[u'player_baseline'][u'status'] = u'error'
            raw[u'player_baseline'][u'reason'] = u'%s' % ex
    # Style profile reads the same session cache — no second inventory scan.
    try:
        cache = _get_session_cache()
        if cache is not None and cache.is_ready():
            raw[u'owned_vehicle_snaps'] = list(cache.entries.values())
            try:
                from gui.mods.wormuzz_tank_advisor import player_style_profile as psp
                sel_cd = raw.get(u'compactDescr')
                built_before = getattr(cache, 'style_profile', None) is not None
                model = psp.get_or_build_style_profile(cache, selected_int_cd=sel_cd)
                raw[u'style_profile'] = model
                if not built_before and isinstance(model, dict):
                    line = model.get(u'debug_line') or psp.format_cache_debug_line(
                        model.get(u'cache_summary'), model.get(u'status'))
                    _info(line)
                    unk = model.get(u'roles_unknown')
                    if unk:
                        _info(u'player_style_profile_cache roles_unknown_excluded=%s' % unk)
            except Exception as ex:
                raw[u'style_profile'] = None
                _info(u'player_style_profile_cache status=error reason=%s' % ex)
        else:
            raw[u'owned_vehicle_snaps'] = []
            raw[u'style_profile'] = None
    except Exception:
        raw[u'owned_vehicle_snaps'] = []
        raw[u'style_profile'] = None

    try:
        raw[u'tank_progress_lines'] = _extract_tank_progress(raw)
    except Exception:
        raw[u'tank_progress_lines'] = []

    # Stage 0I — deterministic vehicle-fit signal (no UI / no final advice)
    try:
        raw[u'vehicle_fit'] = _extract_vehicle_fit(raw.get(u'player_baseline'))
    except Exception as ex:
        raw[u'fit_note'] = u'fit_fail:%s' % ex
        s0i = _stage0i_mod()
        if s0i is not None:
            raw[u'vehicle_fit'] = s0i.build_vehicle_fit(None)
            raw[u'vehicle_fit'][u'status'] = u'error'
            raw[u'vehicle_fit'][u'reason_codes'] = [u'fit_exception']

    # Stage 0J — equipment setup advice (read-only; no mutation)
    try:
        raw[u'setup_advice'] = _extract_setup_advice(raw)
    except Exception as ex:
        raw[u'setup_note'] = u'setup_fail:%s' % ex
        s0j = _stage0j_mod()
        if s0j is not None:
            raw[u'setup_advice'] = s0j.build_setup_advice({})
            raw[u'setup_advice'][u'status'] = u'error'
            raw[u'setup_advice'][u'limitations'] = [u'setup_exception']

    # Stage 0K-B — consumables advice (diagnostic; no final user advice)
    try:
        raw[u'consumables_advice'] = _extract_consumables_advice(raw)
    except Exception as ex:
        raw[u'consumables_advice_note'] = u'consumables_advice_fail:%s' % ex
        s0ka = _stage0k_advice_mod()
        if s0ka is not None:
            raw[u'consumables_advice'] = s0ka.build_consumables_advice({})
            raw[u'consumables_advice'][u'status'] = u'error'
            raw[u'consumables_advice'][u'reason_codes'] = [u'advice_exception']

    try:
        raw[u'ammo_advice'] = _extract_ammo_advice(raw)
    except Exception as ex:
        raw[u'ammo_advice_note'] = u'ammo_advice_fail:%s' % ex
        amadv = _ammo_advice_mod()
        if amadv is not None:
            raw[u'ammo_advice'] = amadv.build_ammo_advice({u'shells': raw.get(u'shells')})
            raw[u'ammo_advice'][u'status'] = u'error'

    return raw


def _stage0d_mod():
    try:
        from gui.mods.wormuzz_tank_advisor import stage0d as s0d
        return s0d
    except Exception:
        return None


def _stage0k_mod():
    try:
        from gui.mods.wormuzz_tank_advisor import stage0k as s0k
        return s0k
    except Exception:
        return None


def _stage0k_advice_mod():
    try:
        from gui.mods.wormuzz_tank_advisor import stage0k_advice as s0ka
        return s0ka
    except Exception:
        return None


def _stage0_shells_mod():
    try:
        from gui.mods.wormuzz_tank_advisor import stage0_shells as s0sh
        return s0sh
    except Exception:
        return None


def _ammo_advice_mod():
    try:
        from gui.mods.wormuzz_tank_advisor import ammo_advice as amadv
        return amadv
    except Exception:
        return None


def _shot_row_from_gun_shot(shot, index):
    sd = {
        u'index': index,
        u'evidence': [u'gun.shots[%d]' % index],
    }
    if _snap is None or shot is None:
        return sd
    shell, src = _snap.resolve_shell_from_shot(shot)
    if src:
        sd[u'evidence'].append(src)
    if shell is not None:
        sd[u'shell'] = shell
        for attr in (u'userString', u'userName'):
            try:
                v = getattr(shell, attr, None)
                if v is not None and callable(v):
                    v = v()
                if v:
                    sd[u'local_name'] = unicode(v) if isinstance(v, unicode) else unicode(str(v))
                    sd[u'evidence'].append(u'shell.%s' % attr)
                    break
            except Exception:
                pass
        if u'local_name' not in sd:
            try:
                st = getattr(shell, u'type', None)
                if st is not None:
                    for attr in (u'userString', u'userName'):
                        v = getattr(st, attr, None)
                        if v is not None and callable(v):
                            v = v()
                        if v:
                            sd[u'local_name'] = unicode(v) if isinstance(v, unicode) else unicode(str(v))
                            sd[u'evidence'].append(u'shell.type.%s' % attr)
                            break
            except Exception:
                pass
    kind = _snap.read_shell_kind(shell)
    sd[u'kind'] = kind.get(u'value') or kind.get(u'raw')
    sd[u'kind_status'] = kind.get(u'status')
    sd[u'kind_raw'] = kind.get(u'raw')
    dmg = _snap.parse_shell_damage(shell)
    sd[u'damage'] = dmg.get(u'value')
    try:
        pp = getattr(shot, 'piercingPower', None)
        if pp is not None and len(pp):
            sd[u'penetration'] = int(pp[0])
    except Exception:
        pass
    if shell is not None:
        try:
            spd = getattr(shell, 'speed', None)
            if spd is not None:
                sd[u'speed'] = int(spd)
        except Exception:
            pass
        for attr, key in ((u'explosionRadius', u'splash_radius'), (u'stunDuration', u'stun_duration')):
            try:
                v = getattr(shell, attr, None)
                if v is None and hasattr(shell, 'type'):
                    v = getattr(shell.type, attr, None)
                if v is not None:
                    sd[key] = float(v)
            except Exception:
                pass
    return sd


def _read_shell_layout(veh):
    counts = []
    layout_ok = False
    shells_eq = getattr(veh, 'shells', None)
    if shells_eq is None:
        return counts, layout_ok
    layout = getattr(shells_eq, 'layout', None)
    if layout is not None:
        try:
            for i in range(len(layout)):
                try:
                    counts.append(int(layout[i] or 0))
                except Exception:
                    counts.append(0)
            layout_ok = len(counts) > 0
        except Exception:
            counts = []
    if not layout_ok:
        installed = getattr(shells_eq, 'installed', None)
        if installed is not None:
            try:
                for i in range(len(installed)):
                    item = installed[i]
                    cnt = 0
                    try:
                        cnt = int(getattr(item, 'count', None))
                    except Exception:
                        cnt = None
                    if cnt is None:
                        try:
                            cnt = int(item)
                        except Exception:
                            cnt = 0
                    counts.append(cnt)
                layout_ok = len(counts) > 0
            except Exception:
                counts = []
    return counts, layout_ok


def _shell_item_int_cd(item):
    if item is None:
        return None
    try:
        cd = getattr(item, 'intCD', None)
        if cd is not None:
            return int(cd)
    except Exception:
        pass
    try:
        d = getattr(item, 'descriptor', None)
        if d is not None:
            cd = getattr(d, 'compactDescr', None)
            if cd is not None:
                return int(cd)
    except Exception:
        pass
    try:
        cd = getattr(item, 'compactDescr', None)
        if cd is not None:
            return int(cd)
    except Exception:
        pass
    return None


def _shell_item_count(item):
    if item is None:
        return None
    for attr in ('count', 'quantity', 'amount'):
        try:
            if hasattr(item, attr):
                return int(getattr(item, attr))
        except Exception:
            pass
    return None


def _parse_intcd_count_map(mapping):
    s0sh = _stage0_shells_mod()
    if s0sh is not None and hasattr(s0sh, 'parse_intcd_count_map'):
        return s0sh.parse_intcd_count_map(mapping)
    out = {}
    if mapping is None:
        return out
    try:
        items = mapping.iteritems() if hasattr(mapping, 'iteritems') else mapping.items()
        for k, v in items:
            try:
                cd = int(k)
                cnt = int(v)
                if cd > 0 and 0 <= cnt <= 256:
                    out[cd] = cnt
            except Exception:
                pass
    except Exception:
        pass
    return out


def _read_shell_layout_sources(veh):
    """Read in-tank shell counts keyed by intCD (WG layoutDict); not warehouse."""
    shells_eq = getattr(veh, 'shells', None)
    if shells_eq is None:
        return None, None, u'missing', u''

    for attr, src in (
        ('layoutDict', u'layoutDict'),
        ('installedDict', u'installedDict'),
    ):
        m = _parse_intcd_count_map(getattr(shells_eq, attr, None))
        if m:
            return m, None, src, src

    installed = getattr(shells_eq, 'installed', None)
    if installed is not None:
        m = {}
        try:
            for i in range(len(installed)):
                item = installed[i]
                if item is None:
                    continue
                cd = _shell_item_int_cd(item)
                cnt = _shell_item_count(item)
                if cd is not None and cnt is not None:
                    m[cd] = cnt
            if m:
                return m, None, u'installed', u'installed'
        except Exception:
            pass

    layout = getattr(shells_eq, 'layout', None)
    if layout is not None:
        try:
            vals = [layout[i] for i in range(len(layout))]
        except Exception:
            vals = []
        if vals:
            counts = []
            all_small = True
            for v in vals:
                try:
                    n = int(v or 0)
                except Exception:
                    all_small = False
                    break
                if n > 256:
                    all_small = False
                    break
                counts.append(n)
            if all_small and counts:
                return None, counts, u'layout_list', u'layout_list'
    return None, None, u'unavailable', u''


def _read_gun_shots_list(gun):
    if gun is None:
        return None, 0, False
    shots = getattr(gun, 'shots', None)
    if shots is None:
        shots = getattr(gun, 'shot', None)
    try:
        nshots = len(shots) if shots is not None else 0
    except Exception:
        nshots = 0
        shots = None
    return shots, nshots, bool(shots is not None and nshots > 0)


def _extract_shells_model(veh, raw):
    """
    Fitted gun: veh.descriptor.gun (same path as gun extractor).
    Layout: veh.shells.layout / installed. Telemetry from gun snapshot in raw.
    Read-only. Does not mutate loadout.
    """
    s0sh = _stage0_shells_mod()
    td, gun_src = _vehicle_descriptor(veh)
    gun = getattr(td, 'gun', None) if td is not None else None
    source_label = u'veh.%s.gun' % (gun_src or u'descriptor')

    shots, nshots, shots_ok = _read_gun_shots_list(gun)
    layout_map, layout_list, layout_src, layout_src_detail = _read_shell_layout_sources(veh)

    clip_size = raw.get(u'gun_clip_size') if isinstance(raw, dict) else None
    loading = raw.get(u'gun_loading_system') if isinstance(raw, dict) else None
    intra = raw.get(u'gun_intra_clip_reload') if isinstance(raw, dict) else None

    capacity = None
    if gun is not None:
        try:
            capacity = int(getattr(gun, 'maxAmmo', None))
        except Exception:
            capacity = None
    if (capacity is None or capacity <= 0) and layout_list:
        try:
            capacity = sum(int(x or 0) for x in layout_list)
        except Exception:
            capacity = None

    shot_cds = []
    rows = []
    resolved = None
    layout_ok = False
    current_status = u'unknown'
    current_source = layout_src_detail or layout_src
    if shots_ok:
        for i in range(int(nshots)):
            shot = None
            try:
                shot = shots[i]
            except Exception:
                shot = None
            int_cd = None
            if s0sh is not None and hasattr(s0sh, 'shell_int_cd_from_shot'):
                try:
                    int_cd = s0sh.shell_int_cd_from_shot(shot)
                except Exception:
                    int_cd = None
            shot_cds.append((i, int_cd))
        if s0sh is not None and hasattr(s0sh, 'resolve_shot_counts'):
            resolved = s0sh.resolve_shot_counts(
                shot_cds, layout_map, layout_list, capacity)
        counts = (resolved or {}).get(u'counts') or []
        current_status = (resolved or {}).get(u'status') or u'unknown'
        current_source = (resolved or {}).get(u'source') or layout_src_detail or layout_src
        layout_ok = current_status == u'ok'
        for i in range(int(nshots)):
            shot = None
            try:
                shot = shots[i]
            except Exception:
                shot = None
            sd = _shot_row_from_gun_shot(shot, i)
            cnt = counts[i] if i < len(counts) else 0
            row = {u'index': i, u'shot': sd, u'count': cnt}
            if i < len(shot_cds) and shot_cds[i][1] is not None:
                row[u'int_cd'] = shot_cds[i][1]
            rows.append(row)

    if s0sh is None:
        model = {
            u'status': u'partial',
            u'capacity': capacity,
            u'items': rows,
            u'reason': u'no_stage0_shells_module',
        }
    else:
        model = s0sh.build_shells_model_from_gun_source(
            gun_present=(gun is not None),
            shot_rows=rows,
            capacity=capacity,
            shots_available=shots_ok,
            layout_available=layout_ok,
            gun_source=source_label,
            clip_size=clip_size,
            loading_system=loading,
            intra_clip_reload=intra,
            current_status=current_status if shots_ok else u'unknown',
            current_source=current_source if shots_ok else u'',
        )
        for line in s0sh.format_shells_log_lines(
                model, gun is not None, nshots, layout_ok, source_label):
            _info(line)
        if resolved is not None:
            _info(u'advisor_shell_current status=%s source=%s total=%s matched=%s' % (
                current_status,
                current_source or u'-',
                resolved.get(u'total', u'-'),
                resolved.get(u'matched', u'-'),
            ))
    return model


def _extract_ammo_advice(raw):
    amadv = _ammo_advice_mod()
    if amadv is None:
        return {u'status': u'error', u'reason': u'no_ammo_advice_module'}
    ctx = {
        u'shells': raw.get(u'shells'),
        u'vehicle_class': raw.get(u'vehicle_class'),
        u'role_key': raw.get(u'role_key'),
        u'gun': {
            u'clip_size': raw.get(u'gun_clip_size'),
            u'loading_system': raw.get(u'gun_loading_system'),
            u'intra_clip_reload': raw.get(u'gun_intra_clip_reload'),
        },
    }
    return amadv.build_ammo_advice(ctx)


def _extract_consumables_advice(raw):
    s0ka = _stage0k_advice_mod()
    if s0ka is None:
        return {
            u'status': u'unavailable',
            u'current_profile': u'insufficient_data',
            u'confidence': u'unknown',
            u'slots': 0, u'occupied': 0, u'empty': 0,
            u'covered_needs': [], u'missing_needs': [],
            u'specialization': u'none',
            u'alternatives': [], u'reason_codes': [u'no_stage0k_advice'],
            u'needs': [], u'current_slots': [],
            u'no_final_user_advice': True,
        }
    ctx = {
        u'consumables': raw.get(u'consumables'),
        u'crew_model': raw.get(u'crew_model'),
        # setup_advice / vehicle_fit intentionally not used to force consumable choices
        u'vehicle_class': raw.get(u'vehicle_class'),
    }
    return s0ka.build_consumables_advice(ctx)


def _consumable_record(item):
    """Read-only scalars from a consumable gui item / descriptor."""
    if item is None:
        return None
    try:
        _ints = (int, long)
    except NameError:
        _ints = (int,)
    if isinstance(item, _ints):
        gui = _item_by_cd(item)
        if gui is not None:
            return _consumable_record(gui)
        return {u'internal_id': None, u'int_cd': int(item), u'id': None}

    eq_id = None
    int_cd = None
    reuse_count = None
    try:
        cd = getattr(item, 'intCD', None)
        if cd is not None:
            int_cd = int(cd)
    except Exception:
        int_cd = None
    try:
        d = getattr(item, 'descriptor', None)
        n = getattr(d, 'name', None) if d is not None else None
        if n:
            eq_id = str(n)
        if d is not None and hasattr(d, 'reuseCount'):
            try:
                reuse_count = int(getattr(d, 'reuseCount'))
            except Exception:
                reuse_count = None
    except Exception:
        pass
    if eq_id is None:
        try:
            v = getattr(item, 'name', None)
            if v:
                vs = str(v)
                if u' ' not in vs and all(ord(c) < 128 for c in vs):
                    eq_id = vs
        except Exception:
            pass
    if eq_id is None and int_cd is None:
        return None
    out = {
        u'internal_id': eq_id,
        u'id': eq_id,
        u'int_cd': int_cd,
        u'compact_descr': int_cd,
    }
    if reuse_count is not None:
        out[u'reuse_count'] = reuse_count
    return out


def _extract_consumables_model(veh):
    """
    Source: g_currentVehicle.item.consumables.installed (WG 2.3.1 VehicleEquipment).
    Does not read optDevices / shells / battleBoosters / inventory.
    """
    s0k = _stage0k_mod()
    cons = getattr(veh, 'consumables', None)
    if cons is None:
        if s0k is None:
            return {
                u'status': u'unavailable', u'slots_count': 0, u'occupied_count': 0,
                u'empty_count': 0, u'items': [], u'slot_signature': u'',
                u'reason': u'consumables_missing',
            }
        return s0k.build_consumables_model(None, present=False)
    installed = None
    try:
        installed = getattr(cons, 'installed', None)
    except Exception:
        installed = None
    if installed is None:
        if s0k is None:
            return {
                u'status': u'unavailable', u'slots_count': 0, u'occupied_count': 0,
                u'empty_count': 0, u'items': [], u'slot_signature': u'',
                u'reason': u'installed_missing',
            }
        return s0k.build_consumables_model(None, present=False, error=u'installed_missing')
    try:
        n = len(installed)
    except Exception:
        if s0k is None:
            return {
                u'status': u'error', u'slots_count': 0, u'occupied_count': 0,
                u'empty_count': 0, u'items': [], u'slot_signature': u'',
                u'reason': u'installed_len_fail',
            }
        return s0k.build_consumables_model(None, present=True, error=u'installed_len_fail')
    rows = []
    for i in range(int(n)):
        item = None
        try:
            item = installed[i]
        except Exception:
            item = None
        # Empty slot is None — not an error. Slot 0 with item is valid.
        if item is None:
            rows.append({u'slot_index': i, u'item': None})
            continue
        rec = None
        try:
            rec = _consumable_record(item)
        except Exception:
            rec = None
        rows.append({u'slot_index': i, u'item': rec})
    if s0k is None:
        occupied = sum(1 for r in rows if r.get(u'item'))
        return {
            u'status': u'partial' if occupied else (u'empty' if n else u'unavailable'),
            u'slots_count': n,
            u'occupied_count': occupied,
            u'empty_count': n - occupied,
            u'items': [],
            u'slot_signature': u'',
            u'reason': u'no_stage0k_module',
        }
    return s0k.build_consumables_model(rows, present=True)


def _fill_parameter_sources(raw, veh, td):
    """Mark descriptor.gun as configuration base; try effective via items.utils."""
    s0d = _stage0d_mod()
    fields = {}
    # Base = already filled gun_* from descriptor
    fields[u'avg_dmg'] = {
        u'base': raw.get(u'gun_avg_damage'),
        u'effective': None,
        u'status': u'BASE_CONFIRMED',
        u'source': u'shot.shell.armorDamage|damage',
        u'note': u'nominal shell damage; not VehicleParams KPI',
    }
    fields[u'penetration'] = {
        u'base': raw.get(u'gun_piercing'),
        u'effective': None,
        u'status': u'BASE_CONFIRMED',
        u'source': u'shot.piercingPower[0]',
    }
    fields[u'reload'] = {
        u'base': raw.get(u'gun_reload_time'),
        u'effective': None,
        u'status': u'MIXED',
        u'source': u'gun.reloadTime',
        u'note': u'base XML; effective=items.utils.getReloadTime',
    }
    fields[u'aiming_time'] = {
        u'base': raw.get(u'gun_aiming_time'),
        u'effective': None,
        u'status': u'MIXED',
        u'source': u'gun.aimingTime',
    }
    fields[u'dispersion'] = {
        u'base': raw.get(u'gun_dispersion_at_100m') or raw.get(u'gun_dispersion'),
        u'effective': None,
        u'base_unit': u'm_per_100m',
        u'effective_unit': None,
        u'status': u'MIXED',
        u'source': u'shotDispersionAngle_x100',
        u'comparison': u'base_only',
        u'effective_source': None,
        u'effective_reason': u'not_computed_yet',
        u'note': u'base angle*100; effective=functions.getClientShotDispersion standard*100',
    }
    fields[u'clip_size'] = {
        u'base': raw.get(u'gun_clip_size'),
        u'effective': raw.get(u'gun_clip_size'),
        u'status': u'CONFIGURATION_VALUE',
        u'source': u'gun.clip[0]',
    }
    fields[u'intra_clip_reload'] = {
        u'base': raw.get(u'gun_intra_clip_reload'),
        u'effective': None,
        u'status': u'MIXED',
        u'source': u'gun.clip[1]',
    }

    effective_ok = False
    try:
        from items import utils as items_utils
        from gui.shared.items_parameters import functions
        descr = getattr(veh, 'descriptor', None) or td
        if descr is not None and veh is not None:
            factors = functions.getVehicleFactors(veh)
            fields[u'reload'][u'effective'] = float(items_utils.getReloadTime(descr, factors))
            fields[u'aiming_time'][u'effective'] = float(items_utils.getGunAimingTime(descr, factors))
            # WG 2.3.1: getClientShotDispersion lives in gui.shared.items_parameters.functions
            # (removed from items.utils). Signature: (vehicleDescr, shotDispersionFactor) → tuple radians.
            try:
                sdf = factors.get('shotDispersion', 1.0)
                if s0d is not None:
                    shot_factor, factor_meta = s0d.resolve_shot_dispersion_factor(sdf)
                else:
                    if isinstance(sdf, (list, tuple)):
                        shot_factor = float(sdf[0]) if sdf else 1.0
                    else:
                        shot_factor = float(sdf) if sdf is not None else 1.0
                    factor_meta = u'legacy'
                presence = {
                    u'items.utils.getClientShotDispersion': hasattr(items_utils, 'getClientShotDispersion'),
                    u'items.utils.getReloadTime': hasattr(items_utils, 'getReloadTime'),
                    u'items.utils.getGunAimingTime': hasattr(items_utils, 'getGunAimingTime'),
                    u'gui.shared.items_parameters.functions.getClientShotDispersion': False,
                    u'gui.shared.items_parameters.functions.getVehicleFactors': False,
                }
                fn = getattr(items_utils, 'getClientShotDispersion', None)
                api_source = None
                if fn is not None:
                    api_source = u'items.utils.getClientShotDispersion'
                try:
                    from gui.shared.items_parameters import functions as ip_functions
                    presence[u'gui.shared.items_parameters.functions.getClientShotDispersion'] = hasattr(
                        ip_functions, 'getClientShotDispersion'
                    )
                    presence[u'gui.shared.items_parameters.functions.getVehicleFactors'] = hasattr(
                        ip_functions, 'getVehicleFactors'
                    )
                    if fn is None:
                        fn = getattr(ip_functions, 'getClientShotDispersion', None)
                        if fn is not None:
                            api_source = u'gui.shared.items_parameters.functions.getClientShotDispersion'
                except Exception as iex:
                    if fn is None:
                        fields[u'dispersion'][u'effective_reason'] = u'functions_import_fail:%s' % iex
                if s0d is not None:
                    raw[u'dispersion_api_inventory'] = s0d.format_dispersion_api_inventory(presence)
                if shot_factor is None:
                    fields[u'dispersion'][u'effective_reason'] = u'bad_shot_factor:%s' % factor_meta
                elif fn is None:
                    if not fields[u'dispersion'].get(u'effective_reason'):
                        fields[u'dispersion'][u'effective_reason'] = u'getClientShotDispersion_missing'
                else:
                    gun_tags = ()
                    try:
                        gun_tags = getattr(getattr(descr, 'gun', None), 'tags', ()) or ()
                    except Exception:
                        gun_tags = ()
                    try:
                        disp_vals = fn(descr, shot_factor)
                    except Exception as dex:
                        if s0d is not None:
                            res = s0d.build_effective_dispersion_result(
                                None, gun_tags=gun_tags, api_source=api_source,
                                api_error=u'exception:%s' % dex,
                            )
                            fields[u'dispersion'].update({
                                u'effective': res[u'effective'],
                                u'effective_unit': res[u'effective_unit'],
                                u'effective_source': res[u'effective_source'],
                                u'effective_reason': res[u'effective_reason'],
                                u'comparison': res[u'comparison'],
                            })
                        else:
                            fields[u'dispersion'][u'effective_reason'] = u'exception:%s' % dex
                    else:
                        if s0d is not None:
                            res = s0d.build_effective_dispersion_result(
                                disp_vals, gun_tags=gun_tags, api_source=api_source,
                            )
                            fields[u'dispersion'].update({
                                u'effective': res[u'effective'],
                                u'effective_unit': res[u'effective_unit'],
                                u'effective_source': res[u'effective_source'],
                                u'effective_reason': res[u'effective_reason'],
                                u'comparison': res[u'comparison'],
                            })
                            if res[u'effective'] is not None:
                                fields[u'dispersion'][u'status'] = u'MIXED'
                        else:
                            seq = list(disp_vals) if disp_vals is not None else []
                            if seq:
                                fields[u'dispersion'][u'effective'] = float(seq[0]) * 100.0
                                fields[u'dispersion'][u'effective_unit'] = u'm_per_100m'
                                fields[u'dispersion'][u'effective_reason'] = u'ok'
                                fields[u'dispersion'][u'comparison'] = u'confirmed'
            except Exception as dex:
                fields[u'dispersion'][u'effective'] = None
                fields[u'dispersion'][u'effective_reason'] = u'exception:%s' % dex
                fields[u'dispersion'][u'comparison'] = u'base_only'
            try:
                if raw.get(u'gun_clip_size') and raw.get(u'gun_clip_size') > 1:
                    fields[u'intra_clip_reload'][u'effective'] = float(
                        items_utils.getClipTimeBetweenShots(descr, factors)
                    )
            except Exception:
                pass
            effective_ok = True
            fields[u'reload'][u'status'] = u'MIXED'
            fields[u'aiming_time'][u'status'] = u'MIXED'
            if fields[u'dispersion'].get(u'effective') is None:
                fields[u'dispersion'][u'status'] = u'MIXED'
                if not fields[u'dispersion'].get(u'comparison'):
                    fields[u'dispersion'][u'comparison'] = u'base_only'
    except Exception as ex:
        raw[u'stage0d_note'] = u'effective_unavailable:%s' % ex

    if s0d is not None:
        raw[u'parameter_sources'] = s0d.build_parameter_sources(
            fields,
            gun_status=s0d.PARAM_GUN_STATUS_CONFIGURATION,
            evidence=s0d.PARAM_GUN_EVIDENCE,
            effective_ok=effective_ok,
        )
    else:
        raw[u'parameter_sources'] = {
            u'gun': {
                u'status': u'configuration_value',
                u'evidence': u'descriptor.gun',
                u'effective_available': effective_ok,
                u'fields': fields,
            }
        }


def _extract_equipment_slots(veh):
    """Read optDevices slots including empty — no mutation."""
    s0d = _stage0d_mod()
    out = []
    od = getattr(veh, 'optDevices', None)
    if od is None:
        return out, u'optDevices_missing'
    n = None
    try:
        slots_meta = getattr(od, 'slots', None)
        if slots_meta is not None:
            n = len(slots_meta)
    except Exception:
        n = None
    if n is None:
        try:
            installed = getattr(od, 'installed', None)
            n = len(installed)
        except Exception:
            n = None
    if n is None:
        return out, u'slot_count_unknown'
    installed = getattr(od, 'installed', None)
    for i in range(int(n)):
        item = None
        try:
            if installed is not None:
                item = installed[i]
        except Exception:
            item = None
        eid = None
        if item is not None:
            try:
                rec = _eq_record(item)
                if rec:
                    eid = rec.get(u'id')
            except Exception:
                eid = None
        bonus = u'unknown'
        reason = None
        locked = None
        available = True if item is None or item is not None else None
        try:
            slot = od.getSlot(i)
            cats = None
            if slot is not None:
                slot_item = getattr(slot, 'item', None)
                cats = getattr(slot_item, 'categories', None) if slot_item is not None else None
                # dynamic/locked hints if present
                if hasattr(slot, 'isDynamic'):
                    pass
            if s0d is not None:
                bonus, reason = s0d.map_slot_bonus_category(cats)
            elif cats:
                bonus = u'unknown'
                reason = u'no_stage0d'
        except Exception as ex:
            reason = u'slot_meta_fail'
        if s0d is not None:
            out.append(s0d.build_slot_record(i, eid, bonus, locked, available, reason))
        else:
            out.append({
                u'slot_index': i,
                u'installed_item_id': eid,
                u'bonus_category': bonus,
                u'locked': locked,
                u'available': available,
                u'reason': reason,
            })
    return out, None


def _iter_optional_device_descriptors():
    """Yield low-level optional device descriptors from client cache (no inventory)."""
    try:
        from items import vehicles
        cache = vehicles.g_cache
    except Exception:
        return
    # Prefer dedicated optionalDevices API if present
    for getter in ('optionalDevices', 'getOptionalDevices'):
        try:
            fn = getattr(cache, getter, None)
            if fn is None:
                continue
            data = fn() if callable(fn) else fn
            if data is None:
                continue
            if hasattr(data, 'itervalues'):
                for d in data.itervalues():
                    yield d
                return
            if hasattr(data, 'values'):
                for d in data.values():
                    yield d
                return
        except Exception:
            continue
    # Fallback: equipments cache filtered by tags / type
    try:
        eqs = cache.equipments()
        for d in eqs.itervalues():
            tags = getattr(d, 'tags', None) or ()
            name = getattr(d, 'name', u'') or u''
            # skip consumables / boosters by rough tags
            tset = set(tags) if tags is not None else set()
            if u'armor' in tset or u'medkit' in tset or u'repairkit' in tset:
                continue
            if u'BattleBooster' in name or u'battleBooster' in name:
                continue
            yield d
    except Exception:
        return


def _opt_device_gui_item(compact_descr):
    try:
        from helpers import dependency
        from skeletons.gui.shared import IItemsCache
        return dependency.instance(IItemsCache).items.getItemByCD(int(compact_descr))
    except Exception:
        return None


def _is_premium_variant_name(name):
    n = (name or u'').lower().replace(u'_', u'')
    for bad in (u'delux', u'deluxe', u'trophy', u'bounty', u'modernized', u'experimental',
                u'battlebooster', u'directive'):
        if bad in n:
            return True
    return False


def _pick_candidate_descriptors(category):
    """All standard (non-special) descriptors matching category stems — no pre-pick."""
    s0d = _stage0d_mod()
    stems = s0d.CANDIDATE_ID_STEMS.get(category, ()) if s0d is not None else ()
    found = []
    seen = set()
    for d in _iter_optional_device_descriptors():
        try:
            name = getattr(d, 'name', None) or u''
        except Exception:
            continue
        if s0d is not None:
            if s0d.is_special_equipment_id(name):
                continue
        elif _is_premium_variant_name(name):
            continue
        key = name.lower().replace(u'_', u'')
        for stem in stems:
            st = stem.lower().replace(u'_', u'')
            if st and st in key:
                if name not in seen:
                    seen.add(name)
                    found.append(d)
                break
    return found


def _vehicle_compatible_only(veh, device_descr):
    """
    Read-only vehicle-level compatibility.
    Does NOT call mayInstallOptionalDevice (mutates descriptor temporarily).
    """
    try:
        ok = device_descr.checkCompatibilityWithVehicle(veh.descriptor)
        if isinstance(ok, tuple):
            compatible, reason = ok[0], (ok[1] if len(ok) > 1 else u'')
        else:
            compatible, reason = bool(ok), u'checkCompatibilityWithVehicle'
        if compatible:
            return True, u'checkCompatibilityWithVehicle', reason or u'ok'
        return False, u'checkCompatibilityWithVehicle', _clip_reason(reason) or u'incompatible'
    except Exception as ex1:
        last_reason = u'check_fail:%s' % ex1
    # GUI fallback: checkCompatibilityWithVehicle only — never mayInstall for slots
    try:
        cd = getattr(device_descr, 'compactDescr', None)
        if cd is None:
            return u'unknown', u'no_compactDescr', last_reason
        gui = _opt_device_gui_item(cd)
        if gui is None:
            return u'unknown', u'gui_item_missing_not_inventory', u'descriptor_ok_gui_none'
        fn = getattr(gui, 'checkCompatibilityWithVehicle', None)
        if fn is None:
            return u'unknown', u'gui_no_checkCompatibility', last_reason
        ok = fn(veh)
        if isinstance(ok, tuple):
            compatible, reason = ok[0], (ok[1] if len(ok) > 1 else u'')
        else:
            compatible, reason = bool(ok), u''
        if compatible:
            return True, u'OptionalDevice.checkCompatibilityWithVehicle', reason or u'ok'
        return False, u'OptionalDevice.checkCompatibilityWithVehicle', _clip_reason(reason) or u'incompatible'
    except Exception as ex:
        return u'unknown', u'compat_exception', _clip_reason(ex)


def _clip_reason(v):
    try:
        s = unicode(v)
    except Exception:
        s = str(v)
    if len(s) > 64:
        return s[:64]
    return s


def _loading_system_restriction(raw, category, compatible):
    if category != u'rammer':
        return u'unknown'
    ls = raw.get(u'gun_loading_system')
    if ls == u'magazine' and compatible is False:
        return u'confirmed_magazine_blocks_or_client_reject'
    if ls == u'autoreloader' and compatible is False:
        return u'confirmed_autoreloader_blocks_or_client_reject'
    if ls == u'single_shot' and compatible is True:
        return u'confirmed_single_shot_allows_or_client_ok'
    return u'unknown'


def _installed_id_for_category(raw, category):
    items = raw.get(u'equipment_items') or []
    for it in items:
        if not isinstance(it, dict):
            continue
        if it.get(u'category') == category:
            return it.get(u'id')
        # classify if category missing
        try:
            from gui.mods.wormuzz_tank_advisor import equipment as eqm
            c = eqm.classify_equipment_item(it)
            if c.get(u'category') == category:
                return c.get(u'id') or it.get(u'id')
        except Exception:
            pass
    return None


def _fill_compatible_equipment(raw, veh, slot_count):
    s0d = _stage0d_mod()
    cats = s0d.CANDIDATE_CATEGORIES if s0d is not None else (
        u'ventilation', u'rammer', u'stabilizer', u'aiming_drives', u'improved_aiming',
        u'turbo', u'hardening', u'optics', u'exhaust', u'commander_vision',
        u'rotation_mechanism', u'improved_configuration',
    )
    out = []
    for cat in cats:
        descriptors = _pick_candidate_descriptors(cat)
        installed_id = _installed_id_for_category(raw, cat)
        if not descriptors:
            if s0d is not None:
                sel = s0d.select_category_compatibility([], installed_id)
                slots = s0d.resolve_allowed_slots(False, reason=u'no_candidates')
                out.append(s0d.build_compatibility_record(
                    None, cat, u'unknown', u'cache_lookup',
                    sel.get(u'reason') or u'no_standard_descriptor_found',
                    allowed_slots=slots[u'allowed_slots'],
                    allowed_slots_status=slots[u'allowed_slots_status'],
                    allowed_slots_reason=slots[u'allowed_slots_reason'],
                    candidates_count=0, checked_count=0,
                    selection_reason=sel.get(u'selection_reason'),
                    status=sel.get(u'status'),
                    installed_consistency=sel.get(u'installed_consistency'),
                ))
            continue

        checked_rows = []
        descr_by_id = {}
        for d in descriptors:
            eid = getattr(d, 'name', None)
            descr_by_id[eid] = d
            compatible, source, reason = _vehicle_compatible_only(veh, d)
            checked_rows.append({
                u'id': eid,
                u'compatible': compatible,
                u'reason': reason,
                u'source': source,
            })

        if s0d is not None:
            sel = s0d.select_category_compatibility(checked_rows, installed_id)
            comp = sel[u'compatible']
            slots = s0d.resolve_allowed_slots(
                comp is True,
                slot_probe=u'vehicle_only',
                reason=u'read_only_no_slot_mutation',
            )
            lsr = _loading_system_restriction(raw, cat, comp)
            rammer_meta = None
            if cat == u'rammer':
                rammer_meta = s0d.rammer_consistency(comp, raw.get(u'gun_loading_system'))
            # primary source from any successful check
            src = u'checkCompatibilityWithVehicle'
            for row in checked_rows:
                if row.get(u'source'):
                    src = row[u'source']
                    break
            out.append(s0d.build_compatibility_record(
                sel.get(u'selected_id'),
                cat,
                comp,
                src,
                sel.get(u'reason'),
                allowed_slots=slots[u'allowed_slots'],
                allowed_slots_status=slots[u'allowed_slots_status'],
                allowed_slots_reason=slots[u'allowed_slots_reason'],
                level_restriction=u'unknown',
                class_restriction=u'unknown',
                loading_system_restriction=lsr,
                candidates_count=sel.get(u'candidates_count'),
                checked_count=sel.get(u'checked_count'),
                compatible_ids=sel.get(u'compatible_ids'),
                rejected_ids=sel.get(u'rejected_ids'),
                selected_id=sel.get(u'selected_id'),
                selection_reason=sel.get(u'selection_reason'),
                status=sel.get(u'status'),
                installed_consistency=sel.get(u'installed_consistency'),
                rammer_meta=rammer_meta,
            ))
        else:
            # minimal fallback without stage0d helpers
            any_ok = [r for r in checked_rows if r.get(u'compatible') is True]
            any_bad = [r for r in checked_rows if r.get(u'compatible') is False]
            if any_ok:
                comp, reason = True, u'at_least_one'
                eid = any_ok[0][u'id']
            elif any_bad and len(any_bad) == len(checked_rows):
                comp, reason = False, u'all_incompatible'
                eid = None
            else:
                comp, reason = u'unknown', u'inconclusive'
                eid = None
            out.append({
                u'equipment_id': eid,
                u'category': cat,
                u'compatible': comp,
                u'reason': reason,
                u'allowed_slots': [],
                u'allowed_slots_status': u'vehicle_only' if comp is True else u'unsupported',
                u'candidates_count': len(checked_rows),
                u'checked_count': len(checked_rows),
            })
    return out


def _stage0f_mod():
    try:
        from gui.mods.wormuzz_tank_advisor import stage0f as s0f
        return s0f
    except Exception:
        return None


def _stage0g_mod():
    try:
        from gui.mods.wormuzz_tank_advisor import stage0g as s0g
        return s0g
    except Exception:
        return None


def _stage0h_mod():
    try:
        from gui.mods.wormuzz_tank_advisor import stage0h as s0h
        return s0h
    except Exception:
        return None


def _stage0i_mod():
    try:
        from gui.mods.wormuzz_tank_advisor import stage0i as s0i
        return s0i
    except Exception:
        return None


def _stage0j_mod():
    try:
        from gui.mods.wormuzz_tank_advisor import stage0j as s0j
        return s0j
    except Exception:
        return None


def _extract_vehicle_fit(baseline):
    s0i = _stage0i_mod()
    if s0i is None:
        return {
            u'status': u'unavailable',
            u'signal': u'unknown',
            u'confidence': u'insufficient',
            u'evidence_positive': [],
            u'evidence_negative': [],
            u'evidence_neutral': [],
            u'metrics_used': [],
            u'metrics_skipped': [],
            u'reason_codes': [u'no_stage0i'],
            u'no_final_user_advice': True,
        }
    return s0i.build_vehicle_fit(baseline)


def _extract_setup_advice(raw):
    s0j = _stage0j_mod()
    if s0j is None:
        return {
            u'status': u'unavailable',
            u'archetype': u'unknown',
            u'archetype_confidence': u'unknown',
            u'needs': [],
            u'current_setup': {u'status': u'insufficient_data'},
            u'presets': [],
            u'limitations': [u'no_stage0j'],
            u'read_only': True,
            u'no_final_user_advice': True,
        }
    gun = {
        u'avg_damage': raw.get(u'gun_avg_damage'),
        u'reload_time': raw.get(u'gun_reload_time'),
        u'aiming_time': raw.get(u'gun_aiming_time'),
        u'dispersion': raw.get(u'gun_dispersion'),
        u'dispersion_at_100m': raw.get(u'gun_dispersion_at_100m'),
        u'dispersion_status': raw.get(u'gun_dispersion_status'),
        u'clip_size': raw.get(u'gun_clip_size'),
        u'is_clip': raw.get(u'gun_is_clip'),
        u'loading_system': raw.get(u'gun_loading_system'),
        u'intra_clip_reload': raw.get(u'gun_intra_clip_reload'),
        u'intra_clip_status': raw.get(u'gun_intra_clip_status'),
    }
    vclass = raw.get(u'vehicle_class')
    if not vclass and raw.get(u'tags') is not None:
        try:
            from gui.mods.wormuzz_tank_advisor import snapshot as snap
            vclass = snap.class_from_tags(raw.get(u'tags'))
        except Exception:
            vclass = None
    ctx = {
        u'vehicle_class': vclass,
        u'level': raw.get(u'level'),
        u'gun': gun,
        u'equipment_items': raw.get(u'equipment_items'),
        u'compatible_equipment': raw.get(u'compatible_equipment'),
        u'vehicle_fit': raw.get(u'vehicle_fit'),
    }
    return s0j.build_setup_advice(ctx)


def _stats_call(obj, name):
    """Read-only getter call; never request/update/set."""
    if obj is None:
        return None, u'missing_obj'
    try:
        fn = getattr(obj, name, None)
    except Exception as ex:
        return None, u'getattr:%s' % ex
    if fn is None:
        return None, u'no_attr'
    if not callable(fn):
        return fn, u'ok'
    try:
        return fn(), u'ok'
    except Exception as ex:
        return None, u'call:%s' % ex


def _vehicle_class_from_veh(veh):
    try:
        from gui.mods.wormuzz_tank_advisor import snapshot as snap
        tags = None
        try:
            td = getattr(veh, 'descriptor', None)
            t = getattr(td, 'type', None) if td is not None else None
            tags = getattr(t, 'tags', None) if t is not None else None
            if tags is not None:
                tags = list(tags)
        except Exception:
            tags = None
        if tags is None:
            try:
                tags = list(getattr(veh, 'tags', None) or [])
            except Exception:
                tags = None
        return snap.class_from_tags(tags)
    except Exception:
        return None


def _read_random_stats_model_by_cd(items, int_cd):
    """Local self VehicleDossier random stats only. No databaseID / no request."""
    s0g = _stage0g_mod()
    if s0g is None or items is None or int_cd is None:
        return None
    try:
        dossier = items.getVehicleDossier(int(int_cd))
    except Exception:
        return None
    if dossier is None:
        return None
    try:
        dcd = getattr(dossier, 'getCompactDescriptor', None)
        if callable(dcd):
            got = dcd()
            if got is not None and int(got) != int(int_cd):
                return None
    except Exception:
        return None
    try:
        stats = dossier.getRandomStats()
    except Exception:
        return None
    if stats is None:
        return None
    raw = {
        u'mode': u'random',
        u'block_kind': u'random',
        u'source': s0g.SOURCE_VEHICLE_DOSSIER_RANDOM,
    }
    mapping = (
        (u'battles', u'getBattlesCount'),
        (u'wins', u'getWinsCount'),
        (u'losses', u'getLossesCount'),
        (u'draws', u'getDrawsCount'),
        (u'damage_total', u'getDamageDealt'),
        (u'frags_total', u'getFragsCount'),
        (u'survived', u'getSurvivedBattlesCount'),
        (u'spotted_total', u'getSpottedEnemiesCount'),
        (u'assist_radio_total', u'getDamageAssistedRadio'),
        (u'assist_track_total', u'getDamageAssistedTrack'),
        (u'assist_stun_total', u'getDamageAssistedStun'),
        (u'blocked_total', u'getDamageBlockedByArmor'),
        (u'shots', u'getShotsCount'),
        (u'hits', u'getHitsCount'),
        (u'piercings', u'getPierced'),
        (u'capture_points', u'getCapturePoints'),
        (u'defense_points', u'getDroppedCapturePoints'),
        (u'xp_total', u'getXP'),
        (u'damage_received', u'getDamageReceived'),
        (u'max_xp', u'getMaxXp'),
        (u'max_damage', u'getMaxDamage'),
        (u'max_frags', u'getMaxFrags'),
    )
    for key, getter in mapping:
        val, reason = _stats_call(stats, getter)
        raw[key] = val if reason == u'ok' else None
    try:
        gstats = dossier.getGlobalStats()
        lbt, lreason = _stats_call(gstats, u'getLastBattleTime')
        raw[u'last_battle_time'] = lbt if lreason == u'ok' else None
    except Exception:
        raw[u'last_battle_time'] = None
    dossier = None
    stats = None
    return s0g.build_vehicle_stats_model(raw)


def _min_snap_from_stats(int_cd, vehicle_class, level, stats_model, flags=None):
    s0h = _stage0h_mod()
    metrics = {}
    if s0h is not None:
        metrics = s0h.metrics_from_stats_model(stats_model) or {}
    snap = {
        u'int_cd': int(int_cd),
        u'vehicle_class': vehicle_class,
        u'level': level,
        u'battles': metrics.get(u'battles'),
        u'mode': metrics.get(u'mode') or u'random',
        u'dossier_ok': stats_model is not None and (
            isinstance(stats_model, dict) and stats_model.get(u'status') in (u'ok', u'partial')
        ),
        u'win_rate': metrics.get(u'win_rate'),
        u'damage_avg': metrics.get(u'damage_avg'),
        u'frags_avg': metrics.get(u'frags_avg'),
        u'survival_rate': metrics.get(u'survival_rate'),
        u'spotted_avg': metrics.get(u'spotted_avg'),
        u'assist_avg': metrics.get(u'assist_avg'),
        u'blocked_avg': metrics.get(u'blocked_avg'),
        u'hit_rate': metrics.get(u'hit_rate'),
        u'xp_avg': metrics.get(u'xp_avg'),
    }
    if isinstance(flags, dict):
        snap[u'is_rented'] = flags.get(u'is_rented')
        snap[u'is_event'] = flags.get(u'is_event')
        if flags.get(u'is_clip') is not None:
            snap[u'is_clip'] = flags.get(u'is_clip')
    return snap


def _veh_is_clip(veh):
    """Best-effort magazine flag from vehicle already in inventory scan."""
    try:
        descr = getattr(veh, 'descriptor', None)
        gun = getattr(descr, 'gun', None) if descr is not None else None
        clip = getattr(gun, 'clip', None) if gun is not None else None
        if clip is not None:
            try:
                size = int(clip[0])
            except Exception:
                size = int(getattr(clip, 'size', 0) or 0)
            return size > 1
    except Exception:
        pass
    return None


def _peer_gun_dict(veh):
    """Minimal gun traits from vehicle already loaded in inventory scan (no dossier)."""
    gun = {}
    try:
        descr = getattr(veh, 'descriptor', None)
        g = getattr(descr, 'gun', None) if descr is not None else None
        if g is None:
            return gun
        clip_size = None
        clip = getattr(g, 'clip', None)
        if clip is not None:
            try:
                clip_size = int(clip[0])
            except Exception:
                try:
                    clip_size = int(getattr(clip, 'size', 0) or 0)
                except Exception:
                    clip_size = None
        is_clip = clip_size is not None and clip_size > 1
        loading = u'magazine' if is_clip else u'single_shot'
        # autoreloader tag if present
        try:
            tags = getattr(g, 'tags', None) or ()
            tag_set = set(tags) if not isinstance(tags, set) else tags
            if u'autoreloader' in tag_set or u'autoLoader' in tag_set:
                loading = u'autoreloader'
                is_clip = False
        except Exception:
            pass
        gun[u'clip_size'] = clip_size
        gun[u'is_clip'] = is_clip
        gun[u'loading_system'] = loading
        try:
            gun[u'aiming_time'] = float(getattr(g, 'aimingTime', None))
        except Exception:
            pass
        try:
            from gui.mods.wormuzz_tank_advisor import snapshot as snap
            disp = snap.read_gun_dispersion(g)
            if isinstance(disp, dict):
                gun[u'dispersion'] = disp.get(u'at_100m')
                gun[u'dispersion_at_100m'] = disp.get(u'at_100m')
                gun[u'dispersion_status'] = disp.get(u'status')
        except Exception:
            pass
        try:
            dmg = getattr(g, 'shots', None)
            if dmg:
                sh0 = dmg[0]
                gun[u'avg_damage'] = float(getattr(getattr(sh0, 'shell', sh0), 'damage', [0])[0])
        except Exception:
            pass
    except Exception:
        pass
    return gun


def _peer_combat_traits(veh):
    """HP / armor / turret / speed / depression / view / wheeled from descriptor."""
    out = {}
    try:
        from gui.mods.wormuzz_tank_advisor import lt_combat_profile as ltcp
        td, _src = _vehicle_descriptor(veh)
        if td is not None:
            out.update(ltcp.extract_lt_traits_from_descr(td) or {})
    except Exception:
        try:
            from gui.mods.wormuzz_tank_advisor import mt_combat_profile as mtcp
            td, _src = _vehicle_descriptor(veh)
            if td is not None:
                out.update(mtcp.extract_mt_traits_from_descr(td) or {})
        except Exception:
            try:
                from gui.mods.wormuzz_tank_advisor import ht_combat_profile as htcp
                td, _src = _vehicle_descriptor(veh)
                if td is not None:
                    out.update(htcp.extract_ht_traits_from_descr(td) or {})
            except Exception:
                pass
    try:
        lvl = int(getattr(veh, 'level', None))
        out[u'level'] = lvl
    except Exception:
        pass
    return out


def _peer_installed_categories(veh):
    """Installed equipment families from inventory vehicle (no dossier re-read)."""
    cats = []
    try:
        from gui.mods.wormuzz_tank_advisor import equipment as eq
    except Exception:
        eq = None
    items = []
    try:
        od = getattr(veh, 'optionalDevices', None)
        installed = getattr(od, 'installed', None) if od is not None else None
        if installed is not None:
            n = len(installed)
            for i in range(n):
                try:
                    it = installed[i]
                except Exception:
                    it = None
                if it is not None:
                    items.append(it)
    except Exception:
        items = []
    for it in items:
        try:
            eid = getattr(it, 'name', None) or getattr(it, 'descriptor', None)
            if eid is not None and hasattr(eid, 'name'):
                eid = eid.name
            eid = unicode(eid) if eid is not None else None
        except Exception:
            eid = None
        fam = None
        if eq is not None and eid:
            try:
                norm = eq.normalize_equipment_item({u'id': eid, u'name': eid})
                if isinstance(norm, dict):
                    fam = norm.get(u'category') or norm.get(u'family')
            except Exception:
                fam = None
        if fam and fam not in (u'unknown', u'empty', None):
            if fam not in cats:
                cats.append(fam)
    return cats


def _get_session_cache():
    """One BaselineSessionCache per init→fini. Empty entries dict is valid shared store."""
    global _session_cache
    s0h = _stage0h_mod()
    if s0h is None:
        return None
    if _session_cache is None:
        _session_cache = s0h.BaselineSessionCache()
    return _session_cache


def _veh_ownership_flags(veh):
    flags = {}
    try:
        flags[u'is_rented'] = bool(getattr(veh, 'isRented', False))
    except Exception:
        flags[u'is_rented'] = None
    try:
        is_event = bool(getattr(veh, 'isOnlyForEventBattles', False))
        if not is_event and hasattr(veh, 'isEvent'):
            is_event = bool(veh.isEvent)
        flags[u'is_event'] = is_event
    except Exception:
        flags[u'is_event'] = None
    return flags


def _build_peer_snap(items, veh, cache):
    """Normalize one inventory vehicle into cache scalars. Counts dossier reads via cache.put."""
    try:
        int_cd = int(getattr(veh, 'intCD', None) or getattr(veh, 'compactDescr', None))
    except Exception:
        return None
    vclass = _vehicle_class_from_veh(veh)
    try:
        level = int(getattr(veh, 'level', None))
    except Exception:
        level = None
    flags = _veh_ownership_flags(veh)
    clip_flag = _veh_is_clip(veh)
    if clip_flag is not None:
        flags[u'is_clip'] = clip_flag
    if flags.get(u'is_event') is True:
        snap = {
            u'int_cd': int_cd,
            u'vehicle_class': vclass,
            u'level': level,
            u'battles': 0,
            u'mode': u'random',
            u'dossier_ok': False,
            u'is_event': True,
            u'skip_reason': u'event_vehicle',
        }
        if flags.get(u'is_rented') is not None:
            snap[u'is_rented'] = flags[u'is_rented']
        cache.put(int_cd, snap, from_dossier_read=False)
        return snap
    stats = _read_random_stats_model_by_cd(items, int_cd)
    snap = _min_snap_from_stats(int_cd, vclass, level, stats, flags)
    if stats is None:
        snap[u'dossier_ok'] = False
    try:
        un = getattr(veh, 'userName', None)
        if un:
            snap[u'user_name'] = unicode(un)
    except Exception:
        pass
    # Role traits from the same vehicle object — no second scan / no dossier re-read.
    try:
        from gui.mods.wormuzz_tank_advisor import player_style_profile as psp
        psp.attach_role_traits(
            snap,
            vehicle_class=vclass,
            gun=_peer_gun_dict(veh),
            installed_categories=_peer_installed_categories(veh),
            combat_traits=_peer_combat_traits(veh),
        )
    except Exception as ex:
        snap[u'role_status'] = u'unknown'
        snap[u'role_trait_error'] = u'%s' % ex
    cache.put(int_cd, snap, from_dossier_read=True)
    return snap


def _refresh_selected_peer_snap(items, veh, cache):
    """One local dossier read for selected tank; updates session cache row only."""
    if items is None or veh is None or cache is None:
        return None, None, 0
    try:
        int_cd = int(getattr(veh, 'intCD', None) or getattr(veh, 'compactDescr', None))
    except Exception:
        return None, None, 0
    stats = _read_random_stats_model_by_cd(items, int_cd)
    dossier_reads = 1 if stats is not None else 0
    vclass = _vehicle_class_from_veh(veh)
    try:
        level = int(getattr(veh, 'level', None))
    except Exception:
        level = None
    flags = _veh_ownership_flags(veh)
    clip_flag = _veh_is_clip(veh)
    if clip_flag is not None:
        flags[u'is_clip'] = clip_flag
    snap = _min_snap_from_stats(int_cd, vclass, level, stats, flags)
    if stats is None:
        snap[u'dossier_ok'] = False
    try:
        un = getattr(veh, 'userName', None)
        if un:
            snap[u'user_name'] = unicode(un)
    except Exception:
        pass
    try:
        from gui.mods.wormuzz_tank_advisor import player_style_profile as psp
        psp.attach_role_traits(
            snap,
            vehicle_class=vclass,
            gun=_peer_gun_dict(veh),
            installed_categories=_peer_installed_categories(veh),
            combat_traits=_peer_combat_traits(veh),
        )
    except Exception as ex:
        snap[u'role_status'] = u'unknown'
        snap[u'role_trait_error'] = u'%s' % ex
    return snap, stats, dossier_reads


def _verify_dossier_resync_event():
    """
    WG 2.3.1: DossierCache.__onSyncComplete fires events.onDossiersResync()
    after vehicle dossier sync (scripts.pkg static audit).
    """
    try:
        from PlayerEvents import g_playerEvents
    except Exception as ex:
        return False, u'import_PlayerEvents:%s' % ex
    if not hasattr(g_playerEvents, u'onDossiersResync'):
        return False, u'missing_onDossiersResync'
    return True, u'ok'


def _log_post_battle_refresh(vehicle_cd, dossier_reads, inventory_scans, status):
    _info(
        u'advisor_post_battle_refresh vehicle=%s dossier_reads=%s inventory_scans=%s status=%s' % (
            vehicle_cd, dossier_reads, inventory_scans, status,
        )
    )


def _silent_rebuild_report(veh, preloaded_stats):
    if _snap is None or veh is None:
        return None
    raw = _extract_raw(veh, preloaded_vehicle_stats=preloaded_stats)
    report = _snap.build_probe_report(raw)
    return _enrich_report_for_mvp(report, raw, veh)


def _run_post_battle_refresh():
    global _last_report
    if not _enabled or not _in_lobby():
        _log_post_battle_refresh(u'-', 0, 0, u'skip_not_lobby')
        return
    cache = _get_session_cache()
    if cache is None or not cache.is_ready():
        _log_post_battle_refresh(u'-', 0, 0, u'cache_not_ready')
        return
    veh = _current_vehicle()
    if veh is None:
        _log_post_battle_refresh(u'-', 0, 0, u'no_vehicle')
        return
    try:
        int_cd = int(getattr(veh, 'intCD', None) or getattr(veh, 'compactDescr', None))
    except Exception:
        _log_post_battle_refresh(u'-', 0, 0, u'no_int_cd')
        return
    try:
        from helpers import dependency
        from skeletons.gui.shared import IItemsCache
        items = dependency.instance(IItemsCache).items
    except Exception as ex:
        _log_post_battle_refresh(int_cd, 0, 0, u'items_cache:%s' % ex)
        return
    try:
        from gui.mods.wormuzz_tank_advisor import post_battle_refresh as pbr
    except Exception as ex:
        _log_post_battle_refresh(int_cd, 0, 0, u'no_pbr:%s' % ex)
        return
    before = dict(cache.entries)
    cache.begin_query()
    snap, stats, dossier_reads = _refresh_selected_peer_snap(items, veh, cache)
    if snap is None:
        _log_post_battle_refresh(int_cd, 0, 0, u'refresh_failed')
        return
    refresh = pbr.apply_single_vehicle_cache_refresh(
        cache, int_cd, snap, dossier_reads=dossier_reads)
    dossier_reads = int(refresh.get(u'dossier_reads') or dossier_reads or 0)
    if not pbr.peers_unchanged_except(before, cache.entries, int_cd):
        _log_post_battle_refresh(int_cd, dossier_reads, 0, u'peer_scope_violation')
        return
    preloaded = stats
    if preloaded is None:
        s0g = _stage0g_mod()
        preloaded = {
            u'status': u'unavailable',
            u'mode': u'random',
            u'battles': snap.get(u'battles'),
            u'source': s0g.SOURCE_VEHICLE_DOSSIER_RANDOM if s0g else u'',
        }
    report = _silent_rebuild_report(veh, preloaded)
    if report is not None:
        _last_report = report
    _log_post_battle_refresh(int_cd, dossier_reads, 0, u'ok')


def _schedule_post_battle_refresh():
    global _post_battle_pending, _post_battle_debounce
    if not _enabled:
        return
    try:
        import BigWorld
        from gui.mods.wormuzz_tank_advisor import post_battle_refresh as pbr
    except Exception:
        _run_post_battle_refresh()
        return
    if _post_battle_debounce is None:
        _post_battle_debounce = pbr.ResyncDebounce(_POST_BATTLE_DEBOUNCE)

    def _schedule(delay, fn):
        return BigWorld.callback(delay, fn)

    def _cancel(token):
        BigWorld.cancelCallback(token)

    _post_battle_debounce.schedule(_schedule, _cancel, _run_post_battle_refresh)


def _on_dossiers_resync(*_a, **_k):
    _schedule_post_battle_refresh()


def _hook_post_battle():
    global _post_battle_hooked
    if _post_battle_hooked:
        return
    ok, reason = _verify_dossier_resync_event()
    if not ok:
        _info(
            u'advisor_post_battle_refresh event=onDossiersResync status=blocked reason=%s '
            u'note=no_polling_fallback' % reason
        )
        return
    try:
        from PlayerEvents import g_playerEvents
        g_playerEvents.onDossiersResync += _on_dossiers_resync
        _post_battle_hooked = True
        _info(u'hooked g_playerEvents.onDossiersResync')
    except Exception as ex:
        _info(u'post_battle hook failed: %s' % ex)


def _unhook_post_battle():
    global _post_battle_hooked, _post_battle_pending, _post_battle_debounce
    if _post_battle_hooked:
        try:
            from PlayerEvents import g_playerEvents
            g_playerEvents.onDossiersResync -= _on_dossiers_resync
        except Exception:
            pass
        _post_battle_hooked = False
    try:
        import BigWorld
        if _post_battle_pending is not None:
            BigWorld.cancelCallback(_post_battle_pending)
    except Exception:
        pass
    _post_battle_pending = None
    _post_battle_debounce = None


def build_session_vehicle_cache(cache):
    """
    Stage 0H.1 — one inventory + local dossier scan per session.
    Guard: ready/building handled by cache.ensure_built; do not call when ready.
    """
    out = {}
    for _ in _iter_session_vehicle_cache(cache, out):
        pass
    return out.get(u'ok', False)


def _ensure_built_sliced(cache, s0h):
    """Hangar-safe build: ~12 ms of scan per frame instead of one multi-second freeze.
    Returns cache.ready now; on completion re-emits so dialog/hint get the full cohort."""
    if cache.state != s0h.CACHE_UNINITIALIZED and not (
            cache.state == s0h.CACHE_FAILED and not cache._retry_used):
        return cache.ensure_built(build_session_vehicle_cache)
    try:
        import BigWorld
    except Exception:
        return cache.ensure_built(build_session_vehicle_cache)
    import time
    if cache.state == s0h.CACHE_FAILED:
        cache._retry_used = True
    cache.state = s0h.CACHE_BUILDING
    cache.phase = u'building'
    cache.inventory_scans = 1
    out = {}
    steps = _iter_session_vehicle_cache(cache, out)

    def _step():
        if _session_cache is not cache:
            return
        t_end = time.time() + _BASELINE_FRAME_BUDGET
        try:
            while True:
                next(steps)
                if time.time() >= t_end:
                    BigWorld.callback(0.0, _step)
                    return
        except StopIteration:
            pass
        except Exception as ex:
            _info(u'baseline_scan_fail:%s' % ex)
        ok = out.get(u'ok', False) and len(cache.entries) > 0
        cache.state = s0h.CACHE_READY if ok else s0h.CACHE_FAILED
        cache.phase = u'initial_scan' if ok else u'failed'
        if ok and _dialog_open:
            _schedule_emit()

    BigWorld.callback(0.0, _step)
    return False


def _iter_session_vehicle_cache(cache, out):
    """Generator behind build_session_vehicle_cache: one yield per vehicle, result in out['ok']."""
    out[u'ok'] = False
    if cache is None:
        return
    if cache.is_ready():
        out[u'ok'] = True
        return
    import time
    t0 = time.time()
    work = 0.0
    vehicles_seen = 0
    dossiers_available = 0
    eligible = 0
    try:
        from helpers import dependency
        from skeletons.gui.shared import IItemsCache
        items = dependency.instance(IItemsCache).items
        REQ_CRITERIA = None
        try:
            from gui.shared.utils.requesters.ItemsRequester import REQ_CRITERIA as _RC
            REQ_CRITERIA = _RC
        except Exception:
            try:
                from gui.shared.gui_items import REQ_CRITERIA as _RC
                REQ_CRITERIA = _RC
            except Exception:
                REQ_CRITERIA = None
        if REQ_CRITERIA is None:
            _info(u'baseline_scan_fail:no_REQ_CRITERIA')
            return
        vehs = items.getVehicles(REQ_CRITERIA.INVENTORY)
        if vehs is None:
            return
        try:
            seq = list(vehs.itervalues()) if hasattr(vehs, 'itervalues') else list(vehs.values())
        except Exception:
            seq = list(vehs) if not isinstance(vehs, dict) else list(vehs.values())
        if len(seq) > _MAX_BASELINE_VEHICLES:
            seq = seq[:_MAX_BASELINE_VEHICLES]
        s0h = _stage0h_mod()
        for veh in seq:
            t1 = time.time()
            vehicles_seen += 1
            snap = _build_peer_snap(items, veh, cache)
            if snap is not None:
                if snap.get(u'dossier_ok'):
                    dossiers_available += 1
                if s0h is not None and s0h.peer_snapshot_ok(snap):
                    eligible += 1
            work += time.time() - t1
            yield
    except Exception as ex:
        _info(u'baseline_scan_fail:%s' % ex)
        return
    cache.vehicles_seen = vehicles_seen
    cache.dossiers_available = dossiers_available
    cache.eligible = eligible
    cache.elapsed_ms = int(work * 1000.0)
    _info(
        u'baseline_scan_done vehicles_seen=%s dossiers_available=%s eligible=%s elapsed_ms=%s wall_ms=%s' % (
            vehicles_seen, dossiers_available, eligible, cache.elapsed_ms, int((time.time() - t0) * 1000.0),
        )
    )
    out[u'ok'] = vehicles_seen > 0 and len(cache.entries) > 0


def _extract_player_baseline(veh, selected_stats):
    s0h = _stage0h_mod()
    if s0h is None:
        return {
            u'status': u'unavailable',
            u'reason': u'no_stage0h',
            u'selected': {},
            u'cohort': {u'kind': u'none', u'selected_excluded': True},
            u'metrics': [],
            u'comparison_confidence': u'insufficient',
        }
    if veh is None:
        return s0h.build_player_baseline(
            {u'mode': u'random', u'battles': 0, u'int_cd': None}, [],
        )
    import time
    t0 = time.time()
    cache = _get_session_cache()
    if cache is None:
        return s0h.build_player_baseline(
            {u'mode': u'random', u'battles': 0}, [],
        )
    cache.begin_query()
    # Token: stale nested callback must not start a second scan
    global _baseline_build_token
    my_token = _baseline_build_token
    built = _ensure_built_sliced(cache, s0h)
    if my_token != _baseline_build_token:
        # newer vehicle change superseded this build — still return best-effort
        pass
    if not built and cache.state == s0h.CACHE_FAILED and cache._retry_used:
        _info(u'baseline_cache_retry_exhausted state=failed')
    try:
        int_cd = int(getattr(veh, 'intCD', None) or getattr(veh, 'compactDescr', None))
    except Exception:
        return s0h.build_player_baseline(
            {u'mode': u'random', u'battles': 0}, [],
            perf=cache.perf_dict(),
        )
    # Fresh Stage 0G for selected; do NOT overwrite peer cache entry
    selected = _min_snap_from_stats(
        int_cd,
        _vehicle_class_from_veh(veh),
        None,
        selected_stats,
        _veh_ownership_flags(veh),
    )
    try:
        selected[u'level'] = int(getattr(veh, 'level', None))
    except Exception:
        pass
    if isinstance(selected_stats, dict):
        selected[u'battles'] = selected_stats.get(u'battles')
        selected[u'mode'] = selected_stats.get(u'mode') or u'random'
        selected[u'dossier_ok'] = selected_stats.get(u'status') in (u'ok', u'partial')
    # Cohort from session cache only (no getVehicles / no peer dossiers)
    model = s0h.build_selected_vehicle_baseline(selected, cache if cache.is_ready() else {})
    perf = cache.perf_dict()
    if cache.state == s0h.CACHE_READY and cache.phase == u'cache_reuse':
        # reuse path: session totals from first scan; query elapsed only
        perf[u'vehicles_seen'] = cache.vehicles_seen
        perf[u'dossiers_available'] = cache.dossiers_available
        perf[u'eligible'] = cache.eligible
        perf[u'elapsed_ms'] = int((time.time() - t0) * 1000.0)
    else:
        perf[u'elapsed_ms'] = int(cache.elapsed_ms or 0) + int((time.time() - t0) * 1000.0)
    perf[u'initialized'] = cache.state in (
        s0h.CACHE_READY, s0h.CACHE_FAILED, s0h.CACHE_BUILDING,
    )
    perf[u'cleared_on_fini'] = u'no'
    model[u'perf'] = perf
    return model


def _extract_vehicle_stats(veh):
    """
    Local VehicleDossier random stats for selected tank.
    WG 2.3.1: items.getVehicleDossier(intCD) with databaseID default None
    reads ItemsRequester.__dossiers sync cache — no UserDossier request.
    """
    s0g = _stage0g_mod()
    if s0g is None:
        return {
            u'status': u'unavailable',
            u'reason': u'no_stage0g',
            u'mode': u'unknown',
            u'source': u'',
        }
    if veh is None:
        return s0g.build_vehicle_stats_model(
            {u'status': u'unavailable', u'reason': u'no_vehicle', u'mode': u'unknown'},
            status=u'unavailable',
        )
    int_cd = None
    try:
        int_cd = getattr(veh, 'intCD', None)
        if int_cd is None:
            int_cd = getattr(veh, 'compactDescr', None)
        if int_cd is not None:
            int_cd = int(int_cd)
    except Exception as ex:
        return s0g.build_vehicle_stats_model({}, error=u'intCD:%s' % ex)

    if int_cd is None:
        return s0g.build_vehicle_stats_model(
            {u'status': u'unavailable', u'reason': u'no_intCD', u'mode': u'unknown'},
            status=u'unavailable',
        )

    items = None
    try:
        from helpers import dependency
        from skeletons.gui.shared import IItemsCache
        items = dependency.instance(IItemsCache).items
    except Exception as ex:
        return s0g.build_vehicle_stats_model({}, error=u'itemsCache:%s' % ex)

    model = _read_random_stats_model_by_cd(items, int_cd)
    if model is None:
        return s0g.build_vehicle_stats_model(
            {
                u'status': u'unavailable',
                u'reason': u'dossier_none',
                u'mode': u'random',
                u'source': s0g.SOURCE_VEHICLE_DOSSIER_RANDOM,
            },
            status=u'unavailable',
        )
    return model


def _crew_type_cd(descr):
    try:
        if descr is None:
            return None
        return getattr(getattr(descr, 'type', None), 'compactDescr', None)
    except Exception:
        return None


def _crew_read_skill_scalars(skill):
    """Read-only skill scalars — ids/levels only, no userName/icons."""
    out = {}
    try:
        out[u'skill_id'] = getattr(skill, 'name', None)
    except Exception:
        out[u'skill_id'] = None
    try:
        out[u'level'] = getattr(skill, 'level', None)
    except Exception:
        out[u'level'] = None
    try:
        iz = getattr(skill, 'isZero', None)
        if callable(iz):
            out[u'is_zero'] = bool(iz())
        elif iz is None and not hasattr(skill, 'isZero'):
            out[u'is_zero'] = None
        else:
            out[u'is_zero'] = bool(iz)
    except Exception:
        out[u'is_zero'] = None
    try:
        out[u'role_type'] = getattr(skill, 'roleType', None)
    except Exception:
        out[u'role_type'] = None
    try:
        out[u'type_name'] = getattr(skill, 'typeName', None)
    except Exception:
        out[u'type_name'] = None
    out[u'max_level'] = 100
    return out


def _crew_read_member_scalars(tankman, slot_index, vehicle_type_cd):
    data = {u'slot_index': slot_index, u'empty': False}
    if tankman is None:
        data[u'empty'] = True
        return data
    try:
        data[u'primary_role_id'] = getattr(tankman, 'role', None)
    except Exception as ex:
        data[u'member_error'] = u'role:%s' % ex
        return data
    # additional roles from combinedRoles (first is primary)
    add = []
    try:
        combined = getattr(tankman, 'combinedRoles', None)
        if combined is not None:
            seq = list(combined)
            primary = data.get(u'primary_role_id')
            for r in seq:
                if r is None:
                    continue
                if primary is not None and r == primary:
                    continue
                if r not in add:
                    add.append(r)
    except Exception:
        pass
    data[u'additional_role_ids'] = add
    try:
        data[u'qualification_level'] = getattr(tankman, 'roleLevel', None)
    except Exception:
        data[u'qualification_level'] = None
    try:
        data[u'is_in_native'] = bool(tankman.isInNativeTank) if hasattr(tankman, 'isInNativeTank') else None
    except Exception:
        data[u'is_in_native'] = None
    try:
        data[u'native_type_cd'] = _crew_type_cd(getattr(tankman, 'vehicleNativeDescr', None))
    except Exception:
        data[u'native_type_cd'] = None
    data[u'current_type_cd'] = vehicle_type_cd
    # skills
    skills = []
    try:
        for sk in list(getattr(tankman, 'skills', None) or []):
            skills.append(_crew_read_skill_scalars(sk))
    except Exception as ex:
        data[u'member_error'] = (data.get(u'member_error') or u'') + u'|skills:%s' % ex
    data[u'skills'] = skills
    try:
        data[u'skills_in_progress'] = list(getattr(tankman, 'skillsInProgress', None) or [])
    except Exception:
        data[u'skills_in_progress'] = None
    try:
        if hasattr(tankman, 'hasNewSkill'):
            data[u'has_new_skill'] = bool(tankman.hasNewSkill())
        else:
            data[u'has_new_skill'] = None
    except Exception:
        data[u'has_new_skill'] = None
    try:
        data[u'new_skills_count'] = getattr(tankman, 'newSkillsCount', None)
        if callable(data[u'new_skills_count']):
            data[u'new_skills_count'] = tankman.newSkillsCount()
    except Exception:
        data[u'new_skills_count'] = None
    return data


def _crew_skill_catalogs():
    """Read-only WG skill catalogs; never call mutators."""
    commons = None
    roles = None
    by_role = None
    try:
        from items.components import skills_constants as sc
        try:
            commons = frozenset(sc.COMMON_SKILLS)
        except Exception:
            commons = None
        try:
            bags = []
            for name in (
                'COMMANDER_SKILLS', 'GUNNER_SKILLS', 'DRIVER_SKILLS',
                'RADIOMAN_SKILLS', 'LOADER_SKILLS',
            ):
                part = getattr(sc, name, None)
                if part is not None:
                    bags.extend(list(part))
            common_set = frozenset(commons or ())
            roles = frozenset(x for x in bags if x not in common_set)
        except Exception:
            roles = None
        try:
            mapped = {}
            src = getattr(sc, 'SKILLS_BY_ROLES', None)
            if src is not None:
                for role, bag in src.items():
                    rkey = role if isinstance(role, unicode) else unicode(role)
                    mapped[rkey.lower()] = frozenset(
                        (x if isinstance(x, unicode) else unicode(x)).lower()
                        for x in list(bag or ()) if x
                    )
            if not mapped:
                role_names = (
                    (u'commander', u'COMMANDER_SKILLS'),
                    (u'gunner', u'GUNNER_SKILLS'),
                    (u'driver', u'DRIVER_SKILLS'),
                    (u'radioman', u'RADIOMAN_SKILLS'),
                    (u'loader', u'LOADER_SKILLS'),
                )
                common_set = frozenset(commons or ())
                for role, attr in role_names:
                    part = getattr(sc, attr, None)
                    if part is None:
                        continue
                    mapped[role] = frozenset(
                        (x if isinstance(x, unicode) else unicode(x)).lower()
                        for x in list(part)
                        if (x if isinstance(x, unicode) else unicode(x)).lower() not in common_set
                    )
            if mapped:
                by_role = mapped
        except Exception:
            by_role = None
    except Exception:
        pass
    return commons, roles, by_role


def _extract_crew(veh):
    """Read-only crew from current Vehicle item. No PII, no mutators."""
    s0f = _stage0f_mod()
    if veh is None:
        if s0f is not None:
            return s0f.build_crew_model(None, present=False)
        return None
    crew = None
    try:
        crew = getattr(veh, 'crew', None)
    except Exception as ex:
        if s0f is not None:
            return s0f.build_crew_model(None, present=True, error=u'crew_attr:%s' % ex)
        return None
    if crew is None:
        if s0f is not None:
            return s0f.build_crew_model(None, present=False)
        return None

    expected = None
    try:
        td = getattr(veh, 'descriptor', None)
        roles = getattr(getattr(td, 'type', None), 'crewRoles', None)
        if roles is not None:
            expected = len(roles)
    except Exception:
        expected = None

    vehicle_type_cd = None
    try:
        vehicle_type_cd = _crew_type_cd(getattr(veh, 'descriptor', None))
    except Exception:
        vehicle_type_cd = None

    member_datas = []
    try:
        seq = list(crew)
    except Exception as ex:
        if s0f is not None:
            return s0f.build_crew_model(None, present=True, error=u'crew_list:%s' % ex)
        return None

    # crew items: (slotIdx, tankman) or bare tankman
    for i, item in enumerate(seq):
        slot_index = i
        tankman = item
        try:
            if isinstance(item, (tuple, list)) and len(item) >= 2:
                slot_index = item[0]
                tankman = item[1]
        except Exception:
            tankman = item
        try:
            member_datas.append(_crew_read_member_scalars(tankman, slot_index, vehicle_type_cd))
        except Exception as ex:
            member_datas.append({
                u'slot_index': slot_index,
                u'member_error': u'%s' % ex,
            })

    if expected is None:
        expected = len(member_datas)
    if s0f is not None:
        commons, role_skills, skills_by_role = _crew_skill_catalogs()
        return s0f.build_crew_model(
            member_datas,
            expected_slots=expected,
            present=True,
            client_common_skills=commons,
            client_role_skills=role_skills,
            client_skills_by_role=skills_by_role,
        )
    return {
        u'status': u'partial',
        u'expected_slots': expected,
        u'occupied_slots': sum(1 for m in member_datas if not m.get(u'empty')),
        u'empty_slots': sum(1 for m in member_datas if m.get(u'empty')),
        u'members': [],
        u'reason': u'no_stage0f',
    }


def _fill_stage0d(raw, veh, td):
    _fill_parameter_sources(raw, veh, td)
    slots, slot_err = _extract_equipment_slots(veh)
    raw[u'equipment_slots'] = slots
    if slot_err:
        raw[u'stage0d_note'] = (raw.get(u'stage0d_note') or u'') + u'|%s' % slot_err
    try:
        raw[u'compatible_equipment'] = _fill_compatible_equipment(raw, veh, len(slots))
    except Exception as ex:
        raw[u'compatible_equipment'] = []
        raw[u'stage0d_note'] = (raw.get(u'stage0d_note') or u'') + u'|compat_fail:%s' % ex


def _hotkey_combo():
    raw = unicode(_config.get('hotkey') or u'CTRL+SHIFT+A').upper().replace(u' ', u'')
    parts = [p for p in raw.split(u'+') if p]
    need_ctrl = u'CTRL' in parts or u'CONTROL' in parts
    need_shift = u'SHIFT' in parts
    need_alt = u'ALT' in parts
    key_name = u'A'
    for p in parts:
        if p not in (u'CTRL', u'CONTROL', u'SHIFT', u'ALT'):
            key_name = p
            break
    return need_ctrl, need_shift, need_alt, key_name


def _hotkey_from_event(event):
    try:
        import Keys
        need_ctrl, need_shift, need_alt, key_name = _hotkey_combo()
        code = getattr(Keys, u'KEY_' + key_name, None)
        if code is None:
            return False
        if int(getattr(event, 'key', -1)) != int(code):
            return False
        if bool(getattr(event, 'isRepeatedEvent', lambda: False)()):
            return False
        if not bool(getattr(event, 'isKeyDown', lambda: False)()):
            return False
        if need_ctrl and not bool(getattr(event, 'isCtrlDown', lambda: False)()):
            return False
        if need_shift and not bool(getattr(event, 'isShiftDown', lambda: False)()):
            return False
        if need_alt and not bool(getattr(event, 'isAltDown', lambda: False)()):
            return False
        return True
    except Exception:
        return False


def _on_key_event(event):
    try:
        if not _enabled or not _in_lobby():
            return False
        if _hotkey_from_event(event):
            _toggle_advisor()
            return True
    except Exception as ex:
        _info(u'hotkey fail: %s' % ex)
    return False


def _bind_keys():
    global _key_cb
    if _key_cb is not None:
        return True
    try:
        from gui import InputHandler
        g = InputHandler.g_instance
        if g is None:
            return False
        _key_cb = _on_key_event
        g.onKeyDown += _key_cb
        _info(u'hotkey InputHandler.onKeyDown')
        return True
    except Exception as ex:
        _info(u'InputHandler bind fail: %s' % ex)
        return False


def _unbind_keys():
    global _key_cb
    if _key_cb is None:
        return
    try:
        from gui import InputHandler
        g = InputHandler.g_instance
        if g is not None:
            g.onKeyDown -= _key_cb
    except Exception:
        pass
    _key_cb = None


def _hotkey_poll():
    global _poll_prev
    if not _enabled:
        return
    try:
        import BigWorld
        import Keys
        need_ctrl, need_shift, need_alt, key_name = _hotkey_combo()
        code = getattr(Keys, u'KEY_' + key_name, None)
        down = False
        if code is not None:
            down = bool(BigWorld.isKeyDown(code))
            if need_ctrl:
                down = down and (
                    bool(BigWorld.isKeyDown(Keys.KEY_LCONTROL))
                    or bool(BigWorld.isKeyDown(Keys.KEY_RCONTROL))
                )
            if need_shift:
                down = down and (
                    bool(BigWorld.isKeyDown(Keys.KEY_LSHIFT))
                    or bool(BigWorld.isKeyDown(Keys.KEY_RSHIFT))
                )
            if need_alt:
                down = down and (
                    bool(BigWorld.isKeyDown(Keys.KEY_LALT))
                    or bool(BigWorld.isKeyDown(Keys.KEY_RALT))
                )
        if down and not _poll_prev and _in_lobby():
            _toggle_advisor()
        _poll_prev = down
        BigWorld.callback(0.08, _hotkey_poll)
    except Exception:
        try:
            import BigWorld
            BigWorld.callback(1.0, _hotkey_poll)
        except Exception:
            pass


def _start_hotkey_poll():
    try:
        import BigWorld
        BigWorld.callback(0.5, _hotkey_poll)
        _info(u'hotkey poll started')
    except Exception as ex:
        _info(u'hotkey poll fail: %s' % ex)


def _maybe_session_hint():
    global _session_hint_shown
    if _session_hint_shown or not _enabled:
        return
    if not _config.get('showSessionHint', True):
        return
    if not _in_lobby():
        try:
            import BigWorld
            BigWorld.callback(2.0, _maybe_session_hint)
        except Exception:
            pass
        return
    _session_hint_shown = True
    try:
        from gui import SystemMessages
        from gui.SystemMessages import SM_TYPE
        SystemMessages.pushMessage(
            u'Советник по танку готов. Ctrl+Shift+A',
            type=SM_TYPE.Information,
        )
        _info(u'session_hint shown')
    except Exception as ex:
        _info(u'session_hint fail: %s' % ex)


_ADVISOR_DIALOG_SIG = u'SimpleDialogMeta(title,message,buttons)'


def _build_advisor_dialog_buttons(labels, mode):
    _ = mode
    try:
        from gui.Scaleform.daapi.view.dialogs import ISimpleDialogButtonsMeta
    except Exception:
        class ISimpleDialogButtonsMeta(object):
            pass
    try:
        from gui.Scaleform.daapi.view.dialogs import DIALOG_BUTTON_ID
        _submit_id = DIALOG_BUTTON_ID.SUBMIT
        _close_id = DIALOG_BUTTON_ID.CLOSE
    except Exception:
        _submit_id = u'submit'
        _close_id = u'close'

    class _AdvisorDialogButtons(ISimpleDialogButtonsMeta):
        def __init__(self, left_label, right_label):
            self._left = left_label
            self._right = right_label

        def getLabels(self):
            # WG SimpleDialog callback is bool(id==SUBMIT) — custom ids never work.
            if self._right is None:
                return [{
                    u'id': _close_id,
                    u'label': self._left,
                    u'focused': True,
                }]
            return [
                {u'id': _submit_id, u'label': self._right, u'focused': True},
                {u'id': _close_id, u'label': self._left, u'focused': False},
            ]

    lb = list(labels or (u'Закрыть',))
    if len(lb) <= 1:
        return _AdvisorDialogButtons(lb[0] if lb else u'Закрыть', None)
    return _AdvisorDialogButtons(lb[0], lb[1])


def _cancel_advisor_dialog_reopen():
    global _dialog_reopen_pending, _dialog_reopen_token, _dialog_reopen_cb
    _dialog_reopen_pending = False
    _dialog_reopen_token += 1
    cb = _dialog_reopen_cb
    _dialog_reopen_cb = None
    if cb is not None:
        try:
            import BigWorld
            BigWorld.cancelCallback(cb)
        except Exception:
            pass


def _terminate_advisor_dialog_session():
    global _dialog_open, _dialog_session, _dialog_reopen_pending
    _cancel_advisor_dialog_reopen()
    _dialog_open = False
    _dialog_session = None
    _dialog_reopen_pending = False


def _schedule_advisor_dialog(resume=True):
    """Reopen SimpleDialog after previous one closed (no stacked dialogs)."""
    global _dialog_reopen_pending, _dialog_reopen_token, _dialog_reopen_cb
    if _dialog_reopen_pending:
        return
    _dialog_reopen_pending = True
    token = _dialog_reopen_token

    def _open_after_close():
        global _dialog_reopen_pending, _dialog_reopen_cb
        _dialog_reopen_cb = None
        _dialog_reopen_pending = False
        if token != _dialog_reopen_token:
            return
        if _dialog_session is None or _dialog_open:
            return
        _show_advisor_dialog(resume=resume)

    try:
        import BigWorld
        _dialog_reopen_cb = BigWorld.callback(0.0, _open_after_close)
    except Exception:
        _open_after_close()


def _dialog_closed(result=None):
    global _dialog_open, _dialog_session
    _dialog_open = False
    if _dialog_session is None or _mvp is None:
        _cancel_advisor_dialog_reopen()
        return
    state = _dialog_session.get(u'state') or {}
    try:
        _info(u'advisor_dialog_result raw=%s type=%s mode=%s page=%s' % (
            result, type(result).__name__, state.get(u'mode'), state.get(u'page_index', 0)))
    except Exception:
        pass
    action = _mvp.ui_map_dialog_result(state, result)
    if action == _mvp.ADVISOR_BTN_CLOSE:
        _terminate_advisor_dialog_session()
        return
    new_state, close = _mvp.ui_apply_action(state, action)
    if close:
        _terminate_advisor_dialog_session()
        return
    _dialog_session[u'state'] = new_state
    _schedule_advisor_dialog(resume=True)


def _log_ammo_diagnostics(report, body_lines=None):
    amadv = _ammo_advice_mod()
    if amadv is None or report is None:
        return
    try:
        # format_ammo_advisor_log returns 5 lines now (+ advisor_ammo_target);
        # fixed 4-tuple unpack failed with "too many values to unpack".
        for line in amadv.format_ammo_advisor_log(report, body_lines):
            _info(line)
    except Exception as ex:
        _info(u'advisor_ammo_log fail: %s' % ex)


def _log_crew_skill_plan(report):
    if not _config.get('debugLogging') or not isinstance(report, dict):
        return
    plan = report.get(u'crew_skill_plan')
    if not isinstance(plan, dict):
        return
    _debug(u'crew_skill_plan role=%s reason=%s members=%s merged=%s' % (
        plan.get(u'role_key'),
        plan.get(u'reason'),
        len(plan.get(u'members') or []),
        len(plan.get(u'merged') or []),
    ))
    for row in (plan.get(u'members') or [])[:6]:
        nxt = row.get(u'next') or []
        ev = (nxt[0] or {}).get(u'evidence') if nxt else u''
        _debug(u'crew_skill_plan member=%s learning=%s next=%s evidence=%s' % (
            row.get(u'ordinal'),
            (row.get(u'learning') or {}).get(u'skill_id'),
            [x.get(u'skill_id') for x in nxt[:2]],
            ev,
        ))


def _compose_model(report):
    if _mvp is None or report is None:
        return None
    try:
        model = _mvp.compose_advisor_mvp(report, _config)
        _log_crew_skill_plan(report)
        return model
    except Exception as ex:
        _info(u'compose fail: %s' % ex)
        return None


def _show_advisor_dialog(resume=False):
    global _dialog_open, _dialog_session
    if not _enabled or not _in_lobby():
        return
    if _dialog_open:
        _info(u'advisor dialog skip: already open')
        return
    if not resume or _dialog_session is None:
        report = _last_report
        if report is None:
            try:
                _emit()
            except Exception:
                pass
            report = _last_report
        model = _compose_model(report)
        if model is None:
            _info(u'advisor dialog: no model')
            return
        _log_ammo_diagnostics(report, _mvp.format_all_dialog_text(model) if _mvp else None)
        _dialog_session = {
            u'report': report,
            u'model': model,
            u'state': _mvp.ui_initial_state(model) if _mvp else {},
            u'target_int_cd': model.get(u'generated_for_int_cd'),
        }
    else:
        report = _dialog_session.get(u'report')
        model = _dialog_session.get(u'model')
        if model is None or report is None:
            _dialog_session = None
            return
    state = _dialog_session.get(u'state') or {}
    title = unicode(model.get(u'title') or u'Советник')
    message = _mvp.format_dialog_message(
        model, state.get(u'mode'), state.get(u'page_index', 0)) if _mvp else u''
    labels = _mvp.ui_button_labels(
        state.get(u'mode'), state.get(u'page_index', 0)) if _mvp else (u'Закрыть',)
    stage = u'show'
    try:
        from gui import DialogsInterface
        from gui.Scaleform.daapi.view.dialogs import SimpleDialogMeta
        buttons = _build_advisor_dialog_buttons(labels, state.get(u'mode'))
        meta = SimpleDialogMeta(title, message, buttons)
        DialogsInterface.showDialog(meta, _dialog_closed)
        _dialog_open = True
        _info(u'advisor dialog open intCD=%s mode=%s page=%s' % (
            _dialog_session.get(u'target_int_cd'),
            state.get(u'mode'),
            state.get(u'page_index', 0),
        ))
    except Exception as ex:
        _dialog_open = False
        _info(u'advisor dialog fail stage=%s constructor_signature=%s err=%s' % (
            stage, _ADVISOR_DIALOG_SIG, ex))


def _toggle_advisor():
    global _dialog_open
    if _dialog_open:
        _dialog_open = False
    _open_advisor_for()


def _refresh_open_dialog():
    # SimpleDialogMeta has no in-place update API — avoid stacking dialogs.
    # Cached report is refreshed; player reopens with Ctrl+Shift+A.
    if not _dialog_open:
        return
    _info(u'advisor model refreshed (reopen hotkey to view)')


def _localize_crew_for_mvp(crew):
    if not isinstance(crew, dict):
        return crew
    role_map = {
        u'commander': u'Командир', u'gunner': u'Наводчик', u'driver': u'Механик-водитель',
        u'radioman': u'Радист', u'loader': u'Заряжающий',
    }
    try:
        from helpers import i18n
    except Exception:
        i18n = None

    def _perk_name(sid):
        if not sid or i18n is None:
            return None
        try:
            key = '#crew_perks:%s/name' % sid
            s = i18n.makeString(key)
            if not s or s == key or str(s).startswith('#'):
                return None
            # reject raw id echo
            if unicode(s).lower() == unicode(sid).lower():
                return None
            return unicode(s)
        except Exception:
            return None

    members = []
    for m in crew.get(u'members') or []:
        if not isinstance(m, dict):
            members.append(m)
            continue
        mm = dict(m)
        rid = unicode(mm.get(u'primary_role_id') or u'').lower()
        mm[u'primary_role_ru'] = role_map.get(rid) or mm.get(u'primary_role_ru')
        sid = mm.get(u'current_skill_id')
        if sid:
            loc = _perk_name(sid)
            if loc:
                mm[u'current_skill_ru'] = loc
        skills = []
        for sk in mm.get(u'skills') or []:
            if not isinstance(sk, dict):
                continue
            ss = dict(sk)
            if ss.get(u'skill_id'):
                loc = _perk_name(ss[u'skill_id'])
                if loc:
                    ss[u'skill_ru'] = loc
            skills.append(ss)
        if skills:
            mm[u'skills'] = skills
        members.append(mm)
    out = dict(crew)
    out[u'members'] = members
    return out


def _build_equipment_exact_names(raw):
    """exact installed id → localized name (never family candidate titles)."""
    out = {}
    for it in raw.get(u'equipment_items') or []:
        if not isinstance(it, dict):
            continue
        eid = it.get(u'id')
        name = it.get(u'name')
        if eid and name:
            out[unicode(eid)] = unicode(name)
            continue
        if eid and not name:
            loc = _i18n_artefact_name(eid)
            if loc:
                out[unicode(eid)] = loc
    return out


def _build_equipment_name_map(raw):
    """family → STANDARD candidate display name only. Never seed from installed specials."""
    out = {}
    _ = raw  # installed items intentionally ignored here
    try:
        from items import vehicles as veh_mod
        from gui.mods.wormuzz_tank_advisor import equipment as eqm
        cache = veh_mod.g_cache
        opt = cache.optionalDevices() if callable(getattr(cache, 'optionalDevices', None)) else getattr(cache, 'optionalDevices', None)
        if opt:
            seq = opt.values() if hasattr(opt, 'values') else list(opt)
            for d in seq:
                try:
                    eid = getattr(d, 'name', None)
                    us = getattr(d, 'userString', None) or getattr(d, 'userName', None)
                    if not eid or not us:
                        continue
                    if eqm.is_special_equipment_id(eid):
                        continue
                    if not eqm.is_standard_family_id(eid):
                        continue
                    cat = eqm.category_from_internal_id(eid)
                    if cat and cat not in out:
                        out[cat] = unicode(us)
                except Exception:
                    continue
    except Exception:
        pass
    return out


def _effective_params_from_raw(raw):
    dpm = None
    try:
        dmg = raw.get(u'gun_avg_damage')
        reload = raw.get(u'gun_reload_time')
        if dmg is not None and reload:
            dpm = float(dmg) * 60.0 / float(reload)
    except Exception:
        dpm = None
    return {
        u'reload': raw.get(u'gun_reload_time'),
        u'aiming_time': raw.get(u'gun_aiming_time'),
        u'dispersion': raw.get(u'gun_dispersion_at_100m') or raw.get(u'gun_dispersion'),
        u'view_range': raw.get(u'view_range') or raw.get(u'circular_vision_radius'),
        u'hp': raw.get(u'max_health') or raw.get(u'hp'),
        u'speed': raw.get(u'max_speed') or raw.get(u'top_speed'),
        u'dpm': dpm,
    }


def _enrich_report_for_mvp(report, raw, veh):
    """Attach display names + optional client/formula projections (read-only)."""
    if not isinstance(report, dict):
        return report
    report = dict(report)
    report[u'equipment_items'] = raw.get(u'equipment_items') or report.get(u'equipment_items')
    report[u'equipment_slots'] = raw.get(u'equipment_slots') or report.get(u'equipment_slots')
    report[u'compatible_equipment'] = raw.get(u'compatible_equipment')
    report[u'equipment_exact_names'] = _build_equipment_exact_names(raw)
    report[u'equipment_name_map'] = _build_equipment_name_map(raw)
    report[u'effective_params'] = _effective_params_from_raw(raw)
    report[u'vehicle_class'] = raw.get(u'vehicle_class')
    report[u'level'] = raw.get(u'level')
    report[u'combat_traits'] = dict(raw.get(u'combat_traits') or {})
    if raw.get(u'armor_front') is not None:
        report[u'combat_traits'].setdefault(u'armor_front', raw.get(u'armor_front'))
    if raw.get(u'armor_turret') is not None:
        report[u'combat_traits'].setdefault(u'armor_turret', raw.get(u'armor_turret'))
    if raw.get(u'gun_depression') is not None:
        report[u'combat_traits'].setdefault(u'gun_depression', raw.get(u'gun_depression'))
    if raw.get(u'has_turret') is not None:
        report[u'combat_traits'].setdefault(u'has_turret', raw.get(u'has_turret'))
    if raw.get(u'camouflage') is not None:
        report[u'combat_traits'].setdefault(u'camouflage', raw.get(u'camouflage'))
    if raw.get(u'siege_mode') is not None:
        report[u'combat_traits'].setdefault(u'siege_mode', raw.get(u'siege_mode'))
    if raw.get(u'specific_power') is not None:
        report[u'combat_traits'].setdefault(u'specific_power', raw.get(u'specific_power'))
    if raw.get(u'engine_power') is not None:
        report[u'combat_traits'].setdefault(u'engine_power', raw.get(u'engine_power'))
    if raw.get(u'view_range') is not None:
        report[u'combat_traits'].setdefault(u'view_range', raw.get(u'view_range'))
    if report[u'effective_params'].get(u'view_range') is not None:
        report[u'combat_traits'].setdefault(
            u'view_range', report[u'effective_params'].get(u'view_range'))
    if raw.get(u'camouflage_still') is not None:
        report[u'combat_traits'].setdefault(u'camouflage_still', raw.get(u'camouflage_still'))
    if raw.get(u'camouflage_moving') is not None:
        report[u'combat_traits'].setdefault(u'camouflage_moving', raw.get(u'camouflage_moving'))
    if raw.get(u'wheeled') is not None:
        report[u'combat_traits'].setdefault(u'wheeled', raw.get(u'wheeled'))
    if raw.get(u'stabilization') is not None:
        report[u'combat_traits'].setdefault(u'stabilization', raw.get(u'stabilization'))
    if raw.get(u'tags') is not None:
        report[u'combat_traits'].setdefault(u'tags', raw.get(u'tags'))
    if raw.get(u'level') is not None:
        report[u'combat_traits'].setdefault(u'level', raw.get(u'level'))
    if report[u'effective_params'].get(u'hp') is not None:
        report[u'combat_traits'].setdefault(u'hp', report[u'effective_params'].get(u'hp'))
    if report[u'effective_params'].get(u'speed') is not None:
        report[u'combat_traits'].setdefault(u'speed', report[u'effective_params'].get(u'speed'))
    report[u'owned_vehicle_snaps'] = raw.get(u'owned_vehicle_snaps') or []
    report[u'style_profile'] = raw.get(u'style_profile')
    report[u'tank_progress_lines'] = raw.get(u'tank_progress_lines') or []
    report[u'gun'] = {
        u'is_clip': raw.get(u'gun_is_clip'),
        u'clip_size': raw.get(u'gun_clip_size'),
        u'loading_system': raw.get(u'gun_loading_system'),
        u'intra_clip_reload': raw.get(u'gun_intra_clip_reload'),
        u'intra_clip_status': raw.get(u'gun_intra_clip_status'),
        u'reload_time': raw.get(u'gun_reload_time'),
        u'aiming_time': raw.get(u'gun_aiming_time'),
        u'dispersion': raw.get(u'gun_dispersion_at_100m') or raw.get(u'gun_dispersion'),
        u'avg_damage': raw.get(u'gun_avg_damage'),
        u'piercing': raw.get(u'gun_piercing'),
        u'splash_radius': raw.get(u'gun_splash_radius'),
        u'stun_duration': raw.get(u'gun_stun_duration'),
        u'gun_elevation': raw.get(u'gun_elevation'),
        u'shell_kind': raw.get(u'gun_shell_kind'),
    }
    report[u'shells'] = raw.get(u'shells')
    report[u'ammo_advice'] = raw.get(u'ammo_advice')
    report[u'consumables'] = raw.get(u'consumables')
    report[u'consumables_advice'] = raw.get(u'consumables_advice')
    if raw.get(u'gun_splash_radius') is not None:
        report[u'combat_traits'].setdefault(u'splash_radius', raw.get(u'gun_splash_radius'))
    if raw.get(u'gun_stun_duration') is not None:
        report[u'combat_traits'].setdefault(u'stun_duration', raw.get(u'gun_stun_duration'))
    if raw.get(u'gun_elevation') is not None:
        report[u'combat_traits'].setdefault(u'gun_elevation', raw.get(u'gun_elevation'))
    if isinstance(report.get(u'crew_model'), dict):
        report[u'crew_model'] = _localize_crew_for_mvp(report[u'crew_model'])

    projections = {}
    setup = report.get(u'setup_advice') or {}
    main = None
    for p in setup.get(u'presets') or []:
        if isinstance(p, dict) and p.get(u'compatible') and p.get(u'changes_categories'):
            main = p
            break
    if main and veh is not None:
        try:
            from gui.mods.wormuzz_tank_advisor import advisor_delta as ad
        except Exception:
            ad = None
        if ad is not None:
            changes = main.get(u'changes_categories') or []
            inst = raw.get(u'equipment_items') or []
            remove_slot = None
            remove_cat = None
            for it in inst:
                if not isinstance(it, dict):
                    continue
                cat = it.get(u'category')
                if cat and cat not in (main.get(u'categories') or []):
                    if it.get(u'special'):
                        continue
                    remove_slot = it.get(u'slot_index')
                    remove_cat = cat
                    break
            install_cat = changes[0] if changes else None
            install_cd = None
            if install_cat:
                for row in raw.get(u'compatible_equipment') or []:
                    if isinstance(row, dict) and row.get(u'category') == install_cat:
                        # selected_id is internal name; need compactDescr from cache
                        sid = row.get(u'selected_id') or row.get(u'id')
                        try:
                            from items import vehicles as veh_mod
                            opt = veh_mod.g_cache.optionalDevices()
                            # optionalDevices may be dict by id
                            device = None
                            if hasattr(opt, 'get'):
                                device = opt.get(sid)
                            if device is None:
                                for d in (opt.values() if hasattr(opt, 'values') else list(opt)):
                                    if getattr(d, 'name', None) == sid:
                                        device = d
                                        break
                            if device is not None:
                                install_cd = getattr(device, 'compactDescr', None)
                        except Exception:
                            install_cd = None
                        break
            effects = None
            if remove_slot is not None and install_cd is not None:
                effects, reason = ad.project_swap_on_clone(veh, remove_slot, install_cd)
                _debug(u'projection clone reason=%s effects=%s' % (reason, 0 if not effects else len(effects)))
            if not effects and install_cat:
                effects = ad.project_swap_formula(
                    report[u'effective_params'], remove_cat, install_cat)
                _debug(u'projection formula effects=%s' % (0 if not effects else len(effects)))
            if effects:
                key = u'%s>%s' % (remove_cat, install_cat)
                projections[key] = effects
                projections[u'primary'] = effects
                for eff in effects:
                    _debug(
                        u'delta param=%s cur=%s proj=%s delta=%s src=%s conf=%s' % (
                            eff.get(u'param'), eff.get(u'current_value'),
                            eff.get(u'projected_value'), eff.get(u'delta'),
                            eff.get(u'calculation_source'), eff.get(u'confidence'),
                        )
                    )
    elif main:
        try:
            from gui.mods.wormuzz_tank_advisor import advisor_delta as ad
            changes = main.get(u'changes_categories') or []
            install_cat = changes[0] if changes else None
            remove_cat = None
            for it in raw.get(u'equipment_items') or []:
                if not isinstance(it, dict) or it.get(u'special'):
                    continue
                cat = it.get(u'category')
                if cat and cat not in (main.get(u'categories') or []):
                    remove_cat = cat
                    break
            if install_cat:
                effects = ad.project_swap_formula(
                    report.get(u'effective_params') or {}, remove_cat, install_cat)
                if effects:
                    projections[u'primary'] = effects
        except Exception:
            pass
    report[u'equipment_projections'] = projections
    # Debug what-if matrix (0.2.16) — does not change UI advice.
    try:
        from gui.mods.wormuzz_tank_advisor import equipment_what_if as ewi
        resolve_cd = None
        clone_fn = None
        if veh is not None:
            def resolve_cd(eq_id):
                try:
                    from items import vehicles as veh_mod
                    opt = veh_mod.g_cache.optionalDevices()
                    device = None
                    if hasattr(opt, 'get'):
                        device = opt.get(eq_id)
                    if device is None:
                        for d in (opt.values() if hasattr(opt, 'values') else list(opt)):
                            if getattr(d, 'name', None) == eq_id:
                                device = d
                                break
                    if device is not None:
                        return getattr(device, 'compactDescr', None)
                except Exception:
                    return None
                return None

            def clone_fn(slot_index, install_cd):
                return ewi.clone_swap_what_if(veh, slot_index, install_cd)

        report[u'equipment_what_if'] = ewi.build_equipment_what_if(
            report,
            clone_swap_fn=clone_fn if veh is not None else None,
            resolve_compact_descr=resolve_cd if veh is not None else None,
        )
        _debug(
            u'equipment_what_if status=%s pairs=%s complete=%s partial=%s unavailable=%s' % (
                (report[u'equipment_what_if'] or {}).get(u'status'),
                ((report[u'equipment_what_if'] or {}).get(u'totals') or {}).get(u'pairs'),
                ((report[u'equipment_what_if'] or {}).get(u'totals') or {}).get(u'complete'),
                ((report[u'equipment_what_if'] or {}).get(u'totals') or {}).get(u'partial'),
                ((report[u'equipment_what_if'] or {}).get(u'totals') or {}).get(u'unavailable'),
            )
        )
        try:
            from gui.mods.wormuzz_tank_advisor import equipment_optimizer as eopt
            report[u'equipment_optimizer'] = eopt.build_equipment_optimizer(report)
            _debug(
                u'equipment_optimizer status=%s role=%s rec=%s trade=%s rej=%s keep=%s' % (
                    (report[u'equipment_optimizer'] or {}).get(u'status'),
                    (report[u'equipment_optimizer'] or {}).get(u'role_key'),
                    ((report[u'equipment_optimizer'] or {}).get(u'totals') or {}).get(u'recommended'),
                    ((report[u'equipment_optimizer'] or {}).get(u'totals') or {}).get(u'tradeoff'),
                    ((report[u'equipment_optimizer'] or {}).get(u'totals') or {}).get(u'rejected'),
                    ((report[u'equipment_optimizer'] or {}).get(u'totals') or {}).get(u'keep_current'),
                )
            )
        except Exception as ex_opt:
            report[u'equipment_optimizer'] = {
                u'status': u'unavailable',
                u'reason': u'build_fail:%s' % ex_opt,
                u'slots': [],
                u'totals': {},
            }
            _debug(u'equipment_optimizer fail: %s' % ex_opt)
        try:
            from gui.mods.wormuzz_tank_advisor import equipment_set_optimizer as esopt
            clone_set_fn = None
            if veh is not None:
                def clone_set_fn(assignment):
                    return esopt.clone_apply_full_set(
                        veh, assignment, resolve_compact_descr=resolve_cd)
            report[u'equipment_set_optimizer'] = esopt.build_equipment_set_optimizer(
                report, clone_apply_fn=clone_set_fn if veh is not None else None)
            _debug(
                u'equipment_set_optimizer status=%s role=%s built=%s complete=%s ms=%s primary=%s' % (
                    (report[u'equipment_set_optimizer'] or {}).get(u'status'),
                    (report[u'equipment_set_optimizer'] or {}).get(u'role_key'),
                    ((report[u'equipment_set_optimizer'] or {}).get(u'perf') or {}).get(u'combos_built'),
                    ((report[u'equipment_set_optimizer'] or {}).get(u'perf') or {}).get(u'combos_evaluated_complete'),
                    ((report[u'equipment_set_optimizer'] or {}).get(u'perf') or {}).get(u'elapsed_ms'),
                    ((report[u'equipment_set_optimizer'] or {}).get(u'primary') or {}).get(u'decision'),
                )
            )
        except Exception as ex_set:
            report[u'equipment_set_optimizer'] = {
                u'status': u'unavailable',
                u'reason': u'build_fail:%s' % ex_set,
                u'candidates': [],
                u'perf': {},
            }
            _debug(u'equipment_set_optimizer fail: %s' % ex_set)
    except Exception as ex:
        report[u'equipment_what_if'] = {
            u'status': u'unavailable',
            u'reason': u'build_fail:%s' % ex,
            u'vector': [],
            u'slots': [],
            u'totals': {},
        }
        report[u'equipment_optimizer'] = {
            u'status': u'unavailable',
            u'reason': u'what_if_missing',
            u'slots': [],
            u'totals': {},
        }
        report[u'equipment_set_optimizer'] = {
            u'status': u'unavailable',
            u'reason': u'what_if_missing',
            u'candidates': [],
            u'perf': {},
        }
        _debug(u'equipment_what_if fail: %s' % ex)
    return report


def _vehicle_by_inv_or_cd(inv_id=None, int_cd=None):
    try:
        from helpers import dependency
        from skeletons.gui.shared import IItemsCache
        ic = dependency.instance(IItemsCache)
        if inv_id:
            veh = ic.items.getVehicle(int(inv_id))
            if veh is not None:
                return veh
        if int_cd is not None:
            # inventory vehicles
            try:
                inv = ic.items.getVehicles()
                if inv:
                    for veh in inv.itervalues() if hasattr(inv, 'itervalues') else inv.values():
                        try:
                            if int(veh.intCD) == int(int_cd):
                                return veh
                        except Exception:
                            continue
            except Exception:
                pass
    except Exception as ex:
        _info(u'vehicle lookup fail: %s' % ex)
    return _current_vehicle()


def _build_report_for_vehicle(veh):
    if _snap is None:
        return None
    raw = _extract_raw(veh)
    report = _snap.build_probe_report(raw)
    return _enrich_report_for_mvp(report, raw, veh)


_CM_OPTION = u'wormuzzTankAdvisor'
_CM_RESET_OPTION = u'wormuzzProgressReset'
_PROGRESS_RESET_CONFIRM = u'progress_reset_confirm'
_PROGRESS_RESET_CANCEL = u'progress_reset_cancel'
_cm_patched = False
_orig_cm_init = None
_orig_cm_gen = None


def _hook_context_menu():
    global _cm_patched, _orig_cm_init, _orig_cm_gen
    if _cm_patched:
        return True
    try:
        from gui.Scaleform.daapi.view.lobby.hangar.hangar_cm_handlers import VehicleContextMenuHandler
    except Exception as ex:
        _info(u'context menu import fail: %s' % ex)
        return False

    _orig_cm_init = VehicleContextMenuHandler.__init__
    _orig_cm_gen = VehicleContextMenuHandler._generateOptions

    def _patched_init(self, cmProxy, ctx=None):
        _orig_cm_init(self, cmProxy, ctx)
        try:
            handlers = self._AbstractContextMenuHandler__handlers
            handlers[_CM_OPTION] = u'showWormuzzTankAdvisor'
            handlers[_CM_RESET_OPTION] = u'showWormuzzProgressReset'
        except Exception as ex:
            _info(u'cm handlers inject fail: %s' % ex)

    def _patched_gen(self, ctx=None):
        options = _orig_cm_gen(self, ctx)
        try:
            # Exactly one advisor item; keep all stock options.
            options.append(self._makeItem(
                _CM_OPTION,
                u'Советник по танку',
                {u'enabled': True},
            ))
            options.append(self._makeItem(
                _CM_RESET_OPTION,
                u'Начать новый отсчёт прогресса',
                {u'enabled': True},
            ))
        except Exception as ex:
            _info(u'cm append fail: %s' % ex)
        return options

    def showWormuzzTankAdvisor(self):
        try:
            inv_id = None
            int_cd = None
            try:
                inv_id = self.getVehInvID()
            except Exception:
                pass
            try:
                int_cd = self.getVehCD()
            except Exception:
                pass
            _info(u'context menu advisor inv=%s cd=%s' % (inv_id, int_cd))
            _open_advisor_for(inv_id=inv_id, int_cd=int_cd)
        except Exception as ex:
            _info(u'cm advisor fail: %s' % ex)

    def showWormuzzProgressReset(self):
        try:
            inv_id = None
            int_cd = None
            try:
                inv_id = self.getVehInvID()
            except Exception:
                pass
            try:
                int_cd = self.getVehCD()
            except Exception:
                pass
            _info(u'context menu progress_reset inv=%s cd=%s' % (inv_id, int_cd))
            veh = _vehicle_by_inv_or_cd(inv_id=inv_id, int_cd=int_cd)
            _show_progress_reset_confirm(veh, int_cd, inv_id=inv_id)
        except Exception as ex:
            _info(u'cm progress_reset fail: %s' % ex)

    VehicleContextMenuHandler.__init__ = _patched_init
    VehicleContextMenuHandler._generateOptions = _patched_gen
    VehicleContextMenuHandler.showWormuzzTankAdvisor = showWormuzzTankAdvisor
    VehicleContextMenuHandler.showWormuzzProgressReset = showWormuzzProgressReset
    _cm_patched = True
    _info(u'context menu VehicleContextMenuHandler patched')
    return True


def _open_advisor_for(inv_id=None, int_cd=None):
    global _last_report, _dialog_open, _dialog_session
    if not _enabled or not _in_lobby():
        return
    veh = _vehicle_by_inv_or_cd(inv_id=inv_id, int_cd=int_cd)
    report = _build_report_for_vehicle(veh)
    if report is None:
        return
    _last_report = report
    _terminate_advisor_dialog_session()
    _show_advisor_dialog()


def _emit():
    global _last_cd, _emitted_once, _last_report
    if not _enabled:
        return
    if not _in_lobby():
        return
    if _snap is None:
        _info(u'snapshot module missing')
        return
    veh = _current_vehicle()
    raw = _extract_raw(veh)
    cd = raw.get(u'compactDescr') if raw.get(u'has_vehicle') else None
    if _emitted_once and not _snap.should_emit(_last_cd, cd):
        return
    report = _snap.build_probe_report(raw)
    report = _enrich_report_for_mvp(report, raw, veh)
    _last_cd = cd
    _emitted_once = True
    _last_report = report
    for line in _snap.format_log_lines(report):
        _info(line)
    _log_ammo_diagnostics(report)
    if _adv is not None:
        try:
            advice = _adv.analyze(report)
            for line in _adv.format_advisor_log_lines(advice):
                _info(line)
        except Exception as ex:
            _info(u'advisor fail: %s' % ex)
    if _mvp is not None and _config.get('debugLogging'):
        try:
            model = _mvp.compose_advisor_mvp(report, _config)
            _info(u'mvp title=%s conf=%s' % (
                model.get(u'title'), model.get(u'confidence')))
        except Exception as ex:
            _info(u'mvp debug fail: %s' % ex)
    _refresh_open_dialog()


def _schedule_emit():
    global _pending, _baseline_build_token
    if not _enabled:
        return
    _baseline_build_token += 1
    try:
        import BigWorld
        if _pending is not None:
            try:
                BigWorld.cancelCallback(_pending)
            except Exception:
                pass

        def _fire():
            global _pending
            _pending = None
            _emit()

        _pending = BigWorld.callback(_DEBOUNCE, _fire)
    except Exception:
        _emit()


def _on_vehicle_changed(*_a, **_k):
    global _last_report, _last_cd, _emitted_once
    # Полный разбор оборудования вешается на кадр ангара на 2–4 с и клик «В бой» пропадает.
    # Считаем только пока открыт диалог; иначе сбрасываем кэш, разбор будет при открытии.
    if not _dialog_open:
        _last_report = None
        _last_cd = None
        _emitted_once = False
        return
    _schedule_emit()


def _hook():
    global _hooked
    if _hooked:
        return
    try:
        from CurrentVehicle import g_currentVehicle
        g_currentVehicle.onChanged += _on_vehicle_changed
        _hooked = True
        _info(u'hooked g_currentVehicle.onChanged')
    except Exception as ex:
        _info(u'hook failed: %s' % ex)


def _unhook():
    global _hooked, _pending
    if not _hooked:
        return
    try:
        from CurrentVehicle import g_currentVehicle
        g_currentVehicle.onChanged -= _on_vehicle_changed
    except Exception:
        pass
    _hooked = False
    try:
        import BigWorld
        if _pending is not None:
            BigWorld.cancelCallback(_pending)
    except Exception:
        pass
    _pending = None


def fini():
    global _session_cache, _baseline_build_token, _dialog_open, _last_report
    global _progress_store, _progress_store_path
    _unhook()
    _unhook_post_battle()
    _unbind_keys()
    _dialog_open = False
    _last_report = None
    if _session_cache is not None:
        try:
            _session_cache.clear()
        except Exception:
            pass
        _session_cache = None
    _baseline_build_token = 0
    _progress_store = None
    _progress_store_path = None
    _info(
        u'player_baseline_cache lifecycle=session initialized=yes reused=yes '
        u'cleared_on_fini=yes persistent_storage=no'
    )
    _info(u'tank_progress lifecycle=persistent cleared_on_fini=memory_only')
    _info(u'fini')


def init():
    global _enabled, _last_cd, _emitted_once, _config
    global _session_cache, _baseline_build_token, _session_hint_shown
    global _dialog_open, _last_report, _poll_prev
    _config = _load_config()
    _enabled = _load_enabled()
    _last_cd = None
    _emitted_once = False
    _dialog_open = False
    _last_report = None
    _poll_prev = False
    _session_hint_shown = False
    if _session_cache is not None:
        try:
            _session_cache.clear()
        except Exception:
            pass
    _session_cache = None
    _baseline_build_token = 0
    _info(u'init enabled=%s mvp=0.2.47' % _enabled)
    if not _enabled:
        _info(u'disabled by config — set res_mods/configs/wormuzz/tank_advisor.json enabled=true')
        return
    if _snap is None:
        _info(u'ABORT: snapshot import failed')
        return
    _get_session_cache()
    _hook()
    _hook_post_battle()
    _hook_context_menu()
    _bind_keys()
    _start_hotkey_poll()
    try:
        import BigWorld
        BigWorld.callback(2.5, _maybe_session_hint)
    except Exception:
        pass
