"""
What gives away a score that is built from single recordings, measured (the numbers in docs/STORY-SOUND.md are from here).

    python proof.py tuning [notes.json]     every note's recording against equal temperament, as the page has it; with the
                                            notes of a performance: which instruments hold the same note, and how they beat
    python proof.py rounds [notes.json]     every recording that goes round: can its round be heard?
    python proof.py again  notes.json       the same recording twice in a row
    python proof.py clicks sound.wav notes.json    clicks in the finished sound; tails that are cut off
    python proof.py balance sound.wav notes.json [--low low.wav low.json]   the long-term spectrum; in one channel; and, with
                                            the night's low notes alone (film-sound.mjs --only), on a laptop's loudspeakers
"""
import json
import math
import os
import re
import sys

from ears import RATE, db, hz, name, read, rms

import numpy as np
from scipy import signal

from check import NOTE, PLUCKED, ROOT, bank, blip, out_of, seam
from cook import heard

# How far out a note may be (cents): struck ones are heard clearly, bowed and blown ones move by themselves, and so do the
# contrabass's plucked strings (on the low B flat the first partial lies 19 cents under the second: it is set between them).
BOWED = {"bass", "cello", "viola", "violin", "cellos", "violas", "violins", "lone", "trem", "solo", "horn", "flute", "clarinet", "pluck"}


def decoded():
    """Every clip as the page plays it: (samples, its turning points)."""
    packs, insts, clips = bank()
    data = []
    for f, _, _ in packs:
        x = read(os.path.join(ROOT, "public", "story", "sound", f))[0]
        data.append((x, blip(x)))
    out = {}
    for n, (k, at, long, *ring) in clips.items():
        x, o = data[k]
        y = x[o + round(at * RATE) : o + round((at + long) * RATE)].copy()
        if ring:
            ring = [int(round(v * RATE)) for v in ring]
            seam(y, ring)
        out[n] = (y, ring)
    return out, insts


def ways(inst, seg, to):
    """Its pitch in cents from the note, measured in two ways: by the peaks of its spectrum, and by how its partials' phases turn."""
    f = hz(to)
    if inst == "bell":
        return (1200 * math.log2(out_of(inst, seg, to) / f),) * 2
    if inst in ("chime", "vibes", "bowed", "glass"):
        # (Bars and glasses: only their first partial makes the note, the others are no multiples of it.)
        low = signal.butter(4, [0.7 * f, 1.4 * f], "band", fs=RATE, output="sos")
        seg = signal.sosfiltfilt(low, seg)
    if inst in PLUCKED:
        # (The strongest partial alone, and what all of them agree on.)
        size = 1 << 20
        w = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), size))
        k = max(range(1, 4), key=lambda k: w[int(f * k * 0.97 * size / RATE) : int(f * k * 1.03 * size / RATE)].max())
        i = int(f * k * 0.97 * size / RATE)
        a = (i + int(np.argmax(w[i : int(f * k * 1.03 * size / RATE)]))) * RATE / size / k
        b = out_of(inst, seg, to)
    else:
        a, b = out_of(inst, seg, to), heard(seg, f, inst == "piano", 0.25)
    return 1200 * math.log2(a / f), 1200 * math.log2(b / f)


