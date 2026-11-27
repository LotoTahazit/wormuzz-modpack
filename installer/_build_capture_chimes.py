# -*- coding: utf-8 -*-
"""Звуки захвата базы вместо сирены клиента (= воздушная тревога): «таймер» и «сердцебиение».

Клиент WG/Lesta крутит звук захвата через SoundGroups.getSound2D -> WWISE.WW_getSound и сам глушит его (stop),
когда захват прекращается. Мод wormuzz.capture_sound подставляет вместо base_capture_* имена
wormuzz_capture_timer / _heartbeat / _off, EXPROMT sounds.xc (XVM soundMapping) отправляет их в события
xvm_battleEnd_5_sec / xvm_battleEnd_30_sec / тишину. Эти события XVM в EXPROMT выключены; скрипт кладёт
в банк XVM на их место дорожки по 2 минуты. Последние 10 секунд захвата мод переключает на ту же дорожку
вдвое чаще (wormuzz_capture_*_fast -> xvm_battleEnd_1_min / _2_min), а захват нашей базы — «банкрот»
(wormuzz_capture_bankrupt -> xvm_battleEnd_3_min: 7.5 с Weide-темы с начала музыки, sounds/bankrupt_weide.wav).
Выстрел САУ (тот же мод, «Выстрел арты») ИЗ СБОРКИ УБРАН (ARTY_ENABLED = False): скрипт вынимает из банков события
wormuzz_arty_* вместе с их Sound и медиа, клипы installer/sounds/arty_*.wav и код остаются. При ARTY_ENABLED = True
клипы кладутся в банк XVM как НОВЫЕ события wormuzz_arty_<клип>_v0..v3 (4 уровня громкости; Sound + Play + Event по
образцу xvm_battleEnd_5_sec, ребёнок того же actor-mixer -> Master Audio Bus). Свои события XVM не трогаем.
Id новых объектов — FNV-1 от имени (событие вызывается по имени), повторный запуск только обновляет звук. Новых объектов в банк не добавляем: меняются только DIDX/DATA
и у двух Sound-объектов кодек Vorbis -> PCM и размер. Повторный запуск даёт тот же результат.

  python _build_capture_chimes.py [папка для wav-превью]
"""
from __future__ import print_function

import hashlib
import math
import os
import struct
import sys
import wave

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

# Sound-объекты XVM: событие xvm_battleEnd_5_sec -> 196659818, xvm_battleEnd_30_sec -> 514927868
SOUND_TIMER = 196659818  # «тук» раз в секунду
SOUND_HEARTBEAT = 514927868  # реальное сердцебиение (installer/sounds/heartbeat.wav)
# xvm_battleEnd_1_min / _2_min / _3_min (тоже выключены в EXPROMT)
SOUND_TIMER_FAST = 719097728  # последние 10 с: «тук» раз в полсекунды, на тон выше
SOUND_HEARTBEAT_FAST = 599082073  # последние 10 с: то же сердце ×2 по темпу
SOUND_BANKRUPT = 156386534  # нашу базу захватили: Weide-тема (7.5 с)
FAST_LENGTH = 20.0  # хватает с запасом: игра глушит звук, когда захват кончился или сбит
PEAK = 1.0  # полная шкала после soft-punch (раньше 0.9 — в бою тонуло)
PEAK_FAST = 1.0
# ~2× ощущаемой громкости: drive + tanh, без жёсткого клипа на Master Bus.
LOUD_DRIVE = 2.2
# Реальная запись тише «томов» — сильнее punch, иначе тонет в бою.
HEART_DRIVE = 3.2
HEART_WAV = 'heartbeat.wav'
BANKRUPT_WAV = 'bankrupt_weide.wav'
BANKRUPT_DRIVE = 2.8
# Выстрел арты: новые события банка XVM wormuzz_arty_<клип>_v<уровень>; клип — installer/sounds/arty_<клип>.wav.
# Громкость звука XVM на лету не меняется, поэтому 4 уровня — отдельные события (v0 тихо ... v3 «в тебя»).
SOUNDS_DIR = os.path.join(HERE, 'sounds')
ARTY_CLIPS = ['chicken_%d' % i for i in range(1, 8)] + ['piu_%d' % i for i in range(1, 4)]
# +6 дБ ≈ 2× ко всем уровням (было -18/-11/-5/0); выше 0 дБ — soft-clip.
ARTY_GAINS_DB = (-12.0, -5.0, 1.0, 6.0)
ARTY_EVENTS = ['wormuzz_arty_%s_v%d' % (c, lvl) for c in ARTY_CLIPS for lvl in range(len(ARTY_GAINS_DB))]
ARTY_ENABLED = False  # звук выстрела арты вынут из модпака (в моде wormuzz.capture_sound — тот же флаг)
TEMPLATE_EVENT = 'xvm_battleEnd_5_sec'  # Play -> Sound (in-memory) в actor-mixer XVM: образец новых
MIXER = 609692383  # actor-mixer XVM -> Master Audio Bus


