"""
What is in the sound packs, and what is done to each recording: the bank's recipe (bank.py cooks it).

Packs are in the order in which the film needs them. An instrument's clip is named after the note it SOUNDS (its number:
60 is C4); the string and mallet recordings are named an octave below that in their libraries (`up` 12).

Kinds:
  struck   from the moment it begins, `n` seconds, dying away
  loop     from the moment it begins, into two stretches that go on for ever, in any order (`n`: how long they are, about;
           `a`: where in the note the first begins; `tune`: it sings one, so it is as loud in its first second as after it;
           `speaks`: it has come to half its strength after so many seconds, or what is before that is cut off)
  bed      only what goes round (weather, machines): from `at`, a stretch `n` seconds long, or two of them
  cut      a piece out of a longer recording: `at` second, `n` seconds
  mix      several pieces together, each {src, at, n, rate, gain (dB), low, high, on (when it comes in)}
"""

# (library, file, how much higher it sounds than its name)
LIB = {
    "piano": ("vcsl", "Chordophones~Zithers~Grand Piano, Steinway B~Sus~JHPiano_Sus_Close_{}_vl2_rr1.wav", 0),
    "bass": ("vsco", "Strings~Solo Contrabass~SusVib~BKCtbss_SusVib_{}_v1_rr1.wav", 12),
    "cello": ("vsco", "Strings~Cello Section~susvib~susvib_{}_v1_1.wav", 12),
    "viola": ("vsco", "Strings~Viola Section~susvib~ViolaEns_susvib_{}_v1_1.wav", 12),
    "violin": ("vsco", "Strings~Violin Section~susVib~VlnEns_susVib_{}_v1.wav", 12),
    # (And their stronger takes, for the day: these players speak at once, and their left hands are warm. By night the softest, which hardly shake.)
    "cellos": ("vsco", "Strings~Cello Section~susvib~susvib_{}_v3_1.wav", 12),
    "violas": ("vsco", "Strings~Viola Section~susvib~ViolaEns_susvib_{}_v2_1.wav", 12),
    "violins": ("vsco", "Strings~Violin Section~susVib~VlnEns_susVib_{}_v2.wav", 12),
    "cellotrem": ("vsco", "Strings~Cello Section~trem~trem_{}_v1_1.wav", 12),
    "violatrem": ("vsco", "Strings~Viola Section~trem~Violas_trem_{}_v1_rr1.wav", 12),
    "violintrem": ("vsco", "Strings~Violin Section~Trem~VlnEns_Trem_{}_v1.wav", 12),
    # (Plucked: one player each. In the sections' recordings the players are up to 85 cents apart. Two takes of every note.)
    "pluck": ("vsco", "Strings~Solo Contrabass~Pizz~BKCtbss_Pizz_{}_v1_rr1.wav", 12),
    "pluckb": ("vsco", "Strings~Solo Contrabass~Pizz~BKCtbss_Pizz_{}_v1_rr2.wav", 12),
    "pizz": ("vsco", "Strings~Solo Violin~Pizz~LLVln_Pizz_{}_p_RR1.wav", 0),
    "pizzb": ("vsco", "Strings~Solo Violin~Pizz~LLVln_Pizz_{}_p_RR2.wav", 0),
    # (The stronger of its two takes: it speaks at once. The softer one needs most of a second, which is a beat of the tune.)
    "solo": ("vsco", "Strings~Solo Violin~Arco Vib~LLVln_ArcoVib_{}_f.wav", 0),
    "harp": ("vsco", "Strings~Harp~KSHarp_{}_mf.wav", 0),
    "vibes": ("vcsl", "Idiophones~Struck Idiophones~Vibraphone~Soft Mallets~Vibes_soft_{}_v1_rr*_Main.wav", 12),
    "bowed": ("vcsl", "Idiophones~Struck Idiophones~Vibraphone~Bowed~Vibes_bowed_{}_rr1_Main.wav", 12),
    "chime": ("vcsl", "Idiophones~Struck Idiophones~Hand Chimes~sus_{}_r01_main.wav", 12),
    "glass": ("vcsl", "Idiophones~Friction Idiophones~Wine Glasses~Sustains~Slow~glass?_{}_Slow_?_Main.wav", 12),
    "bell": ("vcsl", "Idiophones~Struck Idiophones~Tubular Bells 2~TB_hit_{}_v2_*.wav", 0),
    "flute": ("vsco", "Woodwinds~Flute~susNV~LDFlute_susNV_{}_v1_1.wav", 12),
    "clarinet": ("vsco", "Woodwinds~Clarinet~susLong~DCClar_susLong_{}_v1_rr1_sum.wav", 12),
    "horn": ("vsco", "Brass~F Horn~sus~MOHorn_sus_{}_v1_1.wav", 12),
}

