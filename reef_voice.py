"""Read six soundfont-zero clips from a locally supplied US cartridge dump."""

from pathlib import Path
from struct import pack, unpack_from
import hashlib, sys


def compact(samples, book):
    """Refit four-predictor frames to the two predictors the destination holds."""
    from itertools import combinations

    tables = [unpack_from(">16h", book, k) for k in range(8, len(book), 32)]

    def predict(c, history, residuals):
        i = len(residuals)
        total = c[i] * history[0] + c[8 + i] * history[1]
        for j, r in enumerate(residuals):
            total += r * c[7 + i - j]
        return total >> 11

    def frame(c, hist, codes, shift, encode):
        out, result = [], []
        for start in (0, 8):
            residuals = []
            for v in codes[start : start + 8]:
                p = predict(c, hist, residuals)
                if encode:
                    v = max(-8, min(7, round((v - p) / (1 << shift))))
                residuals.append(v << shift)
                result.append(v & 15)
                out.append(max(-32768, min(32767, p + (v << shift))))
            hist = out[-2:]
        return out, result

    decoded, hist = [], [0, 0]
    for k in range(0, len(samples), 9):
        h = samples[k]
        codes = [
            n if n < 8 else n - 16
            for b in samples[k + 1 : k + 9]
            for n in (b >> 4, b & 15)
        ]
        pcm, _ = frame(tables[h & 15], hist, codes, h >> 4, False)
        decoded.append((pcm, h))
        hist = pcm[-2:]
    pair = max(
        combinations(range(4), 2), key=lambda p: sum((h & 15) in p for _, h in decoded)
    )
    result, hist = bytearray(), [0, 0]
    for pcm, h in decoded:
        choices = []
        for idx, c in enumerate(pair):
            for shift in range(max(0, (h >> 4) - 1), 13):
                out, codes = frame(tables[c], hist, pcm, shift, True)
                err = sum((x - y) ** 2 for x, y in zip(pcm, out))
                choices.append((err, shift, idx, out, codes))
                if err < 2 * (1 << (2 * shift)):
                    break
        _, shift, idx, out, codes = min(choices)
        result.append(shift * 16 + idx)
        result.extend(x * 16 + y for x, y in zip(codes[::2], codes[1::2]))
        hist = out[-2:]
    return result, pack(">II", 2, 2) + b"".join(pack(">16h", *tables[i]) for i in pair)


def extract(path):
    rom = Path(path).read_bytes()
    if hashlib.md5(rom).hexdigest() != "2a0a8acb61538235bc1094d297fb6556":
        raise ValueError("Expected the original US .z64 dump")
    font = 0x20700
    result = bytearray()
    for event in (3, 0, 9, 4, 7, 11):
        sample, rate = unpack_from(">If", rom, font + 0x7390 + event * 8)
        size, start, loop, book = unpack_from(">4I", rom, font + sample)
        order, count = unpack_from(">II", rom, font + book)
        size -= size % 9  # Ignore trailing partial ADPCM frames.
        length = 8 + order * count * 16
        assert order == 2 and length <= 136 and size <= 8192 and size % 9 == 0
        coeff = rom[font + book : font + book + length]
        frames = rom[0x97F70 + start : 0x97F70 + start + size]
        if count == 4:
            frames, coeff = compact(frames, coeff)
        result += pack(">IIf", size, len(coeff), rate) + coeff + frames
    return result


def install(d, data):
    base = 0x580E50
    ptr = lambda off: base + unpack_from(">I", d, off)[0]
    off = 0
    for j, inst in enumerate((8, 14, 18)):
        size, length, rate = unpack_from(">IIf", data, off)
        off += 12
        voice = ptr(base + 4 + 4 * inst)
        wave = ptr(voice + 16)
        loop, book = ptr(wave + 8), ptr(wave + 12)
        dest = 0xB30000 + 8192 * (9 + j)
        assert book + length <= loop and 0 < size <= 8192 and length <= 136
        assert off + length + size <= len(data)
        d[book : book + length] = data[off : off + length]
        off += length
        d[dest : dest + size] = data[off : off + size]
        off += size
        d[loop : loop + 16] = pack(">4I", 0, size // 9 * 16, 0, 0)
        d[wave + 16 : wave + 20] = pack(">I", size)
        d[voice + 20 : voice + 24] = pack(">f", rate)
    assert off == 11448


if __name__ == "__main__":
    Path("reef_voice.bin").write_bytes(extract(sys.argv[1]))
