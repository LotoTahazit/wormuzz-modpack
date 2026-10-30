# -*- coding: utf-8 -*-
"""Звуки захвата базы вместо сирены клиента (= воздушная тревога): «таймер» и «сердцебиение».

Клиент WG/Lesta крутит звук захвата через SoundGroups.getSound2D -> WWISE.WW_getSound и сам глушит его (stop),
когда захват прекращается. Мод wormuzz.capture_sound подставляет вместо base_capture_* имена
wormuzz_capture_timer / _heartbeat / _off, EXPROMT sounds.xc (XVM soundMapping) отправляет их в события
xvm_battleEnd_5_sec / xvm_battleEnd_30_sec / тишину. Эти события XVM в EXPROMT выключены; скрипт кладёт
в банк XVM на их место дорожки по 2 минуты. Последние 10 секунд захвата мод переключает на ту же дорожку
вдвое чаще (wormuzz_capture_*_fast -> xvm_battleEnd_1_min / _2_min), а захват нашей базы — «банкрот»
(wormuzz_capture_bankrupt -> xvm_battleEnd_3_min, свой синтез: нисходящие «духовые», не запись из передачи). Новых объектов в банк не добавляем: меняются только DIDX/DATA
и у двух Sound-объектов кодек Vorbis -> PCM и размер. Повторный запуск даёт тот же результат.

  python _build_capture_chimes.py [папка для wav-превью]
"""
from __future__ import print_function

import hashlib
import math
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BANKS = (
    os.path.join(HERE, 'xvm', 'wg', 'res_mods', 'mods', 'shared_resources', 'xvm', 'audioww', 'xvm_wg.bnk'),
    os.path.join(HERE, 'xvm', 'lesta', 'res_mods', 'mods', 'shared_resources', 'xvm', 'audioww', 'xvm_lesta.bnk'),
    os.path.join(HERE, 'mir_tanki_mods', 'xvm', 'lesta', 'res_mods', 'mods', 'shared_resources', 'xvm', 'audioww',
                 'xvm_lesta.bnk'),
)

SR = 16000  # тик — до ~3.4 кГц, барабан ниже; 16 кГц хватает
PCM_PLUGIN = 0x00010001  # AKCODECID_PCM, тип «кодек»; у XVM — Vorbis 0x00040001
MONO_CFG = 0x4101  # AkChannelConfig: 1 канал, standard, FRONT_CENTER
LENGTH = 120.0  # захват одним танком ~100 с; дальше тишина
# обертона: (кратность, громкость, затухание с)
WOOD = ((1.0, 1.0, 0.035), (2.6, 0.45, 0.02), (4.3, 0.2, 0.012))  # деревянный брусок
DRUM = ((1.0, 1.0, 0.20), (1.5, 0.25, 0.10), (2.4, 0.08, 0.05))  # глухой том

# Sound-объекты XVM: событие xvm_battleEnd_5_sec -> 196659818, xvm_battleEnd_30_sec -> 514927868
SOUND_TIMER = 196659818  # «тук» раз в секунду
SOUND_HEARTBEAT = 514927868  # «тум-тум» каждые 1,6 с
# xvm_battleEnd_1_min / _2_min / _3_min (тоже выключены в EXPROMT)
SOUND_TIMER_FAST = 719097728  # последние 10 с: «тук» раз в полсекунды, на тон выше
SOUND_HEARTBEAT_FAST = 599082073  # последние 10 с: «тум-тум» вдвое чаще
SOUND_BANKRUPT = 156386534  # нашу базу захватили: «банкрот»
FAST_LENGTH = 20.0  # хватает с запасом: игра глушит звук, когда захват кончился или сбит
PEAK = 0.9  # громкость дорожек (доля полной шкалы); было 0.6 / 0.7 — тонуло в бою
PEAK_FAST = 0.95
BRASS = ((1, 1.0), (2, 0.62), (3, 0.45), (4, 0.3), (5, 0.2), (6, 0.12), (7, 0.07))


