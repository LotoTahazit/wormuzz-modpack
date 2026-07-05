# -*- coding: utf-8 -*-
"""NIDIN гид: подсветка ПМ по пресетам nidin.ru (Lesta, py2.7) — wormuZZ."""
from __future__ import print_function

import json
import logging
import os

import BigWorld

_VERSION = '0.2.9'
_log = logging.getLogger('wormuzz.nidin_setup')
_TAG = '[nidin_setup]'
_PRESETS = {}
_last_set_idx = {}
_key_cb = None
_initialized = False
_poll_prev = False
_watch_veh_cd = None
_debounce = 0
_xfw_reg = False
_guide = None
_last_pp_view = None
_pp_patched = False
_sf_patched = False
_pp_fill_patched = set()

_ROLE_SLOT = {
    'scouting': u'разведка', 'survivability': u'живучесть',
    'firepower': u'огневая', 'mobility': u'мобильность',
}
_PAIR_ARROWS = {1: u'←', 2: u'→'}

# Шаблоны ПМ по роли танка (мода nidin.ru для ~935 танков; остальным — approx)
_FALLBACK_BY_ROLE = {
    'MT_SNIPER': {'pair_m': '012', 'role_slot_2': 'firepower'},
    'MT_ASSAULT': {'pair_m': '122', 'role_slot_2': 'survivability'},
    'MT_SUPPORT': {'pair_m': '102', 'role_slot_2': 'scouting'},
    'MT_UNIVERSAL': {'pair_m': '10201', 'role_slot_2': 'scouting'},
    'HT_ASSAULT': {'pair_m': '122', 'role_slot_2': 'survivability'},
    'HT_BREAK': {'pair_m': '012', 'role_slot_2': 'firepower'},
    'HT_UNIVERSAL': {'pair_m': '122', 'role_slot_2': 'survivability'},
    'HT_SUPPORT': {'pair_m': '102', 'role_slot_2': 'scouting'},
    'ATSPG_ASSAULT': {'pair_m': '122', 'role_slot_2': 'survivability'},
    'ATSPG_UNIVERSAL': {'pair_m': '012', 'role_slot_2': 'firepower'},
    'ATSPG_SNIPER': {'pair_m': '012', 'role_slot_2': 'firepower'},
    'ATSPG_SUPPORT': {'pair_m': '102', 'role_slot_2': 'scouting'},
    'LT_UNIVERSAL': {'pair_m': '102', 'role_slot_2': 'scouting'},
    'LT_WHEELED': {'pair_m': '102', 'role_slot_2': 'scouting'},
    'SPG': {'pair_m': '012', 'role_slot_2': 'firepower'},
    'SPG_ASSAULT': {'pair_m': '012', 'role_slot_2': 'firepower'},
    'SPG_FLAME': {'pair_m': '012', 'role_slot_2': 'firepower'},
}
_CLASS_TO_ROLE = {
    'lightTank': 'LT_UNIVERSAL',
    'mediumTank': 'MT_UNIVERSAL',
    'heavyTank': 'HT_UNIVERSAL',
    'AT-SPG': 'ATSPG_UNIVERSAL',
    'SPG': 'SPG',
}
_ROLE_GAME_RU = {
    'MT_SNIPER': u'СТ-снайпер', 'MT_ASSAULT': u'СТ-штурм', 'MT_SUPPORT': u'СТ-поддержка',
    'MT_UNIVERSAL': u'СТ-универсал', 'HT_ASSAULT': u'ТТ-штурм', 'HT_BREAK': u'ТТ-прорыв',
    'HT_UNIVERSAL': u'ТТ-универсал', 'HT_SUPPORT': u'ТТ-поддержка',
    'ATSPG_ASSAULT': u'ПТ-штурм', 'ATSPG_UNIVERSAL': u'ПТ-универсал',
    'ATSPG_SNIPER': u'ПТ-снайпер', 'ATSPG_SUPPORT': u'ПТ-поддержка',
    'LT_UNIVERSAL': u'ЛТ', 'LT_WHEELED': u'Колёса', 'SPG': u'САУ',
    'SPG_ASSAULT': u'САУ-штурм', 'SPG_FLAME': u'САУ-огнемёт',
}


def _info(msg):
    line = _TAG + ' ' + msg
    try:
        _log.info(line)
    except Exception:
        pass
    try:
        print(line)
    except Exception:
        pass


