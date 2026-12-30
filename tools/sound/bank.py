"""
Cooks the sound packs: takes the recordings (recipe.py says which), bends them to pitch, cuts, filters and levels them, makes
the held ones go round without a seam, and writes them out as a few MP3s and the list the page finds them by.

    python tools/sound/bank.py [--only press,year] [--raw C:/Nerodyn/story-film/sound/raw] [--wav folder] [--dry]

--only: these packs; the others stay as they are.

Out: public/story/sound/<pack>.<hash>.mp3 and components/story/film/bank.ts. What was done to each: tools/sound/bank.json.
The recordings themselves are not in the repository (get.mjs and licence.mjs fetch them again).
"""
import glob
import hashlib
import json
import math
import os
import re
import subprocess
import sys

from ears import FFMPEG, RATE, db, hz, midi, name, onset, pitch, read, rms

import numpy as np

from cook import apart, bend, even, fades, heard, level, loud, one, quicker, round_and_round, sieve, shelf, tame, tuned
from recipe import CLIPS, LIB, PACKS

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RAW = "C:/Nerodyn/story-film/sound/raw"
# Every clip's loudest moment is this loud (LUFS); the score says how loud it is played.
REF = -23.0
# The head of a pack: silence, one blip, silence. Decoders cut their beginning differently: the page finds the blip and counts from there.
HEAD, BLIP = int(0.12 * RATE), int(0.06 * RATE)
GAP = int(0.05 * RATE)
LEAD = int(0.03 * RATE)
# How finely each pack is written (LAME's VBR scale: 0 is best).
FINE = {"door": 4, "hall": 5, "page": 5, "press": 5, "turn": 5, "day": 5, "bows": 5, "year": 5}

_seen = {}


def recording(src, part=None):
    """One channel of it, and where it is; or a part of it (cook.py `apart`)."""
    if part:
        x, p = recording(src)
        if (p, part) not in _seen:
            _seen.update({(p, k): v for k, v in apart(x).items()})
        return _seen[p, part], p
    lib, f = src if isinstance(src, tuple) else ("things", src + ".*")
    got = glob.glob(os.path.join(RAW, lib, glob.escape(f).replace("[*]", "*").replace("[?]", "?")))
    if not got:
        raise SystemExit(f"no recording: {lib} {f}")
    p = sorted(got)[0].replace("\\", "/")
    if p not in _seen:
        _seen[p] = one(read(p))
    return _seen[p], p


def piece(c):
    """A part of a mix, or a cut: a stretch of a recording, bent, filtered, faded."""
    x, p = recording(c["src"], c.get("part"))
    a = int(c.get("at", 0) * RATE)
    r = c.get("rate", 1.0)
    y = x[a : a + int(c["n"] * RATE * (1 if r >= 1 else 1)) + 400]
    y = bend(y, r) if r != 1 else y.copy()
    y = sieve(y, c.get("low"), c.get("high"), c.get("order", 2))[: int(c["n"] * RATE / r)]
    if c.get("back"):
        y = fades(y, c.get("ins", 0.0015), 0.01)[::-1]
    return y, p


def swarm(c, done):
    """Many pieces of china at once, for ever: the single clinks at chance times, so many a second, end to beginning."""
    rng = np.random.default_rng(c["seed"])
    n = int(c["n"] * RATE)
    y = np.zeros(n)
    own = [done[k] for k in done if k.startswith("china")]
    k = int(c["many"] * c["n"])
    # (Spread evenly and shaken: no holes, no heaps.)
    for i in range(k):
        s = bend(own[rng.integers(len(own))], rng.uniform(*c["rate"]))
        s = s * 10 ** (rng.uniform(-13, 0) / 20)
        at = int(((i + rng.uniform(0, 1)) / k) * n) % n
        idx = (at + np.arange(len(s))) % n
        np.add.at(y, idx, s)
    # (Filtered as it goes round, too: three rounds of it, the middle one kept.)
    z = sieve(np.tile(y, 3), c.get("low"), c.get("high"))[n : 2 * n]
    return np.concatenate([z[-LEAD:], z, z[: int(0.012 * RATE)]]), LEAD, n + LEAD


