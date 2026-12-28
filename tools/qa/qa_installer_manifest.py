# -*- coding: utf-8 -*-
"""QA Department — installer manifest checks (Python 2.7)."""
from __future__ import print_function

import glob
import os
import re
import struct
import zipfile

from qa_utils import (
    QAResult, INSTALLER_DIR, SG_ROOT, SG_SRC, smart_guide_version,
    modpack_version, read_text, load_json, PROFILES_DIR,
)

_RUNTIME_FILES = (
    'tactical_map_planner.py',
    'cover_map.py',
    'minimap_tactics.py',
    'vehicle_subrole.py',
    'smart_coach/action_permissions.py',
    'smart_coach/situation_snapshot.py',
    'smart_coach/trigger_registry.py',
    'smart_coach/advice_consistency.py',
    'smart_coach/advice_arbiter.py',
    'smart_coach/coachbox.py',
    'smart_coach/settings.py',
    'smart_coach/coach_memory.py',
    'common.py',
)
_CONFIG_FILES = ('tactical_maps.json',)


def _check_coach_marker(res, rel, ver):
    """Голубой флаг: SWF снят с клиента той же версии, что в .iss (иначе installer его пропустит)."""
    path = os.path.join(INSTALLER_DIR, *rel.split('/'))
    if not ver or not os.path.isfile(path):
        res.fail('coach marker missing: %s' % rel)
        return
    z = zipfile.ZipFile(path)
    meta = z.read('meta.xml').decode('utf-8')
    swfs = ('res/gui/flash/minimapEntriesLibrary.swf', 'res/gui/flash/battleStaticMarkers.swf')
    if '(client %s)' % ver.group(1) not in meta or any(n not in z.namelist() for n in swfs):
        res.fail('coach marker %s not built for client %s: run installer/_build_coach_marker.py' % (rel, ver.group(1)))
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
        _check_coach_marker(res, 'wormuzz.coach_marker.wotmod', ver)
        cm_lines = [l for l in _iss_active_source(read_text(wg)) if 'wormuzz.coach_marker.wotmod' in l]
        if not cm_lines or 'rvf\\clearshot' not in cm_lines[0]:
            res.fail('WG coach_marker must install with rvf\\clearshot too (blue clear-shot flash)')
        for line in _iss_active_source(read_text(wg)):
            low = line.lower()
            if 'mir_tanki_mods' in low and 'lesta' in low:
                res.fail('WG installer references Lesta staging: %s' % line[:100])
    mt = os.path.join(INSTALLER_DIR, 'installer_mirtanks.iss')
    if os.path.isfile(mt):
        _check_coach_marker(res, 'mir_tanki_mods/smart_guide/mods/payload/wormuzz.coach_marker.mtmod',
                            re.search(r'#define\s+LestaClientVersion\s+"([^"]+)"', read_text(mt)))
        mt_src = _iss_active_source(read_text(mt))
        cs_lines = [l for l in mt_src if 'wormuzz.clear_shot.mtmod' in l]
        if not cs_lines or 'rvf\\clearshot' not in cs_lines[0]:
            res.fail('Lesta installer must ship wormuzz.clear_shot.mtmod under rvf\\clearshot')
        cm_lines = [l for l in mt_src if 'wormuzz.coach_marker.mtmod' in l]
        if not cm_lines or 'rvf\\clearshot' not in cm_lines[0]:
            res.fail('Lesta coach_marker must install with rvf\\clearshot too (blue clear-shot flash)')


def _check_hit_colors_bc7(res):
    """WG decal atlas rejects non-BC7 ('wrong format ... should be BC7')."""
    for path in glob.glob(os.path.join(INSTALLER_DIR, '*', 'WG', 'mods', '*', 'wormuzz.hit_colors.wotmod')):
        with zipfile.ZipFile(path, 'r') as zf:
            for name in zf.namelist():
                if name.endswith('.dds'):
                    head = zf.read(name)[:132]
                    if head[84:88] != b'DX10' or head[128:132] != b'\x62\x00\x00\x00':
                        res.fail('hit_colors texture not BC7 (atlas rejects): %s' % name)
            # 1.5.0: только текстуры. Цветные слои в префабах не гейтятся качеством,
            # а переписанный префаб рискует не загрузиться (= нет следа вообще).
            prefabs = [n for n in zf.namelist() if n.endswith('.prefab')]
            if prefabs:
                res.fail('hit_colors must not override decal prefabs (textures only): %s' % prefabs)
            dds = [n for n in zf.namelist() if n.endswith('.dds')]
            if len(dds) != 12:
                res.fail('hit_colors must ship 12 tinted textures, found %d' % len(dds))
            if 'res/scripts/client/gui/mods/mod_wormuzz_hit_colors.pyc' not in zf.namelist():
                res.fail('hit_colors diagnostics pyc missing (game.log path/vfs report)')


def _check_hit_colors_lesta(res):
    """Мир танков: старые следы D_*_AM.dds (DXT5 128, 8 mip) — схема как на WG, ProTanki не ставим."""
    path = os.path.join(INSTALLER_DIR, u'Цветные попадания', 'Lesta', 'mods', 'wormuzz.hit_colors.mtmod')
    if not os.path.isfile(path):
        res.fail('Lesta hit_colors missing: run "Цветные попадания/_build_hit_colors_lesta.py"')
        return
    with zipfile.ZipFile(path, 'r') as zf:
        dds = [n for n in zf.namelist() if n.endswith('.dds')]
        if len(dds) != 10:
            res.fail('Lesta hit_colors must ship 10 tinted D_* textures, found %d' % len(dds))
        for name in dds:
            head = zf.read(name)[:128]
            if head[84:88] != b'DXT5' or struct.unpack_from('<II', head, 12) != (128, 128):
                res.fail('Lesta hit_colors texture not DXT5 128x128: %s' % name)
        if [n for n in zf.namelist() if n.endswith('.prefab') or n.endswith('.xml') and 'meta' not in n]:
            res.fail('Lesta hit_colors must ship textures only')
    mt = os.path.join(INSTALLER_DIR, 'installer_mirtanks.iss')
    if os.path.isfile(mt):
        src = _iss_active_source(read_text(mt))
        if not any('wormuzz.hit_colors.mtmod' in l and 'rvf\\hits' in l for l in src):
            res.fail('MirTanks installer must ship wormuzz.hit_colors.mtmod under rvf\\hits')
        if any('tv.protanki.damagestickers' in (re.findall(r'Source:\s*"([^"]+)"', l) or [''])[0] for l in src):
            res.fail('MirTanks installer must not ship tv.protanki.damagestickers (same D_* files as hit_colors)')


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


