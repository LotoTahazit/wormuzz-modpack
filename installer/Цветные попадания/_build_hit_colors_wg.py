# -*- coding: utf-8 -*-
"""wormuzz.hit_colors.wotmod (WG): цветные следы попаданий.

WG рисует следы через content/DecalsPrefabs/armor_hit_decal_*.prefab ->
maps/fx/damage_stickers/<AP|APCR|HE|HEAT>/*_AM.dds (particles.pkg).
Старые D_*_AM.dds (tv.protanki.damagestickers) этим клиентом не используются.
Атлас декалей принимает только BC7 исходного размера ("wrong format ... should be BC7"),
поэтому кодируем texconv (Microsoft DirectXTex): BC7_UNORM, полная цепочка mip.
1.5.0: префабы НЕ подменяем. Цветные слои (AP/APCR/HE/HEAT *_AM) в префабах
не ограничены «Качеством эффектов» — гейт стоит только на фоне/копоти, цвету
не нужен. Переписанный гейт (Equal(enum, enum)) лишь рисковал сломать загрузку
префаба (= нет следа вообще). + диагностика mod_wormuzz_hit_colors.pyc в game.log:
подменилась ли текстура в VFS, включены ли префаб-эффекты, каким путём рисуется
каждый след (prefab → этот мод, legacy D_* → tv.protanki.damagestickers).

Python 3 + Pillow:  python _build_hit_colors_wg.py [папка World_of_Tanks]
"""
import glob
import hashlib
import io
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

from PIL import Image

GAME = sys.argv[1] if len(sys.argv) > 1 else r'C:\Games\World_of_Tanks_EU'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'WG', 'mods', '2.4.0.1', 'wormuzz.hit_colors.wotmod')
TEXCONV = os.path.join(HERE, '..', '.cache', 'tools', 'texconv.exe')
BASE = 'maps/fx/damage_stickers/'

PEN, NONPEN, HE_NONPEN, RICOCHET = (235, 35, 25), (40, 220, 50), (245, 245, 245), (40, 170, 255)
TINTS = {
    'AP/AP_flat_1/AP_flat_1_AM.dds': PEN,
    'AP/AP_angled_1/AP_angled_1_AM.dds': PEN,
    'APCR/APCR_flat/APCR_flat_AM.dds': PEN,
    'HEAT/HEAT_flat_1_hit_mark/HEAT_flat_1_hit_mark_AM.dds': PEN,
    'HEAT/HEAT_angled_hit_mark/HEAT_angled_hit_mark_AM.dds': PEN,
    'AP/AP_flat_nonpen/AP_flat_nonpen_AM.dds': NONPEN,
    'AP/AP_angled_nonpen/AP_angled_nonpen_AM.dds': NONPEN,
    'HEAT/HEAT_flat_2_hit_mark_nonpen/HEAT_flat_2_hit_mark_nonpen_AM.dds': NONPEN,
    'HEAT/HEAT_angled_hit_mark_nonpen/HEAT_angled_hit_mark_nonpen_AM.dds': NONPEN,
    'HE/HE_flat_nonpen/HE_flat_nonpen_AM.dds': HE_NONPEN,
    'HE/HE_angled_nonpen/HE_angled_nonpen_AM.dds': HE_NONPEN,
    'AP/AP_ricochet/AP_ricochet_AM.dds': RICOCHET,
}
DIAG_SRC = os.path.join(HERE, 'src', 'mod_wormuzz_hit_colors.py')
DIAG_PYC = 'res/scripts/client/gui/mods/mod_wormuzz_hit_colors.pyc'
PY27 = os.path.join(HERE, '..', '.cache', 'py27', 'tools', 'python.exe')
ALBEDO_PROBE = 'AP/AP_flat_1/AP_flat_1_AM.dds'
LEGACY_WOTMOD = os.path.join(HERE, 'WG', 'mods', '2.4.0.1', 'tv.protanki.damagestickers.wotmod')
META = (b'<root><id>wormuzz.hit_colors</id><version>1.5.0</version>'
        b'<name>wormuZZ hit colors</name>'
        b'<description>pen red, nonpen green, HE white, ricochet blue; textures only + game.log diagnostics</description></root>')


