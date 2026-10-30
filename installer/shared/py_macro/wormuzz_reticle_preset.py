# -*- coding: utf-8 -*-
"""Пресет прицела модпака.

WG: reticle_preset_wg.xml → preferences.xml, только если клиент «голый» (нет arcade/sniper).
Lesta (Мир танков): reticle_preset_lesta.xml → через настройки игры (settingsCore), как окно
  «Настройки»: прицел и обводка хранятся на сервере аккаунта, правка preferences.xml их не меняет
  (и путь там BigWorld.getPreferencesFilePath без wg_ — раньше «preferences.xml not found»).
  Только после синхронизации настроек с сервером; один раз — потом свой прицел игрока не трогаем
  (метка wormuzz_reticle_lesta_applied.txt рядом с preferences.xml). Кроме меток прицела и обводки —
  снайпер: стабилизация, без эффекта оптики, доп. приближения, вход x2 (_LESTA_EXTRA_TAGS).
PyMacro: os/sys не использовать (XVM parser).
"""
from __future__ import print_function

print('[WormuzzReticle] MODULE IMPORTED')

import BigWorld  # noqa: E402
import threading  # noqa: E402
from xfw import IS_WG  # noqa: E402
from xfw.events import registerEvent  # noqa: E402
from xvm_main.xvm import Xvm  # noqa: E402

try:
    unicode  # pylint: disable=undefined-variable
except NameError:
    unicode = str

LOG_PREFIX = '[WormuzzReticle]'
_log_holder = []
_hook_once_lock = threading.Lock()
_armed = False
_BW_HOOK_ONCE = '_wormuzz_reticle_preset_hook_once'
_REPLAY_TAGS = (
    'arcade', 'sniper', 'contour', 'contourPenetrableZone', 'contourImpenetrableZone',
    'armorFlashlightEnabled', 'armorFlashlightColorSchema', 'armorFlashlightOpacity',
    'armorFlashlightFill', 'armorFlashlightResolutionScaling',
)


def _client_cfg():
    if IS_WG:
        return (
            ('modpack_tools', 'reticle_preset', 'reticle_preset_wg.xml'),
            lambda base: [_join(base, 'Wargaming.net', s, 'preferences.xml')
                        for s in ('WorldOfTanks.eu', 'WorldOfTanks', 'World_of_Tanks_EU')],
            'WG',
        )
    return (
        ('modpack_tools', 'reticle_preset', 'reticle_preset_lesta.xml'),
        lambda base: [_join(base, 'Lesta', s, 'preferences.xml')
                    for s in ('MirTankov', 'WorldOfTanks', 'Tanki')],
        'Lesta',
    )


def _get_log_fn():
    if not _log_holder:
        try:
            from xvm_main.logger import logInfo
            _log_holder.append(logInfo)
        except Exception:
            _log_holder.append(None)
    return _log_holder[0]


def _log(msg):
    line = LOG_PREFIX + ' ' + unicode(msg)
    print(line)
    try:
        li = _get_log_fn()
        if li:
            li(line)
    except Exception:
        pass


def _join(*parts):
    segs = []
    for pa in parts:
        s = unicode(pa).replace('/', '\\').strip('\\/')
        if s:
            segs.append(s)
    return '\\'.join(segs)


def _isfile(path):
    try:
        f = open(path, 'rb')
        f.close()
        return True
    except EnvironmentError:
        return False


def _et():
    import xml.etree.ElementTree as ET
    return ET


def _ctypes():
    import ctypes
    return ctypes


def _appdata():
    try:
        ct = _ctypes()
        buf = ct.create_unicode_buffer(260)
        if ct.windll.shell32.SHGetFolderPathW(None, 26, None, 0, buf) == 0:
            return buf.value
    except Exception:
        pass
    return u''

def _client_prefs_path():
    """preferences.xml по пути самого клиента (BigWorld API WG/Lesta).
    Раньше путь собирался только из %APPDATA% через ctypes — в клиенте WG это
    давало «preferences.xml not found», хотя файл на месте."""
    try:
        p = BigWorld.wg_getPreferencesFilePath()
        if isinstance(p, str):
            p = p.decode('utf-8', 'ignore')
        if p:
            p = unicode(p).replace('/', '\\')
            if _isfile(p):
                return p
    except Exception:
        pass
    return None


def _find_preset_xml(preset_rel):
    for roots in ((), ('..',), ('..', '..')):
        p = _join(*(roots + preset_rel))
        if _isfile(p):
            return p
    return u''