def cook(c, done):
    """One clip: its sound, its loop, and what is to be written down about it."""
    k = c["kind"]
    note = {}
    if "inst" in c:
        lib, f, up = LIB[c.get("lib", c["inst"])]
        to = midi(c["note"]) + up
        x, p = recording((lib, f.format(c["note"])))
        low = c.get("low", max(28, hz(to) * 0.6))
        # (As much of it as is wanted: the rest needn't be worked on.)
        long = c["n"] + 0.5 if k == "struck" else c["a"] + sum(c["n"]) + 2 * c.get("spread", 0.4) + c.get("seek", 0) + 1
        x = sieve(x[: onset(x) + int(1.35 * long * RATE)], low, c.get("high"))
        if "soft" in c:
            x = shelf(x, *c["soft"])
        # (Measured where it will be heard: a held note in the stretch that goes round.)
        how = {"piano": "struck", "pizz": "plucked", "pluck": "plucked", "bell": "bell"}.get(c["inst"], "held")
        x, off = tuned(x, to, how=how, start={"plucked": 0.015}.get(how, 0.12) if k == "struck" else c["a"], length={"plucked": 0.35}.get(how, 1.5) if k == "struck" else sum(c["n"]))
        o = max(0, onset(x) - int(0.004 * RATE))
        note = {"sounds": name(to), "was": round(off, 1)}
        title = f"{c['inst']}{to}{c.get('take', '')}"
    else:
        to, title = None, c["name"]
        if k == "swarm":
            y, *points = swarm(c, done)
            y = level(y, REF)
            return title, y, points, {"from": [], "pack": c["pack"]}
        if k == "mix":
            n = int(c["n"] * RATE)
            y = np.zeros(n + RATE)
            ps = []
            for q in c["parts"]:
                s, p = piece(q)
                s = fades(s, 0.001, 0.03) * 10 ** (q.get("gain", 0) / 20) / max(1e-9, float(np.abs(s).max()))
                i = int(q.get("on", 0) * RATE)
                m = min(len(s), len(y) - i)
                y[i : i + m] += s[:m]
                ps.append(p)
            y = level(fades(y[:n], 0.001, min(0.4, c["n"] * 0.5)), REF)
            return title, y, None, {"from": ps, "pack": c["pack"]}
        x, p = recording(c["src"], c.get("part")) if k in ("bed", "struck") else (None, None)
        if k == "cut":
            y, p = piece(c)
            if c.get("back"):
                # (It swells out of nothing, and stops dead.)
                y = level(fades(y, c["outs"], 0.004), REF)
            else:
                y = level(fades(y, c.get("ins", 0.0015), c.get("outs", min(0.08, c["n"] * 0.4))), REF)
            return title, y, None, {"from": [p], "pack": c["pack"]}
        if k == "struck":
            x = sieve(x, c.get("low", 24), c.get("high"))
            o = max(0, onset(x) - int(0.004 * RATE))
        if k == "bed":
            a0 = int((c["at"] - 1.2) * RATE)
            n = c["n"] if isinstance(c["n"], tuple) else (c["n"],)
            s = sieve(x[max(0, a0) : a0 + int((sum(n) + 4) * RATE)], c.get("low"), c.get("high"), c.get("order", 2))
            if "tame" in c:
                s = tame(s, c["tame"])
            y, points, like = round_and_round(s, int(1.2 * RATE), n, cross=c.get("cross", 0.5), spread=c.get("spread", 0.6), flat=c.get("flat", 0.85))
            # (Only what goes round is kept, and the 30 ms that lead up to it.)
            y = y[points[0] - LEAD :]
            return title, level(y, REF), [p_ - points[0] + LEAD for p_ in points], {"from": [p], "pack": c["pack"], "alike": round(like, 2)}
    if k == "struck":
        n = int(c["n"] * RATE)
        y = fades(x[o : o + n], c.get("ins", 0.002), c["n"] * 0.45)
        return title, level(y, REF), None, {"from": [p], "pack": c["pack"], **note}
    # loop
    y = x[o:]
    cut = 0
    if "speaks" in c:
        y, cut = quicker(y, c["speaks"], int(c["a"] * RATE), int((c["a"] + sum(c["n"])) * RATE))
        note["cut"] = round(cut, 3)
    if c.get("tune"):
        y = even(y, int(0.15 * RATE), int((c["a"] + sum(c["n"])) * RATE), 0.8)
    # (Where its first turning point is, too, may be looked for: one that comes again most exactly.)
    tries = [round_and_round(y, int((c["a"] + s) * RATE), c["n"], cross=c.get("cross", 0.3), spread=c.get("spread", 0.4)) for s in np.arange(0, c.get("seek", 0) + 0.01, 0.1)]
    y, points, like = max(tries, key=lambda t: t[2])
    if c["inst"] not in ("bowed", "glass"):
        # (What goes round is what is heard longest: measured once more there, both ways, and put right by what is left.)
        seg, f0 = y[points[0] : points[-1]], hz(to)
        r = f0 / math.sqrt(pitch(seg, f0)[0] * heard(seg, f0, window=0.25))
        if abs(1200 * math.log2(r)) < 12:
            y, points = bend(y, r), [round(p_ / r) for p_ in points]
    y = fades(y, max(c.get("ins", 0.004), min(0.04, cut)), 0)
    # (Its loudness is that of the stretch that goes round.)
    g = 10 ** ((REF - loud(y[points[0] : points[-1]], 1.0)) / 20)
    y = y * min(g, 0.84 / float(np.abs(y).max()))
    return title, y, points, {"from": [p], "pack": c["pack"], "alike": round(like, 2), **note}


