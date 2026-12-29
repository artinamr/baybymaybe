# cobble.video, rebuilt: the page is a video you edit by asking

## The idea in one line

Cobble edits a video when you ask in plain words. So the website lets you do
exactly that, to the website. **Ask the page for something and the page is
re-cut in front of you, with a real number and an Undo.**

## Why this and not a nicer landing page

Any ordinary page can only *tell* people what asking for an edit is like. Here
the visitor does it. Ten seconds in, they have used the product's one idea (say
it, see it happen, undo it) without installing anything.

It also makes the page more useful, not less:

- Busy? "Cut it to 15 seconds" gives a one-screen version.
- Here for the price? "Put the price first." Or "cut everything after the price."
- In a different order? "Swap the price and the questions."
- A question? "Does it work on Android?" gets the real answer from the FAQ.
- Sharing it? Every cut is a link. `cobble.video/#15s` is a page for a TikTok bio.

If someone ignores the ask bar completely, they still get a clear, fast page that
sells the app: what it does, what comes out, what it costs, what it gives back,
what stays on the phone, who makes it, and a button.

## One grammar, used everywhere

| Thing on screen | Always means |
|---|---|
| **Stones** | Clips, in the shape the company is named after. Each one is a video of Sid's, Peter's or Cobble's |
| **The orange line** | An edit is happening here, now. It makes the reel in the film, and it crosses the page when you ask |
| **Dots** | What got cut. It breaks into dots and falls to the floor of the phone (the brand's dither, but now it is *made of* something) |
| **The timeline at the bottom** | This page, as a video: a clip per section, sized by how long it takes to play |
| **The mascot** | There is one of him, and he rides the playhead (brand rule K2: he sits on a progress bar and moves with the fill). He never moves by himself. He only looks |

## The page clock is real

The page has a length in seconds: words on screen ÷ 6 a second, plus a fixed
time for things you watch, plus 1.2 s for each empty gap between sections. Press
Play and it plays in exactly that time. So "Cut the intro, 9.17 s. This page is
now 172.80 s, down from 181.97 s." is a measurement, not a joke. Ask for 30
seconds and it leaves out what matters least until it fits.

## The sequence

1. **The opening.** A cobbled wall of their own videos, laid round a phone that
   runs the app's real editor with Peter's reel in it. Ten of the stones play. When
   the reel gets to a cut, the whole wall cuts with it, from the phone outwards.
   Drag the clips in the phone and the wall is re-cut under your finger. Stop the
   reel and the wall stops; point at a stone then, and that one plays.
2. **How it works.** One shot, driven by the scroll. The phone glides to the
   middle, the wall becomes the 20 clips Peter filmed, and they run through the
   phone past the line. Five of six tries at one sentence turn to dots. The cut
   comes out on the left as a timeline, captions on. Then it runs back to the
   start and the reel plays.
3. **Your style.** The style card from the app. Tap the underlined words and the
   preview beside it is re-cut that way.
4. **Just ask.** Left, a real question and answer from the app. Right, the same
   kind of sentence, working on this page.
5. **What it makes.** Talk, voiceover, montage: a few seconds of each, cut the way
   that kind is cut, with its own timeline running under it.
6. **The editor.** The app's own screens: the first cut, the timeline, the
   captions, the export.
7. **Price.** How many videos you make and how long each one takes you. It works
   out the hours you get back and which plan you need, including when that is the
   free one. The sliders stop at 50 videos, because Pro does.
8. **Privacy.** What stays on the phone, and what goes to the AI when it is on.
9. **Sid and Peter.** 11,000 km apart, and the teaser they made before they said what
   they were building.
10. **Questions.** Their real answers, and four written from their own listing. For
    anything else, the box at the bottom answers more of them.
11. **The end.** The button, a code to scan, and the name made of their videos.

## How it moves

- The film comes from the scroll, so it stops when you stop and runs backwards
  when you go back. Nothing swings, bounces or loops.
- What plays by itself plays through once, when you get to it, and a press stops it. Leave
  halfway and it's there for you when you come back. The wall plays only while the reel in
  the phone does.
- Video is the last thing to load and the first to go. It comes after everything the
  page needs, no larger than the screen can show, and on a slow machine, a slow line, or a
  phone that saves data, the same stills cut at the same moments.
- On a wide screen a mouse wheel is one smooth movement, and when you stop
  between two pictures the page moves on to the next one. A nudge is put back,
  and any touch takes over at once. Trackpads and fingers are left alone.
- An edit is one line across the page with the new cut right behind it. Both run
  on the compositor, so they stay together however busy the page is, and the page
  under them doesn't move.
- Whatever comes first starts under the bar, at the height the opening would have.

## Honest by design

- "This" means what it means in any editor: the part under the playhead. "Cut this part"
  cuts what you are looking at, "it" is the part you were just talking about, and with
  nothing to go on the page asks, the way the app does.
- The ask bar on this page is a small script that only knows this page. It says
  so. The app's AI is Anthropic's Claude.
- Nothing typed here leaves the page. The site stores one thing, light or dark,
  under the same key as before, which is what their privacy policy says.
- No invented numbers, ratings, quotes or logos. Every figure is in
  `docs/SOURCES.md`.
- Only footage and screens Cobble, Sid and Peter already publish. Nothing
  generated, nothing retouched, only cut, resized and cropped. Peter's reel is the one
  that was edited in Cobble, and the footer says so. The three kinds of video were cut
  for this page, and it says that too.

## Brand rules it keeps (docs/design in cobble-ai/website)

Nunito 900 for display, Geist for reading, Geist Mono for times only. One solid
orange button per view. Orange line, orange dots, no gradients, no shadows, no
glass, no 3D. Things snap and stop: no bounce, no loops, everything plays once.
Sentence case, no eyebrow text, never the word "takes", no exclamation marks. The
mascot reacts, sits on something real, is alone in the view and never speaks.
Follows light or dark, with a switch in the footer.

## Where it bends a rule, on purpose

| Rule | What we do | Why |
|---|---|---|
| R12 footage is never cropped | Clips in the wall and in the footer's name are masked to a stone or a letter, and trimmed to leave out burnt-in captions. The three kinds are cropped to one shape | They are clips in a bin, not footage being watched. The finished reel is always shown whole |
| WEB8 how it works is three cards | It is one scroll-driven shot (plain headlines and the reel without JavaScript or with reduced motion) | The cards could only describe it |
| M7 never move text while it's read | The page re-cuts its own text, only when asked | It is the point |
