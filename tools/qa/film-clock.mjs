// The story film's clock with the real Lenis and a pretended window (film-page.mjs): whatever a reader does to the page,
// they get what they meant. No browser, some ten seconds.
//
// usage: node tools/qa/film-clock.mjs     (STORY=<folder>: another state of the project)
// PASS or FAIL for each; exits 1 on a FAIL.
import { film, frame, glide, key, line, load, native, page, paragraphs, place, pointer, run, send, size, stage, start, swipe, tap, thing, time, timeline, touch, wheel, window } from "./film-page.mjs";

const { FILM_LEN, LETS_GO, LET_GO, RESTS, SPANS, capAt, entry } = timeline;
let fails = 0;
const ok = (c, m) => {
  if (!c) fails++;
  console.log(c ? "PASS" : "FAIL", m);
};
const f = (x) => x.toFixed(2);
const rest = (P) => RESTS.findIndex((r) => Math.abs(r - P) < 0.012);
/** What went wrong in a list of [name, good, what was seen]; or how many went right. */
const all = (rows, m) => {
  const bad = rows.filter((r) => !r[1]);
  ok(!bad.length, bad.length ? `${m}: ${bad.length} of ${rows.length} do not (${bad.slice(0, 6).map((r) => `${r[0]}: ${r[2]}`).join("; ")}${bad.length > 6 ? "; ..." : ""})` : `${m} (${rows.length})`);
};