def _load_preset_values(preset_rel):
    px = _find_preset_xml(preset_rel)
    if not px:
        return None
    try:
        ET = _et()
        root = ET.parse(px).getroot()
        rp = root.find('replayPrefs')
        if rp is None:
            return None
        vals = {}
        for tag in _REPLAY_TAGS:
            el = rp.find(tag)
            if el is not None and el.text:
                vals[tag] = el.text.strip()
        return vals if vals else None
    except Exception as ex:
        _log(u'preset load failed: ' + unicode(ex))
        return None


def _replay_text(replay, tag):
    if replay is None:
        return None
    el = replay.find(tag)
    if el is None or not el.text:
        return None
    return el.text.strip()


def _prefs_dir(prefs_path):
    p = unicode(prefs_path).replace('/', '\\')
    if '\\' in p:
        return p.rsplit('\\', 1)[0]
    return u''


def _marker_path(prefs_path):
    d = _prefs_dir(prefs_path)
    return _join(d, 'wormuzz_reticle_modpack_applied.txt') if d else u''


def _marker_exists(prefs_path):
    return _isfile(_marker_path(prefs_path))


def _write_marker(prefs_path):
    try:
        open(_marker_path(prefs_path), 'wb').write(b'1\n')
    except EnvironmentError:
        pass


def _matches_preset(replay, preset):
    for tag, val in preset.items():
        if _replay_text(replay, tag) != val:
            return False
    return True


def _apply_to_prefs(prefs_path, preset):
    ET = _et()
    tree = ET.parse(prefs_path)
    root = tree.getroot()
    scripts = root.find('scriptsPreferences')
    if scripts is None:
        scripts = ET.SubElement(root, 'scriptsPreferences')
    replay = scripts.find('replayPrefs')
    if replay is None:
        replay = ET.SubElement(scripts, 'replayPrefs')
    for tag, val in preset.items():
        el = replay.find(tag)
        if el is None:
            el = ET.SubElement(replay, tag)
        el.text = u' ' + val + u' '
    tmp = prefs_path + u'.wormuzz_reticle_tmp'
    tree.write(tmp, encoding='utf-8')
    try:
        open(tmp, 'rb').close()
        try:
            ct = _ctypes()
            k = ct.windll.kernel32
            k.MoveFileExW(tmp, prefs_path, 1)
        except Exception:
            data = open(tmp, 'rb').read()
            open(prefs_path, 'wb').write(data)
    except Exception as ex:
        _log(u'write failed: ' + unicode(ex))
        return False
    return True


def _try_apply_once():
    preset_rel, path_fn, label = _client_cfg()
    preset = _load_preset_values(preset_rel)
    if not preset:
        _log('skip (' + label + '): reticle preset xml not found')
        return
    prefs_path = _client_prefs_path()
    if not prefs_path:
        base = _appdata()
        if base:
            for p in path_fn(base):
                if _isfile(p):
                    prefs_path = p
                    break
    if not prefs_path:
        _log('skip (' + label + '): preferences.xml not found')
        return
    try:
        ET = _et()
        root = ET.parse(prefs_path).getroot()
        scripts = root.find('scriptsPreferences')
        replay = scripts.find('replayPrefs') if scripts is not None else None
        if _matches_preset(replay, preset):
            _write_marker(prefs_path)
            _log('skip (' + label + '): preset already applied')
            return
        if _marker_exists(prefs_path):
            _log('skip (' + label + '): user reticle customized after modpack apply')
            return
        # Только «голый» клиент (как ApplyReticlePresetIfNaked в установщике): свои
        # arcade/sniper у игрока не перетираем.
        if replay is not None and (replay.find('arcade') is not None or replay.find('sniper') is not None):
            _write_marker(prefs_path)
            _log('skip (' + label + '): user already has own reticle settings')
            return
        if _apply_to_prefs(prefs_path, preset):
            _write_marker(prefs_path)
            _log(u'applied (' + label + u') -> ' + prefs_path)
            _log('full client restart required (prefs load at startup; exit overwrites disk)')
    except Exception as ex:
        _log(u'apply error (' + label + u'): ' + unicode(ex))


def _take_hook_once():
    with _hook_once_lock:
        try:
            if getattr(BigWorld, _BW_HOOK_ONCE, False):
                return False
            setattr(BigWorld, _BW_HOOK_ONCE, True)
            return True
        except Exception:
            return True


_LESTA_MARKER = 'wormuzz_reticle_lesta_applied.txt'
_LESTA_EXTRA_TAGS = ('horStabilizationSnp', 'enableOpticalSnpEffect', 'increasedZoom', 'sniperZoom')
_LESTA_SYNC_TRIES = 60
_lesta_tries = [0]


