#!/bin/bash
# THE LAST STEPS, ONE WORD EACH (bash C:/Nerodyn/story-film/save/last.sh <step>), in this order:
#   need            what is still missing: pictures, moves, start screen, lamp surfaces, pictures finished at home
#   (E08, sent on 1 January at 22:55: the 34 pieces whose pictures and moves were final then. It counts only where nothing under it has changed: `missing` says.)
#   early           brings E08 home
#   missing         which pieces of the 104 are still to be packed, as things stand now
#   plan E10 <pieces> [machines]   those (0-3,10,12-23,... as `missing` prints them). E09: what was final on 2 January at 13:00; E10 to E14: the rest, as it comes home
#   make 49,61      at home, in the join's own folder: only for a piece that lacks nothing but its sharp still (a stop was moved)
#   send            starts it (18 free machines, about half an hour)
#   get E10         brings them home, as often as you like
#   tapeplan        T10: the plain video, once all pieces are home; then `send`, then `tapeget`
#   tapeget
#   door            the start screen (about four minutes, four threads)
#   join            puts everything together
#   weigh           what it weighs, by kind, and with the site (< 1000 MB)
#   serve           serves the build in wt/story/out with this film, port 3154
#   pack            the packs and the list for the release
S=C:/Nerodyn/story-film; F=C:/Nerodyn/wt/farm/tools; E=C:/Nerodyn/wt/enc; Y=C:/Nerodyn/wt/story; L=$S/player/last
export PYTHONIOENCODING=utf8
ALL="--develop $F/develop.py --before 4 --moves $S/final/moves --door plates:$S/final/door --door-moves $S/final/moves/door --meta $S/film.meta.json --work $L/work --out $L/site/story --threads 4"
SHELVES=""; for d in E08 E09 E10 E11 E12 E13 E14 T10; do [ -d $S/player/shelves/$d ] && SHELVES="$SHELVES --shelves $S/player/shelves/$d"; done
case "$1" in
  need) python - <<'PY'
import os, re, json
S = "C:/Nerodyn/story-film/"
def runs(k):
    r = []
    for x in sorted(k):
        if r and x == r[-1][1] + 1: r[-1][1] = x
        else: r.append([x, x])
    return " ".join(f"{a}" if a == b else f"{a}-{b}" for a, b in r) or "nothing"
fs = os.listdir(S + "final/plates")
p = {int(f[:5]) for f in fs if re.fullmatch(r"\d{5}\.jxl", f)}; n = [f for f in fs if re.fullmatch(r"n\d{5}\.jxl", f)]; z = {int(f[:5]) for f in fs if re.fullmatch(r"\d{5}\.z\.png", f)}
print("pictures:", len(p), "of 9601, missing", runs(set(range(9601)) - p)); print("without depth:", runs(p - z)); print("way in:", len(n), "of 240")
m = os.listdir(S + "final/moves"); q = {int(f[:5]) for f in m if re.fullmatch(r"\d{5}\.m\.png", f)}
print("moves:", len(q), "of 9600, missing", runs(set(range(9600)) - q), "; way in", len([f for f in m if re.fullmatch(r"n\d{5}\.m\.png", f)]))
print("start screen:", len([f for f in os.listdir(S + "final/door") if f.endswith(".jxl")]), "of 65; its moves", len(os.listdir(S + "final/moves/door")))
print("lamp surfaces:", len([f for f in os.listdir(S + "surfaces/rests") if f.endswith(".g.jxl")]))
h = json.load(open(S + "final/home.json")); print("finished at home:", [(e["asset"], len(e["names"])) for e in h])
PY
  ;;
  plan) cd $E && for f in encode.py farm.py release.py; do cmp -s $Y/tools/film/$f tools/film/$f || { echo "wt/enc has another $f than wt/story: bring it over first"; exit 1; }; done; for f in timeline.ts film/script.ts film/reel.ts; do cmp -s $Y/components/story/$f components/story/$f || { echo "another $f"; exit 1; }; done; git status --short | head; python tools/film/farm.py plan "${2:?E10}" --cells "${3:?which pieces: see missing}" --per 2 --machines ${4:-18} ;;
  early) cd $E && python tools/film/farm.py get E08 ;;
  missing) cd $E && python -B tools/film/encode.py --join $SHELVES --frames plates:$S/final/plates $ALL ;;
  make) cd $E && python -B tools/film/encode.py --make "${2:?which pieces}" --frames plates:$S/final/plates $ALL ;;
  send) cd $E && python tools/film/farm.py send ;;
  get) cd $E && python tools/film/farm.py get "${2:?E09 or E10}" ;;
  tapeplan) cd $E && python tools/film/farm.py plan T10 --tape ;;
  tapeget) cd $E && python tools/film/farm.py get T10 ;;
  door) mkdir -p $L && cd $E && python -B tools/film/encode.py --make door --frames plates:$S/final/plates $ALL ;;
  join) cd $E && python -B tools/film/encode.py --join $SHELVES --frames plates:$S/final/plates --lamp $S/surfaces/rests --lamp-model $F/handlamp.py $ALL ;;
  weigh) python - <<'PY'
import json, os, collections
B = "C:/Nerodyn/story-film/player/last/site/story/"; D = json.load(open(B + "film.json", encoding="utf8")); M = 1e6
for s in D["streams"]: print(f"{s['name']:>10} {s['bytes'] / M:7.1f} MB in {len(s['chunks'])} files")
for s in D["door"]["streams"]: print(f"  door {s['name']:>10} {sum(c[1] for c in s['chunks']) / M:7.1f}")
print("stills", round(sum(i[2] for i in D["rest"]["items"]) / M, 1), "own", round(sum(i[5] for i in D["rest"]["items"] if len(i) > 5) / M, 1), "of", len(D["rest"]["items"]), "| lamps", len((D.get("lamps") or {}).get("items", [])), "| tape", round(sum(p[1] for p in D["tape"]["pieces"]) / M, 1) if D.get("tape") else "NO TAPE")
tot = lambda r: sum(os.path.getsize(os.path.join(a, f)) for a, _, fs in os.walk(r) for f in fs)
a = tot(B); b = tot("C:/Nerodyn/wt/story/out") - tot("C:/Nerodyn/wt/story/out/story/film"); print(f"the film {a / M:.0f} MB, the site {b / M:.0f} MB, together {(a + b) / M:.0f} MB (1000 at most)", "| drafts", D.get("drafts"))
PY
  ;;
  serve) cd $Y && node tools/qa/serve.mjs $Y/out 3154 --over $L/site ;;
  pack) rm -rf $L/packs && cd $Y && python tools/film/release.py pack $L/site/story $L/packs ;;
  *) sed -n 2,14p "$0" ;;
esac