def _hit(freq, partials, seconds, attack, sweep=None):
    out, ph = [], [0.0] * len(partials)
    for n in range(int(seconds * SR)):
        t = n / float(SR)
        f = freq * (sweep(t) if sweep else 1.0)
        v = 0.0
        for i, (ratio, amp, tau) in enumerate(partials):
            ph[i] += 2 * math.pi * f * ratio / SR
            v += amp * math.exp(-t / tau) * math.sin(ph[i])
        out.append(min(1.0, t / attack) * v)
    return out


def _loop(cycle, period, peak, length=LENGTH):
    """Один такт, повторённый до length; все такты одинаковые."""
    step = int(period * SR)
    cycle = (cycle + [0.0] * step)[:step]
    g = peak / max(abs(v) for v in cycle)
    one = [int(round(v * g * 32767)) for v in cycle]
    count = int(length / period)
    return struct.pack('<%dh' % (step * count), *(one * count))


def _timer():
    return _loop(_hit(520.0, WOOD, 0.3, 0.002), 1.0, PEAK)


def _timer_fast():
    return _loop(_hit(620.0, WOOD, 0.3, 0.002), 0.5, PEAK_FAST, FAST_LENGTH)


def _beat(gap_s):
    beat = _hit(90.0, DRUM, 1.2, 0.003, lambda t: 1.0 + 0.45 * math.exp(-t / 0.035))
    gap = int(gap_s * SR)
    cycle = [0.0] * (gap + len(beat))
    for k, v in enumerate(beat):
        cycle[k] += v
        cycle[gap + k] += v
    return cycle


def _heartbeat():
    return _loop(_beat(0.22), 1.6, PEAK)


def _heartbeat_fast():
    return _loop(_beat(0.18), 0.8, PEAK_FAST, FAST_LENGTH)


def _bankrupt():
    """«Банкрот»: четыре нисходящие ноты «духовых», последняя тянется с вибрато и гаснет (~3,6 с)."""
    notes = ((392.0, 0.0, 0.40), (370.0, 0.48, 0.40), (349.2, 0.96, 0.40), (329.6, 1.44, 2.1))
    total = int(3.7 * SR)
    out = [0.0] * total
    for i, (freq, start, dur) in enumerate(notes):
        last = i == len(notes) - 1
        n0, n = int(start * SR), int(dur * SR)
        ph = 0.0
        for k in range(n):
            t = k / float(SR)
            vib = 1.0 + (0.018 * math.sin(2 * math.pi * 5.5 * t) * min(1.0, t / 0.4) if last else 0.0)
            ph += 2 * math.pi * freq * vib / SR
            env = min(1.0, t / 0.03)  # атака
            env *= math.exp(-t / 1.4) if last else (1.0 if t < dur - 0.06 else max(0.0, (dur - t) / 0.06))
            wah = 0.55 + 0.45 * min(1.0, t / 0.12)  # «уа» в начале ноты
            v = sum(a * math.sin(h * ph) for h, a in BRASS)
            if n0 + k < total:
                out[n0 + k] += v * env * wah
    g = PEAK / max(abs(v) for v in out)
    return struct.pack('<%dh' % total, *[int(round(v * g * 32767)) for v in out])


def sounds():
    return {SOUND_TIMER: _timer(), SOUND_HEARTBEAT: _heartbeat(),
            SOUND_TIMER_FAST: _timer_fast(), SOUND_HEARTBEAT_FAST: _heartbeat_fast(),
            SOUND_BANKRUPT: _bankrupt()}


def wem_pcm(pcm):
    """PCM WEM как у Wwise: fmt 0xFFFE (0x18 байт, channel config Wwise) + hash + data."""
    fmt = struct.pack('<HHIIHHHHI', 0xFFFE, 1, SR, SR * 2, 2, 16, 6, 0, MONO_CFG)
    body = (b'WAVE' + b'fmt ' + struct.pack('<I', len(fmt)) + fmt
            + b'hash' + struct.pack('<I', 16) + hashlib.md5(pcm).digest()
            + b'data' + struct.pack('<I', len(pcm)) + pcm)
    return b'RIFF' + struct.pack('<I', len(body)) + body


