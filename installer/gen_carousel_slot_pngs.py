# -*- coding: utf-8 -*-
"""Создать goldSlot.png / purpleSlot.png / blueSlot.png рядом с special_tanks.json."""
import binascii
import struct
import zlib
from pathlib import Path


def write_slot_png(target: Path, r: int, g: int, b: int, a: int = 220) -> None:
    w = h = 8
    rows = []
    for _ in range(h):
        row = bytearray([0])
        for _x in range(w):
            row.extend([r, g, b, a])
        rows.append(bytes(row))
    raw_b = b''.join(rows)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack('>I', len(data))
            + tag
            + data
            + struct.pack('>I', binascii.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)
    png = (
        b'\x89PNG\r\n\x1a\n'
        + chunk(b'IHDR', ihdr)
        + chunk(b'IDAT', zlib.compress(raw_b, 9))
        + chunk(b'IEND', b'')
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(png)


def main():
    here = Path(__file__).resolve()
    repo = here.parent.parent
    found = None
    for p in repo.rglob('special_tanks.json'):
        if 'EXPROMT_MAX' in p.parts and '01_XVM_Конфиги' in p.parts:
            found = p
            break
    if not found:
        raise SystemExit('special_tanks.json not found under EXPROMT_MAX')
    img = found.parent / 'img'
    write_slot_png(img / 'goldSlot.png', 212, 175, 55)
    write_slot_png(img / 'purpleSlot.png', 130, 70, 185)
    write_slot_png(img / 'blueSlot.png', 55, 110, 210)
    for x in ('goldSlot.png', 'purpleSlot.png', 'blueSlot.png'):
        print('wrote', img / x)


if __name__ == '__main__':
    main()
