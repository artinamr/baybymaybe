"""
The score as it was played, to be looked at: a piano roll, the spectrogram under it, and how loud it is.

    python roll.py <out.jpg> <file.wav> <file.json> [--from s] [--to s] [--film] [--w 1900] [--tall 420]
    python roll.py --levels <file.wav> <file.json>       how loud each scene is
    python roll.py --clashes <file.json> [--from s] [--to s]      which notes rub: a half-tone apart, or that and octaves

The WAV and the JSON are what tools/qa/film-sound.mjs writes (--wav, --notes). Times are real seconds since it began;
--film: from and to are seconds of the film.
"""
import json
import re
import sys

from ears import RATE, db, read

import numpy as np
from PIL import Image, ImageDraw

from look import INK, PAPER, font, spectrogram

HUES = {
    "piano": (40, 44, 60), "harp": (214, 120, 30), "bass": (96, 60, 40), "cello": (150, 60, 40), "viola": (190, 80, 90), "violin": (220, 110, 140), "solo": (240, 60, 120),
    "lone": (120, 30, 30), "pizz": (110, 140, 40), "trem": (170, 100, 170), "horn": (200, 160, 30), "clarinet": (60, 130, 120), "flute": (40, 160, 190), "vibes": (91, 61, 240),
    "bowed": (120, 100, 230), "glass": (120, 180, 230), "chime": (0, 150, 200), "bell": (180, 140, 0), "cellos": (170, 50, 20), "violas": (210, 60, 80), "violins": (240, 90, 130),
}
#: How long each rings by itself (seconds, about): what is drawn of it.
RINGS = {"piano": 2.6, "harp": 1.6, "vibes": 1.8, "chime": 1.8, "bell": 5, "pizz": 0.35}
SCENES = [
    ("the way in", -4, 0), ("one business", 0, 14), ("the slow page", 14, 25.5), ("the shutter", 25.5, 29), ("the in-tray", 29, 44), ("the presses", 44, 58), ("the ramp", 58, 68), ("the wheel", 68, 81),
    ("it runs down", 81, 84.6), ("silence", 85.0, 85.9), ("the storm", 85.9, 90.9), ("day breaks", 90.9, 98), ("the page opens", 98, 108), ("a reply", 108, 113.6), ("asleep", 113.6, 118),
    ("entered once", 118, 131), ("five stars", 131, 135), ("the year", 135, 139), ("booked again", 139, 143), ("six o'clock", 143, 150), ("the door", 150, 156), ("the end", 156, 160),
]
INST = re.compile(r"([a-z]+?)(\d{2,3})b?$")


def k_weighted(x):
    """x (2, n) as ITU-R BS.1770 hears it (48 kHz)."""
    from scipy.signal import lfilter

    y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], x)
    return lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], y)


def momentary(x, step=0.1, long=0.4):
    """Loudness (LUFS) of each 0.4 s, ten times a second."""
    y = k_weighted(x)
    p = np.concatenate([[0], np.cumsum((y**2).sum(0))])
    n, h = int(long * RATE), int(step * RATE)
    a = np.arange(0, x.shape[1] - n, h)
    return a / RATE + long / 2, -0.691 + 10 * np.log10(np.maximum((p[a + n] - p[a]) / n, 1e-10))


def integrated(x):
    """Loudness of all of it, as broadcasters measure it (what is far under the rest isn't counted)."""
    _, l = momentary(x)
    p = 10 ** ((l[l > -70] + 0.691) / 10)
    if not len(p):
        return -99.0
    gate = -0.691 + 10 * np.log10(p.mean()) - 10
    p = p[-0.691 + 10 * np.log10(p) > gate]
    return float(-0.691 + 10 * np.log10(p.mean()))


def note_name(n):
    return ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"][n % 12] + str(n // 12 - 1)


def sounding(d):
    """Every note, struck or held: (from, to, note, instrument, strength)."""
    out = []
    for at, what, n, v, hold, *_ in d["notes"]:
        if n is None:
            continue
        m = INST.match(what)
        inst = m.group(1)
        out.append((at, at + (hold or RINGS.get(inst, 1.0)), n, inst, v))
    for l in d["lines"]:
        if l["n"] is None:
            continue
        a = [p for p in l["at"] if p[1] > 0.012]
        run = []
        for p in a:
            if run and p[0] - run[-1][0] > 0.25:
                out.append((run[0][0], run[-1][0] + 0.1, l["n"], l["what"], max(q[1] for q in run)))
                run = []
            run.append(p)
        if run:
            out.append((run[0][0], run[-1][0] + 0.1, l["n"], l["what"], max(q[1] for q in run)))
    return sorted(out)


