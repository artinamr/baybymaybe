"""
The record of the recordings: which there are, who made them, where they are from, under which licence, and what was taken
of each. Put together from recipe.py (what is done), bank.json (which file is behind which clip) and things.json (what
stands on each recording's own page).

    python tools/sound/record.py                  writes it into docs/STORY-SOUND.md (between its two marks), and, for
                                                  whoever visits the site, into public/story/sound/recordings.txt
    python tools/sound/record.py --lists folder   writes the two lists with which get.mjs and licence.mjs fetch all of them again
"""
import json
import os
import re
import sys

from recipe import CLIPS, LIB

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
LIBS = {
    "vcsl": ("Versilian Community Sample Library (VCSL)", "Versilian Studios LLC", "https://github.com/sgossner/VCSL"),
    "vsco": ("VS Chamber Orchestra: Community Edition (VSCO 2 CE)", "Sam Gossner and Simon Dalzell", "https://github.com/sgossner/VSCO-2-CE"),
}
CHECKED = "2026-12-30"
BEGIN, END = "<!-- the record: tools/sound/record.py writes it -->", "<!-- the end of the record -->"
NAMES = {
    "harp": "Harp", "piano": "Piano (Steinway B)", "bass": "Contrabass, bowed", "lone": "Contrabass, high on its strings (the one low string that sings)", "clarinet": "Clarinet",
    "viola": "Violas, soft", "cello": "Cellos, soft", "violin": "Violins, soft", "violas": "Violas, stronger (by day)", "cellos": "Cellos, stronger (by day)", "violins": "Violins, stronger (by day)", "pluck": "Contrabass, plucked (two takes of each note)", "pizz": "Violin, plucked (two takes)", "trem": "Tremolo: cellos, violas, violins",
    "chime": "Hand chimes", "bell": "Tubular bell", "horn": "Horn", "vibes": "Vibraphone, soft mallets", "bowed": "Vibraphone, bowed", "glass": "Wine glasses", "solo": "Violin, alone", "flute": "Flute",
}

bank = json.load(open(os.path.join(HERE, "bank.json"), encoding="utf8"))
things = json.load(open(os.path.join(HERE, "things.json"), encoding="utf8"))


def plain(x):
    """A number without needless noughts."""
    return f"{x:.3f}".rstrip("0").rstrip(".")


def sieved(c):
    a, z = c.get("low"), c.get("high")
    return f"{a:,} to {z:,} Hz" if a and z else f"{a:,} Hz up" if a else f"up to {z:,} Hz" if z else ""


def done(c):
    """What was taken of a recording, and what was done to it, in a few words."""
    how = []
    n = c.get("n")
    if c["kind"] == "bed":
        how.append(f"{' and '.join(plain(x) for x in n)} s from {plain(c['at'])} s, going round" if isinstance(n, tuple) else f"{plain(n)} s from {plain(c['at'])} s, going round")
    elif "at" in c and n:
        how.append(f"{plain(n)} s from {plain(c['at'])} s")
    elif n:
        how.append(f"its first {plain(n)} s")
    if c.get("rate", 1) != 1 and not isinstance(c["rate"], tuple):
        how.append(f"at {plain(c['rate'])} of its speed")
    if c.get("part"):
        how.append({"call": "what stands out of its noise", "air": "its noise alone"}[c["part"]])
    if c.get("back"):
        how.append("backwards")
    if "tame" in c:
        how.append("its peaks softened")
    if sieved(c):
        how.append(sieved(c))
    return ", ".join(how)


def file_of(src):
    lib, f = src if isinstance(src, tuple) else ("things", src)
    return lib, f


# Which clips are made of which recording, and how.
of = {}
for c in CLIPS:
    if "name" in c and c["kind"] != "swarm":
        for q in c.get("parts", [c]):
            lib, f = file_of(q["src"])
            words = done({**q, "kind": c["kind"]})
            if "parts" in c:
                words += ", with others"
            of.setdefault((lib, f), []).append((c["name"], words))

insts = {}
for c in CLIPS:
    if "inst" in c:
        title = f"{c['inst']}{0}"
        insts.setdefault(c["inst"], []).append(c)


def files(which):
    """The files behind an instrument's clips: its folder, and their names, what is the same in all of them said once."""
    out = []
    for n, v in bank.items():
        m = re.fullmatch(r"([a-z]+)\d+b?", n)
        if m and m.group(1) == which:
            out += v["from"]
    lib = out[0].split("/")[0]
    by = {}
    for f in out:
        folder, _, name = f.split("/", 1)[1].replace("~", "/").rpartition("/")
        by.setdefault(folder, []).append(name)
    said = []
    for folder, names in by.items():
        a = os.path.commonprefix(names)
        z = os.path.commonprefix([n[::-1] for n in names])[::-1]
        if len(names) > 1 and min(len(n) for n in names) > len(a) + len(z):
            said.append(f"{folder}/{a}{{{', '.join(n[len(a):len(n) - len(z)] for n in names)}}}{z}")
        else:
            said.append(f"{folder}/{', '.join(names)}")
    return lib, said


def sounds(which):
    out = []
    for n, v in bank.items():
        m = re.fullmatch(r"([a-z]+)\d+(b?)", n)
        if m and m.group(1) == which and not m.group(2) and v["sounds"] not in out:
            out.append(v["sounds"])
    return out


def kinds(cs):
    c = cs[0]
    if c["kind"] == "loop":
        return f"goes round: two stretches of about {plain(c['n'][0])} and {plain(c['n'][1])} s"
    ns = sorted({x["n"] for x in cs})
    return f"dies away: {plain(ns[0])} to {plain(ns[-1])} s" if len(ns) > 1 else f"dies away: {plain(ns[0])} s"


