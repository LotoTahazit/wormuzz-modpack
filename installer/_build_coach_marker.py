# -*- coding: utf-8 -*-
"""Метка Smart Coach — голубой флаг (FLAG_POINT), отличимый от пингов союзников.

Берёт из клиента gui/flash/minimapEntriesLibrary.swf (флаг на миникарте, FlagPointEntryUI) и
gui/flash/battleStaticMarkers.swf (флаг над землёй, FlagMarkerUI), перекрашивает их растры и
кладёт оба SWF в wormuzz.coach_marker.(wotmod|mtmod). Пересобирать после каждого патча клиента.

У 3D-флага общие с «Внимание на точку» (AttentionMarkerUI / IconStatesUI) свечения НЕ трогаем:
иначе посинеют и пинги союзников. Красим только столб и сам флажок.

Ещё вспышка «враг обнаружен» (firstEnemy / enemySPG — FirstTarget*) — ею мигает прострел
(clear_shot, WG и Мир танков). Красная она один в один «Поддержите огнём» союзника (Attack — свои
растры, не трогаем). Поэтому пакет ставится и с компонентом прострела.
"""
import re
import glob
import io
import os
import struct
import sys
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SWF = 'gui/flash/minimapEntriesLibrary.swf'
# (SWF, [(регэксп символа, усиление альфы, только WG)], символы, чьи растры не трогать)
SWFS = (
    (SWF, ((r'^FlagPointEntryUI$', 1.5, False),
           (r'\.FirstTarget_\d+$', 1.2, False),
           (r'\.FirstTargetSPG_\d+$', 1.2, False)), ()),
    ('gui/flash/battleStaticMarkers.swf', ((r'^FlagMarkerUI$', 1.0, False),),
     ('AttentionMarkerUI', 'IconStatesUI')),
)
TINT = (0x33, 0xDD, 0xFF)
TARGETS = (
    (r'C:\Games\World_of_Tanks_EU', os.path.join(HERE, 'wormuzz.coach_marker.wotmod')),
    (r'C:\Games\Tanki', os.path.join(HERE, 'mir_tanki_mods', 'smart_guide', 'mods', 'payload', 'wormuzz.coach_marker.mtmod')),
)
META = u"""<root>
\t<id>wormuzz.coach_marker</id>
\t<version>1.0.0</version>
\t<name>wormuZZ Smart Coach marker</name>
\t<author>wormuZZ</author>
\t<description>Голубые метки wormuZZ: флаг Smart Coach на миникарте и над землёй, вспышка прострела (client %s)</description>
</root>
"""


class Bits(object):
    def __init__(self, b, p):
        self.b, self.p, self.bit = b, p, 0

    def read(self, n):
        v = 0
        for _ in range(n):
            byte = bytearray(self.b[self.p:self.p + 1])[0]
            v = (v << 1) | ((byte >> (7 - self.bit)) & 1)
            self.bit += 1
            if self.bit == 8:
                self.bit, self.p = 0, self.p + 1
        return v

    def align(self):
        if self.bit:
            self.bit, self.p = 0, self.p + 1
        return self.p


def skip_rect(b, p):
    r = Bits(b, p)
    n = r.read(5)
    r.read(4 * n)
    return r.align()


def skip_matrix(b, p):
    r = Bits(b, p)
    for _ in range(2):
        if r.read(1):
            n = r.read(5)
            r.read(2 * n)
    n = r.read(5)
    r.read(2 * n)
    return r.align()


def tags(buf, p, end):
    while p < end:
        h, = struct.unpack_from('<H', buf, p)
        start, p = p, p + 2
        code, ln = h >> 6, h & 0x3f
        if ln == 0x3f:
            ln, = struct.unpack_from('<I', buf, p)
            p += 4
        yield code, buf[p:p + ln], buf[start:p + ln]
        p += ln
        if code == 0:
            break


def shape_bitmaps(code, b):
    p = skip_rect(b, 2)
    if code == 83:
        p = skip_rect(b, p) + 1
    cnt = bytearray(b[p:p + 1])[0]
    p += 1
    if cnt == 0xff:
        cnt, = struct.unpack_from('<H', b, p)
        p += 2
    out = []
    for _ in range(cnt):
        t = bytearray(b[p:p + 1])[0]
        p += 1
        if t == 0:
            p += 4 if code in (32, 83) else 3
        elif 0x40 <= t <= 0x43:
            bid, = struct.unpack_from('<H', b, p)
            p = skip_matrix(b, p + 2)
            if bid != 0xffff:
                out.append(bid)
        else:
            break
    return out