/* ---- past the film: the offer, the words, the form, the foot of the page ---- */
{
  const c = start({ P: FILM_LEN });
  const foot = page.height() - window.innerHeight;
  for (let i = 0; i < 80; i++) wheel(120), run(c, 0.08);
  run(c, 1.5);
  ok(Math.abs(window.scrollY - foot) < 2, `from the film's end the wheel reaches the foot of the page (${f(place())} of ${f(foot / 900)} screens)`);
  // (The page only ever goes the way it is moved: what stands on it never jumps back under the reader.)
  let back = 0, was = place(), late = 0;
  const see = () => {
    back = Math.max(back, place() - was);
    was = place();
    if (place() < FILM_LEN - 0.3) late = Math.max(late, c.Ps - FILM_LEN);
  };
  for (let i = 0; i < 90; i++) wheel(-120), run(c, 0.08, see);
  run(c, 1, see);
  run(c, 7);
  ok(c.Ps < 28 && rest(c.Ps) >= 0 && back < 0.002 && late < 0.001, `and from there it goes back up into the film (${f(c.Ps)}), without a jump the other way (${back.toFixed(3)} of a screen)`);
}
{
  // Thrown at the end with all one has: the film is played out first, the page never far ahead of it; then the page is free.
  const c = start({ P: 27.76 });
  let lead = 0, fast = 0, was = c.Ps;
  for (let i = 0; i < 160; i++) {
    wheel(240);
    run(c, 0.05, () => {
      if (c.Ps < FILM_LEN - 0.06) lead = Math.max(lead, place() - c.Ps), fast = Math.max(fast, ((c.Ps - was) * 60) / capAt(was));
      was = c.Ps;
    });
  }
  ok(lead < 1.02 && fast < 1.08 && place() > 34, `thrown at the end it plays the film out first (the page at most ${f(lead)} screens ahead of it, the film at most ${f(fast)} of its ceiling), then the page is free (${f(place())})`);
}
{
  const rows = [];
  const link = thing("a[");
  // (With the wheel: for so long, and the link is pressed while the page is still held to the film's own pace, or glides on.)
  const turn = (c, seconds) => {
    for (let s = 0; s < seconds; s += 0.06) wheel(100), run(c, 0.06);
  };
  for (const [name, P, to, first, waits = [0.25]] of [
    ["the closing button", FILM_LEN, 33.1],
    ["while the wheel still runs out", FILM_LEN, 33.1, () => (wheel(120), wheel(120))],
    ["from the middle of the film", 9.2, 33.1],
    ["while it glides to a rest", 9.2, 33.1, (c) => c.goto(10.25)],
    ["while it plays", 17.98, 33.1, (c) => c.play(), [0.25, 5, 5.6, 6.3, 7]],
    ["while it plays to its end", 27.76, 33.1, (c) => c.play(), [4.5, 6, 8, 9, 10, 11]],
    ["in the middle, the wheel turning", 9.2, 33.1, (c) => turn(c, 1.5), [0, 0.05, 0.3, 1.3, 1.6]],
    ["towards the end, the wheel turning", 28.3, 33.1, (c) => turn(c, 2), [0, 0.1, 0.5, 1.4, 1.9, 2.4]],
    ["from the last rest to the offer", 27.76, 29.9],
  ])
    for (const wait of waits) {
      const c = start({ P });
      first?.(c);
      run(c, wait);
      const from = c.P;
      send("click", { button: 0 }, window, link);
      native(to * film.vh);
      run(c, 3);
      rows.push([`${name}, at ${f(from)}`, Math.abs(place() - to) < 0.005, f(place())]);
    }
  all(rows, "a link down the page gets there and stays");
}
{
  const rows = [];
  for (const [name, P, to] of [["from the film's end", FILM_LEN, 30.1], ["from its last rest", 27.76, 29.75], ["from the middle", 12.62, 29.75]])
    for (const late of [false, true])
      for (const glides of [false, true]) {
        const c = start({ P });
        if (glides) c.goto(P > 20 ? FILM_LEN : 14.03);
        run(c, 0.2);
        key("Tab");
        const focus = () => send("focusin", {}, window, thing(".st-end"));
        if (!late) focus();
        native(to * film.vh);
        if (late) focus();
        run(c, 3);
        rows.push([`${name}${glides ? ", gliding" : ""}${late ? ", told late" : ""}`, Math.abs(place() - to) < 0.005, f(place())]);
      }
  all(rows, "what the Tab key finds below the film comes into view and stays");
}
{
  const c = start({ P: FILM_LEN, w: 390, h: 740 });
  swipe(c, 420);
  run(c, 1.5);
  ok(place() > 31, `a finger's flick at the end goes on down the page (${f(place())})`);
}
{
  const rows = [];
  for (const [k, P, taken, to, props] of [
    ["ArrowDown", FILM_LEN, false], ["PageDown", FILM_LEN, false], [" ", FILM_LEN, false], ["End", FILM_LEN, false], ["End", 32, false], ["PageDown", 32, false],
    ["ArrowUp", FILM_LEN, true, 27.76], ["PageUp", FILM_LEN, true, 27.76], [" ", FILM_LEN, true, 27.76, { shiftKey: true }], ["PageUp", 32, false], ["Home", 32, true, 0], ["End", 9.2, true, FILM_LEN], [" ", 9.2, true, 9.84],
  ]) {
    const c = start({ P: Math.min(P, FILM_LEN) });
    if (P > FILM_LEN) native(P * film.vh), run(c, 1);
    const e = key(k, props);
    run(c, 6);
    rows.push([`${JSON.stringify(k)} at ${P}`, e.defaultPrevented === taken && (to === undefined || Math.abs(c.Ps - to) < 0.012), `${e.defaultPrevented ? "taken" : "left to the browser"}, ${f(c.Ps)}`]);
  }
  all(rows, "at the end, and past it, the keys are the browser's again; the way back is the film's");
}

