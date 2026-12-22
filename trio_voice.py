"""Generate three original arcade voice sets with a voiced source and vowel filters."""

from math import sin, cos, pi, exp, log2, ceil
from struct import pack, unpack_from


def clip(person, action):
    length = ((0.32, 0.19, 0.31), (0.26, 0.22, 0.33), (0.33, 0.21, 0.26))[person][
        action
    ]
    n = round(32000 * length / 16) * 16
    f0 = (140, 203, 294)[person]
    ratio = (0.92, 1.08, 1.29)[person]
    vowels = [(280, 2150, 2800), (820, 1260, 2650), (430, 810, 2320)]
    a, b = [(0, 1), (1, 2), (1, 2)][action]
    if person == 1 and action == 1:
        a, b = 2, 1
    phase = 0
    values = []
    rng = 53
    poles = [[0, 0] for _ in range(3)]
    for i in range(n):
        t = i / n
        mix = min(1, max(0, (t - 0.15) * [5, 2, 1.8][action]))
        pitch = (
            1
            + (
                0.75 * sin(pi * t) - 0.35 * t,
                0.57 - 0.83 * t,
                0.38 - 0.61 * t + 0.21 * sin(2 * pi * t),
            )[action]
        )
        phase += f0 * pitch / 32000
        rng = (rng * 1664525 + 1013904223) & 0xFFFFFFFF
        air = rng / 2147483648 - 1
        rasp = 0.16 if person == 1 else 0.035
        pulse = (1 if phase % 1 < f0 * pitch / 32000 else 0) * (
            1 + rasp * sin(phase * pi)
        )
        source = pulse + air * (rasp * 0.2 + 0.22 * max(0, 1 - 7 * t) * (action == 1))
        out = 0
        for j, (prev, older) in enumerate(poles):
            freq = ratio * ((1 - mix) * vowels[a][j] + mix * vowels[b][j])
            r = exp(-pi * (95 + 50 * j) / 32000)
            v = source + 2 * r * cos(2 * pi * freq / 32000) * prev - r * r * older
            poles[j] = [v, prev]
            out += v * [1, 0.82, 0.39][j]
        values.append(out * min(1, 16 * t, 4 * (1 - t)))
    amp = 22500 / max(map(abs, values))
    data = bytearray()
    for i in range(0, n, 16):
        pcm = [v * amp for v in values[i : i + 16]]
        shift = max(0, ceil(log2(max(1, max(map(abs, pcm)) / 7))))
        data.append(shift << 4)
        vals = [round(x / (1 << shift)) & 15 for x in pcm]
        data.extend(a * 16 + b for a, b in zip(vals[::2], vals[1::2]))
    return data, n


def whistle(action):
    # Three short sweeps with a soft second harmonic and a click-free envelope.
    n = (8192, 5632, 7680)[action]
    phase = 0
    data = bytearray()
    for i in range(0, n, 16):
        data.append(12)
        samples = []
        for j in range(16):
            t = (i + j) / n
            hz = (470 + 1120 * t, 1050 - 690 * t, 720 + 415 * sin(3 * pi * t))[action]
            phase += 2 * pi * hz / 32000
            envelope = min(1, t * 16, (1 - t) * 5) * (0.8 + 0.2 * cos(t * 4 * pi))
            samples.append(round(envelope * (5.6 * sin(phase) + sin(2 * phase))) & 15)
        data.extend(a * 16 + b for a, b in zip(samples[::2], samples[1::2]))
    return data, n


def install(d):
    # Unused tracks in bank ten. Leave the existing characters' routes intact.
    events = [16, 18, 19, 20, 23, 33, 40, 56, 57, 22, 27, 28]
    base = 0x580E50
    ptr = lambda x: base + unpack_from(">I", d, x)[0]
    seq = 0x7B0980
    for j, event in enumerate(events):
        addr = seq + unpack_from(">H", d, seq + 0xBB4 + event * 2)[0]
        assert d[addr : addr + 3] == bytes([198, 10, 193])
        # Route the swimmer through spare instruments. The original
        # sequences share instruments with the family voices.
        inst = d[addr + 3] if j < 9 else (8, 14, 18)[j - 9]
        voice = ptr(base + 4 + inst * 4)
        wave = ptr(voice + 16)
        loop, book = ptr(wave + 8), ptr(wave + 12)
        assert book + 40 <= loop
        data, n = clip(j // 3, j % 3) if j < 9 else whistle(j - 9)
        dest = 0xB30000 + 8192 * j
        assert len(data) <= 8192 and not any(d[dest : dest + len(data)])
        d[dest : dest + len(data)] = data
        d[book : book + 40] = pack(">II", 2, 1) + bytes(32)
        d[loop : loop + 16] = pack(">4I", 0, n, 0, 0)
        d[voice + 20 : voice + 24] = pack(">f", 1.0)
        d[wave + 4 : wave + 8] = pack(">I", dest - 0x5936A0)
        d[wave + 16 : wave + 20] = pack(">I", len(data))
        layer = addr + 8 - seq
        d[addr : addr + 12] = bytes(
            [198, 10, 193, inst, 144, layer >> 8, layer & 255, 255, 103, 85, 120, 255]
        )
    table = 0xADE000
    d[table : table + 384] = d[0xA14400:0xA14580]
    for j in range(4):
        for k, event in enumerate(d[0x16400:0x16440]):
            action = 2 if event in (5, 13, 14) else 1 if event in (6, 7) else 0
            d[table + 384 + 64 * j + k] = 15 if event == 15 else events[3 * j + action]
    d[0x977514:0x97751C] = pack(">II", 0x3C098063, 0x3529E000)
