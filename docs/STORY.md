# The story (/story/): "The quiet leak"

Story mode is its own page at `/story/`. A small business is shown as one
production line in a dark hall. Every tile on it is a job someone wants
done. We follow one tile, Sam's (a new deck, 20 square metres), past the
places where jobs fall off: a slow website, a full inbox, the same details
typed three times, and no follow-up. One person turns the whole line by
hand. Then they let go of the wheel, every tile the line ever lost lifts and
lies down as a new floor, and the same evening runs again on a line with no
gaps.

Since round 37 the picture is a **film**: 160 seconds, path-traced in Blender
beforehand and played by the scroll, forwards and back. Before that it was
drawn live in the browser (rounds 22 to 36, in the git history); the owner
judged it "simple mathematical things rather than actual models". What is
live now is the page over it: the words, the clock, the sound, and in the
picture itself the light in the reader's hand, the dust, a little depth under
the pointer, and the slow drift of a rest.

Keep the order of decisions: **the problem, the route, the words, then the
effects.** Three rules hold the metaphor together (an earlier version lost
its readers for want of them):

- **Every station is the real thing, at giant size.** The gate is a phone
  with a page that will not load. The rack is marked Inbox, with a red badge
  that counts. The presses say Spreadsheet, Quote and Invoice. The assistant
  is a speech bubble with its actual reply in it. Nobody should need the
  metaphor explained.
- **One line, left to right, one tile to follow.** Sam's is the only one
  with an amber edge. No marbles, no branching tracks. The camera goes where
  Sam goes.
- **The new line stands where the old one stood.** The same phone, the
  bubble over the rack's place, a sheet for each press, a bend where the
  belt ended, a small desk and a lamp where the wheel was. The comparison
  makes itself.

The words live in `content/story.ts`. The film, the progress controls, the
part labels and the transcript all use it. `docs/BLOG-GUIDE.md` applies:
plain New Zealand English, no em dashes, facts checked and cited, no
invented clients or business results. The client asked for no fluff: each
title says what happens, in the fewest plain words. What is printed inside
the picture follows the same rules: first names only, `sam@example.com`, no
phone numbers.

## The start screen, and the way in

Before the film starts, the page shows the hall at night with one lamp lit
over the person at the wheel. **The lamp hangs from the reader's hand:** it
swings after the pointer (or a finger), goes on swinging when you let go, and
left alone it is never quite still. Every shadow in the hall is traced for
its angle: 65 pictures, half a degree apart, and between two of them the
page fades by the fraction. It means what the light in your hand means in
the film: you are the one who is looking.

"Start" lets it swing straight (0.35 s). The other lamps come on, one after
another, the camera goes up over the wheel, and the film's own first picture
follows without a cut: the way in plays by itself, four seconds, and the
scroll takes over where it ends. The wheel does nothing until then.

**Nobody is left wondering what to do.** Unless the reader takes it over, the
film opens by itself, at its own pace, as far as its first composed frame:
the whole hall, with its title on the wall. If it has stood there for a second
and nobody has touched anything, the word "Scroll" comes up over the bar with
a light running down a thread under it (`.st-hint`; `run.ts`, `clock.waits`).
The first turn of the wheel, key, touch, tick or Play takes it away for good, and so
does being past that first frame, whatever moved the page (a voice, a switch).
With reduced motion the lamp hangs still, and the film begins with a straight
cut to that same frame. (`film-player.mjs opens`.)

**The click does next to nothing.** What the film needs (the page measured,
Lenis, the audio context asleep, a hundred small pieces of the score) is made
behind the start screen in steps of a few milliseconds, between the lamp's
own frames, the dear ones while the lamp turns at the end of its swing
(`run.ts` `prepare`, `audio.ts` `Score.make`). What a quick reader leaves
undone is finished as the film goes.

What comes in which order: the words and one still picture (the page's
largest, about 60 KB), then the film's first piece, then every eighth
picture of the lamp (it answers from here), every fourth, and the rest.

**The lamp, the wheel and the person are always whole.** In a window wider than
the picture it keeps its full height and stands at the right; its left edge is
dark, and comes out of the black the words stand on. On a phone it stands above
the words, as tall as they leave it room (`--box` and `--said` in `story.css`),
with the shoes right over the first line. On the way in it grows to what the
film is seen at (`picture.ts` `frameUp`, `player.ts` `stands`). The still that is
there before it is cut by CSS with the same sum, to the pixel: change one and
`film-units.mjs` says so.

## The route (thirteen chapters)

Chapter IDs are stable (the clock, the score and the overlay refer to them).
Timings: `components/story/timeline.ts` (chapter spans, card windows, rests
and how long each is held) in `P`, screens of scroll; and
`components/story/film/script.ts` (when each thing in the picture happens) in
seconds of film. The two meet in `film.json`'s `map`. What the page counts
(the 53, the pile, the seconds on the slow page, the minutes on the wall)
stands in `script.ts` too (`COUNTS`, and `HOURS` for the clock), once, for
the counters and the score; a film that brings its own list (`counts` in
`film.meta.json`) is followed instead.