def _check_traffic_removed_and_responsive(res):
    """Светофор снят из модпака; быстрый отклик (WG) не стирается сразу после установки."""
    import io
    for name in ('installer.iss', 'installer_mirtanks.iss'):
        path = os.path.join(INSTALLER_DIR, name)
        if not os.path.isfile(path):
            continue
        txt = io.open(path, 'r', encoding='utf-8-sig').read()
        if u'rvf\\traffic' in txt:
            res.fail('%s: Светофор (rvf\\traffic) must stay removed' % name)
        for line in txt.splitlines():
            s = line.strip()
            # Excludes: "…tv.protanki.enemyannouncer_*…" у Винтика/Отметок — это исключение, не поставка.
            if s.startswith(u'Source:') and u'enemyannouncer' in s.split(u'Excludes:')[0].lower():
                res.fail('%s: ships enemyannouncer again: %s' % (name, s[:80]))
    wg = os.path.join(INSTALLER_DIR, 'installer.iss')
    if os.path.isfile(wg):
        txt = io.open(wg, 'r', encoding='utf-8-sig').read()
        if u'Components: "rvf\\responsive"' not in txt:
            res.fail('installer.iss: responsive reticle component/Source missing')
        # RemoveUnselectedComponentFiles идёт ПОСЛЕ копирования: без условия стирает свежий мод.
        if u"if not WizardIsComponentSelected('rvf\\responsive') then" not in txt:
            res.fail('installer.iss: wormuzz.responsive_reticle purged unconditionally after install')


# Sound XVM xvm_battleEnd_5_sec / _30_sec / _1_min / _2_min / _3_min = таймер / сердцебиение /
# они же в последние 10 с / «банкрот»
_CHIME_SOUNDS = (196659818, 514927868, 719097728, 599082073, 156386534)
_CAPTURE_ALIASES = (('wormuzz_capture_timer', 'xvm_battleEnd_5_sec'),
                    ('wormuzz_capture_heartbeat', 'xvm_battleEnd_30_sec'),
                    ('wormuzz_capture_off', ''),
                    ('wormuzz_capture_timer_fast', 'xvm_battleEnd_1_min'),
                    ('wormuzz_capture_heartbeat_fast', 'xvm_battleEnd_2_min'),
                    ('wormuzz_capture_bankrupt', 'xvm_battleEnd_3_min'))
_CHIME_BANKS = (
    'xvm/wg/res_mods/mods/shared_resources/xvm/audioww/xvm_wg.bnk',
    'xvm/lesta/res_mods/mods/shared_resources/xvm/audioww/xvm_lesta.bnk',
    'mir_tanki_mods/xvm/lesta/res_mods/mods/shared_resources/xvm/audioww/xvm_lesta.bnk',
)


_ARTY_EVENTS = ['wormuzz_arty_%s_v%d' % (c, lvl)
                for c in ['chicken_%d' % i for i in range(1, 8)] + ['piu_%d' % i for i in range(1, 4)]
                for lvl in range(4)]


def _fnv(name):
    h = 2166136261
    for c in bytearray(name.lower().encode('ascii')):
        h = ((h * 16777619) & 0xFFFFFFFF) ^ c
    return h


def _check_capture_chime(res):
    """Захват базы без сирены: EXPROMT soundMapping + PCM в банке XVM (_build_capture_chimes.py)."""
    import struct
    xc = read_text(os.path.join(INSTALLER_DIR, 'EXPROMT_MAX', 'sounds.xc'))
    for ev, target in _CAPTURE_ALIASES:
        if not re.search(r'"%s"\s*:\s*"%s"' % (ev, target), xc):
            res.fail('EXPROMT sounds.xc: %s must map to "%s" (wormuzz.capture_sound)' % (ev, target))
    # «Сирена (как в игре)» в моде = исходное имя клиента: XVM не должен его подменять
    if re.search(r'"base_capture_[12]"\s*:', xc):
        res.fail('EXPROMT sounds.xc must not map base_capture_* (the mod switches the sound)')
    for rel in _CHIME_BANKS:
        path = os.path.join(INSTALLER_DIR, *rel.split('/'))
        if not os.path.isfile(path):
            res.fail('XVM bank missing: %s' % rel)
            continue
        with open(path, 'rb') as f:
            raw = f.read()
        secs, off = {}, 0
        while off + 8 <= len(raw):
            size = struct.unpack_from('<I', raw, off + 4)[0]
            secs[raw[off:off + 4]] = (off + 8, size)
            off += 8 + size
        if not all(k in secs for k in (b'HIRC', b'DIDX', b'DATA')):
            res.fail('XVM bank unreadable: %s' % rel)
            continue
        o, s = secs[b'DIDX']
        didx = dict((struct.unpack_from('<I', raw, o + i)[0], struct.unpack_from('<II', raw, o + i + 4))
                    for i in range(0, s, 12))
        data0, o = secs[b'DATA'][0], secs[b'HIRC'][0]
        p, ok = o + 4, set()
        for _ in range(struct.unpack_from('<I', raw, o)[0]):
            otype = ord(raw[p:p + 1])
            size, oid = struct.unpack_from('<II', raw, p + 1)
            if otype == 2 and oid in _CHIME_SOUNDS:
                plugin = struct.unpack_from('<I', raw, p + 9)[0]
                src, msize = struct.unpack_from('<II', raw, p + 14)
                moff, dsize = didx.get(src, (0, -1))
                # PCM-кодек Wwise + WEM fmt 0xFFFE; после обновления XVM здесь снова Vorbis-сирена XVM
                if plugin == 0x00010001 and dsize == msize and raw[data0 + moff + 20:data0 + moff + 22] == b'\xfe\xff':
                    ok.add(oid)
            p += 5 + size
        if ok != set(_CHIME_SOUNDS):
            res.fail('%s: capture sounds missing (XVM siren back?) - run installer/_build_capture_chimes.py' % rel)
        # выстрел арты из сборки убран: событий wormuzz_arty_* (и их Sound/медиа) в банке быть не должно
        ids = set()
        p = o + 4
        for _ in range(struct.unpack_from('<I', raw, o)[0]):
            size, oid = struct.unpack_from('<II', raw, p + 1)
            ids.add(oid)
            p += 5 + size
        left = [n for n in _ARTY_EVENTS if _fnv(n) in ids or _fnv(n + '_snd') in ids]
        if left:
            res.fail('%s: arty sounds must not be in the bank (%d left) - run installer/_build_capture_chimes.py'
                     % (rel, len(left)))


