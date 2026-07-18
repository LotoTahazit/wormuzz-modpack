# -*- coding: utf-8 -*-
"""Stage 0D.2 — effective dispersion API location / factor / DualAccuracy."""
from __future__ import print_function
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import stage0d as s0d


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def test_api_missing():
    r = s0d.build_effective_dispersion_result(None, api_source=None)
    _assert(r[u'effective'] is None, 'none')
    _assert(r[u'effective_reason'] == u'getClientShotDispersion_missing', 'reason')
    _assert(r[u'comparison'] == u'base_only', 'cmp')
    print('OK: api_missing')


def test_float_factor():
    f, meta = s0d.resolve_shot_dispersion_factor(1.05)
    _assert(abs(f - 1.05) < 1e-9 and meta == u'scalar', 'float')
    print('OK: float_factor')


def test_list_tuple_factor():
    f, meta = s0d.resolve_shot_dispersion_factor([0.92, 0.0])
    _assert(abs(f - 0.92) < 1e-9 and meta == u'sequence_index0', 'list')
    f2, meta2 = s0d.resolve_shot_dispersion_factor((0.88, 0.0))
    _assert(abs(f2 - 0.88) < 1e-9 and meta2 == u'sequence_index0', 'tuple')
    print('OK: list_tuple_factor')


def test_generator_single():
    def gen():
        yield 0.0038
    angle = s0d.pick_dispersion_angle_from_client_values(gen())
    _assert(abs(angle - 0.0038) < 1e-9, 'single')
    print('OK: generator_single')


def test_generator_multi_dual():
    def gen():
        yield 0.01
        yield 0.0038
    angle = s0d.pick_dispersion_angle_from_client_values(gen(), gun_tags=(u'dualAccuracy',))
    _assert(abs(angle - 0.0038) < 1e-9, 'dual std')
    print('OK: generator_multi_dual')


def test_dual_accuracy_and_twin():
    # afterShot, standard, siege → standard at index 1
    vals = (0.012, 0.0038, 0.0045)
    angle = s0d.pick_dispersion_angle_from_client_values(vals, gun_tags=(u'dualAccuracy', u'twinGun'))
    _assert(abs(angle - 0.0038) < 1e-9, 'std not siege')
    # twinGun only: standard, siege → index 0
    angle2 = s0d.pick_dispersion_angle_from_client_values((0.0038, 0.0045), gun_tags=(u'twinGun',))
    _assert(abs(angle2 - 0.0038) < 1e-9, 'twin std')
    print('OK: dual_accuracy')


def test_api_exception():
    r = s0d.build_effective_dispersion_result(
        None, api_source=u'functions.getClientShotDispersion',
        api_error=u'exception:TypeError',
    )
    _assert(r[u'effective'] is None, 'none')
    _assert(u'exception:' in r[u'effective_reason'], 'ex')
    print('OK: api_exception')


def test_zero_not_unknown():
    r = s0d.build_effective_dispersion_result((0.0,), api_source=u'functions.getClientShotDispersion')
    _assert(r[u'effective'] == 0.0, 'zero')
    _assert(r[u'effective_reason'] == u'ok', 'ok')
    _assert(r[u'comparison'] == u'confirmed', 'cmp')
    print('OK: zero_ok')


def test_no_base_substitute():
    r = s0d.build_effective_dispersion_result(None, api_source=None)
    _assert(r[u'effective'] is None, 'no base copy')
    f = s0d.build_param_field(u'dispersion', base=0.38, effective=r[u'effective'], status=u'MIXED')
    _assert(f[u'effective'] is None and f[u'base'] == 0.38, 'separate')
    print('OK: no_base_substitute')


def test_confirmed_units():
    r = s0d.build_effective_dispersion_result((0.0038,), api_source=u'x')
    _assert(abs(r[u'effective'] - 0.38) < 1e-6, 'm100')
    _assert(r[u'effective_unit'] == u'm_per_100m', 'unit')
    _assert(r[u'effective'] < 10.0, 'not_double_x100')
    print('OK: units')


def test_inventory_format():
    line = s0d.format_dispersion_api_inventory({
        u'items.utils.getClientShotDispersion': False,
        u'gui.shared.items_parameters.functions.getClientShotDispersion': True,
        u'items.utils.getReloadTime': True,
        u'items.utils.getGunAimingTime': True,
        u'gui.shared.items_parameters.functions.getVehicleFactors': True,
    })
    _assert(line.startswith(u'dispersion_api_inventory '), 'prefix')
    _assert(u'items.utils.getClientShotDispersion=no' in line, 'utils no')
    _assert(u'functions.getClientShotDispersion=yes' in line, 'fn yes')
    print('OK: inventory')


def test_module_constants():
    _assert(s0d.DISPERSION_API_MODULE == u'gui.shared.items_parameters.functions', 'mod')
    _assert(u'functions.getClientShotDispersion' in s0d.DISPERSION_EFFECTIVE_FORMULA, 'formula')
    print('OK: constants')


def test_mod_looks_up_functions():
    mod = os.path.join(
        ROOT, 'src', 'res', 'scripts', 'client', 'gui', 'mods',
        'mod_wormuzz_tank_advisor_probe.py',
    )
    src = open(mod, 'rb').read()
    _assert(b'gui.shared.items_parameters import functions' in src, 'import')
    _assert(b'getClientShotDispersion' in src, 'name')
    print('OK: mod_lookup')


def main():
    test_api_missing()
    test_float_factor()
    test_list_tuple_factor()
    test_generator_single()
    test_generator_multi_dual()
    test_dual_accuracy_and_twin()
    test_api_exception()
    test_zero_not_unknown()
    test_no_base_substitute()
    test_confirmed_units()
    test_inventory_format()
    test_module_constants()
    test_mod_looks_up_functions()
    print('=== stage 0D.2 tests passed ===')
    return 0


if __name__ == '__main__':
    sys.exit(main())
