# cobble.video, rebuilt: the page is a video you edit by asking

## The idea in one line

Cobble edits a video when you ask in plain words. So the website lets you do
exactly that, to the website. **Ask the page for something and the page is
re-cut in front of you, with a real number and an Undo.**

## Why this and not a nicer landing page

There is hardly any footage yet of the app turning words into a cut, so any
ordinary page can only *tell* people about it. This one needs no extra footage.
The visitor's own words are the footage. Ten seconds in, they have used the
product's one idea (say it, see it happen, undo it) without installing anything.

It also makes the page more useful, not less:

- Busy? "Cut it to 15 seconds" gives a one-screen version.
- Here for the price? "Put the price first." Or "cut everything after the price."
- In a different order? "Swap the price and the questions."
- A question? "Does it work on Android?" gets the real answer from the FAQ.
- Sharing it? Every cut is a link. `cobble.video/#15s` is a page for a TikTok bio.

If someone ignores the ask bar completely, they still get a clear, fast page in
the order the brand rules ask for.

## One grammar, used everywhere

| Thing on screen | Always means |
|---|---|
| **Stones** | Clips. Raw footage, in the shape the company is named after |
| **The orange line** | An edit is happening here, now. It cuts the headline, it makes the reel, it sweeps the page when you ask |
| **Dots** | What got cut. It breaks into dots, falls, and becomes the glow on the floor (the brand's dither, but now it is *made of* something) |
| **The timeline at the bottom** | This page, as a video: a clip per section, sized by how long it takes to play |
| **The mascot** | Waits on the playhead, hops up onto the pile when the clips land, and rides the playhead from there on (brand rule K2: he sits on a progress bar and moves with the fill). He goes where his seat goes, off the screen too, and gets to the next one by hopping if the way is clear, or down behind the one and up from behind the other if it isn’t. He never stands in front of a word, a picture or a button: he ducks, or finds a gap |

## The page clock is real

The page has a length in seconds: words on screen ÷ 6 a second, plus a fixed
time for things you watch, plus 1.2 s for each empty gap between sections. Press
Play and it plays in exactly that time. So "Cut 7 pauses, 8.40 s in total. This
page is now 132.83 s, down from 141.23 s." is a measurement, not a joke. Ask for
30 seconds and it leaves out what matters least until it fits.

## The sequence

1. **Intro.** The headline opens with two stumbles in it ("in *um,* 5 minutes, in
   *like,* your style"). The line passes, cuts them, and the words snap together.
   That is the product, in one second, in the headline. Under it: the real app
   screen playing Peter's reel, standing in the pile of the 20 clips it came from.
   You can pick the stones up.
2. **How it works.** One shot, driven by the scroll. The pile queues up on the
   right of the line. Raw stones go in, 5 of 6 tries of the same sentence turn to
   dots and fall, finished and captioned shots come out on the left. At the end
   the line opens into a phone and the reel plays, with its 16 shots running
   through it.
3. **Your style.** The style card from the app. Tap the underlined words and the
   preview is re-cut that way.
4. **Just ask.** Left, a real question and answer from the app. Right, the same
   kind of sentence, working on this page.
5. **What it won't do.** Four things, struck out by the line.
6. **Price.** Say how many videos you make a month; it tells you which plan you
   need, including when that is the free one.
7. **Sid and Peter.** 11,000 km apart. That gap is a pause, so it gets cut.
8. **Questions.** Their real answers.
9. **The end.** Download. Below it, the cutting floor: everything *you* cut from
   this page, as a small pile of stones.

## Honest by design

- “This” means what it means in any editor: the part under the playhead. “Cut this part”
  cuts what you are looking at, “it” is the part you were just talking about, and with
  nothing to go on the page asks, the way the app does.
- The ask bar on this page is a small script that only knows this page. It says
  so, in the bar and in the Ask section. The app's AI is Anthropic's Claude.
- Nothing typed here leaves the page. The site stores one thing, light or dark,
  under the same key as before, which is what their privacy policy says.
- No invented numbers, ratings, quotes or logos. Every figure is in
  `docs/SOURCES.md`.
- Only footage and screens Cobble already publishes. Nothing generated, nothing
  retouched, only resized and cropped.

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
| R12 footage is never cropped | Clips in the pile are masked to a stone shape and trimmed to leave out the burnt-in duration labels | They are thumbnails, not footage being watched. The finished reel is always shown whole |
| WEB8 how it works is three cards | It is one scroll-driven shot (three cards without JavaScript or with reduced motion) | The cards could only describe it |
| M7 never move text while it's read | The page re-cuts its own text, only when asked, and once in the headline | It is the point |