/* ---- the browser glides there by itself ---- */
{
  // Where the browser scrolls smoothly, a far way takes it as many small steps as the screen shows pictures: at 120 or 144 of
  // them a second none of them is large enough to be told from a reader's own scrolling, and the film keeps a page that runs
  // ahead of it. Whatever leads far must arrive all the same, on any screen.
  const rows = [];
  const foot = () => page.height() / film.vh - 1;
  const presses = (...is) => () => {
    const e = send("click", { button: 0 }, window, thing(...is));
    // (Nobody has caught it: the foot of the page does what it does everywhere.)
    if (!e.defaultPrevented) glide(0);
  };
  const jumps = (to) => () => (send("click", { button: 0 }, window, thing("a[")), native(to() * film.vh));
  const keys = (k, props, to) => () => key(k, props).defaultPrevented || glide(to * film.vh);
  for (const hz of [60, 120, 144])
    for (const [name, P, does, to] of [
      ["Back to the top, at the foot of the page", 34, presses(".sf-bar-top"), 0],
      ["...from the words", 31, presses(".sf-bar-top"), 0],
      ["the mark there", 34, presses(".sf-sig-mark"), 0],
      ["the way to the content, over the bar", 15.38, jumps(() => 0), 0],
      ["...from near the start", 0.8, jumps(() => 0), 0],
      ["a link to the form", 9.2, jumps(() => 33.1), 33.1],
      ["a link to the form, at the end", FILM_LEN, jumps(() => 33.1), 33.1],
      ["Ctrl and Home", 20.27, keys("Home", { ctrlKey: true }, 0), 0],
      ["...from the words", 32, keys("Home", { ctrlKey: true }, 0), 0],
      ["...near the start", 5.34, keys("Home", { ctrlKey: true }, 0), 0],
      ["Ctrl and End", 9.2, keys("End", { ctrlKey: true }, 99), FILM_LEN],
      ["...at the film's end", FILM_LEN, keys("End", { ctrlKey: true }, 99), foot],
      ["Cmd and the arrow up, on a Mac", 20.27, keys("ArrowUp", { metaKey: true }, 0), 0],
      ["Cmd and the arrow down, on a Mac", 9.2, keys("ArrowDown", { metaKey: true }, 99), FILM_LEN],
    ]) {
      Object.defineProperty(navigator, "platform", { value: name.includes("Mac") ? "MacIntel" : "Win32", configurable: true });
      const c = start({ P: Math.min(P, FILM_LEN) });
      if (P > FILM_LEN) native(P * film.vh), run(c, 1, null, hz);
      does();
      run(c, 4, null, hz);
      const at = typeof to === "function" ? to() : to;
      rows.push([`${name}, at ${hz} pictures a second`, Math.abs(place() - at) < 0.012 && Math.abs(c.Ps - Math.min(FILM_LEN, at)) < 0.012, `${f(place())}, the film at ${f(c.Ps)}`]);
    }
  all(rows, "whatever leads far down or up the page gets there, at 60, 120 and 144 pictures a second");
  // (The same keys mean something else to other systems, and with another one held down.)
  Object.defineProperty(navigator, "platform", { value: "Win32", configurable: true });
  const left = [["ArrowUp", { metaKey: true }], ["ArrowDown", { metaKey: true }], ["Home", { ctrlKey: true, shiftKey: true }], ["Home", { altKey: true }], ["p", { ctrlKey: true }], ["End", { ctrlKey: true, metaKey: true }]].map(([k, props]) => {
    const c = start({ P: 9.2 });
    const e = key(k, props);
    run(c, 3);
    return [`${Object.keys(props).join(" ")} ${k}`, !e.defaultPrevented && Math.abs(c.Ps - 9.2) < 0.001, f(c.Ps)];
  });
  all(left, "...and the system's and the browser's own keys are left alone");
}
{
  // A tap on the clock above it takes a phone's page to its top, with no finger on the page. A page a finger has thrown is held as ever.
  const rows = [];
  for (const hz of [60, 120])
    for (const [P, first] of [[1.44], [5.34], [14.88], [27.76], [FILM_LEN], [33], [9.2, (c) => (swipe(c, 200), run(c, 6, null, hz))], [17.98, (c) => tap(c, thing("button"))]]) {
      const c = start({ P: Math.min(P, FILM_LEN), w: 390, h: 740, phone: true });
      if (P > FILM_LEN) native(P * film.vh), run(c, 1, null, hz);
      first?.(c);
      glide(0, 0.45);
      run(c, 4, null, hz);
      rows.push([`from ${P}${first ? ", touched before" : ""}, at ${hz} pictures a second`, place() < 0.012 && c.Ps < 0.012, `${f(place())}, the film at ${f(c.Ps)}`]);
    }
  all(rows, "on a phone a tap on its clock leads to the top of the page");
  let lead = 0;
  const c = start({ P: 1.44, w: 390, h: 740, phone: true });
  const was = c.update.bind(c);
  c.update = (dt, now) => (was(dt, now), !c.touching && !c.gliding && (lead = Math.max(lead, Math.abs(c.P - c.Ps))));
  for (let i = 0; i < 4; i++) swipe(c, 620, { frames: 6, keeps: 0.98 });
  ok(lead < 1.02 && c.Ps > 3, `...and a page thrown by a finger is held to the film as ever (at most ${f(lead)} screens ahead of it, at ${f(c.Ps)})`);
}

