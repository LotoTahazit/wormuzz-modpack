# -*- coding: utf-8 -*-
"""Уменьшение размера прицела без липкости (wormuZZ).

Замена ключевой фичи Pruszko DispersionReticle «reticle-size.multiplier»:
масштаб отображаемого круга сведения к реальному разбросу орудия
(фактор ~0.5814 — Jak_Attackka / StranikS_Scan / Pruszko).

НЕ трогает VehicleGunRotator / COLLIDE_DYNAMIC_AND_STATIC — прицел не
прилипает к рельефу сильнее ванили. Не копирует focused/hybrid/server
оверлеи Pruszko и не тащит Flash DispersionReticleFlash.swf.

0.1.1: второй круг танков с двойной стабилизацией (_DualAccMarkerController
переопределяет _getMarkerSize → dualAccSize) тоже уменьшаем, иначе круги
разного масштаба. Патчим только классы со СВОИМ _getMarkerSize — иначе
наследник умножил бы дважды. Арта (SPG-контроллеры) — без изменений.

0.1.2: клиент не рисует круг меньше aih_constants.GUN_MARKER_MIN_SIZE (32 px ×
масштаб интерфейса) — сведённый уменьшенный круг упирался в этот предел и выглядел
как ванильный. Предел уменьшаем в той же пропорции. Раз за бой в game.log —
фактический размер круга (с модом и как было бы без него).

0.1.3: «Мир танков» 1.46 — у Lesta нет _getMarkerSize: размер приходит в
_DefaultGunMarkerController.update(..., sizeVector=(size, idealSize), ...) и идёт через свой
фильтр. Оборачиваем только базовый update (DualAcc наследует его, SPG — свой).

Совместим с wormuzz.no_elevate и wormuzz.ballistic_reticle.
"""
from __future__ import print_function

import logging

_VERSION = '0.1.3'
_log = logging.getLogger('wormuzz.dispersion')

# Реальный визуальный разброс WG (см. Pruszko config comments)
_SIZE_MULT = 0.5814
_CLASS_NAMES = ('_DefaultGunMarkerController', '_DualAccMarkerController')
_LABELS = {'_DefaultGunMarkerController': 'main', '_DualAccMarkerController': 'dual-accuracy'}
_REPORT_AFTER = 15.0  # с первого кадра прицела в бою до строки в game.log

# {класс: оригинальный _getMarkerSize}
_originals = {}
_min_size = {}  # {'orig': ванильный GUN_MARKER_MIN_SIZE}
_reported = {}  # {(класс, id контроллера): время первого кадра или True}
_patched = False


def _info(msg):
    try:
        _log.info('[dispersion] ' + msg)
    except Exception:
        pass


def _report(self, name):
    """Раз за бой на контроллер: размер круга в пикселях (после прошлого кадра)."""
    key = (name, id(self))
    state = _reported.get(key)
    if state is True:
        return
    import BigWorld
    now = BigWorld.time()
    if state is None:
        if len(_reported) > 32:
            _reported.clear()
        _reported[key] = now
        return
    if now - state < _REPORT_AFTER:
        return
    _reported[key] = True
    px = getattr(self, '_DefaultGunMarkerController__currentSize', None)  # WG
    if px is None:
        px = getattr(self, '_DefaultGunMarkerController__curSize', None)  # Lesta (после фильтра)
    if px:
        _info('battle: %s circle %.0f px (vanilla %.0f px), min %.1f px' % (
            name, px, px / _SIZE_MULT, _current_min()))


def _make_wrapper(orig, name):
    def _wrapped_get_marker_size(self, gunMarkerInfo):
        size = orig(self, gunMarkerInfo)
        try:
            _report(self, name)
        except Exception:
            pass
        try:
            return size * _SIZE_MULT
        except Exception:
            return size
    _wrapped_get_marker_size.wormuzz_dispersion = True
    return _wrapped_get_marker_size


def _make_update_wrapper(orig):
    """Lesta 1.46: размер приходит в update(markerType, pos, direction, sizeVector=(size, idealSize), ...)."""
    def _wrapped_update(self, *args, **kw):
        try:
            if len(args) > 3:
                args = args[:3] + (_scaled(args[3]),) + args[4:]
            elif 'sizeVector' in kw:
                kw['sizeVector'] = _scaled(kw['sizeVector'])
        except Exception:
            pass
        try:
            _report(self, _LABELS.get(type(self).__name__, 'main'))
        except Exception:
            pass
        return orig(self, *args, **kw)
    _wrapped_update.wormuzz_dispersion = True
    return _wrapped_update


def _scaled(size_vector):
    return (size_vector[0] * _SIZE_MULT, size_vector[1] * _SIZE_MULT) + tuple(size_vector[2:])


def _current_min():
    try:
        import aih_constants
        return float(aih_constants.GUN_MARKER_MIN_SIZE)
    except Exception:
        return 0.0


def _patch_min_size():
    """Предел читается при создании маркера (_setupGunMarkerSizeLimits) — до боя успеваем."""
    try:
        import aih_constants
    except Exception:
        return
    if 'orig' not in _min_size:
        _min_size['orig'] = aih_constants.GUN_MARKER_MIN_SIZE
        aih_constants.GUN_MARKER_MIN_SIZE = _min_size['orig'] * _SIZE_MULT
        _info('min circle %.1f -> %.1f px' % (_min_size['orig'], aih_constants.GUN_MARKER_MIN_SIZE))


def _patch():
    global _patched
    if _patched:
        return True
    try:
        from AvatarInputHandler import gun_marker_ctrl
    except Exception as ex:
        _info('patch fail: %s' % ex)
        return False
    names = []
    default = getattr(gun_marker_ctrl, '_DefaultGunMarkerController', None)
    if default is not None and '_getMarkerSize' not in default.__dict__ and 'update' in default.__dict__:
        # Lesta: только базовый update — DualAcc его наследует (иначе уменьшили бы дважды), SPG — свой.
        orig = default.__dict__['update']
        if default not in _originals and not getattr(orig, 'wormuzz_dispersion', False):
            _originals[default] = ('update', orig)
            default.update = _make_update_wrapper(orig)
            names.append('_DefaultGunMarkerController.update')
    else:
        for name in _CLASS_NAMES:
            cls = getattr(gun_marker_ctrl, name, None)
            if cls is None or cls in _originals:
                continue
            orig = cls.__dict__.get('_getMarkerSize')
            if orig is None or getattr(orig, 'wormuzz_dispersion', False):
                continue
            _originals[cls] = ('_getMarkerSize', orig)
            cls._getMarkerSize = _make_wrapper(orig, _LABELS[name])
            names.append(name + '._getMarkerSize')
    _patched = bool(_originals)
    if names:
        _info('patched %s x%s' % ('/'.join(names), _SIZE_MULT))
    if _patched:
        _patch_min_size()
    return _patched


def _unpatch():
    global _patched
    for cls, (attr, orig) in _originals.items():
        try:
            if getattr(cls.__dict__.get(attr), 'wormuzz_dispersion', False):
                setattr(cls, attr, orig)
        except Exception:
            pass
    _originals.clear()
    if 'orig' in _min_size:
        try:
            import aih_constants
            aih_constants.GUN_MARKER_MIN_SIZE = _min_size.pop('orig')
        except Exception:
            pass
    _reported.clear()
    _patched = False


def init():
    _info('init v%s mult=%s (NO collide / NO stick)' % (_VERSION, _SIZE_MULT))
    if not _patch():
        import BigWorld
        BigWorld.callback(1.0, _patch)
        BigWorld.callback(3.0, _patch)


def fini():
    _unpatch()
    _info('fini')