def _check_reserve_filter_mod(res):
    """wormuzz.reserve_filter: пакеты, компонент в обоих установщиках, кнопка XVM; логика карусели/меню на заглушках."""
    import imp
    import io
    import shutil
    import sys
    import tempfile
    import types
    import zipfile as _zip
    for rel, iss, src, comp in (
            ('wormuzz.reserve_filter.wotmod', 'installer.iss', u'Source: "{#ReserveMod}"', u'rvf\\reserve'),
            ('mir_tanki_mods/reserve_filter/mods/payload/wormuzz.reserve_filter.mtmod', 'installer_mirtanks.iss',
             u'Source: "mir_tanki_mods\\reserve_filter\\mods\\payload\\wormuzz.reserve_filter.mtmod"', u'rvf\\reserve')):
        path = os.path.join(INSTALLER_DIR, *rel.split('/'))
        if not os.path.isfile(path):
            res.fail('reserve_filter package missing: %s' % rel)
        elif 'res/scripts/client/gui/mods/mod_wormuzz_reserve_filter.pyc' not in _zip.ZipFile(path).namelist():
            res.fail('reserve_filter package without pyc: %s' % rel)
        txt = io.open(os.path.join(INSTALLER_DIR, iss), 'r', encoding='utf-8-sig').read()
        line = [l for l in txt.splitlines() if l.startswith(src)]
        if not line or 'Components: "%s"' % comp not in line[0]:
            res.fail('%s: reserve_filter Source must belong to component %s' % (iss, comp))
        if u'Name: "rvf\\reserve"' not in txt:
            res.fail('%s: component rvf\\reserve missing' % iss)
        if u'wormuzz.reserve_filter*' not in txt:
            res.fail('%s: reserve_filter missing in cleanup' % iss)
        if u'wormuzz_reserve_hangar.py' not in txt:
            res.fail('%s: XVM button py_macro missing' % iss)
    for rel in ('xvm/wg/res_mods/configs/xvm/py_macro/wormuzz_reserve_hangar.py',
                'xvm/lesta/res_mods/configs/xvm/py_macro/wormuzz_reserve_hangar.py',
                'mir_tanki_mods/xvm/lesta/res_mods/configs/xvm/py_macro/wormuzz_reserve_hangar.py',
                'EXPROMT_MAX/wormuzzReserveWidget.xc'):
        if not os.path.isfile(os.path.join(INSTALLER_DIR, *rel.split('/'))):
            res.fail('reserve_filter file missing: %s' % rel)
    wtxt = io.open(os.path.join(INSTALLER_DIR, 'EXPROMT_MAX', 'widgets.xc'), 'r', encoding='utf-8-sig').read()
    if u'wormuzzReserveWidget.xc' not in wtxt:
        res.fail('widgets.xc: reserve widget not included')
    src = os.path.join(INSTALLER_DIR, '..', 'wormuzz_reserve_filter', 'src', 'res', 'scripts', 'client', 'gui', 'mods',
                       'mod_wormuzz_reserve_filter.py')
    cp = 'gui.Scaleform.daapi.view.common.vehicle_carousel.carousel_data_provider'
    cm = 'gui.Scaleform.daapi.view.lobby.hangar.hangar_cm_handlers'
    pkgs = ('gui', 'gui.Scaleform', 'gui.Scaleform.daapi', 'gui.Scaleform.daapi.view', 'gui.Scaleform.daapi.view.common',
            'gui.Scaleform.daapi.view.common.vehicle_carousel', 'gui.Scaleform.daapi.view.lobby',
            'gui.Scaleform.daapi.view.lobby.hangar')
    try:
        import qa_reserve_new_hangar
        qa_reserve_new_hangar.run(src, res)
        import qa_reserve_xvm_sync
        qa_reserve_xvm_sync.run(src, res)
        import qa_random_reserve
        qa_random_reserve.run(res)
        import qa_server_pick
        qa_server_pick.run(res)
    except Exception as ex:
        res.fail('reserve_filter new hangar QA failed to run: %s' % ex)
    names = ('BigWorld', cp, cm) + pkgs
    saved = dict((n, sys.modules.get(n)) for n in names)
    cwd = os.getcwd()
    tmp = tempfile.mkdtemp(prefix='qa_reserve_')
    try:
        bw = types.ModuleType('BigWorld')

        class _P(object):
            databaseID = 777
        bw.player = lambda: _P()
        bw.callback = lambda t, f: 1
        sys.modules['BigWorld'] = bw
        for n in pkgs:
            m = types.ModuleType(n)
            m.__path__ = []
            sys.modules[n] = m

        class _V(object):
            def __init__(self, cd, inv):
                self.intCD = cd
                self.invID = inv

        class _DP(object):
            def __init__(self):
                self._vehicles = [_V(1, 11), _V(2, 12), _V(3, 13), _V(4, 14)]
                self._currentVehicleInvID = 11
                self.last = None

            def _getCurrentVehicles(self):
                return list(self._vehicles)

            def applyFilter(self, forceApply=False):
                self.last = [v.intCD for v in self._getCurrentVehicles()]

        mc = types.ModuleType(cp)
        mc.CarouselDataProvider = _DP
        sys.modules[cp] = mc

        class _CM(object):
            class itemsCache(object):
                class items(object):
                    @staticmethod
                    def getVehicle(i):
                        return _V(2, i)

            def __init__(self):
                self.sel = []

            def getVehInvID(self):
                return 12

            def getVehCD(self):
                return 2

            def _makeItem(self, i, l, d=None):
                return {'id': i, 'label': l}

            def _makeSeparator(self):
                return {'id': 'sep'}

            def _generateOptions(self, ctx=None):
                return [{'id': 'info'}, {'id': 'confirmReserveVehicle'}, {'id': 'uncheckReserveVehicle'}, {'id': 'vehicleCheck'}, {'id': 'vehicleUncheck'}]

            def onOptionSelect(self, o):
                self.sel.append(o)
        mm = types.ModuleType(cm)
        mm.VehicleContextMenuHandler = _CM
        sys.modules[cm] = mm
        os.chdir(tmp)
        mod = imp.load_source('_qa_reserve_filter', src)
        mod.init()
        dp = _DP()
        dp.applyFilter()
        if dp.last != [1, 2, 3, 4]:
            res.fail('reserve_filter: empty reserve must not hide anything: %s' % dp.last)
        cmh = _CM()
        ids = [o['id'] for o in cmh._generateOptions()]
        if mod.MENU_TOGGLE not in ids:
            res.fail('reserve_filter: context menu has no reserve item: %s' % ids)
        if 'vehicleCheck' not in ids or 'vehicleUncheck' not in ids:
            res.fail('reserve_filter: WG favorite items (osnovnoy) must stay in the tank menu: %s' % ids)
        if 'confirmReserveVehicle' in ids or 'uncheckReserveVehicle' in ids:
            res.fail('reserve_filter: built-in XVM reserve items must be removed from the tank menu: %s' % ids)
        cmh.onOptionSelect(mod.MENU_TOGGLE)
        if not mod.is_reserve(2) or dp.last != [1, 3, 4]:
            res.fail('reserve_filter: marked tank must leave the normal carousel: %s' % dp.last)
        cmh.onOptionSelect(mod.MENU_VIEW)
        if dp.last != [2]:
            res.fail('reserve_filter: reserve view must show only reserve tanks: %s' % dp.last)
        cmh.onOptionSelect('info')
        if cmh.sel != ['info']:
            res.fail('reserve_filter: foreign menu options must go to the original handler: %s' % cmh.sel)
        mod.toggle_vehicle(1)
        mod.set_view(False)
        if dp.last != [1, 3, 4]:
            res.fail('reserve_filter: current tank must stay visible in the normal carousel: %s' % dp.last)
        mod.set_view(True)
        mod.toggle_vehicle(1)
        mod.toggle_vehicle(2)
        if mod.view_reserve() or dp.last != [1, 2, 3, 4]:
            res.fail('reserve_filter: empty reserve must drop the reserve view: %s' % dp.last)
        mod.toggle_vehicle(3)
        _P.databaseID = 888
        mod._st['loaded'] = False
        if mod.reserve_count() != 0:
            res.fail('reserve_filter: reserve list must be per account')
        _P.databaseID = 777
        mod._st['loaded'] = False
        if not mod.is_reserve(3):
            res.fail('reserve_filter: reserve list must survive reload')
        mod.fini()
        if getattr(_DP, '_wormuzz_reserve_hooked', False):
            res.fail('reserve_filter: fini must unhook the carousel')
    except Exception as ex:
        res.fail('reserve_filter mod test crashed: %s' % ex)
    finally:
        os.chdir(cwd)
        shutil.rmtree(tmp, ignore_errors=True)
        for n, m in saved.items():
            if m is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = m