/* ---- another size ---- */
{
  const rows = [];
  for (const [name, a, b, P] of [
    ["lower", [1440, 900], [1440, 720], 20.27], ["taller", [1440, 720], [1440, 900], 5.34], ["the whole screen", [1200, 720], [1920, 1000], 20.27], ["zoomed in", [1536, 730], [1229, 584], 14.88],
    ["a phone on its side", [390, 740], [844, 340], 9.2], ["upright again", [844, 340], [390, 740], 9.2], ["narrower", [1440, 900], [900, 900], 26.68], ["at the end", [1440, 900], [1440, 700], FILM_LEN],
  ]) {
    const c = start({ w: a[0], h: a[1], P });
    let off = 0;
    size(...b);
    run(c, 6, () => (off = Math.max(off, Math.abs(c.Ps - P))));
    rows.push([name, off < 0.004 && Math.abs(place() - P) < 0.004 && film.vh === b[1], `${f(P)} went to ${f(c.Ps)}`]);
  }
  all(rows, "the window gets another size, and the film stays where it is");
}
{
  // While it is on its way, by itself or because it was sent.
  const rows = [];
  for (const [name, P, go, to] of [["sent to a chapter", 9.2, (c) => c.goto(11.6), 11.6], ["settling", 9.2, () => native(9.52 * film.vh), 9.84], ["playing", 17.98, (c) => c.play(), 19.01]]) {
    const c = start({ P });
    go(c);
    let was = c.Ps, jump = 0, back = 0;
    const see = () => {
      jump = Math.max(jump, Math.abs(c.Ps - was));
      back = Math.min(back, c.Ps - was);
      was = c.Ps;
    };
    run(c, name === "settling" ? 1.6 : 0.9, see);
    size(1440, 640);
    run(c, name === "playing" ? 5.5 : 9, see);
    rows.push([name, jump < 0.02 && back > -0.002 && (name === "playing" ? c.Ps > 18.05 && c.Ps < 19.02 : Math.abs(c.Ps - to) < 0.012), `at ${f(c.Ps)} for ${f(to)}, at most ${f(jump)} in a frame, ${back.toFixed(3)} back`]);
  }
  all(rows, "...and goes on to where it was going");
}
{
  // In a narrower window the words take more lines: what is being read stays where it is, anywhere in the text.
  const rows = [];
  for (const [a, b] of [[[1440, 900], [1280, 720]], [[1280, 720], [1440, 900]], [[1440, 900], [1000, 900]], [[390, 844], [844, 390]], [[844, 390], [390, 844]], [[390, 664], [390, 744]]])
    for (const down of [1700, 2600, 4100, 5200]) {
      const c = start({ w: a[0], h: a[1], P: FILM_LEN });
      native(FILM_LEN * page.vh + down);
      run(c, 1);
      // (Under the bar, or the next below it: its first line; or, if that is out of sight, the one at the top of the window.)
      const at = (y) => paragraphs.find((p) => p.getBoundingClientRect().top <= y && p.getBoundingClientRect().bottom > y);
      const read = [120, 180, 240, 300].map((y) => at(y)).map((e) => ({ e, was: e.getBoundingClientRect(), off: 0 }));
      size(...b);
      run(c, 3, () => {
        for (const x of read) {
          const r = x.e.getBoundingClientRect();
          x.off = Math.max(x.off, x.was.top >= 0 ? Math.abs(r.top - x.was.top) : Math.abs(r.top - (x.was.top * r.height) / x.was.height));
        }
      });
      const off = Math.min(...read.map((x) => x.off));
      rows.push([`${a.join("x")} to ${b.join("x")} at ${down}`, off < 2, `${off.toFixed(1)} points off`]);
    }
  all(rows, "past the film what is being read stays where it is, though its lines break anew");
}
{
  const rows = [];
  for (const P of [2.06, 9.2, 20.27, 26.68]) {
    const c = start({ P, w: 390, h: 664 });
    let off = 0;
    for (const h of [744, 664, 744]) {
      size(390, h);
      run(c, 3, () => (off = Math.max(off, Math.abs(c.Ps - P))));
    }
    rows.push([P, off < 0.004 && film.vh === 664, `${off.toFixed(3)} away`]);
  }
  all(rows, "a phone's toolbars come and go, and the film doesn't notice");
}