def recolor(b, boost=1.5):
    cid, fmt, w, h = struct.unpack_from('<HBHH', b, 0)
    if fmt != 5:
        raise ValueError('bitmap %d format %d' % (cid, fmt))
    px = bytearray(zlib.decompress(b[7:]))
    for i in range(0, len(px), 4):
        a = px[i]
        if not a:
            continue
        rgb = [min(255, c * 255 // a) for c in px[i + 1:i + 4]]
        lum, white = (max(rgb) / 255.0) ** 0.5, min(rgb) / 255.0
        px[i] = a = min(255, int(a * boost))
        for k in range(3):
            c = (TINT[k] + (255 - TINT[k]) * white * white) * lum
            px[i + 1 + k] = int(c * a / 255)
    return struct.pack('<HBHH', cid, fmt, w, h) + zlib.compress(bytes(px), 9)


def _client_swf(game, swf):
    pkgs = sorted(glob.glob(os.path.join(game, 'res', 'packages', 'gui*.pkg')))
    return next(zipfile.ZipFile(p).read(swf) for p in pkgs if swf in zipfile.ZipFile(p).NameToInfo)


def recolor_swf(raw, specs, avoid=()):
    """SWF с перекрашенными растрами символов specs [(регэксп, усиление)] (кроме общих с avoid) -> (swf, ids)."""
    body = zlib.decompress(raw[8:]) if raw[:3] == b'CWS' else raw[8:]
    d = raw[:8] + body
    pos = skip_rect(d, 8) + 4
    names, shapes, sprites, lossless = {}, {}, {}, set()
    for code, b, _ in tags(d, pos, len(d)):
        if code == 76:
            n, = struct.unpack_from('<H', b, 0)
            q = 2
            for _ in range(n):
                cid, = struct.unpack_from('<H', b, q)
                e = b.index(b'\0', q + 2)
                names[b[q + 2:e].decode('latin1')] = cid
                q = e + 1
        elif code in (2, 22, 32, 83):
            shapes[struct.unpack_from('<H', b, 0)[0]] = shape_bitmaps(code, b)
        elif code == 39:
            refs = []
            for c2, bb, _ in tags(b, 4, len(b)):
                if c2 in (26, 70) and bytearray(bb[:1])[0] & 2:
                    refs.append(struct.unpack_from('<H', bb, (1 if c2 == 26 else 2) + 2)[0])
            sprites[struct.unpack_from('<H', b, 0)[0]] = refs
        elif code == 36 and bytearray(b[2:3])[0] == 5:
            lossless.add(struct.unpack_from('<H', b, 0)[0])

    def collect(cid, seen):
        if cid in seen:
            return set()
        seen.add(cid)
        if cid in sprites:
            return set().union(*[collect(r, seen) for r in sprites[cid]] or [set()])
        return set(shapes.get(cid, []))

    keep = set()
    for other in avoid:
        if other in names:
            keep |= collect(names[other], set())
    boosts = {}
    for pattern, boost in specs:
        found = [cid for n, cid in names.items() if re.search(pattern, n)]
        got = set().union(*[collect(cid, set()) for cid in found] or [set()]) - keep
        got &= lossless
        if not got:
            raise ValueError('%s bitmaps not found' % pattern)
        for cid in got:
            boosts[cid] = boost
    ids = set(boosts)
    out, done = [d[:pos]], set()
    for code, b, whole in tags(d, pos, len(d)):
        cid = struct.unpack_from('<H', b, 0)[0] if len(b) >= 2 else None
        if code == 36 and cid in ids:
            nb = recolor(b, boosts[cid])
            whole = struct.pack('<HI', (36 << 6) | 0x3f, len(nb)) + nb
            done.add(cid)
        out.append(whole)
    if done != ids:
        raise ValueError('not recolored: %s' % sorted(ids - done))
    new = b''.join(out)
    return b'CWS' + new[3:4] + struct.pack('<I', len(new)) + zlib.compress(new[8:], 9), done


def build(game, out_path):
    ver = _client_version(game)
    with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_STORED) as z:
        z.writestr('meta.xml', (META % ver).encode('utf-8'))
        wg = out_path.endswith('.wotmod')
        for swf_path, specs, avoid in SWFS:
            specs = [(p, b) for p, b, wg_only in specs if wg or not wg_only]
            swf, done = recolor_swf(_client_swf(game, swf_path), specs, avoid)
            z.writestr('res/' + swf_path, swf)
            print('  %s %s bitmaps %s' % (swf_path, [p for p, _ in specs], sorted(done)))
    print('OK: %s (client %s)' % (out_path, ver))


def _client_version(game):
    with io.open(os.path.join(game, 'version.xml'), encoding='utf-8', errors='replace') as f:
        t = f.read()
    v = t.split('<version>')[1].split('</version>')[0].strip()
    return v.split('#')[0].strip().lstrip('v.').strip()


if __name__ == '__main__':
    only = sys.argv[1:]
    for game, out_path in TARGETS:
        if (not only or any(o in out_path for o in only)) and os.path.isdir(game):
            build(game, out_path)
