# The story (/story/): "The quiet leak"

Story mode is its own page at `/story/`. A small business is shown as one
production line in a dark hall. Every tile on it is a job someone wants
done. We follow one tile, Sam's (a new deck, 20 square metres), past the
places where jobs fall off: a slow website, a full inbox, the same details
typed three times, and no follow-up. One person turns the whole line by
hand. Then they let go of the wheel, the hall turns over, and the same
evening runs again on a line with no gaps.

Keep the order of decisions: **the problem, the route, the words, then the
effects.** The factory came back on request (December 2026), after the
marble machine of round 22 was rejected ("the roller coaster thingy …
doesn't have spreadsheet or reply automation … too far of a metaphor and
too complicated for the target audience"). So the factory follows three
rules that the machine broke:

- **Every station is the real thing, at giant size.** The gate is a phone
  with a page that will not load. The hopper is a red in-tray marked Inbox.
  The presses are rubber stamps marked Spreadsheet, Quote and Invoice, and
  what they print is a filled-in form. The assistant is a speech bubble with
  its actual reply in it. Nobody should need the metaphor explained.
- **One line, left to right, one tile to follow.** Sam's is the only one
  with an amber edge. No loops, no marbles, no branching tracks. The camera
  goes where Sam goes.
- **The new line stands where the old one stood.** The same phone, the
  bubble over the in-tray's place, a sheet for each stamp, a bend where the
  belt ended, a table and a lamp where the wheel was. The comparison makes
  itself.

The words live in `content/story.ts`. The film, the progress controls, the
part labels and the transcript all use it. `docs/BLOG-GUIDE.md` applies:
plain New Zealand English, no em dashes, facts checked and cited, no
invented clients or business results. The client asked for no fluff: each
title says what happens, in the fewest plain words. Text drawn inside the
film (`components/story/film/faces.ts`) follows the same rules: first names
only, `sam@example.com`, `yourbusiness.example`, no phone numbers.

## The route (thirteen chapters)

Chapter IDs are stable (the clock, the camera, the score and the overlay
refer to them). Timings: `components/story/timeline.ts` (chapter spans, card
windows, composed rests) and `components/story/film/script.ts` (every beat,
the clock, and where Sam's tile is).

| Chapter | P | What happens |
|---|---|---|
| open | 0–2.4 | The whole hall under its lamps; thousands of small plates on the back wall turn over to write the title. Down to the tiles coming in, and to Sam's. |
| website | 2.4–5.0 | A phone the height of a house, a shutter where its button should be, a spinner. The wall counts 1s, 2s, 3s. Then 53 of a hundred tiles tip off the belt, one after another. The shutter lifts for Sam. |
| inbox | 5.0–7.8 | Up a climb and down into the red in-tray. The night passes on the wall (7:40pm, 8pm, 11pm, 2am, 4am, 8am, a moon going over) while tiles pile up on Sam's; eleven slide off. 9:13: Sam's comes out of the bottom. |
| admin | 7.8–10.6 | Three giant stamps, one frame three times: Spreadsheet, Quote, Invoice. Each types name, job and email again, a line at a time. Claws carry the tile between them and drop others. PAID comes down. |
| followup | 10.6–12.8 | The last belt climbs and stops in mid-air. Sam's tile teeters, goes over, and lands on a heap of finished, paid jobs. |
| you | 12.8–15.0 | Back along the drive belts to one white figure turning a tall red wheel. Out to the whole hall: 11:47pm, and the count of what was lost where. |
| turn | 15.0–18.0 | They let go. The wheel runs down, the lamps go out from the ends in, silence. Every fallen tile lifts off the floor and hangs in the dark. Then a wave from the figure's feet: the floor turns over slab by slab, the old machines go under with it, the wall flips from black to white, daylight comes in, and one white loop draws itself. The clock goes back to 7:38pm. |
| new-website | 18.0–19.8 | The same phone, open: a photo of a deck and one indigo button, which is the doorway. Straight through. "Sent 7:40pm". |
| new-ai | 19.8–21.8 | The bubble answers at 7:41pm with three times; Sam picks Wednesday. The hall goes dark for 3:12am with only the bubble lit: Aroha asks about council consent, it says a person will reply by 10am, and her tile goes on the shelf marked For you. |
| new-platform | 21.8–23.8 | Booking, Quote, Invoice: three sheets that fill themselves in as Sam's tile passes. Accepted. Paid online. |
| new-followup | 23.8–25.8 | The line bends round and carries on. Five stars. One year on, a reminder; Sam books the oil. |
| new-you | 25.8–28.0 | A small table where the wheel stood. The lamp off, the wall turns to 6:00pm, the figure walks out, and the line keeps moving. |
| end | 28.0–29.6 | Up, until the pale wall is all there is, and it is the page. "Find your leaks." and the free audit. |

## An illustrative story, with one research finding

The business, its customers, timings and outcomes belong to the film. The
transcript says so and the counters are labelled as film counters. Do not
imply that a real business will keep every customer, answer every enquiry
immediately or let every owner leave at six.

One research finding is used, in the website chapter: Google's 2016 global
data put likely abandonment at 53% when a mobile page took over three
seconds. The film shows it literally (53 of 100 tiles tip off the belt, and the
wall reads 53%). It is
historical context, not a current New Zealand benchmark or a measurement of
the reader's website.

Source: Alex Shellhammer and Juliette Neel, "The need for mobile speed",
Google, 8 September 2016,
https://blog.google/products/admanager/the-need-for-mobile-speed/.
The page and its footnote for this finding were read on 12 October 2026.

The HBR record stays in `SOURCES` for compatibility; the transcript lists
only sources a chapter cites.

## What the effects mean

| Picture | Meaning |
|---|---|
| A tile with a name and a job on it | One customer's job. |
| The amber edge | Sam's: the one to follow. The only warm colour in the new half. |
| A tile on the floor | A customer lost, and where. They stay there; the counter counts these. |
| The phone's shutter | A page that has not loaded: nobody gets through. |
| The tray's growing stack | The inbox overnight, the oldest at the bottom. |
| Three stamps, the same three lines | The same details typed three times. |
| A claw that drops one | A job that slips between two tools. |
| The belt that ends in the air | No follow-up after the job. |
| The heap under it | Paid customers nobody spoke to again. |
| The wheel, and belts from it to every machine | The owner does all of it. When they stop, it stops. |
| The wall of plates | The time, and the few numbers that matter. |
| Lamps in the dark, then daylight | After hours; then not. |
| The floor turning over | The same business, the other way up: nothing is moved in from somewhere else. |
| The tiles lifting | The lost jobs, coming back to the line. |
| Indigo | Work the system does (the button, the reply, the ticks, the light in the rail). |
| The shelf marked For you | What still needs a person. |
| The loop | The line has no end: a finished job is the start of the next. |

## The look

**Old:** a real workshop at night. Dark racing-green and oxblood enamel,
brass, worn oak, leather belts, cream glazed tiles, pools of tungsten light
from enamel lamps, a black floor polished enough to hold the reflection.
**New:** the same hall in low sun. Porcelain, anodised metal, pale stone,
one line of indigo light inside a rail; window light falls in long bars
across the wall. One light casts shadows in each (masked to the lamps'
pools by night: `mats.ts` `poolMask`).

The figure is white and blank, with no face or hair and no gender
(`figure.ts`). The print on a tile is matt and holds back from white under a
lamp, so a name can always be read (`jobs.ts` `PRINT_LIT`).

Rejected, never revive: marbles, tracks and roller coasters; wires or halo
rings in the air; a system of light over a town; the drop of liquid glass
(rounds 22 to 26). They are in the git history.

## Rules the film keeps

- **The words come first.** They stand on the floor of the picture, title
  left and one line right, over a shade of the hall's own dark or pale
  (`story.css` `.st-cards`). The compositions keep the subject above them.
- **Nothing appears, vanishes or jumps in view.** Check with
  `story-pops.mjs`.
- **A held frame still lives**: the wheel turns, the lamps dip, the tiles
  come, the camera breathes. All of it is a function of `P` and the time, so
  any moment looks the same when you come back to it.
- **The scroll drives, the loop runs.** In the two wide views of the new
  line the loop also runs on its own.

## Reading and control

**You steer, it keeps its pace** (`clock.ts`, `timeline.ts` `capAt`): the
film runs no faster than about 2.6 times its own playing pace whatever the
wheel does (the turn slower still), and the page is held no more than a
screen ahead of the film, so a hard flick runs it briskly, never past what
can be seen, and when you stop it coasts for a moment and settles on a
composed frame. A full flick-through takes about seventy seconds. Measured
with a synthetic wheel: a hard flick that used to carry 1.8 screens at 1.5
screens a second now runs at 0.5 and lands on the next rest.

The film must make sense with sound off. The full words and scene
descriptions are server-rendered in `Transcript.tsx`, in the order they
appear in the film. Reduced motion and unavailable WebGL still reach the
text.

Scrolling sets the film clock `P`, in screens. Play, the arrow keys and
chapter selection use the same positions. Move the pointer over the wall and
its plates stir; hover a part to read what it is in a business; "Send an
enquiry" drops a tile of your own on the line (it may not make it, the old
way). `lib/storyLength.ts` works out the length the home page quotes ("a
five-minute film") from the rests: check it after changing them.

## The parts (components/story/film)

`world.ts` runs the script: light, camera, people, what the wall says, the
grade. `line.ts` has every place on both lines (belts, beds, the loop, the
lamps). `jobs.ts` is the tiles: where each of the 540 is at any `P`, Sam's,
and yours. `oldline.ts` and `newline.ts` build and move the two lines on
`tables.ts` (the round tables that turn over with a line on each side).
`wall.ts` is the back wall (20,520 plates that write). `floor.ts` is the
slabs and the reflection. `faces.ts` draws everything printed; `ui.ts` its
type. `figure.ts` and `people.ts` are the figure and its poses. `camera.ts`
is the shot list (Hermite keys, holds at every rest, smoothed). `script.ts`
is the beats and the clock. `mats.ts`, `model.ts`, `build.ts`, `envs.ts`,
`post.ts`, `audio.ts`, `clock.ts`, `dom.ts`, `Film.tsx` as named.

## What a frame costs, and how it is kept down

Proved against the finished picture, frame by frame (18 stills and 24
moments in motion: no visible difference). Keep these when changing the
hall:

- **Only what is in the shot is drawn.** The wall is 38 blocks of 540
  plates, each culled on its own, and a block with nothing moving in it
  uploads nothing. The tiles are handed over each frame by `Jobs.cull`:
  those in the shot first (the picture draws only these), then those in the
  reflection or inside the shadow map's box. Triangles a frame: from about
  1.2 million to between 0.2 and 0.7 million.
- **Only light that arrives is worked out.** `poolMask` skips the lamps by
  day, the window by night, and lamps that are out; a face turned from the
  light skips both and the shadow map.
- **The dear shaders go last.** Floor, table tops and wall draw after what
  stands on and in front of them (`renderOrder` 2 to 4), so hidden parts are
  never shaded.
- **The scene is placed once a frame** (`matrixWorldAutoUpdate` off), not
  once for each pass.
- **The scale adapts** (`Film.tsx`): the ceiling is the screen's own ratio
  up to 1.5; frame gaps are watched in windows of 90 frames, a slow median
  (past 19 ms) steps the scale down by 15% (to 0.7 at the least), a fast one
  steps it back up. Nothing is drawn under the paper at the end, while
  reading, or once the page is left.

Drawing time fell by 30% over six frames measured in turns against the
version before (18% to 40% each), on a software renderer. Not measured: a
real graphics card, a phone.

Two traps from earlier rounds: three shades every point light at every
pixel (the light cull in `mats.ts` skips dark ones), and uploading a canvas
texture with `flipY` stalls the frame (`Board` draws upside down instead).

## Checking it

- Look-dev: `/story/?at=<P>&freeze=1&hud=0`; `q=low|high`; `?cam=x,y,z,ax,ay,az,fov`;
  `?perf=1`; `window.__story` exposes `jump`, `frames`, `state`, `bench`, `world`.
- `node tools/qa/story.mjs <base> [1|2|3]` uses the page: the door, scroll,
  rests, keys, sending an enquiry, hover labels, play, the end; no WebGL;
  reading. The three parts can run side by side.
- `node tools/qa/story-camera.mjs [step] [--phone]` (no browser) flies the
  film's camera through the built hall and fails on any surface within
  0.2 m of the lens, a tile within 0.25 m, or an eye under the floor or
  behind the wall.
- `node tools/qa/story-pops.mjs [step]` (no browser) lists anything that
  turns on or off, or jumps, in the frame. Expected: the tiles rising and
  flying to the new line at the turn, and the old stamps going under it.
- `node tools/qa/story-flow.mjs` (no browser) lists where the picture moves
  fastest or changes speed abruptly.
- `node tools/qa/story-stills.mjs`, `storycard.mjs` (the share card).
- Judge motion in motion (recordings), not only from stills.