/* ---- hands ---- */
{
  const c = start({ P: 17.98, w: 390, h: 740, alone: true });
  swipe(c, 30, { keeps: 0.8 });
  const t0 = time.now;
  while (!film.playing && time.now - t0 < 30000) frame(c);
  ok(film.playing, `after a finger's swipe by day the film goes on by itself (${film.playing ? `${((time.now - t0) / 1000).toFixed(1)} s later` : "not in 30 s"})`);
}
{
  // A finger on one of the page's controls is for that. "Pause" pauses; the sound button leaves the film going, or standing.
  const button = thing("button");
  const rows = [];
  for (const [P, wait] of [[17.98, 0.4], [17.98, 1.7], [17.98, 3.3], [17.98, 5.2], [20.27, 6.4], [2.06, 8.1]]) {
    const c = start({ P, w: 390, h: 740, phone: true });
    tap(c, button, () => c.toggle());
    const plays = film.playing;
    run(c, wait);
    tap(c, button, () => c.toggle());
    const at = c.P;
    run(c, 6);
    rows.push([`Play, and Pause ${wait} s later, at ${f(at)}`, plays && !film.playing && Math.abs(c.Ps - at) < 0.05, `${plays ? "" : "never played, "}${film.playing ? "goes on" : "stands"} at ${f(c.Ps)}`]);
  }
  for (const [name, on] of [["the sound", button], ["a link", thing("a, ")]]) {
    const c = start({ P: 17.98, w: 390, h: 740, phone: true });
    c.play();
    run(c, 2);
    const at = c.Ps;
    tap(c, on);
    run(c, 3);
    rows.push([`${name}, while it plays`, film.playing && c.Ps > at + 0.1, `${film.playing ? "goes on" : "stopped"} at ${f(c.Ps)}`]);
    // (Paused between two composed frames it stands right there: a tap on the sound is no wish to move on.)
    run(c, 0.4);
    c.toggle();
    run(c, 1);
    const stood = c.Ps;
    tap(c, on);
    run(c, 6);
    rows.push([`${name}, while it is paused at ${f(stood)}`, !film.playing && Math.abs(c.Ps - stood) < 0.002, f(c.Ps)]);
  }
  all(rows, "a finger's tap on a control does what that says, and nothing to the film");
  // ...unless it goes on to scroll the page.
  const c = start({ P: 17.98, w: 390, h: 740, phone: true });
  c.play();
  run(c, 6);
  const from = place();
  let back = 0, was = from;
  const each = c.update.bind(c);
  c.update = (dt, now) => (each(dt, now), (back = Math.max(back, was - place())), (was = place()));
  swipe(c, 330, { keeps: 0.8, from: button });
  const stopped = !film.playing;
  run(c, 5);
  ok(stopped && back < 0.002 && c.Ps > from + 0.3 && rest(c.Ps) >= 0, `...but a finger that comes down on one and scrolls the page has the film (from ${f(from)} to ${f(c.Ps)}, ${back.toFixed(3)} of a screen back)`);
}
{
  // "Let go of the wheel.": however they come there, and however slow the machine is, it goes on so long after they did.
  const rows = [];
  const took = [];
  for (const fps of [60, 30, 20, 10]) {
    for (const to of [15.0, 15.1, 15.25, 15.37, 15.38, 15.41, 15.5]) {
      const c = start({ P: 14.88, alone: true });
      // (A turn of the wheel moves the page by 0.85 of what it says.)
      let t0 = 0;
      for (let left = ((to - 14.88) * film.vh) / 0.85; left > 0; left -= 40) wheel(Math.min(40, left)), (t0 = time.now), frame(c, 1000 / fps);
      let there = 0;
      while (!film.playing && time.now - t0 < 20000) {
        frame(c, 1000 / fps);
        if (Math.abs(c.Ps - LET_GO) > 0.004) there = time.now;
      }
      const s = (time.now - t0) / 1000;
      const stood = (time.now - there) / 1000;
      took.push(s);
      rows.push([`${to} at ${fps} pictures a second`, film.playing && Math.abs(c.Ps - LET_GO) < 0.02 && s > LETS_GO - 0.05 && s < LETS_GO + 1.25 && stood > 0.5, `${f(s)} s, of which it stood ${f(stood)}`]);
    }
  }
  all(rows, `"Let go of the wheel.": it goes on ${f(Math.min(...took))} to ${f(Math.max(...took))} s after they have, from wherever they stopped, on slow machines too`);
}
{
  const c = start({ P: 17.98 });
  pointer("pointerdown", { pointerType: "touch", pointerId: 5 }, stage);
  pointer("pointercancel", { pointerType: "touch", pointerId: 5 });
  run(c, 0.5);
  let off = 0;
  const bare = () => {
    for (let i = 1; i <= 60; i++) pointer("pointermove", { buttons: 0, clientY: 500 - i * 5 }), frame(c), (off = Math.max(off, Math.abs(place() - 17.98)));
  };
  bare();
  // (And let go of outside the window, where nobody hears it.)
  pointer("pointerdown", {}, stage);
  bare();
  ok(off < 0.001, `a mouse with no button down moves nothing (${f(off)})`);
}
{
  const rows = [];
  for (const [points, s] of [[300, 0.5], [600, 1.5], [-300, 0.5], [900, 0.4]]) {
    const c = start({ P: 5.98 });
    pointer("pointerdown", { clientY: 700 }, stage);
    const n = Math.round(s * 60);
    for (let i = 1; i <= n; i++) pointer("pointermove", { clientY: 700 - (points * i) / n }), frame(c);
    run(c, 4);
    // (Never more than a lead ahead of the film, as with the wheel.)
    const [held, want] = [c.Ps - 5.98, (points * 2.2) / 900];
    pointer("pointerup");
    run(c, 7);
    rows.push([`${points} points`, Math.abs(held) < Math.abs(want) + 0.03 && Math.abs(held) > Math.min(1, Math.abs(want)) - 0.03 && held * want > 0 && rest(c.Ps) >= 0 && (c.Ps - 5.98) * points > 0, `went ${f(held)} of ${f(want)}, then to ${f(c.Ps)}`]);
  }
  all(rows, "the picture drawn along by a mouse goes as far as the hand, stays there while it is held, and settles that way");
}
{
  // A finger says which way as well as a wheel does.
  const rows = [];
  for (const way of [1, -1]) {
    const c = start({ P: 10.25, w: 390, h: 740 });
    const to = RESTS[RESTS.indexOf(10.25) + way];
    swipe(c, (to - 10.25) * 740 * 0.35, { keeps: 0.5 });
    run(c, 6);
    rows.push([way > 0 ? "on" : "back", Math.abs(c.Ps - to) < 0.012, `${f(c.Ps)} for ${f(to)}`]);
  }
  all(rows, "a finger that goes a third of the way goes all of it, either way");
}
{
  // From every composed frame, by night and by day: one stroke of a finger, however short, and lifted with a tremble. The film goes on to the next one that way; it never goes back to the one it left.
  const rows = [];
  const still = [];
  for (let i = 1; i < RESTS.length - 2; i++)
    for (const way of [1, -1]) {
      for (const points of [45, 90, 200, 420]) {
        const c = start({ P: RESTS[i], w: 390, h: 740 });
        run(c, 0.2);
        // (What went before it was the other way.)
        c.dir = -way;
        swipe(c, points * way, { keeps: 0.9, trembles: points < 420 ? 8 : 0 });
        let stood = -1, n = 0, was = 0;
        run(c, 9, () => {
          n = Math.abs(c.Ps - was) < 1e-5 ? n + 1 : 0;
          was = c.Ps;
          if (stood < 0 && n > 20) stood = rest(c.Ps);
        });
        const next = (stood - i) * way;
        // (Farther than one only if the finger has been there.)
        const far = RESTS.findIndex((r) => r >= RESTS[i] + (way * points * 2.5) / 740);
        rows.push([`${points} points ${way > 0 ? "on" : "back"} from ${RESTS[i]}`, stood >= 0 && next >= 1 && (next === 1 || points > 300 || Math.abs(RESTS[stood] - RESTS[i]) < (points * 1.5) / 740 + 0.4), `${stood < 0 ? "nowhere" : RESTS[stood]} (${far})`]);
      }
      const c = start({ P: RESTS[i], w: 390, h: 740 });
      run(c, 0.2);
      swipe(c, 22 * way, { keeps: 0.3 });
      run(c, 2.4);
      still.push([`from ${RESTS[i]}`, rest(c.Ps) === i, f(c.Ps)]);
    }
  all(rows, "one stroke of a finger from a composed frame, however short, goes to the next one that way, never back");
  all(still, "...and a finger that has only stirred leaves the film where it is");
}