def _check_lesta_reticle(res):
    """«Мир танков»: быстрый отклик и круг сведения — пакеты .mtmod и компоненты в installer_mirtanks.iss."""
    import io
    import zipfile as _zip
    txt = io.open(os.path.join(INSTALLER_DIR, 'installer_mirtanks.iss'), 'r', encoding='utf-8-sig').read()
    for comp, rel, pyc in (
            ('rvf\\dispersion', 'mir_tanki_mods/dispersion/mods/payload/wormuzz.dispersion.mtmod',
             'mod_wormuzz_dispersion.pyc'),
            ('rvf\\responsive', 'mir_tanki_mods/responsive_reticle/mods/payload/wormuzz.responsive_reticle.mtmod',
             'mod_wormuzz_responsive_reticle.pyc')):
        if u'Components: "%s"' % comp not in txt:
            res.fail('installer_mirtanks.iss: %s component/Source missing' % comp)
        if u"if not WizardIsComponentSelected('%s') then" % comp not in txt:
            res.fail('installer_mirtanks.iss: %s not purged when unselected' % comp)
        path = os.path.join(INSTALLER_DIR, *rel.split('/'))
        if not os.path.isfile(path):
            res.fail('Lesta package missing: %s' % rel)
        elif 'res/scripts/client/gui/mods/' + pyc not in _zip.ZipFile(path).namelist():
            res.fail('Lesta package without pyc: %s' % rel)


def _check_reticle_preset_lesta(res):
    """Пресет прицела в «Мире танков»: прицел на сервере аккаунта — через settingsCore после синхронизации,
    один раз (потом свой прицел игрока не трогаем); WG — прежняя запись в preferences.xml."""
    import imp
    import shutil
    import sys
    import tempfile
    import types
    src = os.path.join(INSTALLER_DIR, 'shared', 'py_macro', 'wormuzz_reticle_preset.py')
    preset_src = os.path.join(INSTALLER_DIR, u'\u041f\u0440\u0438\u0446\u0435\u043b \u041b\u0435\u0441\u0442\u0430',
                              'reticle_preset_lesta.xml')
    names = ('BigWorld', 'xfw', 'xfw.events', 'xvm_main', 'xvm_main.xvm', 'xvm_main.logger', 'helpers',
             'skeletons', 'skeletons.account_helpers', 'skeletons.account_helpers.settings_core')
    saved = dict((n, sys.modules.get(n)) for n in names)
    old_cwd = os.getcwd()
    tmp = tempfile.mkdtemp(prefix='wormuzz_qa_reticle_')
    known = ('arcade', 'sniper', 'contour', 'contourPenetrableZone', 'contourImpenetrableZone',
             'horStabilizationSnp', 'enableOpticalSnpEffect', 'increasedZoom', 'sniperZoom')

    class SettingAbstract(object):
        """Как в клиенте: настройки нет — заглушка, не None."""

    class _Options(object):
        indices = dict((n, i) for i, n in enumerate(known))

        def getSetting(self, name):
            return object() if name in known else SettingAbstract()

    class _Core(object):
        def __init__(self):
            self.vals = {'arcade': {'net': 100, 'gunTagType': 3}, 'sniper': {'net': 100, 'cassette': 0},
                         'contour': 0, 'contourPenetrableZone': 2, 'contourImpenetrableZone': 1,
                         'horStabilizationSnp': False, 'enableOpticalSnpEffect': True, 'increasedZoom': False,
                         'sniperZoom': 0}
            self.applied = []
            self.options = _Options()

        def getSetting(self, name):
            return self.vals.get(name)

        def applySettings(self, diff):
            self.applied.append(sorted(diff))
            for k, v in diff.items():
                if isinstance(v, dict):
                    cur = dict(self.vals.get(k) or {})
                    cur.update(v)
                    v = cur
                self.vals[k] = v

        def applyStorages(self, restart):
            return []

        def confirmChanges(self, c):
            pass

        def clearStorages(self):
            pass

    synced = [False]
    core = _Core()

    class _ICore(object):
        pass

    class _ICache(object):
        pass

    class _Cache(object):
        def isSynced(self):
            return synced[0]

    def _run(is_wg):
        """Свежий импорт макроса, вход в ангар, все отложенные вызовы до конца."""
        cbs = []
        bw = types.ModuleType('BigWorld')
        bw.callback = lambda d, f: cbs.append(f)
        bw.savePreferences = lambda: None
        bw.getPreferencesFilePath = lambda: prefs
        sys.modules['BigWorld'] = bw
        xfw = types.ModuleType('xfw')
        xfw.IS_WG = is_wg
        sys.modules['xfw'] = xfw
        ev = types.ModuleType('xfw.events')
        ev.registerEvent = lambda cls, name: (lambda f: f)
        sys.modules['xfw.events'] = ev
        sys.modules['xvm_main'] = types.ModuleType('xvm_main')
        xv = types.ModuleType('xvm_main.xvm')
        xv.Xvm = object
        sys.modules['xvm_main.xvm'] = xv
        sys.modules['xvm_main.logger'] = types.ModuleType('xvm_main.logger')
        hp = types.ModuleType('helpers')
        hp.dependency = type('D', (), {'instance': staticmethod(
            lambda iface: core if iface is _ICore else _Cache())})
        sys.modules['helpers'] = hp
        for n in ('skeletons', 'skeletons.account_helpers', 'skeletons.account_helpers.settings_core'):
            sys.modules[n] = types.ModuleType(n)
        sys.modules['skeletons.account_helpers.settings_core'].ISettingsCore = _ICore
        sys.modules['skeletons.account_helpers.settings_core'].ISettingsCache = _ICache
        mod = imp.load_source('wormuzz_qa_reticle_preset_%d' % len(core.applied), src)
        calls = []
        mod._try_apply_once = lambda: calls.append('wg')
        mod.wormuzz_reticle_preset_hangar_init(None)
        for _ in range(10):
            if not cbs:
                break
            cbs.pop(0)()
        return calls, cbs

    try:
        if not os.path.isfile(src) or not os.path.isfile(preset_src):
            res.fail('reticle preset macro/preset missing')
            return
        os.makedirs(os.path.join(tmp, 'modpack_tools', 'reticle_preset'))
        shutil.copy(preset_src, os.path.join(tmp, 'modpack_tools', 'reticle_preset', 'reticle_preset_lesta.xml'))
        prefs = os.path.join(tmp, 'preferences.xml')
        open(prefs, 'w').write('<root/>')
        marker = os.path.join(tmp, 'wormuzz_reticle_lesta_applied.txt')
        os.chdir(tmp)

        calls, cbs = _run(False)  # синхронизации ещё нет — ждёт, ничего не пишет
        if core.applied or not cbs:
            res.fail('reticle preset (Lesta): must wait for account settings sync, applied=%r' % (core.applied,))
        synced[0] = True
        while cbs:
            cbs.pop(0)()
        want = ['arcade', 'contour', 'contourImpenetrableZone', 'contourPenetrableZone', 'enableOpticalSnpEffect',
                'horStabilizationSnp', 'increasedZoom', 'sniper', 'sniperZoom']
        if core.applied != [want]:
            res.fail('reticle preset (Lesta): expected one apply of %r (no armorFlashlight), got %r' % (want, core.applied))
        a = core.vals.get('arcade') or {}
        if a.get('net') != 0 or a.get('gunTagType') != 6 or (core.vals.get('sniper') or {}).get('cassette') != 100:
            res.fail('reticle preset (Lesta): values from reticle_preset_lesta.xml not applied: %r' % (core.vals,))
        if (not core.vals['horStabilizationSnp'] or core.vals['enableOpticalSnpEffect']
                or not core.vals['increasedZoom'] or core.vals['sniperZoom'] != 1):
            res.fail('reticle preset (Lesta): sniper stabilization/lens/zoom not applied: %r' % (core.vals,))
        if not os.path.isfile(marker):
            res.fail('reticle preset (Lesta): marker not written after apply (unknown settings counted?)')
        core.vals['sniper'] = dict(core.vals['sniper'], net=100)  # игрок сам поменял прицел
        _run(False)
        if len(core.applied) != 1:
            res.fail('reticle preset (Lesta): own reticle overwritten after the one-time apply')
        calls, _ = _run(True)
        if calls != ['wg'] or len(core.applied) != 1:
            res.fail('reticle preset: WG must keep the preferences.xml path (_try_apply_once), got %r' % (calls,))
    except Exception as ex:
        res.fail('reticle preset (Lesta) check crashed: %s' % ex)
    finally:
        os.chdir(old_cwd)
        shutil.rmtree(tmp, ignore_errors=True)
        for n, m in saved.items():
            if m is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = m


