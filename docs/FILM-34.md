# The home film, round 34 (as built)

What changed from `docs/FILM-33.md`, which still describes the rest: the hero,
the shatter, the lock and the falling core are as they were (the hero is
pixel-identical). Laptop is the target; the client may make a separate site for
phones, so phones are kept working, not tuned.

## The scenes (film time F)

| F | What happens | Where |
| --- | --- | --- |
| 3.42 to 3.88 | The stone locks and is cut into its plates (`LOCK`, `CUT`) | lib/choreo.ts |
| 3.88 to 4.62 | **The unscrewing.** One wave climbs the stone: each plate turns three quarters and lifts onto the next, and the stone is the tower. No plate is swapped or resized out of sight: every height is summed from the joints below it (`stackUp`), so the stack never tears | lib/formations.ts |
| 4.74 to 5.07 | The tower closes on the core (`CLOSE`) | lib/choreo.ts |
| 5.02 to 9.14 | The clear glass (`lib/crystal.ts`, `components/stage/crystalPass.ts`, `shaders/crystal.ts`) | |
| inside it | On the way in the dark stone opens into **a flower of five** and folds back to one; between the claims **the hall turns** round the lens; on the way out the flower opens again | `crystal.fan`, `fanTurn` |
| 9.95 to 11.45 | **"Let's talk."** The stone stands between the two words, clear | lib/choreo.ts, `components/chapters/Audit.tsx` |

- **Slow stretches.** A chapter's `slow: [fromF, toF, extraScreens]`
  (lib/chapters.ts) gives a stretch of film more scroll without moving a key.
- **Words wait for the glass.** The camera's weight has it trail the scroll by
  about half a second. `scroll.film` is the film time on screen, on the camera's own
  spring (CameraRig), which tightens while the hall turns; Build and Why
  come and go by it, and nothing is said during
  `WHY_HUSH` or after `DISCIPLINE_OUT`. Judge legibility in a live scroll: a
  frozen still snaps the two clocks together and hides the fault. Without a GPU use
  `tools/qa/simscroll.mjs`: a wheel scroll on a simulated clock, 33 ms a frame.
- The petals share one shading pass (nearest petal wins), and a ray is turned
  away by one sphere round them all, then by each one's sphere and round bar
  (`uInB`, `inner`): exact tests, so the picture is the same. `innerPoints` returns nothing while the flower is open.

## The pages between

- **Selected work** (`Work.tsx`, server; `NextWindow.tsx`, client): the three
  concept sites as browser windows that pile up under the bar, tabs showing.
  CSS sticky and a `view()` timeline, no script. The last window is empty: its
  address bar is the reader's.
- **How we work** (`Process.tsx`): one numeral counts fourteen days with the
  scroll and stops, in indigo, on the four days the client decides.
  `DECISIONS` and `STAGE_ENDS` (lib/content.ts) also feed the methodology's plan.
- **One address, typed once** (`lib/yours.ts`): the empty window, the field beside
  "Let's talk." and the audit form are the same value.

## The bar and the words under it

The bar takes the site's frosted paper whenever the page moves beneath it: the
hero leaving, a sheet arriving or leaving, and the flight past the great "AI"
(`data-reading`, lib/scroll.ts). Small copy also fades just before it reaches the
bar (`under-bar`, app/home.css). The "AI" word is bounded by film time as well as
by the glass's progress: a jump past the glass never sets that progress.

## Checking a change that must not show

Let both builds settle 18 s before comparing stills: at 10 s the hero differs
from itself by up to 243/255 in software rendering, at 18 s by 1/255.

## Not proven

Rendered in software only: frame time and shader build time on a real GPU, and
Safari and Firefox (without `animation-timeline` the windows arrive flat).