/* ---- sent somewhere ---- */
{
  const rows = [];
  const E = SPANS.map((s) => entry(s.id));
  for (const a of E)
    for (const b of E)
      for (const dir of [1, -1]) {
        if (a === b) continue;
        const c = start({ P: a });
        // (It has moved that way last.)
        wheel(dir * 1);
        run(c, 0.1);
        c.touched();
        c.goto(b);
        run(c, 14);
        rows.push([`${a} to ${b}, last moved ${dir > 0 ? "on" : "back"}`, Math.abs(c.Ps - b) < 0.012 && Math.abs(place() - b) < 0.012, f(c.Ps)]);
      }
  all(rows, "from chapter to chapter: each way ends where it was sent");
  ok(SPANS.every((s) => rest(entry(s.id)) >= 0), `a chapter is entered at one of its composed frames (${SPANS.filter((s) => rest(entry(s.id)) < 0).map((s) => `${s.id} at ${entry(s.id)}`).join(", ") || "all"})`);
}
{
  const rows = [];
  for (const gap of [90, 150, 250, 400, 700, 1000])
    for (const [k, from, n] of [["ArrowDown", 2.06, 8], ["ArrowUp", 20.27, 6], ["PageDown", 9.2, 3]]) {
      const c = start({ P: from });
      for (let i = 0; i < n; i++) key(k), run(c, gap / 1000);
      run(c, 14);
      const to = rest(from) + (k === "ArrowUp" ? -n : n);
      rows.push([`${k} ${n} times, ${gap} ms apart`, rest(c.Ps) === to, `rest ${rest(c.Ps)} for ${to}`]);
    }
  all(rows, "so many taps on a key are so many rests");
}
{
  // Held down: the first repeat after half a second, then thirty a second. It goes on from rest to rest, at the film's own ceiling.
  const rows = [];
  for (const [k, from, way] of [["ArrowDown", 2.06, 1], ["ArrowUp", 9.2, -1], ["PageDown", 17.237, 1]]) {
    const c = start({ P: from });
    const key0 = key(k);
    let next = time.now + 500, still = 0, most = 0, was = c.Ps, left = 0;
    run(c, 9, () => {
      if (time.now >= next) next += 33.4, (left += key(k, { repeat: true }).defaultPrevented ? 0 : 1);
      still = (c.Ps - was) * way * 60 < 0.02 ? still + 1 / 60 : 0;
      most = Math.max(most, still);
      was = c.Ps;
    });
    const gone = Math.abs(rest(from) - RESTS.findIndex((r, i) => r <= c.Ps + 0.01 && (RESTS[i + 1] ?? 99) > c.Ps + 0.01));
    run(c, 6);
    rows.push([k, key0.defaultPrevented && !left && gone >= 4 && most < 0.75 && rest(c.Ps) >= 0, `${gone} rests in 9 s, standing for up to ${f(most)} s, ends at ${f(c.Ps)}`]);
  }
  all(rows, "a key held down goes on from rest to rest");
}

