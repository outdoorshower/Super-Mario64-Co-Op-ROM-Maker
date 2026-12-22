"""Generate an original metallic robot voice and install optional swimmer clips."""

from pathlib import Path
from struct import pack, unpack_from


def speech():
    import subprocess, wave, io
    import numpy as np
    from scipy.signal import resample_poly

    out = bytearray()
    for word, pitch in [("whoa!", 48), ("ouch!", 27), ("hah!", 36), ("woo hoo!", 62)]:
        raw = subprocess.check_output(
            [
                "espeak-ng",
                "--stdout",
                "-v",
                "en-us+m3",
                "-s",
                "220",
                "-p",
                str(pitch),
                "-g",
                "0",
                word,
            ]
        )
        with wave.open(io.BytesIO(raw)) as w:
            x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float)
            x = resample_poly(x, 16000, w.getframerate())
        nz = np.flatnonzero(abs(x) > 170)
        x = x[max(0, nz[0] - 128) : nz[-1] + 1]
        x = np.pad(x, (0, 1960))
        t = np.arange(len(x)) / 16000
        # Ring modulation, a metallic comb and a short feedback echo.
        y = x * (
            0.65
            + 0.75 * np.cos(2 * np.pi * 79 * t)
            + 0.23 * np.sin(2 * np.pi * 158 * t)
        )
        for delay, gain in ((49, 0.51), (113, 0.29), (877, 0.4), (1721, 0.17)):
            y[delay:] += y[:-delay] * gain
        y = np.tanh(3 * y / max(abs(y))) * 30000
        y = y[:14400]
        y[-320:] *= np.linspace(1, 0, 320)
        data = bytearray()
        for block in y[: len(y) // 16 * 16].reshape(-1, 16):
            shift = max(0, int(max(abs(block)) // 7).bit_length())
            data.append(shift)
            codes = np.rint(block / (1 << shift)).astype(int) & 15
            data.extend(bytes((codes[::2] * 16 + codes[1::2]).astype("u1")))
        out += pack(">I", len(data)) + data
    Path("speech.bin").write_bytes(out)


def install(d):
    seq = 0x7B0980
    base = 0x580E50
    ptr = lambda x: base + unpack_from(">I", d, x)[0]

    def instrument(i):
        return ptr(base + 4 + 4 * i)

    # Compact the private voice scripts, splitting aliases into independent events.
    old = (16, 17, 19, 20, 21, 22, 18, 25, 26, 27, 28, 23, 30)

    def address(j):
        return seq + unpack_from(">H", d, seq + 0xBB4 + 2 * j)[0]

    scripts = {j: bytearray(d[address(j) : address(j) + 12]) for j in old}
    scripts[21][8:12] = bytes([101, 127, 110, 255])
    data = Path("speech.bin").read_bytes()
    chunks = []
    for i in range(4):
        size = unpack_from(">I", data)[0]
        assert 0 < size <= 8192 and size % 9 == 0
        raw = bytearray(data[4 : 4 + size])
        for off in range(0, size, 9):
            if raw[off] == 13:
                raw[off] = 12

                def scale(n):
                    return max(-7, min(7, 2 * (n if n < 8 else n - 16))) & 15

                for k in range(off + 1, off + 9):
                    raw[k] = 16 * scale(raw[k] >> 4) + scale(raw[k] & 15)
        chunks.append((raw, 0.5))
        data = data[4 + size :]
    assert not data
    for j in range(2):
        voice = instrument(21 + j)
        w = ptr(voice + 16)
        loop = ptr(w + 8)
        wave, rate = chunks[j]
        dest = 0xB80000 + 8192 * j
        d[dest : dest + len(wave)] = wave
        d[voice + 20 : voice + 24] = pack(">f", rate)
        d[w + 16 : w + 20] = pack(">I", len(wave))
        d[loop + 4 : loop + 8] = pack(">I", len(wave) // 9 * 16)
        scripts[25 + j][10] = 127
    # Reuse unused predictor storage below the loop structures. Low keys
    # select the new sample and the existing middle key remains unchanged.
    extra = (
        Path("reef_voice.bin").read_bytes()[11448:]
        if Path("reef_voice.bin").exists()
        else b""
    )
    slots = [(37, 21), (38, 22), (24, 5), (29, 6), (34, 12)]
    headers = [0x581190, 0x5811C0, 0x581250, 0x581280, 0x581310]
    for j, (event, inst) in enumerate(slots):
        if j < 2:
            wave, rate = chunks[2 + j]
            book = ptr(ptr(instrument(21) + 16) + 12)
        else:
            if not extra:
                break
            size, n, rate = unpack_from(">IIf", extra)
            assert n == 72 and size <= 8192
            book = (0x5815D0, 0x581850, 0x581910)[j - 2]
            d[book : book + n] = extra[12 : 12 + n]
            wave = extra[12 + n : 12 + n + size]
            extra = extra[12 + n + size :]
            assert len(wave) == size
        voice = instrument(inst)
        assert d[voice + 1] == 0 and not any(d[voice + 8 : voice + 16])
        w = headers[j]
        dest = 0xB90000 + 8192 * j
        assert not any(d[dest : dest + 8192])
        d[dest : dest + len(wave)] = wave
        d[w : w + 32] = pack(
            ">8I", 0, dest - 0x5936A0, w + 32 - base, book - base, len(wave), 0, 0, 0
        )
        d[w + 32 : w + 48] = pack(">4I", 0, len(wave) // 9 * 16, 0, 0)
        d[voice + 1] = 39
        d[voice + 8 : voice + 16] = pack(">If", w - base, rate * 2 ** (4 / 12))
        scripts[event] = bytearray(
            [198, 10, 193, inst, 144, 0, 0, 255, 99, 100, 127, 255]
        )
    for j, event in enumerate(scripts):
        a = 0x7B16AB + 12 * j
        s = scripts[event]
        assert s[4] == 144 and s[7] == s[11] == 255 and a + 12 <= 0x7B1783
        s[5:7] = pack(">H", a + 8 - seq)
        d[a : a + 12] = s
        d[seq + 0xBB4 + 2 * event : seq + 0xBB6 + 2 * event] = pack(">H", a - seq)
    if 34 not in scripts:
        # The optional swimmer pack is absent. Route both special moves
        # to existing whistles instead of the former character aliases.
        for event, fallback in ((24,22), (29,27), (34,28)):
            offset = seq + 0xBB4 + 2 * event
            d[offset:offset+2] = pack(">H", address(fallback)-seq)
    for k in range(64):
        if k in (3, 4, 6, 10, 12, 16, 17, 19, 20, 21, 30, 31, 34, 35, 43, 44, 45, 48):
            bot, reef = 26, 28 if k in (3, 4, 6, 10, 12) else 34
        elif k in (0, 1, 2, 7, 8, 32, 36, 37, 38, 39, 40, 41, 42, 46, 47, 49, 50, 51):
            bot, reef = (25, 22) if k in (0, 7) else (37, 29) if k == 1 else (38, 24)
        else:
            bot, reef = 37, 27 if k in (5, 9, 11, 54) else 29
        d[0xADE140 + k] = bot
        if 34 in scripts:
            d[0xADE240 + k] = reef


if __name__ == "__main__":
    speech()
