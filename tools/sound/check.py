"""
Checks the cooked packs as the page gets them: the MP3s, decoded again, each clip taken from where bank.ts says it is.

    python tools/sound/check.py [--all]      (exit code 1 if one fails; --all: every clip, not only the odd ones)

For each clip:
  its place     the blip at the head of its pack is found, and is alone there
  its note      within 5 cents of the note it is named after
  its ends      it begins and stops without a click (its first and last samples, against its peak)
  its turns     from every turning point to every other the wave goes on (how much the jump is over its usual step from
                sample to sample); no step in level there, beyond what it does by itself anyway; how much it breathes
  its loudness  its loudest 0.4 s (LUFS), and its peak
"""
import json
import os
import re
import sys

from ears import RATE, cents, db, midi, pitch, read, rms

import numpy as np
from scipy import signal

from cook import heard, loud, voted

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
NOTE = re.compile(r"([a-z]+?)(\d{2,3})b?$")
PLUCKED = ("pizz", "pluck")


def bank():
    s = open(os.path.join(ROOT, "components", "story", "film", "bank.ts"), encoding="utf8").read()
    packs = [(a, int(b), float(c)) for a, b, c in re.findall(r'\["([\w.]+)", (\d+), ([\d.]+)\]', s)]
    insts = re.findall(r"^  (\w+): \[[\d, ]+\],$", s.split("CLIPS")[0], re.M)
    clips = {n: json.loads(v) for n, v in re.findall(r"^  (\w+): (\[[^\]]+\]),$", s.split("CLIPS")[1], re.M)}
    return packs, insts, clips


def blip(x):
    """Where the pack's blip is (as band.ts finds it): the strongest sample of its first 8,000."""
    return int(np.argmax(np.abs(x[:8000])))


def seam(y, points):
    """What the page does to a held note once it is decoded (band.ts `ready`): 20 ms on either side of its turning points are made one and the same."""
    n = int(0.02 * RATE)
    a = points[0]
    for b in points[1:]:
        k = (np.arange(n) + 1) / n
        y[b - n : b] += (y[a - n : a] - y[b - n : b]) * k
        m = min(n, len(y) - b)
        k = 1 - np.arange(m) / n
        y[b : b + m] += (y[a : a + m] - y[b : b + m]) * k


def out_of(inst, seg, to):
    """How high it is (Hz), measured as fits the instrument."""
    f = 440 * 2 ** ((to - 69) / 12)
    if inst in PLUCKED:
        return voted(seg, f)[0]
    if inst == "bell":
        low = signal.butter(4, [1.7 * f, 2.4 * f], "band", fs=RATE, output="sos")
        return heard(signal.sosfiltfilt(low, seg), 2 * f, window=0.2) / 2
    return pitch(seg, f, inharmonic=inst == "piano")[0]