def _check_shell_tooltips_py_macro(res):
    """XVM tooltips_shell must keep vanilla shell speed/pen even if the vehicle list fails."""
    for rel in (
            'xvm/wg/res_mods/configs/xvm/py_macro/tooltips_shell.py',
            'xvm/lesta/res_mods/configs/xvm/py_macro/tooltips_shell.py',
            'mir_tanki_mods/xvm/lesta/res_mods/configs/xvm/py_macro/tooltips_shell.py'):
        path = os.path.join(INSTALLER_DIR, *rel.split('/'))
        if not os.path.isfile(path):
            res.fail('shell tooltips py_macro missing: %s' % rel)
            continue
        src = read_text(path)
        if 'CommonStatsBlockConstructor_construct' not in src:
            res.fail('%s: must wrap CommonStatsBlockConstructor.construct' % rel)
        if '_MAX_VEHICLES_LISTED' not in src:
            res.fail('%s: must cap vehicle list (_MAX_VEHICLES_LISTED)' % rel)
        if 'vehicle list skipped' not in src or 'block = base(self)' not in src:
            res.fail('%s: must keep vanilla shell tooltip when vehicle list fails' % rel)


def _check_settings_window_and_f10(res):
    """Окно «Настройка модификаций» — со всеми компонентами с настройками; кнопка «Случайный танк» — только с F10."""
    need = ('rvf\\smartcoach', 'xvm\\capturesound', 'rvf\\wintik', 'rvf\\gunmarks')
    for iss, ext in (('installer.iss', 'wotmod'), ('installer_mirtanks.iss', 'mtmod')):
        lines = _iss_active_source(read_text(os.path.join(INSTALLER_DIR, iss)))
        for api in ('izeberg.modssettingsapi_', 'me.poliroid.modslistapi_'):
            own = [l for l in lines if api in l and ('\\%s' % api) in l and l.split('"')[1].endswith('.' + ext)]
            if not own or not all(c in own[0] for c in need):
                res.fail('%s: %s must install with every component that has settings %r' % (iss, api, need))
            elif not os.path.isfile(os.path.join(INSTALLER_DIR, own[0].split('"')[1])):
                res.fail('%s: %s source missing: %s' % (iss, api, own[0].split('"')[1]))
        if iss == 'installer.iss':
            gf = [l for l in lines if 'net.openwg.gameface_' in l]
            if gf and not all(c in gf[0] for c in need):
                res.fail('installer.iss: gameface must come with ModsListAPI (else SystemExit): %r' % need)
    for rel in ('xvm/wg/res_mods/configs/xvm/py_macro/wormuzz_random_hangar.py',
                'mir_tanki_mods/xvm/lesta/res_mods/configs/xvm/py_macro/wormuzz_random_hangar.py'):
        src = read_text(os.path.join(INSTALLER_DIR, *rel.split('/')))
        if 'def _core_present' not in src or src.count('if not _core_present()') < 4:
            res.fail('%s: F10 button must hide without wormuzz.random_vehicle (F10 unchecked)' % rel)


