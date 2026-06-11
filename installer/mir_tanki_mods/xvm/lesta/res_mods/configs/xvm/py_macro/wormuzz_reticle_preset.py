# -*- coding: utf-8 -*-
"""Пресет прицела в preferences.xml, только если клиент «голый» (нет arcade/sniper).

WG: reticle_preset_wg.xml → %AppData%\\Wargaming.net\\…
Lesta (Мир танков): reticle_preset_lesta.xml → %AppData%\\Lesta\\MirTankov\\…
Общие ключи replayPrefs — одинаковые значения; Lesta-only допишем отдельно при появлении эталона.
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


def _appdata():
    try:
        import os
        p = os.environ.get('APPDATA') or os.environ.get('AppData')
        if p:
            return unicode(p)
    except Exception:
        pass
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 26, None, 0, buf) == 0:
            return buf.value
    except Exception:
        pass
    return u''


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
        import xml.etree.ElementTree as ET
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
    import xml.etree.ElementTree as ET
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
            import ctypes
            k = ctypes.windll.kernel32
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
    base = _appdata()
    prefs_path = None
    if base:
        for p in path_fn(base):
            if _isfile(p):
                prefs_path = p
                break
    if not prefs_path:
        _log('skip (' + label + '): preferences.xml not found')
        return
    try:
        import xml.etree.ElementTree as ET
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
                _try_apply_once()
            except Exception as ex:
                _log(u'deferred error: ' + unicode(ex))

        try:
            BigWorld.callback(3.5, _defer)
        except Exception:
            _defer()
    except Exception as ex:
        _log(u'hook error: ' + unicode(ex))
