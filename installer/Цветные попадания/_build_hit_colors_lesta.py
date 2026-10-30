# -*- coding: utf-8 -*-
"""wormuzz.hit_colors.mtmod (Мир танков): цветные следы попаданий — схема как на WG.

Lesta рисует следы по-старому: scripts/item_defs/vehicles/common/damage_stickers.xml ->
maps/fx/damage_stickers/D_*_AM.dds (misc.pkg, DXT5 128x128, 8 mip). Префабов декалей нет.
Типы следов → текстуры (damage_stickers.xml, клиент 1.46):
  *_hole (пробитие): D_09, D_11, D_02, D_07, D_08; *_hole_APFSDS: D_14; *_hole_hc: D_6; *_hole_he: D_5
  *_ricochet (непробитие и рикошет — один след): D_12; *_ricochet_he (фугас без пробития): D_4
Поэтому на Lesta рикошет не отделить от непробития — оба зелёные.
Заменяет tv.protanki.damagestickers (те же файлы D_*): ставить что-то одно.

Python 3 + Pillow:  python _build_hit_colors_lesta.py [папка Мир танков]
"""
import glob
import io
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

from PIL import Image

GAME = sys.argv[1] if len(sys.argv) > 1 else r'C:\Games\Tanki'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'Lesta', 'mods', 'wormuzz.hit_colors.mtmod')
TEXCONV = os.path.join(HERE, '..', '.cache', 'tools', 'texconv.exe')
BASE = 'maps/fx/damage_stickers/'

# те же цвета, что у WG (_build_hit_colors_wg.py)
PEN, NONPEN, HE_NONPEN = (235, 35, 25), (40, 220, 50), (245, 245, 245)
TINTS = {
    'D_09_AM.dds': PEN, 'D_11_AM.dds': PEN,
    'D_02_AM.dds': PEN, 'D_07_AM.dds': PEN, 'D_08_AM.dds': PEN,
    'D_14_AM.dds': PEN, 'D_6_AM.dds': PEN, 'D_5_AM.dds': PEN,
    'D_12_AM.dds': NONPEN,
    'D_4_AM.dds': HE_NONPEN,
}
META = (b'<root><id>wormuzz.hit_colors</id><version>1.0.0</version>'
        b'<name>wormuZZ hit colors</name>'
        b'<description>Lesta: pen red, nonpen/ricochet green, HE nonpen white; textures only (legacy D_* stickers)</description></root>')


def tint(im, rgb):
    r, g, b, a = im.convert('RGBA').split()
    lum = Image.merge('RGB', (r, g, b)).convert('L').point(lambda v: min(255, 115 + v * 2))
    return Image.merge('RGBA', [lum.point(lambda v, c=c: v * c // 255) for c in rgb] + [a])


def dds_info(data):
    h, w = struct.unpack_from('<II', data, 12)
    return w, h, struct.unpack_from('<I', data, 28)[0], bytes(data[84:88])


def dxt5(im, tmp, mips):
    png = os.path.join(tmp, 'in.png')
    im.save(png)
    subprocess.check_call([TEXCONV, '-nologo', '-y', '-f', 'BC3_UNORM', '-m', str(mips),
                           '--ignore-srgb', '-sepalpha', '-o', tmp, png], stdout=subprocess.DEVNULL)
    with open(os.path.join(tmp, 'in.dds'), 'rb') as f:
        return f.read()


def main():
    pkgs = [zipfile.ZipFile(p) for p in sorted(glob.glob(os.path.join(GAME, 'res', 'packages', '*.pkg')))]

    def read(name):
        for z in pkgs:
            if name in z.NameToInfo:
                return z.read(name)
        raise SystemExit('not in client: ' + name)
    tmp = tempfile.mkdtemp(prefix='wormuzz_hits_lesta_')
    files = {}
    try:
        for name, rgb in sorted(TINTS.items()):
            src = read(BASE + name)
            im = Image.open(io.BytesIO(src))
            im.load()
            out = dxt5(tint(im, rgb), tmp, dds_info(src)[2])
            if dds_info(out) != dds_info(src):
                raise SystemExit('format mismatch %s: %s != %s' % (name, dds_info(out), dds_info(src)))
            files['res/' + BASE + name] = out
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