def ungate(o):
    if isinstance(o, list):
        return sum(ungate(v) for v in o)
    if not isinstance(o, dict):
        return 0
    arg0 = o.get('arg0/expression')
    if isinstance(arg0, dict) and arg0.get('__cvalue__', {}).get('variable/variableName') == 'system/particleQuality':
        o['arg0/expression'] = o['arg1/expression']
        return 1
    return sum(ungate(v) for v in o.values())


def tint(im, rgb):
    r, g, b, a = im.convert('RGBA').split()
    lum = Image.merge('RGB', (r, g, b)).convert('L').point(lambda v: min(255, 115 + v * 2))
    return Image.merge('RGBA', [lum.point(lambda v, c=c: v * c // 255) for c in rgb] + [a])


def dds_info(data):
    h, w = struct.unpack_from('<II', data, 12)
    return w, h, struct.unpack_from('<I', data, 28)[0], struct.unpack_from('<I', data, 128)[0]


def bc7(im, tmp):
    png = os.path.join(tmp, 'in.png')
    im.save(png)
    subprocess.check_call([TEXCONV, '-nologo', '-y', '-f', 'BC7_UNORM', '-m', '0', '-dx10',
                           '--ignore-srgb', '-sepalpha', '-o', tmp, png], stdout=subprocess.DEVNULL)
    with open(os.path.join(tmp, 'in.dds'), 'rb') as f:
        return f.read()


def diag_pyc(albedo_bytes, tmp):
    """Диагностика: md5 наших файлов вшиваем, компилируем Python 2.7 (клиент WG)."""
    with zipfile.ZipFile(LEGACY_WOTMOD) as z:
        legacy = z.read('res/' + BASE + 'D_02_AM.dds')
    src = open(DIAG_SRC, 'rb').read().decode('utf-8')
    src = (src.replace('__ALBEDO_PATH__', BASE + ALBEDO_PROBE)
              .replace('__ALBEDO_MD5__', hashlib.md5(albedo_bytes).hexdigest())
              .replace('__LEGACY_MD5__', hashlib.md5(legacy).hexdigest()))
    py = os.path.join(tmp, 'mod_wormuzz_hit_colors.py')
    pyc = py + 'c'
    open(py, 'wb').write(src.encode('utf-8'))
    subprocess.check_call([PY27, '-c', 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)',
                           py, pyc])
    return open(pyc, 'rb').read()


def main():
    # 2.4.1.0+: particles.pkg разбит на particles-part1/part2
    pkgs = [zipfile.ZipFile(p) for p in sorted(glob.glob(os.path.join(GAME, 'res', 'packages', 'particles*.pkg')))
            if not p.endswith('_hd.pkg')]
    read = lambda name: next(z for z in pkgs if name in z.NameToInfo).read(name)
    tmp = tempfile.mkdtemp(prefix='wormuzz_hits_')
    files = {}
    try:
        for rel, rgb in sorted(TINTS.items()):
            src = read(BASE + rel)
            im = Image.open(io.BytesIO(src))
            im.load()
            out = bc7(tint(im, rgb), tmp)
            if dds_info(out) != dds_info(src):
                raise SystemExit('format mismatch %s: %s != %s' % (rel, dds_info(out), dds_info(src)))
            files['res/' + BASE + rel] = out
        files[DIAG_PYC] = diag_pyc(files['res/' + BASE + ALBEDO_PROBE], tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    dirs = set()
    for path in files:
        parts = path.split('/')[:-1]
        dirs.update('/'.join(parts[:i]) + '/' for i in range(1, len(parts) + 1))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_STORED) as z:
        z.writestr('meta.xml', META)
        for d in sorted(dirs):
            z.writestr(d, b'')
        for path in sorted(files):
            z.writestr(path, files[path])
    print('OK: %s (%d files, %d bytes)' % (OUT, len(files), os.path.getsize(OUT)))


if __name__ == '__main__':
    main()