def _msg(text, ok=True):
    try:
        from gui import SystemMessages
        from gui.SystemMessages import SM_TYPE
        SystemMessages.pushMessage(text, type=SM_TYPE.Information if ok else SM_TYPE.Error)
    except Exception:
        pass
    _info(text)


def _in_lobby():
    try:
        from Avatar import PlayerAvatar
        p = BigWorld.player()
        return p is not None and not isinstance(p, PlayerAvatar)
    except Exception:
        return False


def _read_presets_raw():
    try:
        import ResMgr
        for vfs in (
            'configs/wormuzz/nidin_presets.json',
            'res/configs/wormuzz/nidin_presets.json',
        ):
            try:
                if ResMgr.isFile(vfs):
                    sec = ResMgr.openSection(vfs)
                    if sec is not None:
                        return str(sec.asBinary)
            except Exception:
                pass
    except Exception as ex:
        _info('ResMgr: %s' % ex)
    for path in _presets_disk_paths():
        try:
            with open(path, 'rb') as f:
                return f.read()
        except Exception:
            pass
    return None


def _presets_disk_paths():
    out = []
    here = os.path.dirname(os.path.abspath(__file__))
    for rel in (
        os.path.join('..', '..', '..', '..', 'configs', 'wormuzz', 'nidin_presets.json'),
        os.path.join('configs', 'wormuzz', 'nidin_presets.json'),
    ):
        out.append(os.path.normpath(os.path.join(here, rel)))
    try:
        cwd = os.getcwd()
        if cwd:
            out.append(os.path.join(cwd, 'res_mods', 'configs', 'wormuzz', 'nidin_presets.json'))
    except Exception:
        pass
    return out


def _load_presets():
    global _PRESETS
    if _PRESETS:
        return True
    raw = _read_presets_raw()
    if not raw:
        _info('presets not found (ResMgr + disk)')
        return False
    try:
        data = json.loads(raw.decode('utf-8'))
        _PRESETS = data.get('presets') or {}
        _info('loaded %d presets' % len(_PRESETS))
        return bool(_PRESETS)
    except Exception as ex:
        _info('load err: %s' % ex)
        return False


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


def _preset_key(vid):
    if not vid:
        return None
    s = str(vid)
    return s.rsplit(':', 1)[-1] if ':' in s else s


def _vehicle_id(veh):
    try:
        t = getattr(veh, 'type', None)
        n = getattr(t, 'name', None) if t is not None else None
        if n:
            return str(n)
    except Exception:
        pass
    try:
        from items import vehicles
        int_cd = getattr(veh, 'intCD', None)
        if int_cd is not None:
            vt = vehicles.getVehicleType(int_cd)
            n = getattr(vt, 'name', None)
            if n:
                return str(n)
    except Exception:
        pass
    for attr in ('internalName', 'name'):
        v = getattr(veh, attr, None)
        if v and u' ' not in unicode(v):
            return str(v)
    return None


def _game_role_key(veh):
    try:
        from constants import ROLE_TYPE
        role_id = veh.role
        for name in dir(ROLE_TYPE):
            if name.startswith('_') or name == 'NOT_DEFINED':
                continue
            if getattr(ROLE_TYPE, name, None) == role_id:
                return name
    except Exception:
        pass
    try:
        tags = set(getattr(veh.type, 'tags', ()) or ())
        for tag, key in _CLASS_TO_ROLE.items():
            if tag in tags:
                return key
    except Exception:
        pass
    return 'MT_UNIVERSAL'


def _fallback_preset(veh):
    key = _game_role_key(veh)
    tpl = _FALLBACK_BY_ROLE.get(key)
    if not tpl:
        return None
    out = dict(tpl)
    out['_approx'] = True
    out['_role_key'] = key
    return out


def _resolve_preset(veh, vid):
    """NIDIN пресет или шаблон по роли (снайпер → 012/огневая и т.д.)."""
    nidin = _PRESETS.get(vid) if vid else None
    if nidin:
        preset = dict(nidin)
        pm = preset.get('pair_m') or ''
        if pm and pm != '00000':
            return preset, False
        fb = _fallback_preset(veh)
        if fb:
            for k in ('pair_m', 'role_slot_2'):
                if k in fb and k not in preset:
                    preset[k] = fb[k]
            preset['_approx'] = True
            preset['_role_key'] = fb.get('_role_key')
            return preset, True
        return preset if preset.get('sets') else None, bool(preset.get('sets'))
    fb = _fallback_preset(veh)
    if fb:
        return fb, True
    return None, False