DRUMS = "Membranophones~Struck Membranophones~"
STRUCK = "Idiophones~Struck Idiophones~"

PACKS = ["door", "hall", "page", "press", "turn", "day", "bows", "year"]

CLIPS = []


def notes(pack, inst, kind, which, **kw):
    """`which`: names in the library, each with what is special about it."""
    for w in which:
        n, own = w if isinstance(w, tuple) else (w, {})
        CLIPS.append({"pack": pack, "inst": inst, "kind": kind, "note": n, **kw, **own})


def takes(pack, inst, which, **kw):
    """Notes that were recorded twice: the first take under the note's own name, the second with a b after it. (Or only one of them.)"""
    for n, long, *only in which:
        for k, lib in ((1, inst), (2, inst + "b")):
            if not only or only == [k]:
                CLIPS.append({"pack": pack, "inst": inst, "kind": "struck", "note": n, "n": long, "lib": lib, "take": "" if k == 1 or only else "b", **kw})


# One player's note goes on in step with itself, vibrato and all: its turns are short, and there is more choice where they are.
ALONE = {"cross": 0.12, "spread": 0.7, "seek": 0.6}


def thing(pack, name, kind, src=None, **kw):
    CLIPS.append({"pack": pack, "name": name, "kind": kind, "src": src, **kw})


# --- the way in: lamps, each with a note of the harp; the board's flaps -----------------------------------------------
notes("door", "harp", "struck", [("A2", {"n": 3.2}), ("E3", {"n": 3.0}), ("B3", {"n": 2.8}), ("D4", {"n": 2.6}), ("F4", {"n": 2.4}), ("A4", {"n": 2.2}), ("C5", {"n": 2.0}), ("E5", {"n": 1.8}), ("G5", {"n": 1.6}), ("D6", {"n": 1.3})], high=6500, soft=(2500, -4))
thing("door", "switch1", "cut", "switches2", at=13.854, n=0.15, low=50)
thing("door", "switch2", "cut", "switches2", at=35.080, n=0.15, low=50)
thing("door", "switch3", "cut", "switches1", at=33.268, n=0.14, low=50)
thing("door", "switch4", "cut", "switches3", at=16.470, n=0.17, low=50)
thing("door", "flap1", "cut", "flaps", at=11.088, n=0.066, low=300, high=9000)
thing("door", "flap2", "cut", "flaps", at=11.309, n=0.064, low=300, high=9000)
thing("door", "flap3", "cut", "flaps", at=11.538, n=0.062, low=300, high=9000)
thing("door", "flapping", "bed", "flaps", at=87.0, n=1.8, low=300, high=9000, spread=0.2, cross=0.2)

