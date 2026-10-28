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

Совместим с wormuzz.no_elevate и wormuzz.ballistic_reticle.
"""
from __future__ import print_function

import logging

_VERSION = '0.1.1'
_log = logging.getLogger('wormuzz.dispersion')

# Реальный визуальный разброс WG (см. Pruszko config comments)
_SIZE_MULT = 0.5814
_CLASS_NAMES = ('_DefaultGunMarkerController', '_DualAccMarkerController')

# {класс: оригинальный _getMarkerSize}
_originals = {}
_patched = False


def _info(msg):
    try:
        _log.info('[dispersion] ' + msg)
    except Exception:
        pass


def _make_wrapper(orig):
    def _wrapped_get_marker_size(self, gunMarkerInfo):
        size = orig(self, gunMarkerInfo)
        try:
            return size * _SIZE_MULT
        except Exception:
            return size
    _wrapped_get_marker_size.wormuzz_dispersion = True
    return _wrapped_get_marker_size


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
    for name in _CLASS_NAMES:
        cls = getattr(gun_marker_ctrl, name, None)
        if cls is None or cls in _originals:
            continue
        orig = cls.__dict__.get('_getMarkerSize')
        if orig is None or getattr(orig, 'wormuzz_dispersion', False):
            continue
        _originals[cls] = orig
        cls._getMarkerSize = _make_wrapper(orig)
        names.append(name)
    _patched = bool(_originals)
    if names:
        _info('patched %s._getMarkerSize x%s' % ('/'.join(names), _SIZE_MULT))
    return _patched


def _unpatch():
    global _patched
    for cls, orig in _originals.items():
        try:
            if getattr(cls.__dict__.get('_getMarkerSize'), 'wormuzz_dispersion', False):
                cls._getMarkerSize = orig
        except Exception:
            pass
    _originals.clear()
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