def _check_capture_sound_mod(res):
    """wormuzz.capture_sound: пакеты в обоих установщиках; выбор из окна настроек меняет имя звука захвата."""
    import imp
    import io
    import sys
    import types
    import zipfile as _zip
    for rel, iss in (('wormuzz.capture_sound.wotmod', 'installer.iss'),
                     ('mir_tanki_mods/capture_sound/mods/payload/wormuzz.capture_sound.mtmod', 'installer_mirtanks.iss')):
        path = os.path.join(INSTALLER_DIR, *rel.split('/'))
        if not os.path.isfile(path):
            res.fail('capture sound package missing: %s' % rel)
        elif 'res/scripts/client/gui/mods/mod_wormuzz_capture_sound.pyc' not in _zip.ZipFile(path).namelist():
            res.fail('capture sound package without pyc: %s' % rel)
        txt = io.open(os.path.join(INSTALLER_DIR, iss), 'r', encoding='utf-8-sig').read()
        if u'Components: "xvm\\capturesound"' not in txt:
            res.fail('%s: xvm\\capturesound component/Source missing' % iss)
    src = os.path.join(INSTALLER_DIR, '..', 'wormuzz_capture_sound', 'src', 'res', 'scripts', 'client', 'gui', 'mods',
                       'mod_wormuzz_capture_sound.py')
    names = ('BigWorld', 'gui', 'gui.battle_control', 'gui.battle_control.controllers',
             'gui.battle_control.controllers.team_bases_ctrl', 'gui.modsSettingsApi', 'SoundGroups', 'Avatar')
    saved = dict((n, sys.modules.get(n)) for n in names)
    try:
        bw = types.ModuleType('BigWorld')
        bw.callback = lambda delay, fn: None
        tbc = types.ModuleType('gui.battle_control.controllers.team_bases_ctrl')
        tbc._BASE_CAPTURE_SOUND_NAME_ALLY, tbc._BASE_CAPTURE_SOUND_NAME_ENEMY = 'base_capture_1', 'base_capture_2'
        played = []

        class _Snd(object):
            def __init__(self, name):
                self.name, self.on = name, False

            def play(self):
                self.on = True
                played.append(self.name)

            def stop(self):
                self.on = False

        class _Ctrl(object):
            """Как в клиенте: __sounds[baseTeam] — звук захвата; наша команда 1."""
            def __init__(self):
                self._BattleTeamsBasesController__sounds = {}
                arena = type('DP', (object,), {'isEnemyTeam': lambda s, team: team != 1})()
                self._BattleTeamsBasesController__battleCtx = type(
                    'Ctx', (object,), {'getArenaDP': lambda s: arena})()

            def invalidateTeamBasePoints(self, baseTeam, baseID, points, timeLeft, invadersCnt, capturingStopped):
                pass

            def invalidateTeamBaseCaptured(self, baseTeam, baseID):
                self._BattleTeamsBasesController__sounds.pop(baseTeam, None)
        tbc.BattleTeamsBasesController = _Ctrl
        sg = types.ModuleType('SoundGroups')
        sg.g_instance = type('G', (object,), {'getSound2D': lambda s, name: _Snd(name)})()
        class _Templates(object):
            def __getattr__(self, name):
                return lambda *a, **k: '%s:%s' % (name, a[1] if len(a) > 1 else a)

        class _P(object):
            def __init__(self, x, y, z):
                self.x, self.y, self.z = x, y, z

        class _Tank(object):
            position = _P(0.0, 0.0, 0.0)

            def isAlive(self):
                return True

        bw.entity = lambda vid: _Tank() if vid == 7 else None
        bw.camera = lambda: type('Cam', (object,), {'position': _P(0.0, 0.0, 0.0)})()

        class _Type(object):
            def __init__(self, tags):
                self.type = type('T', (object,), {'tags': frozenset(tags)})()

        class _Av(object):
            """Сигнатура showTracer как у WG 2.4.1."""
            playerVehicleID = 7
            team = 1
            arena = type('A', (object,), {'vehicles': {
                7: {'vehicleType': _Type(['SPG']), 'team': 1}, 21: {'vehicleType': _Type(['SPG']), 'team': 2},
                22: {'vehicleType': _Type(['mediumTank']), 'team': 2},
                23: {'vehicleType': _Type(['SPG']), 'team': 1}}})()

            def showTracer(self, shooterID, shotID, isRicochet, effectsIndex, prefabEffIndex, shellTypeIdx,
                           shellCaliber, refStartPoint, velocity, gravity, maxShotDist, gunIndex,
                           gunInstallationIndex):
                pass
        avmod = types.ModuleType('Avatar')
        avmod.PlayerAvatar = _Av
        _clock = [100.0]
        bw.time = lambda: _clock[0]
        bw.player = lambda: type('Pl', (object,), {'playerVehicleID': 7, 'team': 1})()
        for n in names[:5]:
            sys.modules[n] = types.ModuleType(n)
        sys.modules['BigWorld'] = bw
        sys.modules['SoundGroups'] = sg
        sys.modules['Avatar'] = avmod
        sys.modules[names[4]] = tbc
        sys.modules[names[3]].team_bases_ctrl = tbc
        sys.modules.pop('gui.modsSettingsApi', None)
        mod = imp.load_source('_qa_capture_sound', src)
        mod.init()  # без ModsSettingsAPI — значения по умолчанию
        state = lambda: (tbc._BASE_CAPTURE_SOUND_NAME_ALLY, tbc._BASE_CAPTURE_SOUND_NAME_ENEMY)
        if state() != ('wormuzz_capture_timer', 'wormuzz_capture_off'):
            res.fail('capture_sound defaults must be timer / off, got %s' % (state(),))
        if mod.ARTY_ENABLED or getattr(_Av.showTracer, '__name__', '') == '_tracer_hook':
            res.fail('capture_sound: arty sound must be off in the modpack (ARTY_ENABLED = False, no showTracer hook)')
        tpl_keys = [str(w) for w in mod._template(_Templates())['column1']]
        if any('arty' in k for k in tpl_keys):
            res.fail('capture_sound: settings window must not have the arty option: %s' % tpl_keys)
        mod._on_changed(mod.LINKAGE, {'enabled': True, 'ours': 2, 'enemy': 1})
        if state() != ('base_capture_1', 'wormuzz_capture_heartbeat'):
            res.fail('capture_sound siren/heartbeat choice not applied: %s' % (state(),))
        mod._on_changed(mod.LINKAGE, {'enabled': False})
        if state() != ('base_capture_1', 'base_capture_2'):
            res.fail('capture_sound disabled must restore client siren: %s' % (state(),))
        # 1.1.0: последние 10 с — вдвое чаще; «банкрот» при захвате нашей базы
        mod._on_changed(mod.LINKAGE, {'enabled': True, 'ours': 0, 'enemy': 3, 'bankrupt': True})
        c = _Ctrl()
        snd = c._BattleTeamsBasesController__sounds
        snd[1] = _Snd('wormuzz_capture_timer')
        first = snd[1]
        c.invalidateTeamBasePoints(1, 1, 60, 25, 2, False)
        if snd[1] is not first:
            res.fail('capture_sound: switched before the last 10 s')
        c.invalidateTeamBasePoints(1, 1, 92, 8, 2, False)
        if snd[1].name != 'wormuzz_capture_timer_fast' or first.on:
            res.fail('capture_sound: last 10 s must switch to the fast timer: %s' % snd[1].name)
        fast = snd[1]
        c.invalidateTeamBasePoints(1, 1, 94, 6, 2, False)
        if snd[1] is not fast:
            res.fail('capture_sound: fast timer restarted on every update')
        c.invalidateTeamBasePoints(1, 1, 94, 20, 1, False)
        if snd[1].name != 'wormuzz_capture_timer':
            res.fail('capture_sound: capture slowed down - back to normal tempo expected')
        snd[2] = _Snd('wormuzz_capture_off')
        c.invalidateTeamBasePoints(2, 1, 95, 5, 1, False)
        if snd[2].name != 'wormuzz_capture_off':
            res.fail('capture_sound: "off" must stay silent in the last 10 s')
        del played[:]
        c.invalidateTeamBaseCaptured(1, 1)
        c.invalidateTeamBaseCaptured(1, 1)
        if played != ['wormuzz_capture_bankrupt']:
            res.fail('capture_sound: our base captured must play "bankrupt" once: %s' % played)
        del played[:]
        c.invalidateTeamBaseCaptured(2, 1)
        if played:
            res.fail('capture_sound: enemy base captured must not play "bankrupt"')
        mod._on_changed(mod.LINKAGE, {'bankrupt': False})
        c2 = _Ctrl()
        c2.invalidateTeamBaseCaptured(1, 1)
        if played:
            res.fail('capture_sound: "bankrupt" off in settings must stay silent')
        # Код арты оставлен (флаг ARTY_ENABLED): проверяем при включённом флаге, в сборке он выключен.
        # 1.3.0: выстрел арты (кроме своей) — курица / «пиу», без повтора подряд, громкость по пролёту снаряда
        mod.ARTY_ENABLED = True
        mod._on_changed(mod.LINKAGE, {'arty': 0})
        av = _Av()
        g = 9.81

        def shot(shooter, shot_id, off, ricochet=False):
            # снаряд падает через 6 с в точку (0, 0, off) — в off метрах сбоку от игрока
            _clock[0] += 1.0
            t = 6.0
            start = _P(-300.0, 0.0, off)
            vel = _P(300.0 / t, 0.5 * g * t, 0.0)
            av.showTracer(shooter, shot_id, ricochet, 0, 0, 0, 155, start, vel, g, 2000.0, 0, 0)

        del played[:]
        for i in range(12):
            shot(21, 100 + i, 500.0)
        if len(played) != 12 or any(not p.startswith('wormuzz_arty_chicken_') for p in played):
            res.fail('capture_sound: enemy SPG shot must cluck every time: %s' % played)
        clips = [p.rsplit('_v', 1)[0] for p in played]
        if any(a == b for a, b in zip(clips, clips[1:])) or len(set(clips)) < 4:
            res.fail('capture_sound: arty sounds must vary and not repeat in a row: %s' % clips)
        if any(not p.endswith('_v0') for p in played):
            res.fail('capture_sound: far shell (500 m) must be quiet (v0): %s' % played)
        levels = []
        for i, land in enumerate((0.0, 20.0, 80.0, 400.0)):
            del played[:]
            shot(21, 200 + i, land)
            levels.append(played[0][-2:] if played else None)
        if levels != ['v3', 'v2', 'v1', 'v0']:
            res.fail('capture_sound: loudness must follow shell distance (hit..far): %s' % levels)
        del played[:]
        shot(21, 200, 0.0)  # тот же shotID — повторный трассер
        shot(7, 300, 0.0)  # своя арта
        shot(22, 301, 0.0)  # не САУ
        shot(21, 302, 0.0, ricochet=True)
        if played:
            res.fail('capture_sound: own SPG / non-SPG / ricochet / repeated shot must stay silent: %s' % played)
        shot(23, 303, 0.0)  # союзная арта кудахчет тоже (молчит только своя) — решение автора
        if len(played) != 1:
            res.fail('capture_sound: allied SPG must cluck too, only own SPG is silent: %s' % played)
        # 1.3.1: Lesta шлёт на один выстрел САУ несколько showTracer с разными shotID — один звук
        del played[:]
        burst = _clock[0] + 5.0
        start = _P(-300.0, 0.0, 0.0)
        vel = _P(50.0, 0.5 * g * 6.0, 0.0)
        for i in range(3):
            _clock[0] = burst
            av.showTracer(21, 910 + i, False, 0, 0, 0, 155, start, vel, g, 2000.0, 0, 0)
        _clock[0] = burst
        av.showTracer(23, 920, False, 0, 0, 0, 155, start, vel, g, 2000.0, 0, 0)
        _clock[0] = burst + 1.0
        if len(played) != 2:
            res.fail('capture_sound: one SPG salvo is one cluck, another SPG still clucks: %s' % played)
        if abs(mod.closest_approach(_P(0, 0, 0), _P(100.0, 0.0, 0.0), _P(0.0, 0.0, 0.0), _P(50.0, 30.0, 0.0), 1000.0) - 30.0) > 0.5:
            res.fail('capture_sound: closest approach must accept an acceleration vector (Lesta)')
        mod._on_changed(mod.LINKAGE, {'arty': 1})
        del played[:]
        shot(21, 400, 0.0)
        if not played or not played[0].startswith('wormuzz_arty_piu_'):
            res.fail('capture_sound: "piu" mode must play piu: %s' % played)
        mod._on_changed(mod.LINKAGE, {'arty': 3})
        del played[:]
        shot(21, 401, 0.0)
        if played:
            res.fail('capture_sound: arty sound off must stay silent: %s' % played)
        mod.fini()
        if getattr(_Av.showTracer, '__name__', '') == '_tracer_hook':
            res.fail('capture_sound: fini must restore PlayerAvatar.showTracer')

        class _AvL(_Av):
            """Сигнатура showTracer как у Lesta 1.46: acceleration (вектор) вместо gravity."""
            def showTracer(self, shooterID, shotID, isRicochet, effectsIndex, refStartPoint, velocity,
                           acceleration, maxShotDist, gunIndex):
                pass
        avmod.PlayerAvatar = _AvL
        mod._on_changed(mod.LINKAGE, {'arty': 0})
        mod._patch_avatar()
        del played[:]
        _AvL().showTracer(21, 500, False, 0, _P(-300.0, 0.0, 0.0), _P(50.0, 29.43, 0.0), _P(0.0, -9.81, 0.0), 2000.0, 0)
        _AvL().showTracer(7, 501, False, 0, _P(-300.0, 0.0, 0.0), _P(50.0, 29.43, 0.0), _P(0.0, -9.81, 0.0), 2000.0, 0)
        if len(played) != 1 or not played[0].endswith('_v3'):
            res.fail('capture_sound: Lesta tracer (acceleration) must cluck loud on a hit, own SPG silent: %s' % played)
        mod.fini()
        if getattr(_AvL.showTracer, '__name__', '') == '_tracer_hook':
            res.fail('capture_sound: fini must restore Lesta PlayerAvatar.showTracer')
        mod.ARTY_ENABLED = False
        xc = read_text(os.path.join(INSTALLER_DIR, 'EXPROMT_MAX', 'sounds.xc'))
        for _, ev in mod._CHOICES:
            if ev and not re.search(r'"%s"\s*:' % ev, xc):
                res.fail('capture_sound event %s not mapped in EXPROMT sounds.xc' % ev)
    except Exception as ex:
        res.fail('capture_sound mod test crashed: %s' % ex)
    finally:
        for n, m in saved.items():
            if m is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = m


