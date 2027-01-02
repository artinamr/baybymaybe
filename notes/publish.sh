#!/bin/bash
# PUBLISHING THE FILM, ONE WORD EACH (bash C:/Nerodyn/story-film/save/publish.sh <step>), in this order.
# Everything above the line may be done before the owner has said yes: nobody but them can see any of it.
#   figures         what goes into docs/STORY.md ("Weight.", "Publishing it.") and where the places to fill are
#   stills          the start screen's three stills into wt/story/public/story/door
#   fill "<date>" "<verdict>"   CLAUDE.md's two places, and the sitemap's date (today's)
#   (then: last.sh pack; npm run build in wt/story; git add, commit, push story/film)
#   ready           is all of it there, committed, and does it fit together?
#   draft           uploads the packs as a PRIVATE draft release (about four minutes)
# ---------------- only after the owner's yes ----------------
#   free            does anything of ours run on GitHub? (the deploy stands in the same queue)
#   out             the draft becomes a pre-release, so that the deploy can fetch it
#   merge [dry]     master gets story/film as ONE commit, exactly the files that were built and tested; stops if master has moved
#   live            waits for the deploy, then holds the live page against the list
#   after           the owner's own folder brought up to date (only if it can be done without touching their files)
S=C:/Nerodyn/story-film; Y=C:/Nerodyn/wt/story; L=$S/player/last; R=artinamr/baybymaybe; SITE=https://artinamr.github.io/baybymaybe
export PYTHONIOENCODING=utf8
tag() { python -c "import json;print(json.load(open('$Y/tools/film/files.json',encoding='utf8'))['tag'])"; }
case "$1" in
  figures) python - <<'PY'
import json, os
B = "C:/Nerodyn/story-film/player/last/site/story/"; D = json.load(open(B + "film.json", encoding="utf8")); M = 1e6
door = {s["name"]: sum(c[1] for c in s["chunks"]) for s in D["door"]["streams"]}
post = sum(os.path.getsize(B + f) for f in D["posters"]["sheets"]); cam = os.path.getsize(B + D["camera"]["file"])
rest = sum(i[2] for i in D["rest"]["items"]); own = sum(i[5] for i in D["rest"]["items"] if len(i) > 5); lamps = sum(i[2] for i in D["lamps"]["items"])
for s in D["streams"]:
    print(f"{s['name']:>10}: the film {s['bytes'] / M:6.1f} MB; a whole viewing with the start screen, the stills (own size), the lamp and the small pictures {(s['bytes'] + door.get(s['name'], 0) + own + lamps + post + cam) / M:6.1f}")