def _pick_set_index(veh_id, preset):
    sets = preset.get('sets') or []
    if not sets:
        return None
    prev = _last_set_idx.get(veh_id, -1)
    nxt = (prev + 1) % len(sets)
    _last_set_idx[veh_id] = nxt
    return nxt


def _pair_m_hint(pair_m):
    parts = []
    for i, ch in enumerate(str(pair_m or '')[:5]):
        if ch.isdigit():
            a = _PAIR_ARROWS.get(int(ch))
            if a:
                parts.append(u'%d%s' % (i + 1, a))
    return u' · '.join(parts) if parts else u''


def _pair_steps(post_progression):
    out = []
    try:
        for step in post_progression.iterOrderedSteps():
            try:
                if step.action.isMultiAction():
                    out.append(step)
            except Exception:
                pass
    except Exception:
        pass
    return out


def _mod_id_for_choice(step, choice):
    if choice not in (1, 2):
        return None
    try:
        mods = step.action.modifications
        idx = choice - 1
        if 0 <= idx < len(mods):
            return mods[idx].actionID
    except Exception:
        pass
    return None


def _guide_active_for(veh):
    global _guide
    if not _guide or not _guide.get('active'):
        return False
    if veh is None:
        return False
    try:
        return _guide.get('veh_cd') == veh.intCD
    except Exception:
        return _preset_key(_vehicle_id(veh)) == _guide.get('vid')


def _guide_pair_targets(pp, pair_m):
    """(step, mod_id) для цифр pair_m 1=← 2=→."""
    out = []
    steps = _pair_steps(pp)
    for i, ch in enumerate(str(pair_m or '')[:5]):
        if i >= len(steps):
            break
        choice = int(ch) if ch.isdigit() else 0
        if choice not in (1, 2):
            continue
        mod_id = _mod_id_for_choice(steps[i], choice)
        if mod_id is not None:
            out.append((steps[i], mod_id))
    return out


def _step_on_path_to(pp, step_id, target_id):
    cur = target_id
    while cur is not None:
        if cur == step_id:
            return True
        step = pp.getStep(cur)
        if step is None:
            break
        cur = step.getParentStepID()
    return False


def _build_guide_custom_state(pp, pair_m):
    from post_progression_common import VehicleState
    try:
        state = pp.getState(True)
    except TypeError:
        state = pp.getState()
    if state is None:
        state = VehicleState()
    targets = _guide_pair_targets(pp, pair_m)
    target_ids = [s.stepID for s, _ in targets]
    for step in pp.iterOrderedSteps():
        sid = step.stepID
        for tid in target_ids:
            if sid == tid or _step_on_path_to(pp, sid, tid):
                state.addUnlock(sid)
                break
    for step, mod_id in targets:
        try:
            state.setPair(step.stepID, step.action.getInnerPairType(mod_id))
        except Exception:
            pass
    return state, targets


def _guide_selected_mod(view, step):
    if not _guide or not _guide.get('active'):
        return None
    try:
        if not _guide_active_for(view._vehicle):
            return None
    except Exception:
        return None
    pair_m = _guide.get('pair_m') or ''
    steps = _pair_steps(view._vehicle.postProgression)
    for i, ps in enumerate(steps):
        if ps.stepID != step.stepID:
            continue
        if i >= len(pair_m):
            return None
        ch = pair_m[i]
        choice = int(ch) if ch.isdigit() else 0
        return _mod_id_for_choice(step, choice)
    return None


def _sync_guide_to_view(view):
    if not _guide or not _guide.get('active'):
        return None, ()
    try:
        if not _guide_active_for(view._vehicle):
            return None, ()
    except Exception:
        return None, ()
    pair_m = _guide.get('pair_m') or ''
    if not pair_m or pair_m == '00000':
        return None, ()
    try:
        pp = view._vehicle.postProgression
        sp = view._selectionProvider
    except Exception:
        return None, ()
    state, targets = _build_guide_custom_state(pp, pair_m)
    try:
        multi = sp._SelectionProvider__multiStepsSelection
        for step, mod_id in targets:
            multi[step.stepID] = mod_id
    except Exception:
        pass
    try:
        view._wormuzz_nidin_targets = dict((s.stepID, mid) for s, mid in targets)
    except Exception:
        pass
    return state, targets