/* ---- left anywhere ---- */
{
  // Scrolled from one composed frame towards the next, or past it, and left there.
  const rows = [];
  const stands = (c) => {
    let at = -1, n = 0, was = 0;
    run(c, 9, () => {
      n = Math.abs(c.Ps - was) < 1e-5 ? n + 1 : 0;
      was = c.Ps;
      if (at < 0 && n > 20) at = rest(c.Ps);
    });
    return at;
  };
  for (let i = 1; i < RESTS.length - 1; i++)
    for (const way of [1, -1])
      for (const k of [0.03, 0.12, 0.21, 0.5, 0.81, 0.97, 1.1, 1.3]) {
        const [a, b, z] = [RESTS[i], RESTS[i + way], RESTS[i + 2 * way]];
        if (k > 1 && (z === undefined || b === FILM_LEN)) continue;
        const P = k < 1 ? a + (b - a) * k : b + (z - b) * (k - 1);
        const c = start({ P: a });
        run(c, 0.1);
        // (So slowly that the page never has to wait for the film.)
        const n = Math.abs(P - a) > 1 ? 260 : 80;
        for (let j = 1; j <= n; j++) native((a + ((P - a) * j) / n) * film.vh), frame(c);
        if (Math.abs(Math.abs(P - a) - 0.04) < 0.004) continue;
        const to = k > 1 ? (k - 1 > 0.2 ? i + 2 * way : i + way) : k > 0.2 || Math.abs(P - a) > 0.04 ? i + way : i;
        const at = stands(c);
        rows.push([`from ${a} to ${f(P)}`, at === to, at < 0 ? f(c.Ps) : RESTS[at]]);
      }
  all(rows, "scrolled anywhere, either way, it comes to rest on the frame it was going to");
  // At its end the page's last words are read: a little to and fro is no wish to leave them.
  const end = [];
  for (const [by, to] of [[0.15, FILM_LEN], [0.3, FILM_LEN], [0.5, 27.76]]) {
    const c = start({ P: FILM_LEN });
    run(c, 0.1);
    for (let j = 1; j <= 20; j++) native((FILM_LEN - (by * j) / 20) * film.vh), frame(c);
    run(c, 7);
    end.push([`${by} back from the end`, Math.abs(place() - to) < 0.012, f(place())]);
  }
  all(end, "at the film's end it takes a little more");
}

