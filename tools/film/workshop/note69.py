import io
P = "C:/Nerodyn/story-film/save/player.md"
s = io.open(P, encoding="utf-8", newline="").read().replace("\r\n", "\n")
note = """## STAND 30 December, 23:15: the reader's eight points (69th message), stopped in the middle of the last checks

Everything is written and committed on `story/film` ("work in progress"). Newest build: 22:56:53, in `player/demo4` (not yet
on 3140, which was still the build of 21:32:18; both servers are stopped).

**Done and checked** (each new check fails on the old build and passes on the new one):
1. Pause under a finger: `film-clock.mjs` (taps), `film-player.mjs touch` (phone and laptop: Play/Pause 6 of 6, sound, a point, the picture).
2. iPhone on silent: `film-faults.mjs phone` (pretended `navigator.audioSession`).
3. The screen goes dark: `components/story/awake.ts`, `film-faults.mjs phone` (pretended `navigator.wakeLock`).
7. The plain video: `film-faults.mjs away` (15 s without a line; for good: given up after 20 s, the apology in the window; a browser that loads nothing before play()).
8. After a call: `film-faults.mjs phone` (a pretended "interrupted").
Small ones: the start screen in small windows (`story.mjs 6`; at usual sizes nothing moved by a pixel: `doorsize.mjs`, `doordiff.py`).

**Done, checked only in part:**
5. "Back to the top" and other glides: passes in `film-clock.mjs` at 60, 120, 144; `story.mjs 1` has the check for Chrome, seen to fail on the old build, not yet run on the new one.
6. "Watch it again": the same (`story.mjs 1`).
4. `deploy.yml` (`cancel-in-progress: false`) and "Publishing it" in docs/STORY.md: written; nothing to run here.
Small ones: scrollbar while reading (`story.mjs 3`), no aria-pressed (`story.mjs 1`): written, not yet run on the new build.

**Open / next:** `story.mjs` 1 to 6, `film-player.mjs` letgo, holds, ends, `film-faults.mjs` chunk, door, words, takes, read, end (and back with --keep)
on demo4 (`serve.sh 3147`); then `publish.sh` and 3140; then the report, one line per point. In the last round on the Mac and the
iPhone simulator please try: a tap on the phone's clock (the page glides to its top by itself), the ring switch, the screen staying on, a call.
Tomorrow first: `bash C:/Nerodyn/story-film/player/serve.sh 3147`, then `node tools/qa/story.mjs http://127.0.0.1:3147 1`.

**For the sound** (only what point 8 needs in `audio.ts`): `heard(true)` resumes whatever the state is; `attach` listens for `statechange` and
resumes when the score should be heard, the page is seen and it isn't asleep by its own wish (`nap`); `dispose` takes the listener away.

"""
i = s.index("\n", s.index("# ")) + 1
s = s[:i] + "\n" + note + s[i:].lstrip("\n")
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