# --- the hall: the piano, the ground under it, the machine ------------------------------------------------------------
PIANO = {"high": 7000, "soft": (1500, -7), "ins": 0.005, "struck": True}
notes("hall", "piano", "struck", [("A#1", {"n": 5.6}), ("D2", {"n": 5.6}), ("A#2", {"n": 5.0}), ("D3", {"n": 4.8}), ("F#3", {"n": 4.8}), ("D5", {"n": 3.8}), ("F#5", {"n": 3.6}), ("A#5", {"n": 3.2})], **PIANO)
notes("hall", "bass", "loop", [("A#0", {}), ("D1", {}), ("A1", {})], n=(1.6, 2.6), a=0.9, **ALONE, high=2600)
notes("hall", "clarinet", "loop", [("D3", {}), ("F3", {})], n=(1.6, 2.6), a=0.7, **ALONE, high=5000)
thing("hall", "drum", "struck", ("vcsl", DRUMS + "Bass Drum 2~bassdrum_hit_pp1.wav"), n=1.8, high=900)
# (Its main tone is 99.4 Hz: brought down to D2, 73.4, with its fifth on A2.)
thing("hall", "timp", "cut", ("vcsl", DRUMS + "Timpani 2~Hit~Timpani2A_hit_v2_rr1_main.wav"), at=0.0, n=1.6, rate=0.7386, low=45, high=900, ins=0.004, outs=1.0)
thing("hall", "room", "bed", "hall1", at=20.0, n=(3.1, 4.4), low=32, high=170, order=3)
thing("hall", "belt", "bed", "belt", at=40.0, n=(2.0, 3.0), low=45, high=900)
thing("hall", "crank", "bed", "cider", at=15.2, n=(1.9, 2.9), low=70, high=1500)
RATCHET = STRUCK + "Ratchet~Ratchet1_Slow_rr1_Mid.wav"
IRON = "Miscellania Raw~Misc 1~metal_hit{}.wav"
for i, (at, hit, r) in enumerate([(7.158, 7, 1.5), (4.022, 7, 1.36), (2.584, 6, 1.6)]):
    thing("hall", f"tooth{i + 1}", "mix", parts=[
        {"src": ("vcsl", RATCHET), "at": at, "n": 0.1, "rate": 0.55, "gain": 0, "low": 500, "high": 5200},
        {"src": ("vsco", IRON.format(hit)), "at": 0.0, "n": 0.4, "rate": r, "gain": -7, "low": 110, "high": 1500},
    ], n=0.22)

# --- the slow page: china, stone, seconds, the violas' two notes, the shutter; the in-tray: strings -------------------
for i, (src, at, n) in enumerate([("mug1", 1.070, 0.34), ("mug2", 3.726, 0.34), ("mugs", 29.012, 0.24), ("saucer2", 0.128, 0.19), ("tink", 0.184, 0.24), ("plates", 8.840, 0.32), ("plates", 16.254, 0.3)]):
    thing("page", f"china{i + 1}", "cut", src, at=at, n=n, low=180, high=10500)
for i, (src, at, n) in enumerate([("plates", 3.884, 0.24), ("plates", 6.644, 0.24), ("plates", 31.454, 0.2), ("plates", 39.462, 0.2), ("plates", 28.368, 0.155), ("plates", 22.434, 0.24)]):
    thing("page", f"stone{i + 1}", "cut", src, at=at, n=n, low=90, high=9000)
thing("page", "tick1", "cut", "tick2", at=0.262, n=0.16, low=150, high=9000)
thing("page", "tick2", "cut", "tick2", at=2.258, n=0.16, low=150, high=9000)
thing("page", "tap", "mix", parts=[
    {"src": "phone1", "at": 14.612, "n": 0.12, "gain": 0, "low": 90, "high": 6000},
    {"src": "glasstap", "at": 0.090, "n": 0.3, "gain": -9, "low": 400, "high": 7000},
], n=0.3)
thing("page", "stuck", "cut", "shutter2", at=1.075, n=0.5, low=45, high=6000)
thing("page", "slats", "cut", "shutter2", at=2.3, n=1.1, low=60, high=8000)
notes("page", "viola", "loop", [("D3", {}), ("F3", {}), ("A3", {})], n=(1.6, 2.6), a=0.8, high=7000)
takes("page", "pluck", [("A#0", 1.5), ("D1", 1.5), ("F#1", 1.4), ("A1", 1.3), ("C#2", 1.1), ("E2", 1.0), ("G#2", 0.9)], high=3200)
takes("page", "pizz", [("G3", 0.9, 1), ("A3", 0.8, 2), ("C4", 0.8), ("E4", 0.7), ("G4", 0.6), ("A4", 0.55), ("E5", 0.45), ("G5", 0.4), ("A5", 0.35, 2)], high=8000)
notes("page", "cello", "loop", [("G1", {}), ("B1", {}), ("D2", {}), ("F2", {}), ("A2", {})], n=(1.6, 2.6), a=0.8, high=6000)
notes("page", "violin", "loop", [("C4", {}), ("E4", {}), ("G4", {}), ("B4", {})], n=(1.6, 2.6), a=0.8, high=8500)