def _apply_pp_guide(view):
    global _last_pp_view
    _last_pp_view = view
    state, targets = _sync_guide_to_view(view)
    if state is None:
        return
    try:
        view.onCustomProgressionState(state, True)
    except Exception:
        for attr in ('_notifyCustomState', '_PostProgressionBaseComponentView__notifyCustomState'):
            fn = getattr(view, attr, None)
            if fn is not None:
                try:
                    fn(True)
                    break
                except Exception as ex:
                    _info('guide refresh: %s' % ex)
                    break
    if targets:
        _info('PP guide: %d pair(s) %s' % (len(targets), _guide.get('vid')))


def _refresh_pp_guide():
    if _last_pp_view is not None:
        try:
            _apply_pp_guide(_last_pp_view)
        except Exception:
            pass


def _patch_scaleform_pp():
    global _sf_patched
    if _sf_patched:
        return True
    try:
        from gui.Scaleform.daapi.view.lobby.veh_post_progression.veh_post_progression_base_view import (
            VehiclePostProgressionBaseView,
        )
    except Exception as ex:
        _info('sf pp: %s' % ex)
        return False
    if getattr(VehiclePostProgressionBaseView, '_wormuzz_nidin_sf', False):
        return True
    orig = VehiclePostProgressionBaseView._VehiclePostProgressionBaseView__updateCustomVehicle

    def _upd_sf(self, state, isMerge=False, needDiff=False):
        if _guide and _guide.get('active'):
            try:
                from gui.Scaleform.daapi.view.lobby.veh_post_progression.veh_post_progression_vehicle import (
                    g_postProgressionVehicle,
                )
                veh = g_postProgressionVehicle.item
                if veh is not None and _guide_active_for(veh):
                    state, _ = _build_guide_custom_state(
                        veh.postProgression, _guide.get('pair_m', ''))
                    isMerge = False
                    needDiff = True
            except Exception:
                pass
        return orig(self, state, isMerge, needDiff)

    VehiclePostProgressionBaseView._VehiclePostProgressionBaseView__updateCustomVehicle = _upd_sf
    VehiclePostProgressionBaseView._wormuzz_nidin_sf = True
    _sf_patched = True
    _info('VehiclePostProgressionBaseView patched (NIDIN glow SF)')
    return True


def _resolve_pp_method(cls, *names):
    for name in names:
        fn = getattr(cls, name, None)
        if fn is not None:
            return name, fn
    return None, None


def _make_fill_multi_wrap(orig_fill):
    def _fill_multi_wrap(self, stepModel, step, selectedModID):
        want = None
        targets = getattr(self, '_wormuzz_nidin_targets', None) or {}
        if targets:
            want = targets.get(step.stepID)
        if want is None:
            want = _guide_selected_mod(self, step)
        if want is not None:
            selectedModID = want
        orig_fill(self, stepModel, step, selectedModID)
        if want is None:
            return
        try:
            from gui.impl.gen.view_models.views.lobby.post_progression.step_model import (
                ActionState, StepState,
            )
            idx = step.action.getInnerIdx(want)
            with stepModel.transaction() as m:
                m.setSelectedIdx(idx)
                try:
                    m.setActionState(ActionState.SELECTABLE)
                except Exception:
                    pass
                try:
                    m.setStepState(StepState.AVAILABLEPURCHASE)
                except Exception:
                    pass
                m.setIsDisabled(False)
        except Exception as ex:
            _info('fill multi: %s' % ex)
    return _fill_multi_wrap


def _patch_pp_fill_classes(*classes):
    global _pp_fill_patched
    for cls in classes:
        if cls is None or cls in _pp_fill_patched:
            continue
        if getattr(cls, '_wormuzz_nidin_fill', False):
            _pp_fill_patched.add(cls)
            continue
        attr_fill, orig_fill = _resolve_pp_method(
            cls,
            '_fillMultiStepModel',
            '_PostProgressionBaseComponentView__fillMultiStepModel',
        )
        if orig_fill is None:
            continue
        setattr(cls, attr_fill, _make_fill_multi_wrap(orig_fill))
        cls._wormuzz_nidin_fill = True
        _pp_fill_patched.add(cls)
        _info('fillMulti patched on %s' % getattr(cls, '__name__', cls))