def wav_preview(pcm, seconds=6):
    pcm = pcm[:int(seconds * SR) * 2]
    fmt = struct.pack('<HHIIHH', 1, 1, SR, SR * 2, 2, 16)
    body = b'WAVE' + b'fmt ' + struct.pack('<I', len(fmt)) + fmt + b'data' + struct.pack('<I', len(pcm)) + pcm
    return b'RIFF' + struct.pack('<I', len(body)) + body


def _sections(raw):
    out, off = [], 0
    while off < len(raw):
        tag = raw[off:off + 4]
        size = struct.unpack_from('<I', raw, off + 4)[0]
        out.append([tag, raw[off + 8:off + 8 + size]])
        off += 8 + size
    assert off == len(raw), 'bank tail'
    return out


def patch_bank(raw, pcm_by_sound):
    secs = _sections(raw)
    by_tag = dict((t, i) for i, (t, _) in enumerate(secs))
    for need in (b'BKHD', b'DIDX', b'DATA', b'HIRC'):
        assert need in by_tag, need
    hirc = bytearray(secs[by_tag[b'HIRC']][1])
    media = {}
    p, found = 4, set()
    for _ in range(struct.unpack_from('<I', hirc, 0)[0]):
        otype, size, oid = hirc[p], struct.unpack_from('<I', hirc, p + 1)[0], struct.unpack_from('<I', hirc, p + 5)[0]
        if otype == 2 and oid in pcm_by_sound:
            b = p + 5  # тело: id, plugin, stream type, source id, in-memory size, source bits
            src = struct.unpack_from('<I', hirc, b + 9)[0]
            assert hirc[b + 8] == 0, 'sound %d is streamed' % oid
            wem = wem_pcm(pcm_by_sound[oid])
            struct.pack_into('<I', hirc, b + 4, PCM_PLUGIN)
            struct.pack_into('<I', hirc, b + 13, len(wem))
            media[src] = wem
            found.add(oid)
        p += 5 + size
    assert p == len(hirc), 'HIRC parse'
    assert found == set(pcm_by_sound), 'sounds not in bank: %s' % sorted(set(pcm_by_sound) - found)

    didx, data = secs[by_tag[b'DIDX']][1], secs[by_tag[b'DATA']][1]
    entries = [struct.unpack_from('<III', didx, i) for i in range(0, len(didx), 12)]
    assert set(media) <= set(e[0] for e in entries), 'media ids'
    new_didx, new_data = b'', b''
    for mid, moff, msize in entries:
        blob = media.get(mid, data[moff:moff + msize])
        new_data += b'\0' * ((-len(new_data)) % 16)
        new_didx += struct.pack('<III', mid, len(new_data), len(blob))
        new_data += blob
    secs[by_tag[b'HIRC']][1] = bytes(hirc)
    secs[by_tag[b'DIDX']][1] = new_didx  # число записей то же -> начало DATA не сдвигается
    secs[by_tag[b'DATA']][1] = new_data
    return b''.join(t + struct.pack('<I', len(b)) + b for t, b in secs)


def main():
    pcm = sounds()
    preview_dir = sys.argv[1] if len(sys.argv) > 1 else None
    if preview_dir:
        names = {SOUND_TIMER: 'capture_timer.wav', SOUND_HEARTBEAT: 'capture_heartbeat.wav',
                 SOUND_TIMER_FAST: 'capture_timer_fast.wav', SOUND_HEARTBEAT_FAST: 'capture_heartbeat_fast.wav',
                 SOUND_BANKRUPT: 'capture_bankrupt.wav'}
        for sid, data in pcm.items():
            with open(os.path.join(preview_dir, names[sid]), 'wb') as f:
                f.write(wav_preview(data))
    for path in BANKS:
        if not os.path.isfile(path):
            print('skip (нет файла):', path)
            continue
        with open(path, 'rb') as f:
            raw = f.read()
        out = patch_bank(raw, pcm)
        if out != raw:
            with open(path, 'wb') as f:
                f.write(out)
        print('OK:', os.path.relpath(path, HERE), len(raw), '->', len(out))


if __name__ == '__main__':
    main()