def names_of(clips):
    return ", ".join(clips)


def markdown():
    rows = ["**Instruments**, from two libraries, both given to the public domain (CC0 1.0; read in their own `LICENSE` files on " + CHECKED + "):", ""]
    for name, who, url in LIBS.values():
        rows.append(f"- {name}, by {who}: <{url}>")
    rows += ["", "| Instrument | Files (VCSL or VSCO 2 CE) | Sounds at | Kept |", "| --- | --- | --- | --- |"]
    for i, cs in insts.items():
        lib, said = files(i)
        what = ", ".join(x for x in (kinds(cs), sieved({k: cs[0].get(k) for k in ("low", "high")})) if x)
        rows.append(f"| {NAMES[i]} | {'VCSL' if lib == 'vcsl' else 'VSCO'}: {'; '.join(f'`{s}`' for s in said)} | {' '.join(sounds(i))} | {what} |")
    rows += ["", "Drums, bells and iron from the same two:", "", "| Clip | File | Kept |", "| --- | --- | --- |"]
    for (lib, f), clips in of.items():
        if lib != "things":
            rows.append(f"| {names_of(dict.fromkeys(n for n, _ in clips))} | {'VCSL' if lib == 'vcsl' else 'VSCO'}: `{f.replace('~', '/')}` | {'; '.join(dict.fromkeys(w for _, w in clips))} |")
    rows += ["", "**Things, weather and birds.** Every one of them is CC0 1.0 on its own page, read there on the day given.", "", "| Clip | Recording | By | Read | Kept |", "| --- | --- | --- | --- | --- |"]
    for (lib, f), clips in of.items():
        if lib == "things":
            r = things[f]
            rows.append(f"| {names_of(dict.fromkeys(n for n, _ in clips))} | [{r['title']}]({r['page']}) | {r['author']} | {r['checked']} | {'; '.join(f'{n}: {w}' if len(clips) > 1 else w for n, w in clips)} |")
    rows += ["", "(`tremble` and `storm` are made of the china above: eleven, and forty-six, of its strokes a second, end to beginning.)"]
    return "\n".join(rows)


def text():
    rows = [
        "THE RECORDINGS IN THE STORY'S SOUND",
        "",
        "Every sound of the film at /story/ is a recording that its maker has given to the public domain (CC0 1.0,",
        "https://creativecommons.org/publicdomain/zero/1.0/). No credit is asked for. Here it is all the same, with thanks.",
        f"Each licence was read at its source on 2026-12-29, and those of the two libraries again on {CHECKED}.",
        "",
        "INSTRUMENTS",
        "",
    ]
    for lib, (name, who, url) in LIBS.items():
        rows += [f"{name}", f"by {who}", url, ""]
        for i in insts:
            if files(i)[0] == lib:
                rows += [f"  {NAMES[i]}"] + [f"    {s}" for s in files(i)[1]]
        more = [f.replace("~", "/") for (k, f) in of if k == lib]
        rows += ["  Drums, bells and iron"] + [f"    {f}" for f in more] + [""]
    rows += ["THINGS, WEATHER AND BIRDS", ""]
    for (lib, f), clips in of.items():
        if lib == "things":
            r = things[f]
            rows += [f"{r['title']}", f"  by {r['author']}", f"  {r['page']}", f"  heard as: {', '.join(dict.fromkeys(n for n, _ in clips))}", ""]
    rows += [
        "WHAT WAS DONE TO THEM",
        "",
        "Made one channel, cut to what is needed, tuned, cleaned of what lies below and above, and brought to one loudness.",
        "What was taken of each: docs/STORY-SOUND.md in the site's repository.",
        "",
    ]
    return "\n".join(rows)


def main():
    if "--lists" in sys.argv:
        out = sys.argv[sys.argv.index("--lists") + 1]
        os.makedirs(out, exist_ok=True)
        lib = sorted({f for c in bank.values() for f in c["from"] if not f.startswith("things/")})
        with open(os.path.join(out, "instruments.txt"), "w", encoding="utf8", newline="\n") as fh:
            fh.write("\n".join(f"{f.split('/')[0]} {f.split('/', 1)[1].replace('~', '/')}" for f in lib) + "\n")
        with open(os.path.join(out, "things.txt"), "w", encoding="utf8", newline="\n") as fh:
            for n, r in things.items():
                m = re.search(r"people/([^/]+)/sounds/(\d+)", r["page"])
                fh.write(f"{n} freesound {m.group(1)}/{m.group(2)}\n" if m else f"{n} inaturalist {r['page'].rsplit('/', 1)[1]}/{re.search(r'sounds/([0-9]+)', r['url']).group(1)}\n")
        print(f"{len(lib)} files of the libraries, {len(things)} things: {out}")
        return
    doc = os.path.join(ROOT, "docs", "STORY-SOUND.md")
    s = open(doc, encoding="utf8").read()
    a, z = s.index(BEGIN) + len(BEGIN), s.index(END)
    open(doc, "w", encoding="utf8", newline="\n").write(f"{s[:a]}\n\n{markdown()}\n\n{s[z:]}")
    with open(os.path.join(ROOT, "public", "story", "sound", "recordings.txt"), "w", encoding="utf8", newline="\n") as fh:
        fh.write(text())
    print(f"{len(insts)} instruments, {sum(k != 'things' for k, _ in of)} drums, bells and irons, {sum(k == 'things' for k, _ in of)} things")


if __name__ == "__main__":
    main()