def _pp_component_classes():
    out = []
    try:
        from gui.impl.lobby.veh_post_progression import post_progression_base_component as ppbc
        out.append(getattr(ppbc, 'PostProgressionBaseComponentView', None))
    except Exception:
        pass
    for modname, clsname in (
        ('gui.impl.lobby.veh_post_progression.post_progression_cfg_component',
         'PostProgressionCfgComponentView'),
        ('gui.impl.lobby.veh_post_progression.post_progression_cmp_component',
         'PostProgressionCmpComponentView'),
    ):
        try:
            mod = __import__(modname, fromlist=[clsname])
            out.append(getattr(mod, clsname, None))
        except Exception as ex:
            _info('pp class %s: %s' % (clsname, ex))
    return [c for c in out if c is not None]


def _ensure_pp_patch(retry=0):
    if _patch_pp_view():
        return True
    if retry < 8:
        try:
            BigWorld.callback(1.5, lambda: _ensure_pp_patch(retry + 1))
        except Exception:
            pass
    return False


def _patch_pp_view():
    global _pp_patched
    if _pp_patched:
        _patch_pp_fill_classes(*_pp_component_classes())
        return True
    try:
        from gui.impl.lobby.veh_post_progression import post_progression_base_component as ppbc
    except Exception as ex:
        _info('pp import: %s' % ex)
        return False
    cls = getattr(ppbc, 'PostProgressionBaseComponentView', None)
    if cls is None:
        return False
    attr_upd, orig_upd = _resolve_pp_method(
        cls,
        '_PostProgressionBaseComponentView__updateSelection',
        '__updateSelection',
    )
    attr_rnd, orig_rnd = _resolve_pp_method(
        cls,
        '_PostProgressionBaseComponentView__onViewRendered',
        '__onViewRendered',
    )
    attr_notify, orig_notify = _resolve_pp_method(
        cls,
        '_notifyCustomState',
        '_PostProgressionBaseComponentView__notifyCustomState',
    )
    if orig_upd is None:
        _info('pp hooks missing (updateSelection)')
        return False
    def _notify_wrap(self, needDiff=False):
        state, targets = _sync_guide_to_view(self)
        if state is not None:
            try:
                self.onCustomProgressionState(state, True)
            except Exception as ex:
                _info('guide notify: %s' % ex)
            if targets:
                _info('PP guide notify: %d pair(s)' % len(targets))
            return
        return orig_notify(self, needDiff)

    def _upd_wrap(self, needDiff=False):
        _sync_guide_to_view(self)
        orig_upd(self, needDiff)

    def _rnd_wrap(self, *a, **k):
        r = orig_rnd(self, *a, **k) if orig_rnd else None
        try:
            BigWorld.callback(0.05, lambda: _apply_pp_guide(self))
            BigWorld.callback(0.35, lambda: _apply_pp_guide(self))
        except Exception:
            _apply_pp_guide(self)
        return r

    setattr(cls, attr_upd, _upd_wrap)
    if orig_notify is not None:
        setattr(cls, attr_notify, _notify_wrap)
    if orig_rnd is not None:
        setattr(cls, attr_rnd, _rnd_wrap)
    _pp_patched = True
    _patch_scaleform_pp()
    _patch_pp_fill_classes(*_pp_component_classes())
    _info('PostProgressionBaseComponentView patched (NIDIN glow)')
    return True


def _guide_chat_text(veh, vid, preset, set_idx):
    name = getattr(veh, 'userName', vid) or vid
    chunks = []
    pm = _pair_m_hint(preset.get('pair_m'))
    if pm:
        chunks.append(u'ПМ: ' + pm)
    role = preset.get('role_slot_2')
    if role:
        chunks.append(u'роль: ' + _ROLE_SLOT.get(role, role))
    sets = preset.get('sets') or []
    if sets and set_idx is not None:
        chunks.append(u'оборуд. комплект %d' % (set_idx + 1))
    body = u'; '.join(chunks) if chunks else u'пресет'
    if preset.get('_approx'):
        rk = preset.get('_role_key')
        hint = _ROLE_GAME_RU.get(rk, rk or u'?')
        return u'NIDIN approx · %s (%s): %s' % (name, hint, body)
    return u'NIDIN гид · %s: %s' % (name, body)