def draw(out, wav, d, a, z, w=1900, tall=420, spec=300, lev=110):
    x = read(wav)
    i0, i1 = int(a * RATE), min(x.shape[1], int(z * RATE))
    seg = x[:, i0:i1]
    left, lo, hi = 46, 24, 102
    im = Image.new("RGB", (w, tall + spec + lev + 66), PAPER)
    g = ImageDraw.Draw(im)
    small = font(12)
    X = lambda t: left + (t - a) / (z - a) * (w - left - 8)
    Y = lambda n: 20 + (hi - n) / (hi - lo) * tall
    for n in range(lo, hi):
        if n % 12 in (1, 3, 6, 8, 10):
            g.rectangle([left, Y(n + 0.5), w - 8, Y(n - 0.5)], fill=(243, 241, 235))
        if n % 12 == 0:
            g.line([left, Y(n - 0.5), w - 8, Y(n - 0.5)], fill=(205, 200, 190))
            g.text((8, Y(n) - 7), note_name(n), fill=INK, font=small)
    times = np.array(d["times"])
    # (Where the film stands: a grey ground.)
    still = np.abs(np.diff(times, prepend=times[0])) < 0.0012
    k = 0
    while k < len(still):
        if not still[k]:
            k += 1
            continue
        j = k
        while j < len(still) and still[j]:
            j += 1
        if (j - k) / 60 > 0.5 and j / 60 > a and k / 60 < z:
            g.rectangle([X(max(a, k / 60)), 20, X(min(z, j / 60)), 20 + tall], fill=(228, 226, 222))
        k = j
    # (The held ones as thick as they are strong.)
    for l in d["lines"]:
        hue = HUES.get(l["what"], (150, 150, 150))
        if l["n"] is None:
            continue
        for (t0, v0), (t1, v1) in zip(l["at"], l["at"][1:]):
            if t1 < a or t0 > z or t1 - t0 > 0.25 or v0 < 0.004:
                continue
            h = 1 + 9 * min(1, v0 / 0.5)
            g.rectangle([X(max(a, t0)), Y(l["n"]) - h / 2, X(min(z, t1)) + 1, Y(l["n"]) + h / 2], fill=tuple(int(c + (250 - c) * (0.55 - 0.55 * min(1, v0 / 0.3))) for c in hue))
    things = {}
    for at, what, n, v, hold, *_ in d["notes"]:
        if at > z or at < a - 6:
            continue
        if n is None:
            if at >= a:
                things.setdefault(re.sub(r"\d+b?$", "", what), []).append((at, v))
            continue
        inst = INST.match(what).group(1)
        hue = HUES.get(inst, (120, 120, 120))
        end = at + (hold or RINGS.get(inst, 1.0))
        if end < a:
            continue
        m = min(1, 0.25 + 1.3 * v)
        body = tuple(int(c + (246 - c) * (1 - 0.55 * m)) for c in hue)
        g.rectangle([X(max(a, at)), Y(n) - 2, X(min(z, end)), Y(n) + 2], fill=body)
        if at >= a:
            r = 2 + 5 * min(1, v)
            g.rectangle([X(at) - 1, Y(n) - r, X(at) + 3, Y(n) + r], fill=hue)
    y0 = 20 + tall + 4
    for i, (k, hits) in enumerate(sorted(things.items())):
        yy = y0 - 12 - 11 * (i % 9)
        for t, v in hits:
            g.line([X(t), yy, X(t), yy + 3 + 7 * min(1, v)], fill=(90, 90, 100))
        t = min(hits)[0]
        g.text((min(w - 60, X(t) + 4), yy - 3), k, fill=(110, 110, 120), font=font(10))
    used = {INST.match(n[1]).group(1) for n in d["notes"] if n[2] is not None and a - 2 < n[0] < z} | {l["what"] for l in d["lines"] if l["n"] is not None and any(a < p[0] < z for p in l["at"])}
    xx = left
    for k in [k for k in HUES if k in used]:
        g.rectangle([xx, 5, xx + 10, 15], fill=HUES[k])
        g.text((xx + 14, 3), k, fill=INK, font=small)
        xx += 24 + 7 * len(k)
    s, _ = spectrogram(seg.mean(0), w - left - 8, spec)
    im.paste(Image.fromarray(s), (left, y0))
    for f in (55, 110, 220, 440, 880, 1760, 3520, 7040):
        yy = y0 + spec * (1 - np.log(f / 27.5) / np.log(16000 / 27.5))
        g.text((6, yy - 6), str(f), fill=INK, font=font(10))
    # How loud: each 0.4 s, from -60 to -10 LUFS.
    y1 = y0 + spec + 4
    t, l = momentary(seg)
    yy = lambda v: y1 + lev * (-10 - max(-60, min(-10, v))) / 50
    for v in (-20, -30, -40, -50):
        g.line([left, yy(v), w - 8, yy(v)], fill=(215, 212, 205))
        g.text((14, yy(v) - 6), str(v), fill=INK, font=font(10))
    g.line([(X(a + q), yy(v)) for q, v in zip(t, l)], fill=(91, 61, 240), width=2)
    # Real seconds, and the film's.
    y2 = y1 + lev + 2
    step = max(1, round((z - a) / 30))
    for q in range(int(np.ceil(a)), int(z) + 1, step):
        g.line([X(q), y2, X(q), y2 + 4], fill=INK)
        g.text((X(q) + 2, y2 + 2), str(q), fill=INK, font=font(10))
        i = min(len(times) - 1, int(q * 60))
        g.text((X(q) + 2, y2 + 15), f"{times[i]:.1f}", fill=(150, 90, 40), font=font(10))
    g.text((4, y2 + 2), "real", fill=INK, font=font(10))
    g.text((4, y2 + 15), "film", fill=(150, 90, 40), font=font(10))
    im.save(out, quality=88)


