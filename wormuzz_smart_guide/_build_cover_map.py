# -*- coding: utf-8 -*-
"""Кусты из space.bin клиентов (секции SpTr + BWST) → src/res/configs/wormuzz/cover_map.json.

Сетка CELL м в мировых координатах; клетка = укрытие, если в ней >= MIN_BUSH кустов.
Перезапускать после патча карт: python wormuzz_smart_guide/_build_cover_map.py
"""
import base64, glob, json, os, re, struct, zipfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(HERE, 'src', 'res', 'configs', 'wormuzz')
# геометрия карт у клиентов расходится (airfield/dday/czech ~2% совпадения) → свой файл на клиент
CLIENTS = ((r'C:\Games\World_of_Tanks_EU', 'cover_map.json'), (r'C:\Games\Tanki', 'cover_map_lesta.json'))
CELL, MIN_BUSH = 10.0, 2
BUSH = re.compile(r'bush|hawthorn|reed|hedge_|thicket|cedarelfin|pine_young|juniper|lycium'
                  r'|snakeweed|scaevola|aucuba|rhododendron|camellia|bamboo|sugar_cane', re.I)


def _sections(d):
    out = {}
    for i in range(struct.unpack_from('<I', d, 20)[0]):
        o = 24 + i * 24
        _, off, ln = struct.unpack_from('<IQQ', d, o + 4)
        out[d[o:o + 4]] = d[off:off + ln]
    return out


def _bushes(d):
    s = _sections(d)
    st, sp = s.get(b'BWST'), s.get(b'SpTr')
    if not st or not sp:
        return []
    rs, n = struct.unpack_from('<II', st, 0)
    base = 8 + rs * n + 4
    names = {}
    for i in range(n):
        k, off, ln = struct.unpack_from('<III', st, 8 + i * rs)
        names[k] = st[base + off:base + off + ln].decode('latin1')
    rs, n = struct.unpack_from('<II', sp, 0)
    out = []
    for i in range(n):
        r = 8 + i * rs
        name = names.get(struct.unpack_from('<I', sp, r + 64)[0], '')
        if BUSH.search(name) and 'flower' not in name.lower():
            out.append(struct.unpack_from('<fff', sp, r + 48))
    return out


def _grid(pts):
    cnt = {}
    for x, _, z in pts:
        k = (int((x // CELL)), int((z // CELL)))
        cnt[k] = cnt.get(k, 0) + 1
    cells = [k for k, v in cnt.items() if v >= MIN_BUSH]
    if not cells:
        return None
    x0, z0 = min(c[0] for c in cells), min(c[1] for c in cells)
    w, h = max(c[0] for c in cells) - x0 + 1, max(c[1] for c in cells) - z0 + 1
    bits = bytearray((w * h + 7) // 8)
    for cx, cz in cells:
        i = (cz - z0) * w + (cx - x0)
        bits[i >> 3] |= 1 << (i & 7)
    return [int(x0 * CELL), int(z0 * CELL), w, h,
            base64.b64encode(zlib.compress(bytes(bits), 9)).decode('ascii')]


def main():
    for client, name in CLIENTS:
        _build(client, os.path.join(CFG, name))


def _build(client, out):
    maps = {}
    for pk in sorted(glob.glob(os.path.join(client, 'res', 'packages', '*.pkg'))):
        try:
            z = zipfile.ZipFile(pk)
        except Exception:
            continue
        for n in z.namelist():
            parts = n.split('/')
            if len(parts) == 3 and parts[0] == 'spaces' and parts[2] == 'space.bin' \
                    and parts[1] not in maps:
                g = _grid(_bushes(z.read(n)))
                if g:
                    maps[parts[1]] = g
    doc = {'_doc': 'cells %dm, >=%d bushes; _build_cover_map.py' % (CELL, MIN_BUSH),
           'cell': int(CELL), 'maps': maps}
    with open(out, 'w') as f:
        json.dump(doc, f, sort_keys=True, separators=(',', ':'))
    print('cover_map: %d spaces, %d bytes -> %s' % (len(maps), os.path.getsize(out), out))


if __name__ == '__main__':
    main()