def _open_pp_screen(veh):
    if veh is None:
        return False
    try:
        cd = veh.intCD
    except Exception:
        return False
    try:
        from gui.shared import event_dispatcher as evd
        evd.showVehPostProgressionView(cd)
    except Exception as ex:
        _info('open PP: %s' % ex)
        return False
    for delay in (0.15, 0.45, 0.9):
        try:
            BigWorld.callback(delay, _refresh_pp_guide)
        except Exception:
            pass
    _info('open PP %s' % _preset_key(_vehicle_id(veh)))
    return True


def _turn_on_guide(veh, vid, preset, set_idx, open_pp=False, quiet=False):
    global _guide
    _guide = {
        'active': True,
        'vid': vid,
        'veh_cd': veh.intCD,
        'preset': preset,
        'pair_m': preset.get('pair_m') or '',
        'set_idx': set_idx,
        'approx': bool(preset.get('_approx')),
    }
    if not quiet:
        _msg(_guide_chat_text(veh, vid, preset, set_idx))
    if open_pp:
        if not quiet:
            _msg(u'NIDIN: открываю полевую модернизацию с подсветкой')
        _open_pp_screen(veh)
    elif not quiet:
        _msg(u'NIDIN: откройте полевую модернизацию — подсветятся варианты NIDIN')
    _info('guide on %s pair_m=%r set=%s%s' % (
        vid, _guide['pair_m'], set_idx,
        ' approx' if preset.get('_approx') else ''))
    _ensure_pp_patch()
    try:
        BigWorld.callback(0.1, _refresh_pp_guide)
    except Exception:
        _refresh_pp_guide()


def _auto_enable_guide(veh):
    if not _in_lobby() or veh is None or _guide_active_for(veh):
        return
    if not _load_presets():
        return
    vid = _preset_key(_vehicle_id(veh))
    preset, approx = _resolve_preset(veh, vid)
    if not preset or not (preset.get('pair_m') or preset.get('sets')):
        return
    set_idx = _pick_set_index(vid, preset)
    _turn_on_guide(veh, vid, preset, set_idx, quiet=True)


def _schedule_auto_guide(cd):
    global _debounce
    _debounce += 1
    token = _debounce

    def _fire():
        if token != _debounce or not _in_lobby():
            return
        veh = _current_vehicle()
        try:
            if veh is None or veh.intCD != cd:
                return
        except Exception:
            return
        _auto_enable_guide(veh)

    try:
        BigWorld.callback(0.45, _fire)
    except Exception:
        pass


def _rebind_guide_vehicle(veh):
    """Гид включён, в ангаре другой танк — переключить пресет."""
    global _guide
    if not _load_presets() or veh is None:
        return
    vid = _preset_key(_vehicle_id(veh))
    preset, approx = _resolve_preset(veh, vid)
    if not preset or not (preset.get('pair_m') or preset.get('sets')):
        name = getattr(veh, 'userName', None) or vid or u'?'
        _guide = None
        _msg(u'NIDIN: нет пресета для %s — подсказка снята' % name, False)
        _info('guide auto-off (no preset) %s' % vid)
        return
    set_idx = _pick_set_index(vid, preset)
    _turn_on_guide(veh, vid, preset, set_idx, quiet=True)
    _info('guide rebind -> %s' % vid)


def activate_nidin_guide(open_pp=False):
    global _guide
    if not _in_lobby():
        return
    if not _load_presets():
        _msg(u'NIDIN: нет presets.json', False)
        return
    veh = _current_vehicle()
    if veh is None:
        _msg(u'NIDIN: выберите танк', False)
        return
    vid = _preset_key(_vehicle_id(veh))
    preset, approx = _resolve_preset(veh, vid)
    if not preset or not (preset.get('pair_m') or preset.get('sets')):
        name = getattr(veh, 'userName', None) or vid or u'?'
        _msg(u'NIDIN: нет пресета для %s' % name, False)
        return
    if _guide_active_for(veh):
        _guide = None
        _msg(u'NIDIN: подсказка выключена')
        _info('guide off %s' % vid)
        return
    set_idx = _pick_set_index(vid, preset)
    _turn_on_guide(veh, vid, preset, set_idx, open_pp=open_pp)