def main():
    v = sys.argv[1:]
    opt = lambda k, o=None: v[v.index(k) + 1] if k in v else o
    if "--levels" in v:
        i = v.index("--levels")
        x, d = read(v[i + 1]), json.load(open(v[i + 2]))
        times = np.array(d["times"])
        print(f"all of it: {integrated(x):.1f} LUFS, peak {db(np.abs(x).max()):.1f} dB, as one channel {integrated(np.stack([x.mean(0)] * 2)):.1f} LUFS")
        t, l = momentary(x)
        for name, a, z in SCENES:
            i = np.where((times >= a) & (times < z))[0]
            if len(i) < 30:
                continue
            r = (t > i[0] / 60) & (t < i[-1] / 60)
            if not r.any():
                continue
            seg = x[:, int(i[0] / 60 * RATE) : int(i[-1] / 60 * RATE)]
            m = seg.mean(0)
            print(f"  {name:16s} {(i[-1] - i[0]) / 60:5.1f} s   {integrated(seg):6.1f} LUFS, loudest moment {l[r].max():6.1f}, quietest {l[r].min():6.1f}, peak {db(np.abs(seg).max()):6.1f} dB; one channel {db(np.sqrt((m**2).mean())) - db(np.sqrt((seg**2).mean())):+.1f} dB")
        return
    if "--clashes" in v:
        d = json.load(open(v[v.index("--clashes") + 1]))
        a, z = float(opt("--from", -99)), float(opt("--to", 9999))
        times = np.array(d["times"])
        notes = [n for n in sounding(d)]
        seen = {}
        for i, (s0, e0, n0, i0, v0) in enumerate(notes):
            for s1, e1, n1, i1, v1 in notes[i + 1 :]:
                if s1 >= e0:
                    break
                # (A half-tone, or one with octaves between: a seventh is a colour.)
                if (max(n0, n1) - min(n0, n1)) % 12 != 1:
                    continue
                long = min(e0, e1) - s1
                T = times[min(len(times) - 1, max(0, int(s1 * 60)))]
                # (What has all but died away doesn't clash: a struck note loses half its strength in about a third of its ring.)
                left = v0 * 0.5 ** (3 * (s1 - s0) / max(0.3, RINGS.get(i0, 99)))
                if long > 0.25 and a <= T <= z and min(left, v1) > 0.05:
                    seen.setdefault((round(float(T), 1), note_name(n0), note_name(n1), i0, i1), (long, left, v1))
        for (T, n0, n1, i0, i1), (long, v0, v1) in sorted(seen.items()):
            print(f"  {T:7.1f}  {n0:4s} ({i0} {v0:.2f}) with {n1:4s} ({i1} {v1:.2f}) for {long:.1f} s")
        return
    out, wav, d = v[0], v[1], json.load(open(v[2]))
    a, z = float(opt("--from", 0)), float(opt("--to", len(d["times"]) / 60))
    if "--film" in v:
        times = np.array(d["times"])
        a, z = [float(np.argmax(times >= q)) / 60 if (times >= q).any() else len(times) / 60 for q in (a, z)]
    draw(out, wav, d, a, z, int(opt("--w", 1900)), int(opt("--tall", 420)))


if __name__ == "__main__":
    main()