def tuning(notes=None):
    clips, insts = decoded()
    off = {}
    for n, (y, ring) in clips.items():
        m = NOTE.match(n)
        if not (m and m.group(1) in insts):
            continue
        i, to = m.group(1), int(m.group(2))
        long = len(y) / RATE
        a, z = (0.02, 0.02 + min(0.35, long * 0.8)) if i in PLUCKED else (0.12, 0.12 + min(1.5, long * 0.6))
        off[n] = ways(i, y[ring[0] : ring[-1]] if ring else y[int(a * RATE) : int(z * RATE)], to)
    by = {}
    for n, c in off.items():
        by.setdefault(NOTE.match(n).group(1), []).append((n, c))
    bad = 0
    print("Tuning against equal temperament (A = 440), in cents: by the peaks of the spectrum / by the turning of the partials' phases (plucked: the strongest partial / what all of them agree on). The packs as they are decoded.")
    for i, v in by.items():
        most = 10 if i in BOWED else 6
        wrong = [a[0] for a in v if max(map(abs, a[1])) > most]
        bad += len(wrong)
        print(f"  {i:9s} {'  '.join(f'{name(int(NOTE.match(n).group(2)))}{"b" if n[-1] == "b" else ""} {c[0]:+.1f}/{c[1]:+.1f}' for n, c in v)}{'   <- ' + ', '.join(wrong) if wrong else ''}")
    for k, how in enumerate(("the first way", "the second")):
        every = [abs(c[k]) for c in off.values()]
        print(f"  {how}: {np.mean(every):.1f} cents out on average, {max(every):.1f} at most ({max(off, key=lambda n: abs(off[n][k]))})")
    print(f"{'FAIL' if bad else 'PASS'} {len(off)} notes, none further out than 6 cents (bowed, blown, and the contrabass plucked: 10)")
    if notes:
        bad += together(json.load(open(notes, encoding="utf8")), {n: (c[0] + c[1]) / 2 for n, c in off.items()})
    return bad


def picks(insts_notes, inst, n):
    """The recording a held note is played from, as band.ts `pick` has it."""
    return min(insts_notes[inst], key=lambda k: (abs(k - n), -k))


def together(d, off):
    """Held notes of the same name (or an octave apart) at the same time, from different recordings: how fast they beat."""
    s = open(os.path.join(ROOT, "components", "story", "film", "bank.ts"), encoding="utf8").read()
    have = {a: [int(x) for x in b.split(",")] for a, b in re.findall(r"^  (\w+): \[([\d, ]+)\],$", s.split("CLIPS")[0], re.M)}
    spans = []
    for at, what, n, v, hold, on, _, rate, *_ in d["notes"]:
        if n is not None and hold > 0.7:
            # (As high as it was really played: its recording's own note, and how fast that went.)
            m = NOTE.match(what)
            spans.append((at, at + hold, n, what, m.group(1), hz(int(m.group(2))) * rate))
    for l in d["lines"]:
        if l["n"] is None or l.get("bend"):
            continue
        clip = f"{l['what']}{picks(have, l['what'], l['n'])}"
        t = [a for a, v in l["at"] if v > 0.02]
        i = 0
        while i < len(t):
            j = i
            while j + 1 < len(t) and t[j + 1] - t[j] < 0.3:
                j += 1
            spans.append((t[i], t[j], l["n"], clip, l["what"], hz(l["n"])))
            i = j + 1
    worst = {}
    for i, a in enumerate(spans):
        for b in spans[i + 1 :]:
            apart = abs(a[2] - b[2])
            long = min(a[1], b[1]) - max(a[0], b[0])
            if a[3] == b[3] and a[2] == b[2] or apart % 12 or apart > 12 or long < 0.7:
                continue
            fa, fb = (x[5] * 2 ** (off[x[3]] / 1200) for x in (a, b))
            beat = abs(fa - fb) if not apart else abs(max(fa, fb) - 2 * min(fa, fb))
            key = (*sorted([f"{a[4]} {name(a[2])}", f"{b[4]} {name(b[2])}"]),)
            if beat > worst.get(key, (0,))[0]:
                worst[key] = (beat, max(a[0], b[0]), long)
    rows = sorted(worst.items(), key=lambda x: -x[1][0])
    print(f"Held together on the same note, or an octave apart: {len(rows)} pairs; the fastest beats:")
    for (a, b), (beat, at, long) in rows[:12]:
        print(f"  {a:12s} {b:12s} {beat:4.2f} Hz (first at {at:.0f} s, {long:.1f} s together)")
    print(f"{'PASS' if not rows or rows[0][1][0] < 1 else 'FAIL'} none beats faster than {rows[0][1][0] if rows else 0:.2f} Hz")
    return bool(rows and rows[0][1][0] >= 1)