def _vehicle_watch():
    global _watch_veh_cd
    if _in_lobby():
        veh = _current_vehicle()
        cd = None
        try:
            cd = veh.intCD if veh is not None else None
        except Exception:
            pass
        if cd is not None and cd != _watch_veh_cd:
            _watch_veh_cd = cd
            _schedule_auto_guide(cd)
        elif cd is None:
            _watch_veh_cd = None
    try:
        BigWorld.callback(0.35, _vehicle_watch)
    except Exception:
        pass


def _start_vehicle_watch():
    try:
        BigWorld.callback(1.0, _vehicle_watch)
    except Exception:
        pass


def _hotkey_from_event(event, gmod=None):
    import Keys
    key_n = getattr(Keys, 'KEY_N', None)
    try:
        if gmod is not None:
            t = gmod.convertKeyEvent(event)
            if t and len(t) >= 2:
                down, key = t[0], t[1]
                if not down or key != key_n:
                    return False
                mods = t[3] if len(t) > 3 else 0
                try:
                    from gui import InputHandler
                    mctrl = getattr(InputHandler, 'MODIFIER_CTRL', 2)
                    mshift = getattr(InputHandler, 'MODIFIER_SHIFT', 1)
                    return bool(mods & mctrl) and bool(mods & mshift)
                except Exception:
                    pass
    except Exception:
        pass
    try:
        return (event.isKeyDown() and event.isShiftDown() and event.isCtrlDown()
                and event.key == key_n)
    except Exception:
        return False


def _on_key_event(event):
    try:
        if not _in_lobby():
            return False
        if not _hotkey_from_event(event):
            return False
        activate_nidin_guide()
        return True
    except Exception:
        return False


def _bind_xfw_keys():
    global _xfw_reg
    if _xfw_reg:
        return True
    try:
        import game as gmod
    except Exception as ex:
        _info('xfw game: %s' % ex)
        return False
    reg = None
    for modname in ('xfw.events', 'xfw'):
        try:
            m = __import__(modname, fromlist=['registerEvent'])
            reg = getattr(m, 'registerEvent', None)
            if callable(reg):
                break
        except Exception:
            continue
    if reg is None:
        return False

    @reg(gmod, 'handleKeyEvent')
    def _wormuzz_nidin_xfw(event):
        try:
            if _hotkey_from_event(event, gmod) and _in_lobby():
                activate_nidin_guide()
                return True
        except Exception:
            pass
        return None

    _xfw_reg = True
    _info('xfw handleKeyEvent OK')
    return True


def _hotkey_poll():
    global _poll_prev
    import Keys
    try:
        down = (BigWorld.isKeyDown(getattr(Keys, 'KEY_N', 0))
                and (BigWorld.isKeyDown(getattr(Keys, 'KEY_LCONTROL', 0))
                     or BigWorld.isKeyDown(getattr(Keys, 'KEY_RCONTROL', 0)))
                and (BigWorld.isKeyDown(getattr(Keys, 'KEY_LSHIFT', 0))
                     or BigWorld.isKeyDown(getattr(Keys, 'KEY_RSHIFT', 0))))
    except Exception:
        down = False
    if down and not _poll_prev and _in_lobby():
        activate_nidin_guide()
    _poll_prev = down
    try:
        BigWorld.callback(0.08, _hotkey_poll)
    except Exception:
        pass


def _start_hotkey_poll():
    try:
        BigWorld.callback(0.5, _hotkey_poll)
        _info('hotkey poll started')
    except Exception as ex:
        _info('hotkey poll: %s' % ex)


def _bind_keys():
    global _key_cb
    try:
        from gui import InputHandler
        g = InputHandler.g_instance
        if g is None:
            return False
        _key_cb = _on_key_event
        g.onKeyDown += _key_cb
        return True
    except Exception as ex:
        _info('InputHandler: %s' % ex)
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


def init():
    global _initialized
    if _initialized:
        return
    _initialized = True
    _load_presets()
    _ensure_pp_patch()
    _bind_keys()
    _bind_xfw_keys()
    _start_hotkey_poll()
    _start_vehicle_watch()
    _info('v%s guide auto-on (Ctrl+Shift+N — выкл)' % _VERSION)


def fini():
    _unbind_keys()
    _info('unloaded')
