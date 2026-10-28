# -*- coding: utf-8 -*-
"""Цветные следы попаданий (WG, py2.7) — диагностика в game.log. wormuZZ.

Сам мод — только перекрашенные текстуры. Этот скрипт ничего не рисует и
не меняет: пишет в лог, почему следы цветные или нет.

  [hit_colors] vX vfs albedo=MOD|VANILLA|MISSING legacy=MOD|VANILLA|MISSING
      — какие текстуры реально отдаёт файловая система игры (подмена модом
        или ванильные из пакетов);
  [hit_colors] battle prefabEffects=True|False
      — сервер/режим включили префаб-следы (иначе клиент рисует старые D_*);
  [hit_colors] sticker path=prefab|legacy hit=... shell=...
      — каким путём клиент рисует след (первые _DETAIL_PER_BATTLE за бой);
  [hit_colors] summary prefab=N legacy=M
      — итог за бой.

prefab → цвет от wormuzz.hit_colors (maps/fx/damage_stickers/<AP|APCR|HE|HEAT>);
legacy → цвет от tv.protanki.damagestickers (D_*_AM.dds).
"""
from __future__ import print_function

import hashlib
import logging

_VERSION = '1.5.0'
_log = logging.getLogger('wormuzz.hit_colors')
_DETAIL_PER_BATTLE = 6

# Заполняет _build_hit_colors_wg.py (md5 файлов, которые кладут моды).
_ALBEDO_PATH = '__ALBEDO_PATH__'
_ALBEDO_MD5 = '__ALBEDO_MD5__'
_LEGACY_PATH = 'maps/fx/damage_stickers/D_02_AM.dds'
_LEGACY_MD5 = '__LEGACY_MD5__'

_HIT_NAMES = {0: 'pierced_no_damage', 1: 'ricochet', 2: 'final_ricochet', 3: 'not_pierced',
              4: 'pierced', 5: 'critical', 6: 'pierced_device', 15: 'invalid'}

_orig_add = None
_stats = {'prefab': 0, 'legacy': 0, 'unknown': 0, 'shown': 0, 'battle_logged': False}


def _info(msg):
    try:
        _log.info('[hit_colors] ' + msg)
    except Exception:
        pass


def _vfs_state(path, expected_md5):
    try:
        import ResMgr
        if not ResMgr.isFile(path):
            return 'MISSING'
        sec = ResMgr.openSection(path)
        data = sec.asBinary if sec is not None else None
        if not data:
            return 'MISSING'
        if not expected_md5 or expected_md5.startswith('__'):
            return 'UNKNOWN'
        return 'MOD' if hashlib.md5(data).hexdigest() == expected_md5 else 'VANILLA'
    except Exception as ex:
        return 'ERR:%s' % ex


def _prefab_effects_enabled():
    try:
        from helpers import prefab_effects
        return bool(getattr(prefab_effects, '_cachedPrefabEffectsAvailable', None))
    except Exception:
        return None


def _classify(prefab_eff_index, hit_type):
    try:
        from helpers.prefab_effects import resolveDamageStickerPrefab
        from items.components.component_constants import INVALID_EFFECT_INDEX
        from constants import VEHICLE_HIT_EFFECT
        idx, ht = resolveDamageStickerPrefab(prefab_eff_index, hit_type)
        if idx != INVALID_EFFECT_INDEX and ht != VEHICLE_HIT_EFFECT.INVALID:
            return 'prefab'
        return 'legacy'
    except Exception:
        return 'unknown'


def _wrapped_add(self, code, stickerID, prefabEffIndex, data, *args, **kw):
    try:
        if not _stats['battle_logged']:
            _stats['battle_logged'] = True
            _info('battle prefabEffects=%s' % _prefab_effects_enabled())
        path = _classify(prefabEffIndex, getattr(data, 'hitType', None))
        _stats[path] = _stats.get(path, 0) + 1
        if _stats['shown'] < _DETAIL_PER_BATTLE:
            _stats['shown'] += 1
            hit = getattr(data, 'hitType', None)
            _info('sticker path=%s hit=%s shell=%s prefabIdx=%s' % (
                path, _HIT_NAMES.get(hit, hit), getattr(data, 'shellType', None), prefabEffIndex))
    except Exception:
        pass
    return _orig_add(self, code, stickerID, prefabEffIndex, data, *args, **kw)


def _patch():
    global _orig_add
    if _orig_add is not None:
        return True
    try:
        from VehicleStickers import VehicleStickers
        cur = VehicleStickers.__dict__.get('addDamageSticker')
        if cur is None:
            _info('patch skip: VehicleStickers.addDamageSticker not found')
            return False
        _orig_add = cur
        VehicleStickers.addDamageSticker = _wrapped_add
        return True
    except Exception as ex:
        _info('patch fail: %s' % ex)
        return False


def _on_battle_end(*_a, **_k):
    if _stats['prefab'] or _stats['legacy'] or _stats['unknown']:
        _info('summary prefab=%d legacy=%d unknown=%d prefabEffects=%s' % (
            _stats['prefab'], _stats['legacy'], _stats['unknown'], _prefab_effects_enabled()))
    _stats.update(prefab=0, legacy=0, unknown=0, shown=0, battle_logged=False)


def init():
    _info('v%s vfs albedo=%s legacy=%s' % (
        _VERSION, _vfs_state(_ALBEDO_PATH, _ALBEDO_MD5), _vfs_state(_LEGACY_PATH, _LEGACY_MD5)))
    _patch()
    try:
        from PlayerEvents import g_playerEvents
        g_playerEvents.onAvatarBecomeNonPlayer += _on_battle_end
    except Exception as ex:
        _info('subscribe fail: %s' % ex)


def fini():
    global _orig_add
    if _orig_add is not None:
        try:
            from VehicleStickers import VehicleStickers
            if VehicleStickers.__dict__.get('addDamageSticker') is _wrapped_add:
                VehicleStickers.addDamageSticker = _orig_add
        except Exception:
            pass
        _orig_add = None
