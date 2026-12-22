# Home film, round 33: cut glass

The client, 2026-12: "The home page is not bad, but it's nowhere near as
impressive and as crazy as it should be. And the pink part where it goes inside
the thing is just too saturated. Premium means something impressive, like a few
elements. Crazy beautiful, impressive. Interactive things like that. Polished,
well placed, the text orientation … I don't mean cluttered or a lot of
particles. I mean something even crazier. But keep the overall idea the same.
Just maybe change some transitions, completely rewrite some. I want the best 3D
website in the world."

## What was wrong (seen frame by frame)

- From F 3.2 to 6.6 the building material was forty irregular chips: a lump, a
  string, a ragged ring. Small in the frame, and it never looked made.
- Inside the stone everything was violet: fog, flat triangles, a flat heart.
- Every chapter set its words the same way: a small column on the left, the 3D
  on the right. The type never touched the 3D after the hero.
- The finale was a small stone in an empty frame.

## The idea

One stone, its cuts, its light, and the words. The story is the same (the stone
breaks, finds its order, builds up into something bigger, a light works through
it, we go inside, it stands whole). Three things changed how it is told:

1. **Plates, not chips.** The same stone exists twice in the one geometry: as
   the forty shards and as 24 polished plates cut level through it, square
   frames of black glass round an open well. A line of light climbs the stone
   and turns one into the other (`u.cutY`), so nothing is ever swapped in view.
2. **The words are in the room.** Every discipline's word is a different thing
   in a different place: "Websites" across the frame and over the stone,
   "Platforms" on its side, climbing with the tower, "AI" beside the well.
   Where glass passes behind a letter the letter is paper (a second copy,
   clipped each frame to the pieces' outlines: `silhouettes()`, lib/project.ts).
3. **Inside is black.** The camera is inside the closed plates: black walls,
   silver where they mirror the daylight at the far end, and one point of white
   fire. Indigo exists only where that fire falls off.

## Scenes (film time F)

| F | what happens |
|---|---|
| 0 to 1 | the hero: unchanged, pixel for pixel |
| 1 to 2.25 | the statement, large, across the stone; its letters turn to paper on the glass |
| 2.25 to 2.85 | the shatter: kept |
| 3.0 to 3.9 | WEBSITES. **The lock.** The wreckage hangs in depth, and from one place to stand every shard lines up into the whole stone, exactly (`prepareLock`: the shards are ordered by their real cut planes, moved along the eye's own rays and scaled, so the picture is the stone while the pieces are metres apart). The hand moves you off that place and it comes apart; let go and it heals |
| 3.8 to 4.0 | the line of light climbs and the stone parts into plates |
| 4.0 to 4.9 | PLATFORMS. Plate by plate drops home; the tower climbs over the lens, every plate turned a little further than the last |
| 4.9 to 5.94 | AI. Over the top and straight down the well: frame inside frame, the light sinking through them |
| (sheet: selected work; the film holds at 5.94) | |
| 5.98 to 6.8 | **The fall.** The camera goes over the edge after the light; the plates close round it. No cut: the vault is the tower, closed |
| 6.8 to 8.4 | WHY. **The vault.** Two claims, large, on the wall the light keeps off. At 7.7 to 8.5 alternate plates turn an eighth and the square tunnel becomes a star. The hand winds it |
| 8.42 to 9.08 | **It opens.** No words. The stone parts at the middle, daylight comes in level, and the camera leaves backwards through the slit with the light burning between the halves |
| 9.05 to 9.3 | the halves shut; a line of light heals the cuts; "Nothing rented." beside the whole stone |
| (sheet: how we work; the film holds at 9.3) | |
| 9.3 to 11.5 | LET'S TALK. The two words stand on the floor at the size of the room, reflected in it, the stone between them |

## Type

- No two scenes set their words the same way. A big word belongs to the room;
  the small copy keeps a quiet place where nothing crosses it (`u.calm` darkens
  the glass behind the claims, not a panel over it).
- Reveals rise from behind a mask. **Never a blur**: the browser builds a
  shader for each new blur the first time it is drawn, and that was a stall of
  up to 280 ms in the middle of the scroll (found with `scrollfilm.mjs`; the
  round-13 "focus pull" had it all along). The same goes for any paint the page
  has not used yet when it appears mid-film: a gradient under a clip path, on
  9 px bullets, cost 100 to 180 ms.
- The bar has no ground of its own over the film. Each label has a twin in
  paper lying on it (`OnGlass`, Chrome.tsx), clipped each frame to the glass
  behind (`barGlass`, lib/project.ts): ink on the page, paper on the glass,
  letter by letter. It follows the glass on screen, never film time: the camera
  runs behind the film, and a flag on film time made the bar vanish on the way
  in. (A difference blend was tried first: over mid-grey glass it comes out
  mid-grey, and indigo comes out green.)
- The statement leaves at F 1.86 (`leaveAt`, lib/chapters.ts), before its lines
  reach the bar.
- Phones: the glass above, the word and its copy below. A tablet held upright
  has the same order at its own size (`upright` in lib/choreo.ts and the
  matching rule in app/home.css: keep the two in step).

## The lens

- **The vault has its own target**, at 0.7 of the size (`cam.small`, F 6.22 to
  8.62: from where the glass fills the frame and the blur is wide), allocated
  at load. Resolving a full-size multisampled half-float target cost more than
  shading the glass; a smaller viewport in the big target saves nothing. Phones
  keep every pixel.
- **The light is folded before the antialiasing** there (`cam.fold`, `uFold`:
  c / (1 + max), undone in the gather). A plain average of a highlight and black
  is still a highlight, so edges between silver and black came out in steps.
  Only where nothing but opaque glass is drawn.
- Taps go by the blur's area (48 at 16 px), not by its share of the widest blur.
- An edge pixel keeps the focus of its NEAREST neighbour: without it a sharp
  piece's antialiasing is blurred away with the background and its outline
  breaks into steps.
- A polished edge thinner than a pixel gives up its shine on the core and the
  plates (`obsThin`): full white, it broke into dots.
- The cursor's area light is never hidden, only out: a light more or less
  recompiles every glass program (2.6 s, mid-scroll). The shader skips it at 0.

## The well's own turn

The well turns slowly while the light works it. What it gathers is wrapped to
an eighth of a turn when another form takes the plates (a square turned a
quarter is the same square), eased to nothing by F 4.6 on the way back, and is
part of where the plates close from on the way in (`sl.turn`). It used to be
dropped in one frame: a snap on scrolling up, a long unwinding in the fall.

## Tools

`tools/qa/film.mjs` (stills at any film time in one page load), `scrollfilm.mjs`
(a real wheel scroll, recorded, with its frame gaps), `filmgpu.mjs` (GPU time
per pass along the film). Judge motion from recordings, never only from stills.

## Rules that still hold

No particles, no wires, no fog, no veils over the page, no flat violet, no
white-outs, no serif display faces, one family of type (Inter), no em dashes.
Nothing compiles or draws for the first time mid-film.