| Chapter | P | Film | What happens |
|---|---|---|---|
| open | 0 to 2.4 | 0 to 14 s | The plates of a station board turn over and spell "The quiet leak". Back, to the whole hall: one long line, a great wheel, presses, and drifts of tiles that fell off before. Down to the line, and to Sam's tile. |
| website | 2.4 to 5.0 | 14 to 29 s | A phone the height of a house, a shutter where its button should be, a spinner that counts the seconds: Still loading. Fifty-three of a hundred tip off the deck. The shutter lifts for Sam. |
| inbox | 5.0 to 7.8 | 29 to 44 s | Up a climb and down into a tall rack marked Inbox. The night passes, the pile grows on top of Sam's, the badge reads 128. Eleven slide off. 9:13am: Sam's comes out of the bottom. |
| admin | 7.8 to 10.6 | 44 to 58 s | Three presses, numbered: Spreadsheet, Quote, Invoice. The same name, job and email each time. One more blow: Paid. |
| followup | 10.6 to 12.8 | 58 to 68 s | The last belt climbs and ends in mid-air. Sam's tile goes over the edge, on to a heap of finished, paid jobs. |
| you | 12.8 to 15.0 | 68 to 79 s | Back along the line to one white figure at a brass hand wheel, which turns the great one. Out to the whole hall: 11:47pm. |
| turn | 15.0 to 18.0 | 79 to 98 s | They let go. The wheel runs down, the lamps go out, silence. Every tile lifts and turns round them in one storm; seen from above, the tiles lay themselves down as a floor, and it is day: a white hall under a cedar roof, the sun in long bands, and at its far end a jacaranda in flower. The clock on the wall runs back from 11:47 to 7:38pm, and what was stamped on Sam's tile comes off again, mark by mark. |
| new-website | 18.0 to 19.8 | 98 to 108 s | The same phone, open: a photo of a deck and one indigo button, "Get a quote", which is the doorway. Straight through. "Sent 7:40pm". |
| new-ai | 19.8 to 21.8 | 108 to 120 s | The bubble answers at 7:41pm with three times; Sam picks Wednesday. Then 3:12am, in moonlight: Aroha asks about council consent, and her tile goes on the shelf marked For you. |
| new-platform | 21.8 to 23.8 | 120 to 131 s | Booking, Quote, Invoice: three sheets that fill themselves in as Sam's tile passes. |
| new-followup | 23.8 to 25.8 | 131 to 143 s | The line bends round the jacaranda. "How's the new deck?" Five stars, one after another. Then a year goes by in the tree, and no words stand while it does: the flowers come down, it is green, gold, bare, and in flower again, while the bubble says March, June, September, December. The reminder; Sam books again. |
| new-you | 25.8 to 28.0 | 143 to 156 s | The figure beside a small round desk with a lamp. The lamp off, the great door opens on the evening, 6:00pm, and they walk out under a line that keeps moving. |
| end | 28.0 to 29.6 | 156 to 160 s | After them, under the line, until the sky fills the frame and turns to the page's paper. "Find your leaks." and the free audit. |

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
| The amber edge | Sam's: the one to follow. The only warm accent in the new half. |
| The drifts of tiles | Every job this line has ever dropped. They were there before the film began. |
| A tile falling into them | A customer lost, and where. The counter counts these. |
| The phone's shutter | A page that has not loaded: nobody gets through. |
| The rack's growing pile | The inbox overnight, the oldest at the bottom. |
| Three presses, the same three lines | The same details typed three times. |
| The belt that ends in the air | No follow-up after the job. |
| The heap under it | Paid customers nobody spoke to again. |
| The wheel | The owner drives all of it by hand. When they stop, it stops. |
| The board and the clock | The time, and the few numbers that matter. |
| Lamps in the dark, then daylight | After hours; then not. |
| The storm, and the floor it lays | The lost jobs are what the new business stands on. |
| Indigo | Work the system does (the button, the reply, the ticks, the light in the rail). |
| The shelf marked For you | What still needs a person. |
| The jacaranda | It stands where the old line dropped its finished customers on a heap: something that grows, inside the line's bend. Its year is the year between two jobs. |
| The loop | The line has no end: a finished job is the start of the next. |
| The light in your hand | By night it lifts what is near it; stop, and it lights the hall itself. You are the one looking for the leaks. |

Rejected, never revive: marbles, tracks and roller coasters; wires or halo
rings in the air; a system of light over a town; the drop of liquid glass
(rounds 22 to 26); anything that looks like primitives with materials on
them.

## The footage, and how it becomes a film

The shots are made elsewhere (Blender; its own notes live with it). What
arrives here is a folder of numbered pictures, a folder of depth pictures
(grey, white is near), and one `film.meta.json`. One command turns them into
what the page plays, in `public/story/`:

    python tools/film/encode.py --frames <pictures> --depth <depth pictures> \
        --meta <film.meta.json> --fps 60 --work <a folder for finished parts>

`--quick` makes a preview in a few minutes (H.264 at full size only). Any
16:9 size and any rate will do: smaller pictures are scaled up. It can be stopped and
started again (finished parts are kept in `--work`), and only parts whose
pictures changed are made again. `python tools/film/encode.py --help` has the
rest. The page needs no rebuild for a new film, only the new files (how they get
to the live site: "Publishing it", below).