def _lesta_prefs_path():
    try:
        p = BigWorld.getPreferencesFilePath()
        if isinstance(p, str):
            p = p.decode('utf-8', 'ignore')
        if p:
            p = unicode(p).replace('/', '\\')
            if _isfile(p):
                return p
    except Exception:
        pass
    base = _appdata()
    if base:
        for p in _client_cfg()[1](base):
            if _isfile(p):
                return p
    return None


def _load_lesta_preset(preset_rel):
    px = _find_preset_xml(preset_rel)
    if not px:
        return None
    try:
        rp = _et().parse(px).getroot().find('replayPrefs')
        if rp is None:
            return None
        vals = {}
        for tag in _REPLAY_TAGS + _LESTA_EXTRA_TAGS:
            el = rp.find(tag)
            if el is not None and el.text:
                vals[tag] = el.text.strip()
        return vals or None
    except Exception as ex:
        _log(u'preset load failed: ' + unicode(ex))
        return None


def _has_setting(core, tag):
    """Настройка есть в этом клиенте (для чужой Lesta getSetting даёт SettingAbstract, не None)."""
    indices = getattr(core.options, 'indices', None)
    if indices is not None:
        return tag in indices
    setting = core.options.getSetting(tag)
    return setting is not None and type(setting).__name__ != 'SettingAbstract'


def _decode_preset(preset):
    import base64
    import cPickle
    out = {}
    for tag, text in preset.items():
        try:
            out[tag] = cPickle.loads(base64.b64decode(text))
        except Exception as ex:
            _log(u'preset value %s unreadable: %s' % (tag, unicode(ex)))
    return out


def _same_value(want, got):
    if isinstance(want, dict):
        return isinstance(got, dict) and all(got.get(k) == v for k, v in want.items())
    if isinstance(want, bool) or isinstance(got, bool):
        return bool(want) == bool(got)
    return want == got


def _try_apply_lesta():
    """Мир танков: пресет через settingsCore после синхронизации с сервером, один раз."""
    from helpers import dependency
    from skeletons.account_helpers.settings_core import ISettingsCache, ISettingsCore
    core = dependency.instance(ISettingsCore)
    if not dependency.instance(ISettingsCache).isSynced():
        _lesta_tries[0] += 1
        if _lesta_tries[0] <= _LESTA_SYNC_TRIES:
            BigWorld.callback(1.0, _try_apply_lesta)
        else:
            _log('skip (Lesta): account settings not synced')
        return
    preset = _load_lesta_preset(_client_cfg()[0])
    if not preset:
        _log('skip (Lesta): reticle preset xml not found')
        return
    prefs_path = _lesta_prefs_path()
    if not prefs_path:
        _log('skip (Lesta): preferences.xml not found')
        return
    marker = _join(_prefs_dir(prefs_path), _LESTA_MARKER)
    want = {}
    for tag, val in _decode_preset(preset).items():
        try:
            if _has_setting(core, tag):
                want[tag] = val
        except Exception:
            pass  # armorFlashlight* в «Мире танков» нет
    if not want:
        _log('skip (Lesta): no preset settings in this client')
        return
    if all(_same_value(v, core.getSetting(k)) for k, v in want.items()):
        open(marker, 'wb').write(b'1\n')
        _log('skip (Lesta): preset already applied')
        return
    if _isfile(marker):
        _log('skip (Lesta): user reticle customized after modpack apply')
        return
    core.applySettings(want)
    core.confirmChanges(core.applyStorages(False))
    try:
        core.clearStorages()
    except Exception:
        pass
    BigWorld.savePreferences()
    bad = [k for k, v in want.items() if not _same_value(v, core.getSetting(k))]
    if bad:
        _log(u'apply (Lesta) incomplete: ' + u', '.join(sorted(bad)))
        return
    open(marker, 'wb').write(b'1\n')
    _log('applied (Lesta) via settings: ' + ', '.join(sorted(want)))


@registerEvent(Xvm, 'hangarInit')
def wormuzz_reticle_preset_hangar_init(self):
    global _armed  # pylint: disable=global-statement
    try:
        if not _take_hook_once():
            return
        if _armed:
            return
        _armed = True

        def _defer():
            try:
                if IS_WG:
                    _try_apply_once()
                else:
                    _try_apply_lesta()
            except Exception as ex:
                _log(u'deferred error: ' + unicode(ex))

        try:
            BigWorld.callback(3.5, _defer)
        except Exception:
            _defer()
    except Exception as ex:
        _log(u'hook error: ' + unicode(ex))