/* ---- the line on the bar ---- */
{
  const { Seek } = await load("components/story/film/seek.ts");
  const rows = [];
  for (const [name, on, x, then] of [
    ["a point pressed, the hand slid off, let go of outside", thing("button"), 600, () => window],
    ["...and nobody heard it let go", thing("button"), 600, () => null],
    ["the line pressed by a finger, slid off", line, 700, () => window],
  ]) {
    const c = start({ P: 9.2 });
    const stop = new AbortController();
    new Seek(c, stop.signal);
    const kind = name.includes("finger") ? { pointerType: "touch", pointerId: 7 } : {};
    send("pointerdown", { button: 0, buttons: 1, pointerId: 1, pointerType: "mouse", clientX: x, clientY: 860, ...kind }, line, on);
    const at = then();
    if (at) pointer("pointerup", { ...kind, clientX: x, clientY: 700 }, at);
    run(c, 0.4);
    for (let i = 0; i < 20; i++) pointer("pointermove", { buttons: 0, clientX: x + 10 * i, clientY: 860, ...kind }, line), frame(c);
    run(c, 0.4);
    rows.push([name, Math.abs(c.P - 9.2) < 0.002, f(c.P)]);
    stop.abort();
  }
  all(rows, "a bare hand over the bar's line moves nothing");
}
void LETS_GO;
void touch;
process.exit(fails ? 1 : 0);