**What in the pictures comes from outside**, all of it CC0 (public domain): scans of
eight surfaces from Poly Haven (`concrete_layers_02`, `concrete_floor_worn_001`,
`metal_plate`, `metal_plate_02`, `brown_leather`, `dark_wooden_planks`,
`plastered_wall_04`, `japanese_cedar_planks`); the wood of the tree (Poly Haven's
`jacaranda_tree`, turned and pruned; its blossom is ours); the evening sky beyond the
great door (Poly Haven's `flamingo_pan`, its birds taken out); and the body the figure is
built on (MakeHuman's base). The hall, the machines, both lines, the clothes, the storm
and the island were modelled, cut and simulated for this film. No picture in it was made
by an image generator. Where every sound comes from: docs/STORY-SOUND.md.

**From the plates, stretch by stretch.** The final pictures are kept as plates:
sixteen bits, logarithmic, the grade not yet on them (`00600.jxl`, a sixtieth
of a second to a number; `n04000.jxl`, milliseconds before the film; the depth
beside each, `00600.z.png`). They take days to draw, in no particular order.

    python tools/film/encode.py --frames plates:<folder> --develop <develop.py> \
        --filler <a preview of the whole film> --meta <film.meta.json> --work <folder>

`--develop` is the studio's own Python file with the grade in it (`read16`,
`develop`, `when`). The film is cut into cells of 96 pictures, 1.6 seconds:
one whose plates are all there is developed once and encoded in every form,
straight from the sixteen bits; everywhere else stands the preview, so the
whole film can be watched on any day (in H.264 and HEVC; the AV1 and the plain video
are put together when all of it is there). The studio holds each plate's light
still against the three on either side of it, so a cell waits for these as
well. The plates are larger than the film, 2880 by 1620: each is developed at
its own size and made smaller after, and the sharp stills for the rests are
the plates themselves (no `--rest` needed). Run the same command again whenever
more has come: only what is new is worked on, and the files of everything else
keep their names. A plate that is drawn again, or a grade that changes there, makes
its cell again. `film.json` lists under `drafts` the seconds that are still
the preview; when that list is gone, the film is whole. (`--minutes 30`: no
new cell after half an hour.)

**Where the film stands, a picture is looked at, not passed.** So each of the 35 stops was
chosen at full size: both hands on the wheel, every name on the rising line whole. To move
one: `STOPS` in `timeline.ts` (and keep it inside its card's time), the studio's lists
(`film/rests.txt` and the three beside it), by night the lamp's four pictures for it, and its
sharp still: its cell counts as unfinished until it has one, and `--make <cell>` with the same
`--work` folder makes that alone. What the stamps shake loose hangs in the air while the film
runs; of the one picture a stop stands on it is taken out, with the pixels of the pictures
beside it (the studio's `tools/spots.py`).

What goes with the film, each in a folder of its own:

- `--way`: the way in, its pictures named by the milliseconds before the film
  begins (`n04000.jpg` to `n00017.jpg`), as many seconds as it likes. It
  becomes the film's own first pictures, before nought.
- `--door`: the lamp's pictures (`00.jpg` to `64.jpg`). They become two short
  streams, about 1.2 MB for all 65, and the still behind the words.
- `--rest`: the sharp stills, one for a rest, 2880 by 1620, named by the
  film's milliseconds (`8400.png`). `--rests` prints which are wanted.
- `--lamp`: what the things in the picture are made of, for the rests by night
  (`04449.g.jxl`, a sixtieth of a second to a number): four pictures of 1440 by
  810 one under the other, matt colour, the colour of the shine, which way a
  surface faces, how rough it is and how near. With it the lamp in the reader's
  hand lights the hall as a real one would (see the player). `--lamp-model` is
  the studio's own sum for that light (`handlamp.py`): where the lamp hangs, how
  warm it is and the curve its light goes through are read from there. About
  0.3 MB a rest.
- `--moves` (and `--door-moves` for the lamp's pictures): how far each thing goes
  by itself in a sixtieth of a second (`00600.m.png`), a quarter of the picture's
  width. With them the page moves two pictures to any moment between them.

It looks at the joins (the hanging lamp to the way in's first picture, the
way in's last to the film's first) and warns when they differ in light or in
place. And it prints **the table of rests**: how fast the picture moves at
each, whether it may drift there, and a calmer moment close by with the same
words on it, if there is one.

**Three codecs**, because no one of them plays everywhere, and the first two
carry ten bits: half of this film is night, whose long soft slopes show their
steps at eight. AV1 is the best for its bytes, and cards of the last few years
decode it; HEVC nearly every card since about 2017; H.264 everything there is
(eight bits, scattered finely from the sixteen).

**Weight.** What counts is what one reader fetches: about 90 MB for the
whole film in a window up to 1920 across (125 in H.264, for the few machines that
have neither of the other two), 160 on a large screen, 50 to 70 on a phone or a
thin line; and nobody fetches more than 45 seconds ahead of where they are.
Worked out from three finished stretches (the hall, the white hall, the tree)
the settled qualities (`SETTLED` in the encoder) give, in MB: HEVC 87, HEVC at
2560 across 157, AV1 88, H.264 125, the light sizes 72 (H.264) and 50 (AV1), the
plain video 38, all else 16: about 630 in all, give or take a tenth. All the
files together may come to 900. No file is over 25 MB, so that
the film can stand on any free host (GitHub takes none over 100, others none over
25): the streams come in pieces of about one, and the plain video, for browsers
that can do no better, in pieces of 16 seconds. The encoder says what it all
weighs.

**A floor.** A mean says that all is well while the bark of a tree in full motion
has gone smooth. So every cell is held against its own master where least is left of
the picture (`faith.py`: fields of 64 points, of a picture the worst tenth of them, of
a cell the worst quarter of its pictures). Where that is under 0.94 the cell is made
finer, by as much as it seems to need, and once more if that wasn't enough. On
finished pictures the storm, the great tree and the crowd fall under it, whatever moves
fast and is full of edges; most of the hall, the night and the board don't. It costs a
few per cent of the film's weight, and the storm a third more of its own. The encoder
says which cells it was, and where least is left (`--floor`).

**The print.** What a reader looks at are the names on the cards, and an encoder
gives them less than the bare wall beside them: black strokes on white make a block
busy. So the print is looked at by itself (`reading.py`: thin dark strokes on ground
that is bright and even; of a picture the worst tenth of its blocks, of a cell the
worst quarter of its pictures). Where less than 0.935 of it is left, the blocks it
stands in, and no others, are made finer, by up to eight steps (`--reads`; AV1's
encoder takes no regions, there the cell gets up to three steps finer). On the crowd
before the phone, where the camera is at its fastest, 17% more bytes bring the names
back.

**No beat.** Each picture leans on the one before it, a little of a wall's faint
lines is lost at every step, and the next key frame brings all of them back at once:
the film seemed to breathe, two and a half times a second. So every eighth picture is
made finer than the others, and they lean on that one (`finer`).

**A coded frame** is 1920 by 1152: the picture on top, and under it the depth
picture, a quarter of its width, cut into four strips side by side. Its light is
how near everything is; its colours are how far everything goes by itself (the
root of it, so that small moves are kept fine: `strip.py`). So a picture, its depth
and its moves can never come apart. The shadows are lifted before
the encoder and put back by the shader (`ungrade`): half of this film is
night, and an encoder is careless with the dark.

**Three sizes.** The film as it is; a lighter one of 1280 by 720 (laid out
the same way in 1280 by 768), at well under half the weight; and one of 2560 by
1440, in HEVC only, for canvases more than 2,100 pixels across whose card says it
decodes that easily. It can be left out without encoding anything again: its
files (`hevc-1440-*`, `door-hevc-1440-*`) and its two entries in `film.json`. A window that
could not show more than about 1,600 pixels across gets the lighter one, and
so do phones, people who save data and slow lines. All that is fetched goes
through one meter (`line.ts`), and what is needed first has the line to itself
(`shelf.ts`). When a line gets thin on the way, the film slows down, gently,
long before it would run out, to the pace the line can hold; it plays out what
is in hand, and the lighter one goes on from exactly there. So nothing stands
and nothing is fetched twice. The whole one comes back once the line can bring
it easily, and at a rest the picture that stands is then taken from it again
(`player.ts` `thin`, `keepUp`, `hand`, `outgrow`; `film-player.mjs lean`).

**On other machines.** A cell takes one of the host's free machines about five
minutes, in all six streams, and there are a hundred of them; so they are made
there, not here (`tools/film/farm.py`, `.github/workflows/film-encode.yml`).
`farm.py plan E01` writes which job makes which cells and where the plates and
moves it needs lie (a picture drawn twice: the newest, held against the one at
home, or the job stops); `get E01` brings the finished cells home; `encode.py
--shelves <them> --join` puts them side by side in seconds. The plain video and the start screen
are jobs of their own (`--make tape`, `--make door`), and the start screen comes before the `--join`,
in the same work folder: the join only takes what is finished. A picture that was finished at home
(two drawings laid over one another, so that a thing comes in gently) lies in no machine's results:
`farm.py home <draft release> <name.zip> <from> <to>` puts it where they find it, and has to be said
again whenever those pictures change.

**Where the files live** (`components/story/where.ts`). Beside the page, in
`/story/`, unless the build is told another address:
`NEXT_PUBLIC_FILM_BASE=https://example.org/story/`. Then everything of the film
comes from there, `film.json` first, without cookies and without a request that
has to be asked for beforehand; the page's head opens the line early. That host
must send `Access-Control-Allow-Origin: *`, may let browsers keep everything in
`film/` for good (the names change with the contents) and must not let them keep
`film.json` for long. It need not know how to send a part of a file: the plain
video's pieces are fetched whole. Only what the page shows before any script runs
stays with the page itself: the still behind the start screen (`door/`) and the
share card.

**Publishing it.** The files don't go into the repository, where every clone would
carry them from then on. They lie in a release of it, and the deploy fetches them
(`tools/film/release.py`, `.github/workflows/deploy.yml`). **The release and the list
first, then the merge, never the other way round:** from the moment this page is on
`master` a deploy without them fails, and with it every other change to the site.

1. Put the finished film together in `public/story/` (`encode.py ... --join`) and look at it there.
2. `python tools/film/release.py pack public/story <an empty folder>` makes the packs, and the list of all files with their sums, `tools/film/files.json` (`--without hevc-1440` leaves a stream out).
3. Make the release with the line it prints: a pre-release, never a draft (the deploy can't see those).
4. Commit `tools/film/files.json` together with the three stills in `public/story/door/`, on the branch the page is on.
5. Only when both are there, the release on GitHub and the list in the branch, merge it into `master` and push. Start nothing else on GitHub's machines while it deploys (no rendering or encoding on the farm): the deploy would stand in the same queue.
6. The deploy builds the site, fetches the packs, holds every file against the list and only then publishes. If one is missing or damaged it fails, and the site that is up stays up. A deploy that is publishing is never cut off by the next push (`cancel-in-progress: false`): that one waits its turn.

To go back to an older film, take that commit back: its release is still there. (So never
change the files of a release: a new film is a new one.) A build at home needs none of
this; without the files the page shows the written story. GitHub allows a site 1 GB, and
the last step of a deploy, which hands it over, ten minutes; fetching and checking
come before that, in the first job. (Should it ever not get through in that time:
`--without hevc-1440` is a quarter of the weight less.) **The rest of the site can grow without a
thought for the film:** when both together come near the 1 GB, the deploy leaves out the version of the
film that is missed least (the H.264 in 1080, then the 1440, then the light AV1; `release.py`
`SPARE`), says so in a warning, and goes on. And GitHub allows about 100 GB of traffic a month:
a soft limit, some 600 full viewings in the largest size or 1,600 in the smaller ones. Should
more people come than that, the way out is another host for the film (the repository variable
`FILM_BASE`, above); then nothing is fetched.

**`film.json`** says what there is and what goes with it. Times are seconds
of film, positions are parts of the picture from its top left corner:

| Field | What it is |
|---|---|
| `fps`, `frames`, `size`, `coded` | The film's measures. |
| `lead`, `way`, `deep` | How many pictures of the stream lie before the film's first; how many of them are the way in (the ones before fill up a group); whether those have depth. |
| `depth` | Where the strips are, and what white and black mean (`near`, `far` in metres, `curve`). |
| `moves` | That the strips' colours say how things move: in how many parts of a second (`per`), and the farthest they can say (`top`, points of a 1920 wide picture). |
| `map` | `[P, t]`: scroll to seconds. Straight from key to key, corners rounded in the player. |
| `focus` | `[t, x, y]`: what must stay in view when the window is not the picture's shape. |
| `lamp`, `dust`, `parallax`, `creep` | `[t, 0..1]`: the reader's light, the dust, the give under the pointer, the drift at rest (none where the camera is quick). |
| `rest` | The sharp stills: which picture of the stream each one is, its file, its weight, and how far the picture moves there from one to the next (pixels); then the file and the weight of the same still in the film's own size. |
| `lamps` | What the lamp in the hand lights at the rests by night: which picture of the stream each one is for, its file, its weight, how long the lens was; and the lamp itself (`at`, `off`, `pool`, `warm`, `curve`). |
| `door` | The start screen: how far the lamp swings, what stays in view, where its light falls, its pictures. |
| `counts` | When things are counted in the picture, in seconds, if the film says so itself: the names of `COUNTS` (`script.ts`), and `clock`, `[t, minutes]`, what the wall says. |
| `spots` | Parts you can point at: `[t, x0, y0, x1, y1]`, named as in `PARTS` (`content/story.ts`). |
| `paper` | `[P0, P1]`: where the last picture turns to the page's paper. The page's last words wait for it. |
| `camera` | Where the camera was, at every picture: for the moments between two of them, the give under the pointer and the dust. |
| `streams` | The encodes: AV1, HEVC and H.264; the other sizes (`-720`, `-1440`) say how they are laid out. Codec, distance between key frames, files. |
| `posters`, `tape` | A small picture for every half second; and the film as a plain video, in pieces (`[file, bytes, first picture]`). |
| `drafts` | While the film is still being drawn: `[from, to]`, the seconds where a preview stands in for it. |

Files are named by their contents, so a browser may keep them for good;
`film.json` alone is asked for again.

## The player (components/story/film)

`run.ts` is the frame loop: the clock, the picture, the words and the sound
move together. `player.ts` puts the right picture on the screen for where the
clock stands. `line.ts` fetches, and knows how fast things come in; `shelf.ts`
says what of the encoded film comes next: round the playhead, then ahead, then
the rest. `decode.ts` (WebCodecs) keeps the pictures that matter most round
the playhead in textures, both ways. `picture.ts` and `glsl.ts` draw: plain
WebGL2, no library. `reel.ts` reads `film.json`; `curve.ts` its tracks;
`camera.ts` and `motes.ts` the dust; `posters.ts` the small stand-in pictures;
`tape.ts` the plain video. `door.ts` is the start screen's picture and
`sway.ts` the lamp in the hand; `creep.ts` the living rest, `sharp.ts` its
stills, `lamp.ts` what the lamp lights there. `clock.ts` is the scroll, `script.ts` the beats, `tally.ts` the
counters, `dom.ts` the words and controls; `audio.ts`, `band.ts`, `music.ts`,
`room.ts` and `bank.ts` are the score.

Rules it keeps:

- **Never black, never a hard stop.** What isn't there yet is held back by
  slowing the clock (`film.wait`), then by the nearest picture, then by its
  small stand-in, and dissolves into the real one. A canvas that is given a
  new size is drawn again in the same task.
- **Between two drawn pictures everything is moved, not faded.** There are sixty
  to a second, and a reader may scroll as slowly as they like: whatever moment
  they are at, both neighbours are bent to it. How far the camera went between the two
  the page works out itself, from its keys and how near each thing is; how far
  a thing went by itself is in the strip. Where one of the two shows what
  the other hides, that one alone counts; where they disagree (a glass, a
  glitter, a flap too quick to say) it is a plain mix. A card without float targets
  gets the plain mix everywhere (`picture.ts` `between`, `glsl.ts` MOVE).
- **A film that stands shows one picture**, never two mixed; the slower it
  goes, the shorter the change from one to the next where it can only fade
  (`creep.ts` `share`).
- **Every encode looks the same.** What the processor decodes reaches the card
  as its own planes, all ten bits of it. What the card decodes comes through
  the browser, in eight; and Chrome and Edge take a 256th off a ten-bit picture
  on that way, which leaves its greys a touch green and its white short of the
  page's. The depth picture is grey wherever nothing moves by itself, so its
  colour tells whether that happens here, and then it is put back (`spread.ts`
  `taken`). The browser also spreads each colour, of which there is one to four
  pixels, over its neighbours; that is undone as well, exactly (`spread`), or a
  moving tile would lend its move to the wall beside it.
- **At rest it breathes, by day.** (By night it stands: a machine that nobody
  turns does not turn.) Where the camera is slow the film drifts half a
  second each way, as far as the picture bears (no more than 32 pixels in
  all, nor more than about one from one picture to the next: beyond that it
  would step). Where the camera is quick it stands. Everywhere it leans a
  little by itself, near against far, as it does under the pointer. All of it
  gives way the moment the film moves on, never by running back. Not with reduced
  motion.
- **A picture that stands gets sharper.** A film is packed to move, and its
  edges are a little less clean than they were drawn. So where a rest that has
  a still stands, the still fades in over the film's own picture (0.25 s): the
  same picture packed as a picture, under the same light, grain and tilt, in
  the film's own size, and half as large again where the film is drawn more
  than 2,200 pixels wide (never on a phone; not at all where it is drawn less
  than 1,200 wide). On the first turn of the wheel it is
  gone within 0.12 s, before the film has moved a pixel or two. Only the next
  one, and the ones to either side, are ever fetched, when the film has what
  it needs; if one is late or missing, nothing happens.
- **By night, where the reader stops, the lamp in their hand is a real light.**
  While the film runs it only lifts what is near the pointer. At a rest the
  picture's own surfaces come after it (`lamp.ts`), and over 0.7 s it lights
  them: the boards and the drifts come up a little out of the dark, brass has a
  soft light on it, and what stands in front throws a soft shadow on what is close
  behind it, and none on a wall ten metres back (looked for through
  the depth picture, twelve steps a frame at half the size, gathered over the
  frames; clear in a quarter of a second once the hand is still). Where two things or
  two sides of one meet (a lattice, a spoke, the edge of a tile) it is worked out a step
  beside the edge, on the side that answers a light less, and nothing shines there
  (`glsl.ts` `MEET`, once a picture): or a bright thread would run along everything. It is held off
  the words. It goes as the film starts, in a quarter of a second. Where the light
  falls is the studio's own sum (`handlamp.py`), and was held against it; the rest is the
  page's: four fifths as strong, its pool drawn in to half, its shine softened to a
  sheen, something of the simple light under it (so it is felt at the pointer over the
  far wall too), and never more than three tenths of white on top of the picture, come
  to softly. It is the reader's own part in the film: felt at once when the hand moves,
  and no glare. While the camera goes by and the hand is still, what it adds changes by
  less than 6 of 255 from one picture of the film to the next, but on the film's own moving
  edges (`film-player.mjs shimmer`). With nobody's hand on
  the picture it is the picture, to the last bit. A card that is too slow for it, a
  phone, a thin line: the simple lamp stays.
- **Quiet.** Whatever the page lays over the film stays under what is noticed at
  first sight: nothing asks to be looked at, nothing glitters by itself, one thing at
  a time. The four measures of it stand in one place (`picture.ts` `QUIET`): how
  far near things give under the pointer, the lamp in the hand, the dust, the night's
  grain. No mote flares up, the sound's sign beats twice and stands, the light on the
  thread by "Scroll" runs down it five times. A label comes up only for a pointer
  that rests on something (`dom.ts` `RESTS_ON`): whoever carries the light about
  meets none. Held to numbers by `film-player.mjs quiet`: by itself the page changes
  no square of the picture by more than 10 of 255, and where the film stands it leans
  by less than 4 points, in some five seconds; the lamp in the hand, by night, changes the one
  it lights most by 40 to 60; by day and at 3:12 am there is none.
- **It is only as sharp as the machine can draw in time**: timed once behind
  the door, and afterwards it only ever gives way downward: first the true
  light of the lamp, then the size.
- **Which encode:** the size that suits the window, then what the graphics
  card decodes, AV1 before HEVC before H.264; by the processor H.264. The line is timed on the first few
  hundred kilobytes: too slow for the full size, and the lighter one starts
  instead. If the film runs dry later on, or the decoder can't keep up, the
  lighter one takes over where the reader is; and a window that grows past
  what the lighter one can fill gets the whole film.
- **Nothing is drawn for the first time while the film runs.** A browser has
  to learn how to draw each new kind of thing, and everything waits while it
  does (0.1 to 0.3 s on a first visit). So the words, the bar, the counter and
  the rest are drawn once behind the start screen, too faint to be seen: as
  soon as the film can be started, and the lamp hangs still until it is done
  (`run.ts` `rehearse`; `data-st-warm` in `story.css`). Whatever is new over
  the film belongs in that rehearsal. Meanwhile nothing may be read straight
  from the card: the page would stand until all it has in hand is done (half a
  second on a phone). What the page must know of the first pictures (what the browser does to
  their colours) it has fetched beside it, and they wait the moment until it has come
  (`picture.ts` `unsure`).
- **Only what is needed is fetched**: round the playhead first, then 45
  seconds of film ahead. Not everyone stays to the end.
- **Whatever goes wrong, the film goes on, or the page does without it.** A file
  that doesn't come is asked for again, each time a little later; a decoder that
  dies, or never answers, is started again, then the next kind is tried; a card
  that is reset gets everything anew, and if it isn't given back within five
  seconds the plain video takes its place. Without WebCodecs the plain video goes
  through the same shader (so it does in a browser that hasn't said after four seconds
  what it can play); without WebGL, or on a card that refuses the shaders, it is shown
  as it is; without any of them
  the page says so and carries on in words, at any moment of the film, and
  brings that to where the reader is. (Whatever plays it lies exactly on the still it
  comes out of behind the start screen, in size and in place: `picture.ts` `windowOn`,
  `story.css` `.st-still`.) (Whoever has chosen to read goes on reading: nothing
  on their page changes when the film fails behind them, and "Watch the film" loads the page
  anew, for another try.) The plain video is asked for as long as it takes:
  past the end of what is there the small pictures carry the film on, and only when the
  piece that is wanted has been missing for twenty seconds, without a byte, is it given
  up. So long the start screen, too, asks for the film's description, unless the answer is
  that there is none. (`film-faults.mjs`; `card`, `reader`.)
- **A line that goes away doesn't hold the film.** All but standing for want of pictures
  for two and a half seconds, it goes on over the small ones (they came at the start) at
  six tenths of its pace, and says "Waiting for your connection"; the real ones take over
  as they come (`player.ts` `SPARSE`, `PARCHED`, `waits`).
- **What happens while nobody looks ends nothing** (`seen.ts`). A page is opened behind
  another one, or a phone locks while it loads: nothing is drawn then, timers hardly run,
  and the line goes. So patience is counted only while the page is seen; and whatever came
  to nothing meanwhile, or still hangs on a line that has died, is asked for anew the moment
  somebody looks, as if it never had been. A script that was lost no browser asks for again:
  then the page is loaded anew, as soon as a request gets through (`lost.ts`; it lies in the
  page itself, for it has to work when nothing else does). And where something broke for good
  (a decoder, the card), the film doesn't make do with less: all of it is made anew, once,
  and goes on where it was, or stands there if the reader had paused it (`run.ts` `fail`). Only what fails before the reader's eyes may
  end in the page's apology. (`film-faults.mjs behind`, `pocket`, `silent`, `gap`, `broke`, `paused`.)
- **On a phone.** With the sound on, the page says that it is meant to be heard
  (`store.ts` `audible`): or an iPhone whose ring switch is off plays none of it, and the
  button says it is on. Sound off, or the page left, it takes that back. While the film goes
  by itself the screen stays on (`awake.ts`), and only then. A call stops the sound; it is
  there again when that is over (`audio.ts` `calls`). An iPhone too old for the film itself
  loads nothing of a plain video before that is told to play, so every piece is (`tape.ts`).
  The browser's own bars, above and below the page, go from night to day with the film. Most
  browsers are told by the meta tag (`bars.ts`). Safari from iOS 26 on is not: each of its bars
  takes the colour of what is fixed at that edge of the window, over everything else. So a
  strip for each tone stands there, masked away, and only the one whose turn it is
  (`story.css` `.st-edge`; tried on an iPhone's simulator, in every other way too).
  (`film-faults.mjs phone`, `away`: a phone pretended in Chrome.)
- **Grain only by night.** The paper-fine grain hides the steps in the dark; by day
  a twentieth of it is left, which is enough against steps in a white slope
  (`timeline.ts` `dayAt`).
- Nothing runs while the tab is hidden, under the paper, while reading, or
  once the page is left. Browsers keep a page that was left for whoever goes
  back; the film's quarter of a gigabyte on the card is given up meanwhile, and
  is there again half a second after they do (`player.ts` `park`). No three.js
  anywhere on this page.

## The sound

A score for recorded instruments, recorded things, and the hall's own echo.
By night the reader turns the music, by day it plays by itself. All of it is
written down in `docs/STORY-SOUND.md`; to move an event, move it in
`script.ts` or the film's own table, and the sound goes with it.

## Rules the film keeps

- **The words come first.** They stand upper left, title over one line, on a
  breath of the hall's own dark or pale (`.st-ground`; how strong, each card
  says for itself: `ground`, `timeline.ts`; the tone and strength of every
  ground, the bar's too, stand in one block at the top of `story.css`:
  `--st-night` to `--st-top-day`); the shots leave that corner calm. A
  research finding takes the line's place, so nothing moves when it arrives. The admin's line comes a sentence at a time,
  one to each press, as its stamp comes down (`timeline.ts` `said`): between
  them the camera moves on, and no words stand while it does.
  A title's rows end where its sentences do (`Title` in `StoryFilm.tsx`, `.st-s`), and a number stays with what it counts.
  Safari before 26 breaks a row after nearly every word when each word is a box of its own in a balanced title: there
  they are plain text, and the title rises as one (`story.css`, the `@supports` under `st-up`).
  On a phone held upright the picture has the
  upper two thirds and the words stand under it; it shows two fifths of the
  picture's width, and more of it, standing less tall, while there are words
  in the picture itself to be read whole (the board, the phone's headline, the
  reply, the owner with the question they answer: `script.ts` `WHOLE`,
  `reel.ts` `width`, `player.ts` `stands`). Which two fifths is the film's own
  word (`focus`, from the studio's `tools/meta.py`, `FOCUS`): whoever moves the
  camera or a sign there looks at the whole film once more as a phone sees it. The turn's answer stands low
  instead, one half on each side of the person who has let go, and "What it
  can't answer" at the lower left, where the names go by above. Ink where the
  picture is light, paper white where it is dark (`timeline.ts` `lightAt`).
  Every word is checked against what is behind it: `story-words.mjs`; and how
  strong each ground has to be, in windows of every shape: `film-grounds.mjs`. A
  window near the picture's own shape loses its margin evenly on both sides,
  so that corner stays as wide as it was shot; the more is cut off, the further
  the picture goes to where what matters is seen best (`picture.ts` `frameUp`).
  In a window wider than the film the titles go by its height (`--title`,
  `story.css`): they end where the calm corner does. In a low one (a phone held
  sideways) words of a readable size take up more of the picture than that: the
  ground behind them goes further there and is stronger (`.st-ground` `--reach`
  and `--strong`, "max-height: 480px").
- **Nothing appears, vanishes or jumps in view.** `story-jolts.mjs`.
- **The scroll drives.** Everything in the picture is a function of the
  second of film, so any moment looks the same when you come back to it.

## Reading and control

**You steer, it keeps its pace** (`clock.ts`, `timeline.ts` `capAt`): the
film runs no faster than about two and a half seconds of film in one whatever
the wheel does (the turn slower still), and the page is held no more than a
screen ahead of the film, so a hard flick runs it briskly, never past what
can be seen, and when you stop it coasts for a moment and settles on a
composed frame. A full flick-through takes about seventy seconds. Measured
with a synthetic wheel: a hard flick that used to carry 1.8 screens at 1.5
screens a second now runs at 0.5 and lands on the next rest.

**A stroke is never taken back.** From a composed frame one swipe of a finger,
one notch of the wheel or one pull goes on to the next frame that way, up or
down, however short it was; only a touch that stirs the page by less than a
twenty-fifth of its height is nothing. Which way is that of the last movement
that is one, so a finger that trembles as it is lifted turns nothing round. Left
anywhere else, the film goes on the way it was going once it has a fifth of the
way behind it. The one exception is the film's very end, where the last words are
read: there a small stir comes back to them. (`film-clock.mjs`: every frame, both
ways, 264 strokes; `film-player.mjs touch`: a real finger in Chrome.)

**A finger on a control is for that control**, not a hand on the film: or the film would
be paused as the finger comes down on Pause, and the press that follows would play it
again. If it goes on to scroll the page after all, it is a stroke like any other from there.

**Whoever is sent somewhere arrives.** The page is held a screen ahead of the film, and a
browser that glides to the top of a page by itself is, on a fast display, no different from
a reader who scrolls. So on this page "Back to the top", the mark at the foot, Home and End
with every key a system has for them, and links all cut there, as the points on the bar do;
and a phone that glides to the top by its own doing (a tap on its clock) is let. Whoever
comes back into the film from below has the focus on the film's controls again, not on
something that lies under it, so Space is the film's. (`film-clock.mjs`, at 60, 120 and 144
pictures a second; `story.mjs` 1.)

**The film reaches the window's very edge**: while it is on, this page shows no scrollbar and
keeps no place for one. (Whoever reads instead has one, as on any page.) The start screen
fits every usual window; in one too small for it, as one is at 400% zoom, it scrolls
(`story.mjs` 6). **The line on the bar does what a scrollbar does**
(`seek.ts`): take hold of it anywhere, or of its head, and pull; the page goes
where the hand goes (`clock.ts` `hold`), the film follows on a tighter spring
and without its ceiling, and let go of, it settles as after any scroll. A press
on a point is still the way to that chapter; a press far away cuts there. While
the film is pulled past faster than it can be read there are no words and no
score, and the pictures melt into one another as in a long exposure
(`player.ts` `EXPOSED`): a film run through like that would flicker, and that
must never be (measured: at most two and a half flashes a second, three are
allowed). The decoder waits for the place the hand is making for, so it is
sharp about a second after it gets there. For the keys and for screen readers
the line is a slider (`.st-seek`, a real one): the arrow keys go from composed
frame to composed frame, Page Up and Page Down from chapter to chapter, Home
and End to the ends, and it says the chapter and the time. What is out of sight
(the bar behind the start screen, under the last picture and the paper; the page
behind the start screen) is out of the keys' reach too; under the hand or the
keys that have brought the film to its end, the bar stays. (`story.mjs` 4, 5.)

**An address may name a place**: the form, the words, one chapter of them or a
source (`/story/#contact`, `#transcript`, `#st-chapter-inbox`). Then the page opens
as one that is read, there, before its first picture and before any script has come
(`lost.ts`, its first lines; `story.css`); Start still plays the film. A link within the
page remembers where it was pressed, and the browser's Back goes there again
(`StoryFilm.tsx`). What Next keeps on the page's own entry of the history has to be
carried over to the one such a link makes: it loads the whole page anew on the way back
to one that has a state without it. From the words back to the start screen the focus
goes to its title, and the next Tab to Start. (`film-faults.mjs links`, `reader`.)

**In a low window** (a phone held sideways, a laptop's half) the words have the left
half down to the foot and the bar the right half: neither lies on the other, down to
219 pixels; lower still, only the titles are left (`story.css`, "max-height: 360px").

The film must make sense with sound off. The full words and scene
descriptions are server-rendered in `Transcript.tsx`, in the order they
appear in the film. Reduced motion and unavailable WebGL still reach the
text.

**"It only runs while you do." Then: "Let go of the wheel."** The reader has a
wheel under their finger too. By night the film moves only while they move it:
at a rest it stands, on one picture (what lives there is the lean, the dust and
the lamp in their hand). From the open hands on (`LET_GO`, P 15.38) it goes on
by itself when they let go: there after 2.4 seconds, at every later rest after
its own hold (`dwellAt`), as if they had pressed Play, softly out of standing
still and to the end. At the first, the 2.4 seconds run from the reader's last touch, not from when
the film has come to rest: the hands go off the wheel, and that is when it
should answer. (Stopped a little beside the frame, the film glides there first;
it is never more than 3.6.) Any input takes it over at once; letting go gives it back.
Scrolled back into the night, it stands again. Nothing on the page says so:
whoever scrolls on through it notices nothing, whoever does what the film tells
them finds out. It never does it with reduced motion, nor after a pause of the
reader's own (until they press Play), nor while a label is being read; a hidden
tab costs it no time. (`clock.ts` `goes`; `film-player.mjs` `letgo`, `holds`,
`ends`.)

**Pause means stop here.** Paused between two composed frames the film stands
on that very picture, without settling or drifting, until it is moved
(`clock.ts` `halt`). The space bar pauses it too while it plays; otherwise it
goes on to the next composed frame, as the arrow keys do.

In a few stretches there is more scroll to a second of film than elsewhere, the
night over the in-tray, the turn and the year among them (`timeline.ts`
`paceAt`, seconds to a screen); how fast one may scroll follows it.

**By itself it plays as it was shot** (`ride.ts`): a second of film in a second,
one drawn picture to every refresh of the screen, the turn too. The tiles, the
walk and the wheel were made for that speed, and so is the score: by day one
tile a second goes by, and there is one beat in a second. Between two composed
frames the film goes along its own seconds, not along the scroll; it sets off
and comes to rest in 0.6 seconds each (1.2 out of the open hands), and holds as
long as `STOPS` says. (There are 35 of them. The newest is P 21.517, 118.3 s: the
morning after, the owner's hand on her card, "Answered 8:05am", held for 2.4 seconds.) No two clocks go alike, so it runs up to one per cent
faster or slower to stay on the screen's own beat (`Beat`): then whole pictures
come up, never one between two. On a screen of 120 every second refresh is a
drawn picture. A machine that can't keep up leaves pictures out; only a thin
line slows the film. One leg can be given a slower pace of its own (`timeline.ts`
`PACE`, by the rest it leaves from). The whole film takes just under five
minutes.

Scrolling sets the film clock `P`, in screens. Play, the arrow keys and
chapter selection use the same positions. The pointer carries a light by
night, and hovering a part says what it is in a business.
`lib/storyLength.ts` works out the length the home page quotes ("a
five-minute film") from the rests: check it after changing them. Played by
itself, every card stands for at least 0.8 seconds and 0.28 more for each of
its words (`film-units.mjs` works it out from the rests, their holds and the
pace, and fails if one falls short).

## Checking it

- Look-dev: `/story/?at=<P>&freeze=1&hud=0`; `codec=av1|hevc|h264|tape`;
  `set=full|light`; `scale=<pixels drawn to one of the page's>`; `window.__story` has `jump`,
  `frames`, `state`, `player`, `reel`, `Score`. A film encoded after the build
  plays without a new one: `node tools/qa/serve.mjs out 3100 --over public`.
- `node tools/qa/film-units.mjs` (no browser, three seconds): the sums, and the
  film's clock run through from the door to the end.
- `node tools/qa/film-clock.mjs` (no browser): the scroll against a pretended page:
  the wheel, a finger, the keys, the window changing its size, slow machines.
- `node tools/qa/film-ceiling.mjs <out.json>` (no browser): how fast the film can run
  under a hand, place by place. On the workshop's branch `tools/flashpix.py` reads
  that file and counts the flashes in the finished pictures at that speed and below
  it. **After any change to `paceAt`, `capAt` or `SPANS`, run both**: more than three
  in a second must never be.
- `node tools/qa/film-faults.mjs [<base>] [part,...]`: what can go wrong: the line,
  the decoder, the graphics card, a script that doesn't come; all of that while
  nobody sees the page; off to another page and back (`back`: serve it with `--keep`).
- `node tools/qa/film-sound.mjs [--how played|pace|fast|stops|back|jumps]
  [--from s] [--to s] [--wav file]`: the score.
- `node tools/qa/film-player.mjs <base> [part,...]`: the player on the real
  graphics card. It says how busy the machine already was; its numbers are
  only fair on a quiet one. `tools/film/standin.py` makes footage that carries
  its own frame numbers, which the check reads off the screen.
- `node tools/qa/film-firefox.mjs <base>`: Firefox shows Chrome's pictures (its
  colours put right: `spread.ts` `weak`), moves them, and keeps up.
- `python tools/film/release-try.py <folder with film.json>`: publishing, on this
  machine, with all that can be missing or damaged.
- `node tools/qa/story.mjs <base> [1|2|3|4|5]` uses the page: the door, scroll,
  rests, keys, a part's label, play, the end; no film to be had; reading; the
  window's edge and the line on the bar; a phone.
- `node tools/qa/story-words.mjs <base>`: the contrast of every word, through
  the whole film.
- `node tools/qa/film-grounds.mjs <base> 1536x730@1.25,1440x900,844x390@2t`: the
  least ground each card needs in these windows (about two minutes each). After
  new footage, or a card moved in time: the most of them goes into `timeline.ts`.
- `node tools/qa/story-jolts.mjs <base> [from] [to]`: the page played frame by
  frame; anything that changes in one frame.
- `node tools/qa/story-stills.mjs`, `storycard.mjs` (the share card).
- Judge motion in motion (recordings), not only from stills.