# --- the presses, the ramp, the wheel ---------------------------------------------------------------------------------
thing("press", "press", "mix", parts=[
    {"src": "stamp1", "at": 0.497, "n": 0.5, "rate": 0.78, "gain": 0, "low": 35},
    {"src": ("vsco", IRON.format(10)), "at": 0.008, "n": 1.2, "rate": 0.9, "gain": -5, "low": 40, "high": 5000},
    {"src": "press1", "at": 9.806, "n": 0.22, "rate": 0.8, "gain": -11, "low": 120, "high": 6000},
], n=1.0)
thing("press", "lift", "mix", parts=[
    {"src": ("vsco", IRON.format(13)), "at": 0.0, "n": 0.5, "rate": 1.25, "gain": 0, "low": 150, "high": 4500},
    {"src": "press1", "at": 13.416, "n": 0.3, "rate": 1.0, "gain": -6, "low": 200, "high": 6000},
], n=0.45)
thing("press", "scrape", "cut", ("vsco", "Miscellania Raw~Misc 1~brick_scrape.wav"), at=0.05, n=0.9, low=140, high=7000, ins=0.12, outs=0.3)
notes("press", "lone", "loop", [("C#2", {"lib": "bass"}), ("E2", {"lib": "bass"}), ("G#2", {"lib": "bass"})], n=(1.6, 2.6), a=0.6, **ALONE, high=4200)
notes("press", "cello", "loop", [("C3", {})], n=(1.6, 2.6), a=0.8, high=6000)
# (The thin cold morning after the night's email.)
notes("press", "violin", "loop", [("D5", {})], n=(1.6, 2.6), a=0.8, high=8500)
notes("press", "chime", "struck", [("D5", {"n": 2.4})], high=8000)
# (And what of it comes in through the roof, from the bush the tui sings in: the birds furthest off, out of the recording's own
# noise; and that noise, the air. Two of the birds are bent by a half-tone, so that they are at home in the music.)
thing("press", "air", "bed", "tui1", part="air", at=31.2, n=(3.1, 4.4), low=120, high=950)
thing("press", "call1", "cut", "tui1", part="call", at=39.63, n=1.38, rate=0.948, low=1450, high=2500, order=4, ins=0.03, outs=0.12)
thing("press", "call2", "cut", "tui1", part="call", at=11.09, n=0.86, rate=1.0588, low=720, high=1450, order=4, ins=0.03, outs=0.08)
thing("press", "call3", "cut", "tui1", part="call", at=12.82, n=0.98, low=850, high=1450, order=4, ins=0.03, outs=0.12)
notes("press", "piano", "struck", [("A#3", {"n": 4.4}), ("D4", {"n": 4.2}), ("F#4", {"n": 4.0}), ("A#4", {"n": 3.8})], **PIANO)
notes("press", "trem", "loop", [("D2", {"lib": "cellotrem"}), ("A2", {"lib": "cellotrem"}), ("F3", {"lib": "violatrem"})], n=(1.6, 2.6), a=0.5, high=7000, low=110)

# --- the turn: the storm, and day -------------------------------------------------------------------------------------
notes("turn", "trem", "loop", [("A3", {"lib": "violintrem"}), ("C4", {"lib": "violintrem"}), ("E4", {"lib": "violintrem"}), ("G4", {"lib": "violintrem"})], n=(1.6, 2.6), a=0.5, high=8500, low=200)
thing("turn", "tremble", "swarm", many=11, n=3.0, low=500, high=9500, seed=3, rate=(0.95, 1.35))
thing("turn", "storm", "swarm", many=46, n=3.2, low=200, high=9000, seed=5, rate=(0.6, 1.25))
thing("turn", "wash", "bed", ("vcsl", STRUCK + "Suspended Cymbal 2~susCymb2_roll_f1_nloop.wav"), at=6.2, n=2.8, low=190, high=12000)
thing("turn", "cymbal", "cut", ("vcsl", STRUCK + "Suspended Cymbal 2~susCymb2_roll_fff1_rel.wav"), at=0.02, n=5.0, low=190, high=12000, ins=0.01, outs=3.0)
# (A mark comes off again: the press's blow, backwards.)
thing("turn", "unpress", "cut", "stamp1", at=0.497, n=0.42, rate=0.78, low=60, high=7000, ins=0.001, outs=0.3, back=True)
thing("turn", "roll", "bed", ("vcsl", DRUMS + "Timpani 1~Roll~Timpani2_Roll_v3_rr1_Sum.wav"), at=2.0, n=2.6, low=40, high=1400, cross=0.5)
thing("turn", "boom", "struck", ("vcsl", DRUMS + "Bass Drum 2~bassdrum_hit_ff.wav"), n=3.4, high=1200)
notes("turn", "bell", "struck", [("D4", {"n": 6.0})], high=6500)
notes("turn", "horn", "loop", [("D2", {}), ("A2", {})], n=(1.6, 2.6), a=0.8, **ALONE, high=4500)