t = (D.get("tape") or {}).get("pieces", []); print(f"{'tape':>10}: {sum(p[1] for p in t) / M:6.1f} MB"); print(f"   stills {rest / M:.1f} large, {own / M:.1f} own; lamp {lamps / M:.1f}; small pictures {post / M:.1f}; camera {cam / M:.1f}")
tot = sum(os.path.getsize(os.path.join(a, f)) for a, _, fs in os.walk(B) for f in fs); print(f"all files together {tot / M:.0f} MB")
best = {s["name"]: s["bytes"] for s in D["streams"]}
for n in ("hevc", "h264-720"): print(f"   100 GB a month are about {1e5 / ((best[n] + own + lamps + post) / M):.0f} whole viewings in {n}")
PY
  cd $Y && grep -n "{{DATE}}\|{{VERDICT}}" CLAUDE.md | cut -c1-120; grep -n "Weight\.\|full viewings\|All the files together\|flashes a second" docs/STORY.md | cut -c1-140; grep -n '"story/"' app/sitemap.ts ;;
  stills) mkdir -p $Y/public/story/door && cp $L/site/story/door/* $Y/public/story/door/ && ls -la $Y/public/story/door ;;
  fill) python - "$2" "$3" <<'PY'
import sys, datetime, re
d, v = sys.argv[1:3]; assert d and v, "fill <date> <verdict>"; Y = "C:/Nerodyn/wt/story/"
def put(f, pairs):
    s = open(Y + f, encoding="utf8", newline="").read()
    for a, b in pairs:
        assert s.count(a) == 1, (f, a, s.count(a)); s = s.replace(a, b)
    open(Y + f, "w", encoding="utf8", newline="").write(s); print(f, "filled")
put("CLAUDE.md", [("{{DATE}}", d), ("{{VERDICT}}", v)])
s = open(Y + "app/sitemap.ts", encoding="utf8", newline="").read(); m = re.search(r'path: "story/", priority: 0\.6, modified: "(\d{4}-\d\d-\d\d)"', s); assert m
put("app/sitemap.ts", [(m[0], m[0].replace(m[1], datetime.date.today().isoformat()))])
PY
  ;;
  ready) cd $Y && git fetch -q origin; ok=1; no() { echo "NOT READY: $*"; ok=0; }
    [ -z "$(git status --porcelain)" ] || no "something in wt/story is not committed"
    [ "$(git rev-parse HEAD)" = "$(git rev-parse origin/story/film)" ] || no "story/film is not pushed"
    grep -q "{{" CLAUDE.md && no "CLAUDE.md still has a place to fill"
    git cat-file -e HEAD:tools/film/files.json 2>/dev/null || no "tools/film/files.json is not committed"
    [ "$(git merge-base origin/master HEAD)" = "$(git rev-parse origin/master)" ] || no "master has moved: $(git log --oneline HEAD..origin/master | head -3)"
    python tools/film/release.py check $L/site/story || no "the film in last/site is not the list's"
    python - <<'PY' || no "a pack or a still is not the list's"
import json, hashlib, os, sys
d = json.load(open("tools/film/files.json", encoding="utf8")); P = "C:/Nerodyn/story-film/player/last/packs/"
def sum_(f):
    h = hashlib.sha256()
    with open(f, "rb") as r:
        while b := r.read(1 << 20): h.update(b)
    return os.path.getsize(f), h.hexdigest()
bad = [n for n, s, h in d["packs"] if not os.path.exists(P + n) or sum_(P + n) != (s, h)] + [n for n, s, h in d["own"] if sum_("public/story/" + n) != (s, h)]
print("the film", d["film"], f"{d['bytes'] / 1e6:.0f} MB in", len(d["packs"]), "packs;", "bad: " + str(bad) if bad else "packs and stills as listed"); sys.exit(bool(bad))
PY
    [ $ok = 1 ] && echo "READY: $(tag)" ;;
  draft) cd $Y && T=$(tag) && gh release create "$T" $L/packs/$T-*.tar --repo $R --draft --title "The film ${T#film-}" --notes "The story film's files. The deploy fetches them (tools/film/release.py)." && gh release view "$T" --repo $R --json isDraft,assets --jq '"draft: \(.isDraft), \(.assets | length) packs, \([.assets[].size] | add / 1e6 | floor) MB"' ;;
  free) n=0; for st in in_progress queued; do gh run list --repo $R --status $st --limit 30 --json databaseId,name,headBranch --jq '.[] | "runs: \(.databaseId) \(.name) \(.headBranch)"'; done ;;
  out) cd $Y && T=$(tag) && gh release edit "$T" --repo $R --draft=false --prerelease && gh release view "$T" --repo $R --json isDraft,isPrerelease,url --jq '"draft \(.isDraft), pre-release \(.isPrerelease): \(.url)"' ;;
  merge) cd $Y && git fetch -q origin && M=$(git rev-parse origin/master) && H=$(git rev-parse origin/story/film)
    [ "$(git merge-base $M $H)" = "$M" ] || { echo "MASTER HAS MOVED, ask the owner first:"; git log --oneline $H..$M | head; exit 1; }
    [ "$(git rev-parse HEAD)" = "$H" ] && [ -z "$(git status --porcelain)" ] || { echo "wt/story is not what is pushed"; exit 1; }
    [ "$2" = dry ] || [ "$(gh release view "$(tag)" --repo $R --json isDraft --jq .isDraft)" = false ] || { echo "the release is not out yet: the deploy would fail"; exit 1; }
    C=$(git commit-tree "$H^{tree}" -p $M -F $S/save/publish.txt) && echo "one commit $C on $(git log --oneline -1 $M)" && git diff --stat $M $C | tail -1 && git diff --quiet $C $H && echo "its files are exactly those of story/film"
    [ "$2" = dry ] || git push origin $C:refs/heads/master ;;
  live) for i in $(seq 1 120); do s=$(gh run list --repo $R --branch master --workflow deploy.yml --limit 1 --json status,conclusion,headSha --jq '.[0] | "\(.status) \(.conclusion) \(.headSha[:8])"'); case "$s" in completed*) break;; esac; sleep 15; done; echo "deploy: $s"
    python - <<'PY'
import json, hashlib, random, urllib.request as u, concurrent.futures as f
B = "https://artinamr.github.io/baybymaybe/story/"; d = json.load(open("C:/Nerodyn/wt/story/tools/film/files.json", encoding="utf8"))
get = lambda n, m="GET": u.urlopen(u.Request(B + n, method=m, headers={"Cache-Control": "no-cache"}), timeout=60)
print("the page", get("").status, "| its film", json.load(get("film.json"))["id"], "| the list's", d["film"])
def head(x):
    try: return int(get(x[0], "HEAD").headers["Content-Length"]) == x[1]
    except Exception as e: return False
fs = [x for x in d["files"] if x[0] != "film.json"]
with f.ThreadPoolExecutor(12) as p: r = list(p.map(head, fs))
print(sum(r), "of", len(fs), "files there, of the right size;", [x[0] for x, ok in zip(fs, r) if not ok][:5])
s = random.sample(fs, 6); print("sums of six:", [hashlib.sha256(get(x[0]).read()).hexdigest() == x[2] for x in s])
PY
  ;;
  after) cd C:/Nerodyn/baybymaybe && git fetch -q origin && git status -sb | head -3 && git merge --ff-only origin/master 2>&1 | tail -2 ;;
  *) sed -n 2,19p "$0" ;;
esac