OCTAVES = [63, 125, 250, 500, 1000, 2000, 4000, 8000]


def levels(x, step=0.02):
    """How loud it is in each octave, a step every 20 ms (each over 50 ms), round and round (dB); and all of it."""
    hop, n = int(step * RATE), len(x)
    # (Three rounds of it, the middle one kept: a filter has no beginning there.)
    z = np.tile(x, 3)
    out = []
    for c in [None] + OCTAVES:
        y = z if c is None else signal.sosfilt(signal.butter(2, [c / 1.41, min(c * 1.41, RATE * 0.49)], "band", fs=RATE, output="sos"), z)
        q = np.concatenate([[0], np.cumsum(y * y)])
        w = int(0.05 * RATE)
        at = n + np.arange(0, n - hop // 2, hop)
        out.append(10 * np.log10(np.maximum((q[at + w // 2] - q[at - w // 2]) / w, 1e-14)))
    return np.array(out)


def odd(k, i):
    x = math.sin(k * 12.9898 + i * 78.233) * 43758.5453
    return x - math.floor(x)


def held(y, turns, seconds, k):
    """A note held for so long, as the band holds it (band.ts `rounds` and `turn`): from turning point to turning point."""
    out = [y[: turns[0]]]
    if len(turns) == 2:
        n = turns[1] - turns[0]
        return np.concatenate(out + [y[turns[0] : turns[1]]] * int(seconds * RATE / n + 1))
    here, again, long, t = 0, 1, 0, 0.0
    nxt = 0 if odd(k, 0) < 0.4 else 1
    while long < seconds * RATE:
        out.append(y[turns[here] : turns[here + 1]])
        long += len(out[-1])
        t += len(out[-1]) / RATE
        again = again + 1 if nxt == here else 1
        here = nxt
        nxt = 1 - here if again > 1 or odd(k, k * 0.37 + round(t * 60) / 60) < 0.6 else here
    return np.concatenate(out)


def period(x, step=0.02):
    """
    Does it come round? Its level, and the level of each octave that is within 15 dB of the strongest: how much each is like
    itself a while later (0.6 to 12 s; 1: the same again), all of them together. Back: the most alike it ever is, after how long.
    """
    hop = int(step * RATE)
    w = int(0.05 * RATE)
    n = (len(x) - w) // hop
    rows = []
    for c in [None] + OCTAVES:
        y = x if c is None else signal.sosfilt(signal.butter(2, [c / 1.41, min(c * 1.41, RATE * 0.49)], "band", fs=RATE, output="sos"), x)
        q = np.concatenate([[0], np.cumsum(y * y)])
        at = np.arange(n) * hop
        rows.append(np.maximum((q[at + w] - q[at]) / w, 1e-14))
    p = np.array(rows)
    mean = 10 * np.log10(p.mean(1))
    p = p[[0] + [i for i in range(1, len(p)) if mean[i] > mean[1:].max() - 15]]
    # (Smoothed over a tenth of a second: what is quicker is a player's own vibrato.)
    e = 10 * np.log10(np.array([np.convolve(r, np.ones(5) / 5, "valid") for r in p]))
    e -= e.mean(1, keepdims=True)
    m = e.shape[1]
    size = 1 << int(math.ceil(math.log2(2 * m)))
    r = np.fft.irfft(np.abs(np.fft.rfft(e, size, axis=1)) ** 2, size, axis=1)[:, : m // 2].sum(0)
    r = r / np.arange(m, m - m // 2, -1) / (r[0] / m)
    a, z = int(0.6 / step), min(len(r), int(12 / step))
    k = a + int(np.argmax(r[a:z]))
    return float(r[k]), k * step, float(np.percentile(e[0], 95) - np.percentile(e[0], 5))


def rounds(notes=None):
    """Every held recording, held for a minute: is there a time after which it is the same again? (One loop, round and round: 1.0.)"""
    clips, insts = decoded()
    worst = {}
    for n, (y, ring) in clips.items():
        if not ring:
            continue
        got = [period(held(y, ring, 60, k)) for k in (1, 2, 3)]
        most = max(got)
        worst[n] = most[0]
        print(f"  {n:11s} {' + '.join(f'{(b - a) / RATE:.2f}' for a, b in zip(ring, ring[1:])):12s} s; most like itself after {most[1]:5.2f} s: {most[0]:.2f}; its level sways {most[2]:.1f} dB{'   (one stretch)' if len(ring) == 2 else ''}")
    two = [v for n, v in worst.items() if len(clips[n][1]) > 2]
    print(f"{len(two)} held notes with two stretches: {np.mean(two):.2f} on average, {max(two):.2f} at most")
    return max(two) > 0.8


THIRDS = [1000 * 2 ** (k / 3) for k in range(-13, 10)]  # 50 Hz to 8 kHz


def spectrum(x):
    """The long-term spectrum of (channels, n): power for each Hz, in every third of an octave (dB), and the gate it was taken through."""
    n = 1 << 14
    hop = n // 2
    h = np.hanning(n)
    p = np.zeros(n // 2 + 1)
    m = 0
    one = np.atleast_2d(x)
    frames = [i for i in range(0, one.shape[1] - n, hop)]
    # (What is 25 dB softer than the rest of it doesn't count: the silence, and the film standing still.)
    e = np.array([np.mean(one[:, i : i + n] ** 2) for i in frames])
    keep = e > np.mean(e) * 10 ** (-2.5)
    for i, k in zip(frames, keep):
        if k:
            p += np.mean(np.abs(np.fft.rfft(one[:, i : i + n] * h)) ** 2, axis=0)
            m += 1
    p /= max(1, m) * np.sum(h**2) * RATE / 2
    f = np.fft.rfftfreq(n, 1 / RATE)
    return np.array([10 * np.log10(np.mean(p[(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))]) + 1e-16) for c in THIRDS])


def again(notes):
    """
    The same recording again within two seconds: at the same pitch (a third of a half-tone) and as strongly (1 dB); and the
    very same touch, which gives a machine away: pitch, strength and colour all alike (3 cents, 0.2 dB, 1%).
    """
    d = json.load(open(notes, encoding="utf8"))
    rows = sorted((n for n in d["notes"]), key=lambda r: r[0])
    last, same, near, many = {}, {}, {}, {}
    close = 0
    for r in rows:
        at, what, n, v, rate, T, top = r[0], r[1], r[2], r[3], r[7], r[6], r[8]
        many[what] = many.get(what, 0) + 1
        for q in last.get(what, []):
            if 0.0005 < at - q[0] < 2 and abs(12 * math.log2(rate / q[7])) < 0.3:
                near.setdefault(what, []).append((at - q[0], T))
                p, l = 12 * math.log2(rate / q[7]), 20 * math.log10(v / q[3])
                close += abs(l) < 1
                if abs(p) < 0.03 and abs(l) < 0.2 and (not top or abs(top / q[8] - 1) < 0.01):
                    same.setdefault(what, []).append((at - q[0], T, p, l, top))
        last[what] = [q for q in last.get(what, []) if at - q[0] < 2] + [r]
    print(f"{len(rows)} notes and things from {len(many)} recordings; {sum(map(len, near.values()))} come from the same recording at the same pitch as one less than 2 s before them ({', '.join(f'{k} {len(v)}' for k, v in sorted(near.items(), key=lambda x: -len(x[1]))[:6])} ...), {close} of those about as strongly as that; {sum(map(len, same.values()))} are the very same touch:")
    for what, v in sorted(same.items(), key=lambda x: -len(x[1])):
        print(f"  {what:10s} {len(v):3d} of {many[what]:3d}   " + "  ".join(f"{T:.1f} s (after {a:.2f}; {p:+.2f} half-tones, {l:+.1f} dB)" for a, T, p, l, _ in v[:4]) + (" ..." if len(v) > 4 else ""))
    return sum(map(len, same.values()))


def clicks(sound, notes):
    """
    Clicks in the finished sound: the recordings have (nearly) nothing above 17 kHz, a step has. So: bursts up there, a
    quarter of a millisecond long, far above the ten milliseconds round them; and what began there, if anything did (things
    that are struck are allowed to click). And tails: how soon whatever is let go is gone (26 dB softer).
    """
    x = read(sound)
    d = json.load(open(notes, encoding="utf8"))
    high = signal.butter(8, 17000, "high", fs=RATE, output="sos")
    y = signal.sosfilt(high, x, axis=1)
    n = 12
    m = x.shape[1] // n
    e = (y[:, : m * n] ** 2).reshape(2, m, n).mean(2).max(0)
    all_ = (x[:, : m * n] ** 2).reshape(2, m, n).mean(2).max(0)
    k = 40
    around = signal.medfilt(e, 2 * k + 1) + 1e-14
    loud = np.convolve(all_, np.ones(200) / 200, "same") + 1e-12
    hits = np.where((e > 100 * around) & (e > 1e-9) & (e > loud * 10 ** (-4.5)))[0]
    groups = []
    for i in hits:
        if groups and i - groups[-1][-1] < 40:
            groups[-1].append(i)
        else:
            groups.append([i])
    starts = np.array(sorted(r[0] for r in d["notes"]))
    t = np.array(d["times"])
    odd_ones = []
    for g in groups:
        i = max(g, key=lambda i: e[i])
        at = i * n / RATE
        j = np.searchsorted(starts, at)
        before = min((at - s for s in starts[max(0, j - 40) : j] if at - s < 0.6), default=9)
        # (Within the first moment of something struck.)
        if any(-0.004 < at - s < 0.12 for s in starts[max(0, j - 40) : j + 2]):
            continue
        odd_ones.append((at, float(t[min(len(t) - 1, int(at / d["dt"]))]), 10 * math.log10(e[i]), 10 * math.log10(e[i] / loud[i]), before))
    print(f"{len(groups)} bursts above 17 kHz; {len(odd_ones)} of them where nothing was struck in the 0.12 s before:")
    for at, T, a, b, before in odd_ones[:20]:
        print(f"  {at:7.2f} s (film {T:6.2f}): {a:.0f} dB, {b:+.0f} dB beside all that is heard there; the last thing began {before:.2f} s before")
    # Tails: exp(-t / tau) is 26 dB down after 3 tau; the band lets go with a quarter of `out`, or a fifth of its seconds.
    short = [(r[6], r[1], 0.75 * r[9]) for r in d["notes"] if r[4] and 0.75 * r[9] < 0.06]
    drops = [(q[5], q[2], 0.6 * q[4], q[3]) for q in d.get("drops", [])]
    cut = [q for q in drops if q[2] < 0.06]
    print(f"tails: {sum(1 for r in d['notes'] if r[4])} notes let go as written, {len(short)} of them gone in less than 60 ms; {len(drops)} let go before their time (a part gives way to the next, the silence, too many at once), {len(cut)} of them in less than 60 ms")
    for q in (short + cut)[:12]:
        print("  ", q)
    return len(odd_ones) + len(short) + len(cut)


def bar(v, lo=-12, hi=12):
    w = 24
    k = int(round((max(lo, min(hi, v)) - lo) / (hi - lo) * w))
    line = ["."] * (w + 1)
    line[w // 2] = "|"
    line[k] = "#"
    return "".join(line)


def balance(sound, notes, *rest):
    """The long-term spectrum by night and by day, against a line of -4.5 dB an octave; what one loudspeaker loses; a laptop's own."""
    x = read(sound)
    d = json.load(open(notes, encoding="utf8"))
    t = np.array(d["times"])
    real = lambda s: int(np.argmax(t >= s)) * d["dt"] if (t >= s).any() else len(t) * d["dt"]
    parts = {"night": (real(0), real(84.6)), "day": (real(90.9), real(160))}
    bad = 0
    for k, (a, z) in parts.items():
        if z - a < 5:
            continue
        s = x[:, int(a * RATE) : int(z * RATE)]
        l = spectrum(s)
        c = np.array(THIRDS)
        use = (c > 95) & (c < 8300)
        line = -4.5 * np.log2(c / 1000)
        off = l - line
        off -= np.mean(off[use])
        m = spectrum(s.mean(0))
        down = l - m
        print(f"{k}: dB over or under the line of -4.5 dB an octave, by thirds of an octave; and what is lost in one channel")
        for i, f in enumerate(c):
            if f < 45:
                continue
            wrong = (use[i] and abs(off[i]) > 5) or (f > 57 and down[i] > 2)
            bad += bool(wrong)
            print(f"  {f:6.0f} Hz {l[i]:6.1f}  {off[i]:+5.1f} {bar(off[i])}  mono {-down[i]:+4.1f}{'  <-' if wrong else ''}")
        slope = np.polyfit(np.log2(c[use]), l[use], 1)[0]
        print(f"  its own slope: {slope:.1f} dB an octave from 100 Hz to 8 kHz; the furthest from the line {np.abs(off[use]).max():.1f} dB; the most lost in one channel {down[c > 57].max():.1f} dB")
    if rest and rest[0] == "--low":
        bad += readable(x, read(rest[1]), json.load(open(rest[2], encoding="utf8")))
    return bad


def readable(x, low, d):
    """
    A laptop's loudspeakers have nothing below 180 Hz: is the night's low line still there? Its notes are read by their
    overtones, if two or more of them stand out from the rest of the music. (`low`: the low notes alone, from the same place on.)
    """
    n = min(x.shape[1], low.shape[1])
    high = signal.butter(4, 180, "high", fs=RATE, output="sos")
    a, b = (signal.sosfilt(high, v[:, :n].mean(0)) for v in (x, low))
    rest = a - b
    size = 1 << 15
    f = np.fft.rfftfreq(size, 1 / RATE)
    poor, all_ = [], 0
    seen = -9
    counts = []
    for r in sorted(d["notes"]):
        at, what, note = r[0], r[1], r[2]
        # (Notes that begin together are one.)
        if at - seen < 0.1 or (at + 0.45) * RATE > n:
            continue
        seen = at
        i = int((at + 0.03) * RATE)
        w = np.hanning(int(0.4 * RATE))
        p, q = (np.abs(np.fft.rfft(v[i : i + len(w)] * w, size)) ** 2 for v in (b, rest))
        f0 = hz(note)
        out = []
        for k in range(2, 40):
            c = f0 * k
            if c < 180:
                continue
            if c > 1600:
                break
            s = (f > c * 2 ** (-0.5 / 12)) & (f < c * 2 ** (0.5 / 12))
            if p[s].sum() > q[s].sum() * 10 ** (-0.4):
                out.append(k)
        all_ += 1
        counts.append(len(out))
        if len(out) < 2:
            poor.append(f"{name(note)} at {r[6]:.1f} s")
    kw = lambda v: 10 * math.log10(np.mean(v**2) + 1e-15)
    print(f"on a laptop (nothing below 180 Hz): {all_} low notes of the night; {np.mean(counts):.1f} of their overtones up to 1600 Hz stand out from the rest, on average; fewer than two: {len(poor)} ({', '.join(poor[:12])}{' ...' if len(poor) > 12 else ''})")
    print(f"  the low line there is {kw(b) - kw(rest):+.1f} dB beside everything else (with all of its bass: {kw(low[:, :n].mean(0)) - kw(x[:, :n].mean(0) - low[:, :n].mean(0)):+.1f} dB)")
    return len(poor) > 0.1 * all_


if __name__ == "__main__":
    what, *rest = sys.argv[1:]
    fine = {"tuning": tuning, "rounds": rounds, "again": again, "clicks": clicks, "balance": balance}[what](*rest)
    sys.exit(1 if fine is True or (isinstance(fine, int) and fine) else 0)