# --- day --------------------------------------------------------------------------------------------------------------
notes("day", "vibes", "struck", [("C3", {"n": 3.6}), ("E3", {"n": 3.6}), ("G3", {"n": 3.5}), ("B3", {"n": 3.4}), ("D4", {"n": 3.2}), ("F4", {"n": 3.0}), ("A4", {"n": 2.8}), ("C5", {"n": 2.4})], high=7000)
notes("day", "chime", "struck", [("D4", {"n": 3.0}), ("F#4", {"n": 2.8}), ("A4", {"n": 2.6})], high=8000)
notes("day", "bowed", "loop", [("D4", {}), ("A4", {})], n=(1.6, 2.6), a=1.4, **ALONE, high=6000)
notes("day", "glass", "loop", [("F#4", {}), ("D5", {})], n=(1.6, 2.6), a=1.2, **ALONE, high=7000)
notes("day", "piano", "struck", [("D6", {"n": 2.6})], **PIANO)

# --- the day's strings -----------------------------------------------------------------------------------------------
notes("bows", "violins", "loop", [("E4", {}), ("G4", {}), ("C4", {"a": 1.2}), ("B4", {}), ("D5", {})], n=(1.6, 2.6), a=0.8, high=8500, speaks=0.1)
notes("bows", "violas", "loop", [("D3", {}), ("F3", {}), ("A3", {})], n=(1.6, 2.6), a=0.8, high=7000, speaks=0.1)
notes("bows", "cellos", "loop", [("D2", {}), ("A2", {}), ("F2", {}), ("C3", {}), ("B1", {}), ("G1", {})], n=(1.6, 2.6), a=0.8, high=6000, speaks=0.05)

# --- the year, six o'clock, the door ----------------------------------------------------------------------------------
thing("year", "cicada", "bed", "cicada2", at=26.6, n=3.2, low=1500, high=11500, cross=0.12)
thing("year", "green", "bed", "green", at=96.0, n=3.6, low=350, high=9000)
thing("year", "rain", "bed", "drops", at=9.0, n=4.6, low=250, high=11000, cross=0.2, tame=3.2)
thing("year", "leaves", "bed", "leaves", at=10.0, n=3.0, low=900, high=11000, cross=0.25, tame=4)
thing("year", "riroriro", "cut", "riro5", at=5.02, n=2.62, low=1500, high=9000, ins=0.03, outs=0.15)
thing("year", "tui", "cut", "tui1", at=34.545, n=1.66, low=560, high=11000, ins=0.012, outs=0.12)
thing("year", "sea", "bed", "sea1", at=40.0, n=8.0, low=70, high=6500, cross=1.2, spread=1.5, flat=0.35)
thing("year", "door", "cut", "door1", at=0.0, n=3.25, low=32, high=8000, ins=0.2, outs=0.5)
thing("year", "pull", "cut", "pullstring", at=6.86, n=0.62, low=120, high=9000)
notes("year", "solo", "loop", [("C5", {}), ("E5", {}), ("A5", {}), ("C6", {})], n=(1.6, 2.6), a=0.8, **ALONE, high=7500, soft=(2600, -3), ins=0.08, tune=True)
notes("year", "flute", "loop", [("C4", {}), ("E4", {}), ("A4", {})], n=(1.6, 2.6), a=0.8, **ALONE, high=7000)