def before():
    """The packs, the clips and what is written down about them, as they were."""
    s = open(os.path.join(ROOT, "components", "story", "film", "bank.ts"), encoding="utf8").read()
    packs = [json.loads(f"[{a}]") for a in re.findall(r'^  \[("[^\]]+)\],$', s, re.M)]
    clips = {n: json.loads(v) for n, v in re.findall(r"^  (\w+): (\[[^\]]+\]),$", s.split("export const CLIPS")[1], re.M)}
    return packs, clips, json.load(open(os.path.join(HERE, "bank.json"), encoding="utf8"))


def main():
    global RAW
    args = sys.argv[1:]
    opt = {args[i][2:]: (args[i + 1] if i + 1 < len(args) and not args[i + 1].startswith("--") else "1") for i in range(len(args)) if args[i].startswith("--")}
    RAW = opt.get("raw", RAW)
    out = os.path.join(ROOT, "public", "story", "sound")
    os.makedirs(out, exist_ok=True)
    done, info = {}, {}
    rows = {p: [] for p in PACKS}
    only = opt["only"].split(",") if "only" in opt else PACKS
    had = before() if "only" in opt else None
    for c in CLIPS:
        # (The storm is made of the slow page's china.)
        if c["pack"] not in only and not ("turn" in only and c.get("name", "").startswith("china")):
            continue
        t, y, points, note = cook(c, done)
        done[t] = y
        if c["pack"] not in only:
            continue
        rows[c["pack"]].append((t, y, points))
        info[t] = {**note, "seconds": round(len(y) / RATE, 3), "loud": round(loud(y), 1), "peak": round(db(float(np.abs(y).max())), 1), "from": [os.path.relpath(q, RAW).replace("\\", "/") for q in note["from"]]}
        print(f"{c['pack']:6s} {t:12s} {len(y) / RATE:5.2f} s  loud {loud(y):6.1f}  peak {db(float(np.abs(y).max())):6.1f}  {('was %+5.1f c' % note['was']) if 'was' in note else '':14s} {('round ' + ' '.join('%.2f' % (p_ / RATE) for p_ in points) + ' alike %.2f' % note.get('alike', 1)) if points else ''}", flush=True)
    packs, clips = [], {}
    for k, p in enumerate(PACKS):
        if p not in only:
            packs.append(had[0][k])
            clips.update({n: v for n, v in had[1].items() if v[0] == k})
            info.update({n: had[2][n] for n, v in had[1].items() if v[0] == k})
            continue
        buf = [np.zeros(HEAD)]
        t = np.arange(-240, 241) / RATE
        buf[0][BLIP - 240 : BLIP + 241] = 0.7 * np.exp(-((t / 0.0006) ** 2)) * np.cos(2 * np.pi * 2500 * t)
        at = HEAD
        for name_, y, points in rows[p]:
            # (Counted from the blip, in seconds.)
            clips[name_] = [k, round((at - BLIP) / RATE, 5), round(len(y) / RATE, 5)] + [round(p_ / RATE, 5) for p_ in points or []]
            buf += [y, np.zeros(GAP)]
            at += len(y) + GAP
        x = np.concatenate(buf + [np.zeros(int(0.1 * RATE))]).astype("<f4")
        if "wav" in opt:
            os.makedirs(opt["wav"], exist_ok=True)
            subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-c:a", "pcm_f32le", os.path.join(opt["wav"], p + ".wav")], input=x.tobytes(), check=True)
        mp3 = subprocess.run([FFMPEG, "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-map_metadata", "-1", "-c:a", "libmp3lame", "-q:a", str(FINE[p]), "-id3v2_version", "0", "-f", "mp3", "-"], input=x.tobytes(), capture_output=True, check=True).stdout
        h = hashlib.sha256(mp3).hexdigest()[:8]
        f = f"{p}.{h}.mp3"
        if "dry" not in opt:
            for old in glob.glob(os.path.join(out, p + ".*.mp3")):
                os.remove(old)
            with open(os.path.join(out, f), "wb") as fh:
                fh.write(mp3)
        packs.append([f, len(mp3), round(len(x) / RATE, 2)])
        print(f"{p:6s} {len(rows[p]):3d} clips {len(x) / RATE:6.1f} s {len(mp3) / 1024:7.0f} KB  {len(mp3) * 8 / (len(x) / RATE) / 1000:4.0f} kbps")
    print(f"all    {len(clips):3d} clips {sum(p[2] for p in packs):6.1f} s {sum(p[1] for p in packs) / 1024:7.0f} KB; {sum(p[2] for p in packs) * RATE * 4 / 1e6:.0f} MB once decoded at {RATE}")
    if "dry" in opt:
        return
    insts = {}
    for c in CLIPS:
        if "inst" in c and not c.get("take"):
            to = midi(c["note"]) + LIB[c.get("lib", c["inst"])][2]
            insts.setdefault(c["inst"], []).append(to)
    with open(os.path.join(ROOT, "components", "story", "film", "bank.ts"), "w", encoding="utf8", newline="\n") as fh:
        fh.write("/**\n * THE RECORDINGS, as the page finds them. Written by tools/sound/bank.py: change recipe.py and cook again, never this.\n *\n * A pack is one MP3 with many clips in it. A clip: its pack, where it begins (seconds after the pack's blip), how long it\n * is, and, if it can go on for ever, its turning points: from any of them it may go on at any other. Which recordings they\n * are: docs/STORY-SOUND.md.\n */\n")
        fh.write("export type Clip = readonly [pack: number, at: number, length: number, ...turns: number[]];\n\n")
        fh.write("/** [file, bytes, seconds], in the order the film needs them. */\nexport const PACKS: readonly (readonly [string, number, number])[] = [\n" + "".join(f'  ["{a}", {b}, {c}],\n' for a, b, c in packs) + "];\n\n")
        fh.write("/** The notes each instrument has been recorded at (their numbers: 60 is C4). Its clips are named after them. */\nexport const NOTES = {\n" + "".join(f"  {i}: {sorted(v)},\n" for i, v in insts.items()) + "} as const;\n\n")
        fh.write("export const CLIPS: Record<string, Clip> = {\n" + "".join(f"  {n}: {json.dumps(v)},\n" for n, v in clips.items()) + "};\n")
    json.dump({n: info[n] for n in clips}, open(os.path.join(HERE, "bank.json"), "w", encoding="utf8"), indent=1)


if __name__ == "__main__":
    main()