def _punch(cycle, drive=LOUD_DRIVE):
    """Поднимает «тело» удара (~2×), пик потом нормируется отдельно."""
    if drive <= 1.0:
        return cycle
    return [math.tanh(v * drive) for v in cycle]


def _to_pcm16(vals, peak=PEAK):
    m = max(abs(v) for v in vals) or 1.0
    g = peak / m
    return [max(-32767, min(32767, int(round(v * g * 32767)))) for v in vals]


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
    cycle = _punch((cycle + [0.0] * step)[:step])
    one = _to_pcm16(cycle, peak)
    count = int(length / period)
    return struct.pack('<%dh' % (step * count), *(one * count))


def _timer():
    return _loop(_hit(520.0, WOOD, 0.3, 0.002), 1.0, PEAK)


def _timer_fast():
    return _loop(_hit(620.0, WOOD, 0.3, 0.002), 0.5, PEAK_FAST, FAST_LENGTH)


def _loop_pcm(pcm, length, peak=PEAK, drive=LOUD_DRIVE):
    """Повтор PCM-клипа до length с punch/нормировкой."""
    n = len(pcm) // 2
    vals = struct.unpack('<%dh' % n, pcm)
    one = _to_pcm16(_punch([v / 32767.0 for v in vals], drive), peak)
    blob = struct.pack('<%dh' % n, *one)
    need = int(length * SR) * 2
    out = (blob * ((need // len(blob)) + 1))[:need]
    return out


def _speedup_pcm(pcm, factor):
    """Ускорение без смены SR (для urgent): factor=2 → вдвое быстрее, выше тон."""
    n = len(pcm) // 2
    vals = struct.unpack('<%dh' % n, pcm)
    out_n = max(1, int(n / float(factor)))
    out = []
    for i in range(out_n):
        src = i * factor
        j = int(src)
        t = src - j
        a = vals[j]
        b = vals[j + 1] if j + 1 < n else a
        out.append(int(round(a + (b - a) * t)))
    return struct.pack('<%dh' % out_n, *out)


def _heartbeat():
    """Реальная запись сердцебиения (PD), зацикленная на LENGTH."""
    return _loop_pcm(_clip(HEART_WAV, max_s=12.0), LENGTH, PEAK, HEART_DRIVE)


def _heartbeat_fast():
    """То же сердце, ×2 по темпу — последние секунды захвата."""
    return _loop_pcm(_speedup_pcm(_clip(HEART_WAV, max_s=12.0), 2.0), FAST_LENGTH, PEAK_FAST, HEART_DRIVE)


def _bankrupt():
    """«Банкрот» (нашу базу захватили): 7.5 с Weide-темы с начала музыки (bankrupt_weide.wav)."""
    pcm = _clip(BANKRUPT_WAV, max_s=8.0)
    n = len(pcm) // 2
    vals = struct.unpack('<%dh' % n, pcm)
    one = _to_pcm16(_punch([v / 32767.0 for v in vals], BANKRUPT_DRIVE), PEAK)
    return struct.pack('<%dh' % n, *one)


def _clip(name, max_s=1.0):
    """PCM-клип из installer/sounds (16 кГц моно 16 бит)."""
    w = wave.open(os.path.join(SOUNDS_DIR, name), 'rb')
    assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (SR, 1, 2), name
    pcm = w.readframes(w.getnframes())
    w.close()
    assert len(pcm) <= int(max_s * SR) * 2 + 4, '%s longer than %.1f s' % (name, max_s)
    return pcm


def fnv(name):
    """Id Wwise по имени (FNV-1 32 от строки в нижнем регистре)."""
    h = 2166136261
    for c in bytearray(name.lower().encode('ascii')):
        h = ((h * 16777619) & 0xFFFFFFFF) ^ c
    return h


def arty_ids(name):
    """(событие, действие Play, Sound, медиа) для нового события."""
    return fnv(name), fnv(name + '_act'), fnv(name + '_snd'), fnv(name + '_wem')


def sounds():
    out = {SOUND_TIMER: _timer(), SOUND_HEARTBEAT: _heartbeat(),
           SOUND_TIMER_FAST: _timer_fast(), SOUND_HEARTBEAT_FAST: _heartbeat_fast(),
           SOUND_BANKRUPT: _bankrupt()}
    for clip in ARTY_CLIPS if ARTY_ENABLED else ():
        pcm = _clip('arty_%s.wav' % clip)
        n = len(pcm) // 2
        vals = struct.unpack('<%dh' % n, pcm)
        for lvl, db in enumerate(ARTY_GAINS_DB):
            g = 10 ** (db / 20.0)
            # gain×drive + soft-clip: ≥2× к старым уровням, без жёсткого пика
            samples = [max(-32767, min(32767, int(round(
                32767.0 * math.tanh((v / 32767.0) * g * LOUD_DRIVE))))) for v in vals]
            out[arty_ids('wormuzz_arty_%s_v%d' % (clip, lvl))[2]] = struct.pack(
                '<%dh' % n, *samples)
    return out


def wem_pcm(pcm):
    """PCM WEM как у Wwise: fmt 0xFFFE (0x18 байт, channel config Wwise) + hash + data."""
    fmt = struct.pack('<HHIIHHHHI', 0xFFFE, 1, SR, SR * 2, 2, 16, 6, 0, MONO_CFG)
    body = (b'WAVE' + b'fmt ' + struct.pack('<I', len(fmt)) + fmt
            + b'hash' + struct.pack('<I', 16) + hashlib.md5(pcm).digest()
            + b'data' + struct.pack('<I', len(pcm)) + pcm)
    return b'RIFF' + struct.pack('<I', len(body)) + body


def wav_preview(pcm, seconds=None):
    # None = весь клип (банкрот 7 с не резать до 6)
    if seconds is not None:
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


def _objects(hirc):
    """HIRC -> [[тип, id, тело]] (тело с id в начале)."""
    out, p = [], 4
    for _ in range(struct.unpack_from('<I', hirc, 0)[0]):
        otype, size = hirc[p], struct.unpack_from('<I', hirc, p + 1)[0]
        body = bytes(hirc[p + 5:p + 5 + size])
        out.append([otype, struct.unpack_from('<I', body, 0)[0], body])
        p += 5 + size
    assert p == len(hirc), 'HIRC parse'
    return out


def _hirc_bytes(objs):
    return struct.pack('<I', len(objs)) + b''.join(
        struct.pack('<BI', t, len(b)) + b for t, _, b in objs)


def node_parent(otype, body, layout='wg'):
    """DirectParentID из NodeBaseParams.

    wg (Wwise 2022): FX override, FX, metadata override, metadata, bus, parent;
    lesta (старше): FX override, FX, override attachment, bus, parent — на байт короче."""
    p = (18 if otype == 2 else 4) + 1
    nfx = bytearray(body[p:p + 1])[0]
    p += 1
    if nfx:
        p += 1 + nfx * 7
    if layout == 'wg':
        p += 1
        nmeta = bytearray(body[p:p + 1])[0]
        p += 1 + nmeta * 6
    else:
        p += 1
    return struct.unpack_from('<I', body, p + 4)[0]


def _layout(objs):
    """Формат NodeBaseParams банка: тот, где родитель образцового звука — actor-mixer XVM."""
    by_id = dict((o[1], o) for o in objs)
    snd = by_id[SOUND_TIMER]
    for layout in ('wg', 'lesta'):
        if node_parent(2, snd[2], layout) == MIXER:
            return layout
    raise AssertionError('unknown NodeBaseParams layout')


def _mixer_tail(objs):
    layout = _layout(objs)
    kids = sorted(i for t, i, b in objs if t in (2, 5) and node_parent(t, b, layout) == MIXER)
    return kids, struct.pack('<I', len(kids)) + b''.join(struct.pack('<I', k) for k in kids)


def add_events(raw, names):
    """Новые события Play -> Sound по образцу TEMPLATE_EVENT (если ещё нет); медиа — заглушка, звук кладёт patch_bank."""
    secs = _sections(raw)
    by_tag = dict((t, i) for i, (t, _) in enumerate(secs))
    objs = _objects(secs[by_tag[b'HIRC']][1])
    by_id = dict((o[1], o) for o in objs)
    tev = by_id[fnv(TEMPLATE_EVENT)]
    assert tev[0] == 4 and bytearray(tev[2][4:5])[0] == 1 and len(tev[2]) == 9, 'template event'
    tact = by_id[struct.unpack_from('<I', tev[2], 5)[0]]
    assert tact[0] == 3 and struct.unpack_from('<H', tact[2], 4)[0] == 0x0403, 'template action is not Play'
    tsnd = by_id[struct.unpack_from('<I', tact[2], 6)[0]]
    assert tsnd[0] == 2 and node_parent(2, tsnd[2], _layout(objs)) == MIXER, 'template sound'
    mixer = by_id[MIXER]
    kids, tail = _mixer_tail(objs)
    assert mixer[0] == 7 and mixer[2].endswith(tail), 'actor-mixer children layout'
    didx = secs[by_tag[b'DIDX']][1]
    entries = [struct.unpack_from('<III', didx, i) for i in range(0, len(didx), 12)]
    new_snd, groups_new, media_new = [], [], []
    for name in names:
        eid, aid, sid, mid = arty_ids(name)
        if eid in by_id:
            assert by_id.get(sid, [0])[0] == 2, 'event %s exists without its sound' % name
            continue
        assert not ({aid, sid} & set(by_id)) and mid not in [e[0] for e in entries], 'id clash ' + name
        sb = bytearray(tsnd[2])
        struct.pack_into('<I', sb, 0, sid)
        struct.pack_into('<I', sb, 9, mid)
        struct.pack_into('<I', sb, 13, 0)
        ab = bytearray(tact[2])
        struct.pack_into('<I', ab, 0, aid)
        struct.pack_into('<I', ab, 6, sid)
        new_snd.append([2, sid, bytes(sb)])
        groups_new.append((eid, [[3, aid, bytes(ab)], [4, eid, struct.pack('<IBI', eid, 1, aid)]]))
        media_new.append(mid)
    if not new_snd:
        return raw
    i_mix = objs.index(mixer)
    kids2 = sorted(kids + [o[1] for o in new_snd])
    mixer[2] = mixer[2][:-len(tail)] + struct.pack('<I', len(kids2)) + b''.join(
        struct.pack('<I', k) for k in kids2)
    head = objs[:i_mix] + new_snd + [mixer]
    groups, cur = [], []
    for o in objs[i_mix + 1:]:  # действия + событие, события по возрастанию id (как пишет Wwise)
        cur.append(o)
        if o[0] == 4:
            groups.append((o[1], cur))
            cur = []
    assert not cur, 'objects after the last event'
    groups = sorted(groups + groups_new, key=lambda g: g[0])
    secs[by_tag[b'HIRC']][1] = _hirc_bytes(head + [o for _, g in groups for o in g])
    entries = sorted(entries + [(m, 0, 0) for m in media_new])  # заглушки; DATA пересоберёт patch_bank
    secs[by_tag[b'DIDX']][1] = b''.join(struct.pack('<III', *e) for e in entries)
    return b''.join(t + struct.pack('<I', len(b)) + b for t, b in secs)


def remove_events(raw, names):
    """Обратное add_events: убирает события names вместе с Play-действием, Sound, строкой в actor-mixer и медиа."""
    secs = _sections(raw)
    by_tag = dict((t, i) for i, (t, _) in enumerate(secs))
    objs = _objects(secs[by_tag[b'HIRC']][1])
    by_id = dict((o[1], o) for o in objs)
    drop_ids, drop_media = set(), set()
    for name in names:
        eid, aid, sid, mid = arty_ids(name)
        if eid not in by_id:
            continue
        assert by_id[eid][0] == 4 and by_id.get(aid, [0])[0] == 3 and by_id.get(sid, [0])[0] == 2,             'event %s: unexpected objects' % name
        assert struct.unpack_from('<I', by_id[sid][2], 9)[0] == mid, 'event %s: media id' % name
        drop_ids.update((eid, aid, sid))
        drop_media.add(mid)
    if not drop_ids:
        return raw
    kids, tail = _mixer_tail(objs)
    mixer = by_id[MIXER]
    assert mixer[0] == 7 and mixer[2].endswith(tail), 'actor-mixer children layout'
    left = [k for k in kids if k not in drop_ids]
    mixer[2] = mixer[2][:-len(tail)] + struct.pack('<I', len(left)) + b''.join(struct.pack('<I', k) for k in left)
    objs = [o for o in objs if o[1] not in drop_ids]
    didx = secs[by_tag[b'DIDX']][1]
    data = secs[by_tag[b'DATA']][1]
    entries = [struct.unpack_from('<III', didx, i) for i in range(0, len(didx), 12)]
    assert drop_media <= set(e[0] for e in entries), 'media ids'
    new_didx, new_data = b'', b''
    for mid, moff, msize in entries:
        if mid in drop_media:
            continue
        new_data += b'\0' * ((-len(new_data)) % 16)
        new_didx += struct.pack('<III', mid, len(new_data), msize)
        new_data += data[moff:moff + msize]
    secs[by_tag[b'HIRC']][1] = _hirc_bytes(objs)
    secs[by_tag[b'DIDX']][1] = new_didx
    secs[by_tag[b'DATA']][1] = new_data
    return b''.join(t + struct.pack('<I', len(b)) + b for t, b in secs)


def check_bank(raw):
    """Самопроверка: секции, HIRC, медиа в DIDX/DATA, дети actor-mixer, новые события на месте."""
    secs = dict(_sections(raw))
    objs = _objects(secs[b'HIRC'])
    by_id = dict((o[1], o) for o in objs)
    didx = dict((struct.unpack_from('<I', secs[b'DIDX'], i)[0], struct.unpack_from('<II', secs[b'DIDX'], i + 4))
                for i in range(0, len(secs[b'DIDX']), 12))
    for mid, (off, size) in didx.items():
        assert off + size <= len(secs[b'DATA']), 'DIDX outside DATA'
    for t, i, b in objs:
        if t == 2:
            src, size = struct.unpack_from('<II', b, 9)
            assert src in didx and didx[src][1] == size, 'sound %d media' % i
    kids, tail = _mixer_tail(objs)
    assert by_id[MIXER][2].endswith(tail), 'actor-mixer children'
    for name in ARTY_EVENTS:
        eid, aid, sid, mid = arty_ids(name)
        if not ARTY_ENABLED:
            assert not ({eid, aid, sid} & set(by_id)) and mid not in didx and sid not in kids, 'arty left: ' + name
            continue
        assert by_id[eid][0] == 4 and by_id[aid][0] == 3 and by_id[sid][0] == 2, name
        assert sid in kids, name
    return True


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
        if ARTY_ENABLED:
            names.update((arty_ids(n)[2], n[len('wormuzz_'):] + '.wav') for n in ARTY_EVENTS if n.endswith('_v3'))
        for sid, data in pcm.items():
            if sid not in names:
                continue
            with open(os.path.join(preview_dir, names[sid]), 'wb') as f:
                # таймер длинный — первые 8 с; короткие клипы (банкрот 7 с) целиком
                sec = 8 if sid in (SOUND_TIMER, SOUND_HEARTBEAT, SOUND_TIMER_FAST,
                                   SOUND_HEARTBEAT_FAST) else None
                f.write(wav_preview(data, seconds=sec))
    for path in BANKS:
        if not os.path.isfile(path):
            print('skip (нет файла):', path)
            continue
        with open(path, 'rb') as f:
            raw = f.read()
        raw_arty = add_events(raw, ARTY_EVENTS) if ARTY_ENABLED else remove_events(raw, ARTY_EVENTS)
        out = patch_bank(raw_arty, pcm)
        check_bank(out)
        if out != raw:
            tmp = path + '.tmp'
            with open(tmp, 'wb') as f:
                f.write(out)
            os.replace(tmp, path)
        print('OK:', os.path.relpath(path, HERE), len(raw), '->', len(out))


if __name__ == '__main__':
    main()