def _check_voice_retry_mod(res):
    """wormuzz.voice_retry: в обоих установщиках всегда; сбой Vivox -> тихие повторы, окно только в конце."""
    import imp
    import io
    import sys
    import types
    import zipfile as _zip
    for rel, iss, src in (
            ('wormuzz.voice_retry.wotmod', 'installer.iss', u'Source: "{#VoiceRetryMod}"'),
            ('mir_tanki_mods/voice_retry/mods/payload/wormuzz.voice_retry.mtmod', 'installer_mirtanks.iss',
             u'Source: "mir_tanki_mods\\voice_retry\\mods\\payload\\wormuzz.voice_retry.mtmod"')):
        path = os.path.join(INSTALLER_DIR, *rel.split('/'))
        if not os.path.isfile(path):
            res.fail('voice_retry package missing: %s' % rel)
        elif 'res/scripts/client/gui/mods/mod_wormuzz_voice_retry.pyc' not in _zip.ZipFile(path).namelist():
            res.fail('voice_retry package without pyc: %s' % rel)
        txt = io.open(os.path.join(INSTALLER_DIR, iss), 'r', encoding='utf-8-sig').read()
        line = [l for l in txt.splitlines() if l.startswith(src)]
        if not line or 'Components:' in line[0]:
            res.fail('%s: voice_retry must be installed always (Source without Components)' % iss)
        if 'wormuzz.voice_retry*' not in txt:
            res.fail('%s: voice_retry missing in uninstall cleanup' % iss)
    src = os.path.join(INSTALLER_DIR, '..', 'wormuzz_voice_retry', 'src', 'res', 'scripts', 'client', 'gui', 'mods',
                       'mod_wormuzz_voice_retry.py')
    names = ('BigWorld', 'VOIP', 'VOIP.VOIPManager')
    saved = dict((n, sys.modules.get(n)) for n in names)
    try:
        bw = types.ModuleType('BigWorld')
        pending = {}
        seq = [0]

        def callback(delay, fn):
            seq[0] += 1
            pending[seq[0]] = (delay, fn)
            return seq[0]
        bw.callback = callback
        bw.cancelCallback = lambda cid: pending.pop(cid, None)

        def run_next():
            cid = min(pending)
            delay, fn = pending.pop(cid)
            fn()
            return delay
        vmod = types.ModuleType('VOIP.VOIPManager')
        vmod.VOIPCommon = type('VC', (object,), {'KEY_RETURN_CODE': 'rc', 'CODE_SUCCESS': 0})
        log = []

        class _Fsm(object):
            state = 'NONE'

            def reset(self):
                self.state = 'NONE'

        class _Mgr(object):
            """Как клиент WG 2.4.1: initialize(domain, server, livekitServer), onVoipInited -> окно при неудаче."""
            def __init__(self):
                self._VOIPManager__initialized = False
                self._VOIPManager__fsm = _Fsm()

            def initialize(self, domain, server, livekitServer):
                if self._VOIPManager__initialized:
                    return
                self._VOIPManager__fsm.state = 'INITIALIZING'
                log.append(('init', domain, server, livekitServer))

            def onVoipInited(self, data):
                if data['rc'] == 0:
                    self._VOIPManager__initialized = True
                    self._VOIPManager__fsm.state = 'INITIALIZED'
                    log.append('ok')
                else:
                    self._VOIPManager__initialized = False
                    self._VOIPManager__fsm.reset()
                    log.append('dialog')

            def isInitialized(self):
                return self._VOIPManager__initialized

            def isNotInitialized(self):
                return not self._VOIPManager__initialized and self._VOIPManager__fsm.state == 'NONE'

            def logout(self):
                log.append('logout')

            def finalise(self):
                self._VOIPManager__initialized = False
                self._VOIPManager__fsm.reset()

            def destroy(self):
                pass
        vmod.VOIPManager = _Mgr
        _Mgr.__module__ = 'VOIP.VOIPManager'
        pkg = types.ModuleType('VOIP')
        pkg.VOIPManager = vmod
        sys.modules['BigWorld'] = bw
        sys.modules['VOIP'] = pkg
        sys.modules['VOIP.VOIPManager'] = vmod
        mod = imp.load_source('_qa_voice_retry', src)
        mod.init()
        ok, bad = {'rc': 0}, {'rc': 1}
        # 1) всё хорошо с первого раза — как без мода
        m = _Mgr()
        m.initialize('d', 's', '')
        m.onVoipInited(ok)
        if log != [('init', 'd', 's', ''), 'ok'] or pending:
            res.fail('voice_retry: first-time success must pass through: %s %s' % (log, pending))
        # 2) разовый сбой -> без окна, повтор с теми же аргументами, потом успех
        del log[:]
        m = _Mgr()
        m.initialize('d', 's', '')
        m.onVoipInited(bad)
        if 'dialog' in log or len(pending) != 1 or m.isInitialized():
            res.fail('voice_retry: first failure must not show the dialog and must schedule a retry: %s' % log)
        if run_next() != mod.RETRY_DELAYS[0] or log[-1] != ('init', 'd', 's', ''):
            res.fail('voice_retry: retry must call initialize with the same args: %s' % log)
        m.onVoipInited(ok)
        if log[-1] != 'ok' or 'dialog' in log or pending:
            res.fail('voice_retry: success after retry must connect silently: %s %s' % (log, pending))
        # 3) сервер лежит -> 3 тихих повтора, окно один раз в конце
        del log[:]
        m = _Mgr()
        m.initialize('d', 's', '')
        m.onVoipInited(bad)
        delays = []
        for _ in range(10):  # без бесконечного цикла, если мод повторяет вечно
            if not pending:
                break
            delays.append(run_next())
            m.onVoipInited(bad)
        if delays != list(mod.RETRY_DELAYS) or log.count('dialog') != 1 or log[-1] != 'dialog' \
                or log.count(('init', 'd', 's', '')) != 1 + len(mod.RETRY_DELAYS):
            res.fail('voice_retry: persistent failure must retry %s then show the dialog once: %s %s'
                     % (mod.RETRY_DELAYS, delays, log))
        # 4) после повтора нет ответа -> сторож показывает окно
        del log[:]
        m = _Mgr()
        m.initialize('d', 's', '')
        m.onVoipInited(bad)
        run_next()
        if len(pending) != 1 or 'dialog' in log:
            res.fail('voice_retry: watchdog must be armed after a retry: %s' % log)
        if run_next() != mod.WATCHDOG_S or log[-1] != 'dialog':
            res.fail('voice_retry: no answer after retry must end with the client dialog: %s' % log)
        # 5) выход из аккаунта во время ожидания -> повтор отменён
        del log[:]
        m = _Mgr()
        m.initialize('d', 's', '')
        m.onVoipInited(bad)
        m.logout()
        if pending or log != [('init', 'd', 's', ''), 'logout']:
            res.fail('voice_retry: logout must cancel the pending retry: %s %s' % (log, pending))
        # 6) Lesta: initialize(voipSettings)
        del log[:]

        class _MgrL(_Mgr):
            def initialize(self, voipSettings):
                self._VOIPManager__fsm.state = 'INITIALIZING'
                log.append(('initL', voipSettings))
        _MgrL.__module__ = 'VOIP.VOIPManager'
        mod.fini()
        vmod.VOIPManager = _MgrL
        mod.init()
        m = _MgrL()
        conf = {'server': 'x'}
        m.initialize(conf)
        m.onVoipInited(bad)
        run_next()
        m.onVoipInited(ok)
        if log != [('initL', conf), ('initL', conf), 'ok']:
            res.fail('voice_retry: Lesta initialize(voipSettings) must be retried with the same settings: %s' % log)
        mod.fini()
        if getattr(_MgrL.onVoipInited, '__name__', '') == '_inited_hook' \
                or getattr(_MgrL.initialize, '__name__', '') == '_initialize_hook':
            res.fail('voice_retry: fini must restore VOIPManager')
    except Exception as ex:
        res.fail('voice_retry mod test crashed: %s' % ex)
    finally:
        for n, m in saved.items():
            if m is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = m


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
    _check_hit_colors_lesta(res)
    _check_traffic_removed_and_responsive(res)
    _check_capture_chime(res)
    _check_capture_sound_mod(res)
    _check_shell_tooltips_py_macro(res)
    _check_settings_window_and_f10(res)
    _check_voice_retry_mod(res)
    _check_reserve_filter_mod(res)
    _check_lesta_reticle(res)
    _check_reticle_preset_lesta(res)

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