def main():
    every = "--all" in sys.argv
    packs, insts, clips = bank()
    data, zero, bad = [], [], []
    for f, size, seconds in packs:
        p = os.path.join(ROOT, "public", "story", "sound", f)
        if os.path.getsize(p) != size:
            bad.append(f"{f}: its size isn't what bank.ts says")
        x = read(p)[0]
        b = blip(x)
        # (Alone: nothing else within 50 ms is a tenth as loud.)
        near = np.abs(x[max(0, b - 2400) : b + 2400]).copy()
        near[min(b, 2400) - 100 : min(b, 2400) + 100] = 0
        if abs(x[b]) < 0.4 or near.max() > 0.1 * abs(x[b]):
            bad.append(f"{f}: its blip isn't clear")
        data.append(x)
        zero.append(b)
        print(f"{f:22s} {size / 1024:5.0f} KB {len(x) / RATE:6.1f} s, blip at {b / RATE * 1000:.1f} ms, {db(abs(x[b])):.1f} dB")
    worst = {"cents": 0.0, "round": 0.0, "step": 0.0, "ends": -99.0}
    for name, (k, at, n, *ring) in clips.items():
        x, o = data[k], zero[k]
        y = x[o + round(at * RATE) : o + round((at + n) * RATE)]
        if ring:
            ring = [int(round(v * RATE)) for v in ring]
            seam(y, ring)
        pk = float(np.abs(y).max())
        m = NOTE.match(name)
        said, wrong = [], []
        if m and m.group(1) in insts:
            to = int(m.group(2))
            if ring:
                seg = y[ring[0] : ring[-1]]
            else:
                a = int((0.02 if m.group(1) in PLUCKED else 0.12) * RATE)
                seg = y[a : a + int((min(0.35, n * 0.8) if m.group(1) in PLUCKED else min(1.5, n * 0.6)) * RATE)]
            c = cents(out_of(m.group(1), seg, to), to)
            worst["cents"] = max(worst["cents"], abs(c))
            said.append(f"{c:+5.1f} c")
            if abs(c) > 5:
                wrong.append("out of tune")
        # Its ends: over the first and the last half a millisecond.
        first, last = db(float(np.abs(y[:24]).max()) / pk), db(float(np.abs(y[-24:]).max()) / pk)
        if not (ring and ring[0] < 0.04 * RATE):
            worst["ends"] = max(worst["ends"], first)
            if first > -24:
                wrong.append("begins with a step")
        if not ring:
            worst["ends"] = max(worst["ends"], last)
            if last > -30:
                wrong.append("stops with a step")
        said.append(f"ends {first:5.0f} {last:5.0f} dB")
        if ring:
            first, last = ring[0], ring[-1]
            every_ = np.abs(y[first + 2 : last] - 2 * y[first + 1 : last - 1] + y[first : last - 2])
            w = int(0.05 * RATE)
            e = np.array([db(rms(y[i : i + w])) for i in range(first, last - w, w // 2)])
            usual = float(np.percentile(np.abs(np.diff(e)), 98))
            slow = np.convolve(10 ** (e / 10), np.ones(8) / 8, "valid")
            breath = 10 * np.log10(slow.max() / slow.min())
            jump = step = 0.0
            for b in ring[1:]:
                for a in ring[:-1]:
                    # (How well the last samples say the next one, by going straight on: at the turn, and everywhere else.)
                    j = np.concatenate([y[b - 40 : b], y[a : a + 40]])
                    err = np.abs(j[2:] - 2 * j[1:-1] + j[:-2])
                    jump = max(jump, float(err[36:41].max() / np.percentile(every_, 99)))
                    # Its level over the turn, in steps of 25 ms: 50 ms of it at a time.
                    z = np.concatenate([y[b - 4 * w : b], y[a : a + 4 * w]])
                    d = np.abs(np.diff([db(rms(z[i : i + w])) for i in range(0, len(z) - w, w // 2)]))
                    step = max(step, float(d.max()))
            worst["round"] = max(worst["round"], jump)
            worst["step"] = max(worst["step"], step - usual)
            said.append(f"stretches {' '.join(f'{(b - a) / RATE:.2f}' for a, b in zip(ring, ring[1:]))} s, jump {jump:3.1f} of its usual, a turn {step:4.1f} dB (usual {usual:4.1f}), breathes {breath:4.1f} dB")
            if jump > 1.5:
                wrong.append("has a step where it turns")
            if step > usual * 1.15 + 1.0:
                wrong.append("a jump in level where it turns")
        l = loud(y)
        said.append(f"{l:5.1f} LUFS peak {db(pk):5.1f}")
        if pk > 0.9:
            wrong.append("too high")
        if wrong or every:
            print(f"  {name:11s} {'; '.join(said)}{'   <- ' + ', '.join(wrong) if wrong else ''}")
        if wrong:
            bad.append(name)
    print(f"{len(clips)} clips; the worst: {worst['cents']:.1f} cents off, a loop's jump {worst['round']:.1f} of its usual step, {worst['step']:.1f} dB more than usual at a seam, {worst['ends']:.0f} dB at an end")
    print("FAIL " + ", ".join(bad) if bad else "PASS every clip")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
