"use client";

import dynamic from "next/dynamic";
import { Fragment, useEffect, useRef, useState, type CSSProperties } from "react";
import { Pill } from "@/components/chrome/Pills";
import { CHAPTERS, CONTROLS, COUNTER, DOOR, ENDING, SOURCES, type StoryChapter } from "@/content/story";
import { CARDS, FILM_LEN, SPANS, entry, said, type Card as CardAt } from "./timeline";
import { awake } from "./awake";
import { bars } from "./bars";
import { putAway, seenFor } from "./seen";
import { askReel, cmd, early, events, film } from "./store";
import { setSound, SoundIcon } from "./StoryBar";
import { STILL } from "./where";

// The film itself (its player, the sound) is its own chunk, fetched as soon as
// the page is up; the first of the footage arrives behind the door. No other
// page loads any of it. (Should it not come, the page has its words and its form all the same. And if it was lost while
// nobody saw the page, that is loaded anew once somebody does, as soon as a request gets through: lost.ts. So long this waits.)
const Film = dynamic(
  () =>
    import("./film/Film").catch(async () => {
      if (putAway()) await seenFor(20);
      film.failed = true;
      events.emit("failed");
      return { default: () => null };
    }),
  { ssr: false }
);
// (Asked for before React has woken the page: a first visit waits for the footage alone.)
if (typeof window !== "undefined") {
  void import("./film/Film").catch(() => {});
  early.reel = askReel();
}

type Phase = "door" | "wait" | "film" | "read" | "nofilm";
/** What lies past the film; and behind the door, its controls. */
const PAGE = ".st-end, #transcript, .site-foot";
const PAST = `.st-hud, ${PAGE}`;

/** A line's words as spans, so they can land one after another. Its last two, if they are short, share a row (`.st-nb`). */
function Words({ text, base = 0 }: { text: string; base?: number }) {
  const words = text.split(" ");
  const pair = words.length > 3 && words.slice(-2).join(" ").length < 16 ? words.length - 2 : words.length;
  const some = (from: number, to: number) =>
    words.slice(from, to).map((w, k) => (
      <Fragment key={from + k}>
        <span className="w" style={{ "--i": base + from + k } as CSSProperties}>
          <span>{w}</span>
        </span>
        {from + k < words.length - 1 ? " " : null}
      </Fragment>
    ));
  return (
    <>
      {some(0, pair)}
      {pair < words.length ? <span className="st-nb">{some(pair, words.length)}</span> : null}
    </>
  );
}

/** A line said in two halves, on the left and on the right of whoever stands in the middle of the picture. */
function Halves({ text }: { text: string }) {
  const [a, b] = [text.slice(0, text.lastIndexOf(". ") + 1), text.slice(text.lastIndexOf(". ") + 2)];
  return (
    <>
      <span className="st-half">
        <Words text={a} />
      </span>{" "}
      <span className="st-half">
        <Words text={b} base={a.split(" ").length} />
      </span>
    </>
  );
}

const sentences = (text: string) => text.split(". ").map((s, i, a) => (i < a.length - 1 ? `${s}.` : s));

/** A title. A row of it ends where a sentence does, if there is any room for that (`.st-s`). */
function Title({ text }: { text: string }) {
  const all = sentences(text);
  if (all.length < 2) return <Words text={text} />;
  return (
    <>
      {all.map((s, i) => (
        <Fragment key={i}>
          <span className="st-s">
            <Words text={s} base={all.slice(0, i).reduce((n, t) => n + t.split(" ").length, 0)} />
          </span>
          {i < all.length - 1 ? " " : null}
        </Fragment>
      ))}
    </>
  );
}

/** The line under a title, the same way. */
function Sentences({ text }: { text: string }) {
  const all = sentences(text);
  return (
    <>
      {all.map((s, i) => (
        <Fragment key={i}>
          <span className="st-s">{s}</span>
          {i < all.length - 1 ? " " : null}
        </Fragment>
      ))}
    </>
  );
}

/** One card: what it says, and under it what that means. (Where we are is on the bar below it.) */
function Card({ c, part, at }: { c: StoryChapter; part: CardAt["part"]; at?: CardAt["at"] }) {
  const key = `${c.id}-${part}`;
  const { title, line } = said(c, part);
  if (part !== "main") {
    return (
      <div className="st-card st-card-beat" data-card={key} data-ch={c.id} data-at={at}>
        <p className="st-t">
          {c.id === "turn" ? <Halves text={title} /> : <Title text={title} />}
        </p>
      </div>
    );
  }
  return (
    <div className="st-card" data-card={key} data-ch={c.id} data-at={at}>
      <div className="st-card-a">
        <p className="st-t">
          <Title text={title} />
        </p>
      </div>
      {line ? (
        <div className="st-card-b">
          <p className="st-l">
            <Sentences text={line} />
          </p>
          {c.fact ? (
            <div className="st-fact">
              <p className="st-fact-t">{c.fact.text}</p>
              <p className="st-fact-s">{SOURCES[c.fact.source].short}</p>
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

const byId = Object.fromEntries(CHAPTERS.map((c) => [c.id, c])) as Record<string, StoryChapter>;

// What the film's own loop writes to (film/dom.ts), and React never does again. Made once, out here: a click that
// changes the page's state (the start, the sound, playing) doesn't go through six hundred elements to find them the same.
const OVERLAY = (
  <>
    <div className="st-ground" aria-hidden />
    <div className="st-cards" aria-hidden>
      {CARDS.map((k) => (
        <Card key={`${k.id}-${k.part}`} c={byId[k.id]} part={k.part} at={k.at} />
      ))}
    </div>

    <div className="st-count" aria-hidden data-mode="lost">
      <p className="st-count-l">
        <span className="st-count-lost">{COUNTER.lost}</span>
        <span className="st-count-kept">{COUNTER.kept}</span>
      </p>
      <p className="st-count-n">0</p>
      <ul className="st-count-by">
        {(Object.keys(COUNTER.leaks) as (keyof typeof COUNTER.leaks)[]).map((k) => (
          <li key={k} data-leak={k}>
            <span>{COUNTER.leaks[k]}</span>
            <b>0</b>
          </li>
        ))}
      </ul>
    </div>

    <div className="st-tip" aria-hidden>
      <p className="st-tip-n" />
      <p className="st-tip-l" />
    </div>

    {/* The film stands for the first time, and nobody has moved it yet (film/run.ts). */}
    <p className="st-hint" aria-hidden>
      <span>{CONTROLS.hint}</span>
      <i />
    </p>
    {/* Its footage doesn't come: it goes on with small pictures meanwhile (film/player.ts). */}
    <p className="st-slow" aria-hidden>
      {CONTROLS.slow}
    </p>
  </>
);
const PROGRESS = (
  <div className="st-prog">
    {/* What the page's scrollbar would be (film/seek.ts). */}
    <input type="range" className="st-seek" min={0} max={FILM_LEN} step={0.1} defaultValue={0} aria-label="Place in the film" aria-valuetext={CHAPTERS[0].name} />
    <span className="st-prog-track" aria-hidden>
      <i className="st-prog-fill" />
    </span>
    <ol className="st-ticks">
      {SPANS.map((s) => (
        <li key={s.id} style={{ left: `${((s.P0 / FILM_LEN) * 100).toFixed(3)}%` } as CSSProperties}>
          <button type="button" onClick={() => cmd.goto(entry(s.id))} aria-label={`Go to: ${byId[s.id].name}`}>
            <span className="st-tick-l" aria-hidden>
              {byId[s.id].name}
            </span>
          </button>
        </li>
      ))}
    </ol>
    <span className="st-head" aria-hidden>
      <i />
      <span className="st-head-l">{CHAPTERS[0].name}</span>
    </span>
  </div>
);

/**
 * THE STORY'S PAGE, ITS LIVE PART: the door (sound or silence, and behind it
 * the hall, whose lamp swings with the reader's hand; first a still of it,
 * then the film's canvas), the film's stage, its words (drawn over the picture,
 * hidden from screen readers: the transcript below carries them), the
 * controls, the scroll the film runs on, and the offer at the end.
 */
export function StoryFilm() {
  const [state, setPhase] = useState<Phase>("door");
  // (The player says so itself when nothing in this browser can play the film.)
  const [failed, setFailed] = useState(false);
  const plays = !failed;
  // (Somebody who reads meanwhile goes on reading: nothing about their page changes.)
  const phase: Phase = plays || state === "read" ? state : "nofilm";
  const [playing, setPlaying] = useState(false);
  const [sound, setOn] = useState(false);
  const loadRef = useRef<HTMLSpanElement>(null);
  const wantRef = useRef<boolean | null>(null);
  /** The page has heard whether its address named a place past the door (lost.ts). */
  const heardRef = useRef(false);
  /** Where the page is to stand once the film has stepped aside; and what was read when it broke off, and how far down the window that stood. */
  const toRef = useRef<HTMLElement | null>(null);
  /** From the words back to the start screen: that is where the focus goes as well. */
  const backRef = useRef(false);
  const hereRef = useRef<[Element, number] | null>(null);

  // The page's state, for its CSS: the door holds the scroll; nofilm shows the words.
  // (And while the door is closed, and until the way in is over, the keys don't find what lies behind it.)
  useEffect(() => {
    const root = document.documentElement;
    if (!heardRef.current) {
      heardRef.current = true;
      // (Loaded once more at such a place it stands at the top: a browser that leaves the scroll alone doesn't go there either.)
      if (root.dataset.st === "read") return aside(window.scrollY ? null : document.getElementById(location.hash.slice(1)));
    }
    root.setAttribute("data-st", phase);
    const behind = document.querySelectorAll<HTMLElement>(PAST);
    const close = (yes: boolean) => behind.forEach((e) => (e.inert = yes));
    close(phase === "door" || phase === "wait" || (phase === "film" && root.hasAttribute("data-st-in")));
    if (phase === "read" && toRef.current) {
      toRef.current.scrollIntoView();
      toRef.current.focus({ preventScroll: true });
      toRef.current = null;
    }
    if (phase === "door" && backRef.current) {
      backRef.current = false;
      document.getElementById("st-title")?.focus({ preventScroll: true });
    }
    return phase === "film" ? events.on("in", () => close(false)) : undefined;
  }, [phase]);

  useEffect(() => {
    const root = document.documentElement;
    if ("scrollRestoration" in history) history.scrollRestoration = "manual";
    film.reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (film.reduced) root.setAttribute("data-reduced", "");
    const offs = [
      events.on("ready", () => {
        // The first pictures are here: the still gives way to the same picture, alive.
        document.documentElement.toggleAttribute("data-st-lit", true);
        if (wantRef.current !== null) {
          setPhase("film");
          events.emit("start");
        }
      }),
      events.on("failed", () => {
        // (Whoever is past the film already, at the form perhaps, stays there: not every browser sees to that.)
        const at = [...document.querySelectorAll(PAGE)].find((e) => e.getBoundingClientRect().bottom > 0);
        hereRef.current = at ? [at, at.getBoundingClientRect().top] : null;
        awake(false);
        setFailed(true);
      }),
      events.on("playing", (v) => setPlaying(!!v)),
      events.on("sound", (v) => setOn(!!v)),
    ];
    // (It may have failed before anybody listened.)
    if (film.failed) events.emit("failed");
    // Look-dev: `?at=<P>` skips the door, in silence.
    const q = new URLSearchParams(location.search);
    if (q.get("at") !== null) begin(false);

    // The browser has been told to leave the scroll alone, so it doesn't know the way back from where a link on the page has led.
    // (The entry such a link makes has nothing on it. What the framework keeps on the page's own is carried over to it: for one
    // that has something on it, but not that, it loads the whole page anew on the way back.)
    const stop = new AbortController();
    const on = { signal: stop.signal };
    let kept: object | null = null;
    document.addEventListener("click", (e) => {
      if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      if (!(e.target instanceof Element && e.target.closest("a[href^='#']"))) return;
      kept = (history.state as object | null) ?? kept;
      history.replaceState({ ...kept, st: window.scrollY, of: root.dataset.st }, "");
    }, on);
    window.addEventListener("popstate", (e) => {
      if (/door|wait/.test(root.dataset.st ?? "") || root.hasAttribute("data-st-in")) return;
      const was = e.state as { st?: number; of?: string } | null;
      // (A place on the film's long page means nothing on the written one: then that from its top. Nor the other way round: the film stays where it is.)
      if (was?.st !== undefined) {
        if (was.of === root.dataset.st) window.scrollTo(0, was.st);
        else if (root.dataset.st !== "film") window.scrollTo(0, 0);
      } else if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
    }, on);
    return () => {
      stop.abort();
      offs.forEach((f) => f());
    };
  }, []);

  // It broke off after it had begun: the page is a good deal shorter all at once, and the reader somewhere among its words.
  // What has happened is said at the top of it, and whoever goes by the keys or has the page read to them is brought there.
  useEffect(() => {
    if (phase !== "nofilm" || !film.started) return;
    const here = hereRef.current;
    if (film.P < FILM_LEN || !here) {
      window.scrollTo(0, 0);
      document.querySelector<HTMLElement>(".st-door-sorry")?.focus({ preventScroll: true });
    } else window.scrollTo(0, window.scrollY + here[0].getBoundingClientRect().top - here[1]);
  }, [phase]);

  // Without the film (reading, or it can't be played), the bar turns to ink over the paper sections.
  useEffect(() => {
    if (phase !== "read" && phase !== "nofilm") return;
    const root = document.documentElement;
    const els = [document.querySelector(".st-end"), document.getElementById("transcript"), document.querySelector(".site-foot")].filter(Boolean) as Element[];
    const on = new Set<Element>();
    const io = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (e.isIntersecting) on.add(e.target);
          else on.delete(e.target);
        }
        root.toggleAttribute("data-st-paper", on.size > 0);
        bars();
      },
      { rootMargin: "0px 0px -92% 0px" }
    );
    els.forEach((el) => io.observe(el));
    return () => {
      io.disconnect();
      root.removeAttribute("data-st-paper");
      bars();
    };
  }, [phase]);

  // While the door waits for the film, its hairline shows how far along it is.
  useEffect(() => {
    if (phase !== "wait" && phase !== "door") return;
    let raf = 0;
    let was = "";
    const tick = () => {
      raf = requestAnimationFrame(tick);
      const p = film.progress.toFixed(3);
      if (p !== was) loadRef.current?.style.setProperty("--p", (was = p));
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [phase]);

  function begin(withSound: boolean) {
    wantRef.current = withSound;
    setSound(withSound);
    awake(true);
    film.started = true;
    if (film.ready) {
      setPhase("film");
      events.emit("start");
    } else setPhase("wait");
  }

  const again = () => {
    if (phase === "read") {
      // (It didn't come while they read: another try, from the very beginning.)
      if (!plays) return location.assign(location.pathname);
      // Back to the door, at the top: the film was never started.
      window.scrollTo(0, 0);
      film.reading = false;
      backRef.current = true;
      setPhase("door");
      return;
    }
    cmd.goto(0);
    window.setTimeout(() => cmd.play(), 600);
  };

  // "Rather read it?": the film steps aside and the page goes to its words.
  function read(e: React.MouseEvent) {
    if (phase === "nofilm") return;
    e.preventDefault();
    aside(document.getElementById("transcript"));
  }
  /** (None: it stands where it is to stand.) */
  function aside(to: HTMLElement | null) {
    wantRef.current = null;
    toRef.current = to;
    cmd.pause();
    setSound(false);
    // (Asked for in the click on Start, perhaps before there was a film to give it back.)
    awake(false);
    film.started = false;
    film.reading = true;
    events.emit("reading");
    setPhase("read");
  }

  return (
    <>
      {/* THE DOOR (what scrolls the film, held still meanwhile, leaves the wheel to it: it scrolls itself where the window is too small) */}
      <section className="st-door" aria-labelledby="st-title" data-phase={phase} data-lenis-prevent>
        <div className="st-still" aria-hidden>
          <picture>
            <source
              type="image/avif"
              srcSet={`${STILL}1280.avif 1280w, ${STILL}1920.avif 1920w`}
              sizes="((max-width: 760px) and (max-aspect-ratio: 5/4)) or (max-aspect-ratio: 4/5) max(102vw, 120vh), max(102vw, 182vh)"
            />
            <img src={`${STILL}1600.jpg`} alt="" width={1920} height={1080} fetchPriority="high" />
          </picture>
        </div>
        <div className="st-door-in">
          <p className="st-door-k">{DOOR.kicker}</p>
          <h1 id="st-title" className="st-door-t" tabIndex={-1}>
            {DOOR.title}
          </h1>
          <p className="st-door-l">{DOOR.line}</p>
          {plays ? (
            <>
              <div className="st-door-go">
                <button type="button" className="st-btn st-btn-pri" onClick={() => begin(true)} onPointerEnter={() => events.emit("near")} onFocus={() => events.emit("near")}>
                  <SoundIcon on />
                  {DOOR.sound}
                </button>
                <button type="button" className="st-btn" onClick={() => begin(false)}>
                  {DOOR.silent}
                </button>
              </div>
              <p className="st-door-how">{DOOR.how}</p>
            </>
          ) : (
            <p className="st-door-how st-door-sorry" tabIndex={-1}>
              {DOOR.sorry}
            </p>
          )}
          <a className="st-door-read" href="#transcript" onClick={read}>
            {DOOR.read} <span aria-hidden>↓</span>
          </a>
          <p className="st-door-load" aria-live="polite">
            <span className="st-door-bar" ref={loadRef}>
              <i />
            </span>
            <span>{phase === "wait" ? DOOR.loading : ""}</span>
          </p>
        </div>
      </section>

      {/* THE FILM: its stage, its words, its controls */}
      <div id="st-stage" aria-hidden>
        {plays ? <Film /> : null}
      </div>
      <div className="st-veil" aria-hidden />
      {/* (An iPhone's own bars take their colour from what stands at the window's edges: app/story/story.css, .st-edge.) */}
      <div aria-hidden>
        {["night", "light", "dusk", "paper"].map((tone) => (
          <div key={tone}>
            <i className="st-edge" data-tone={tone} />
            <i className="st-edge" data-tone={tone} data-foot />
          </div>
        ))}
      </div>

      {OVERLAY}

      {/* (The focus can be brought here, back into the film: film/clock.ts, `brings`.) */}
      <div className="st-hud" role="group" aria-label="Film controls" tabIndex={-1}>
        <p className="st-now" aria-hidden>
          <span className="st-now-n">01</span>
          <span className="st-now-t">{CHAPTERS[0].name}</span>
        </p>
        {PROGRESS}
        <div className="st-hud-r">
          {/* Named for phones too, where the chip shows only its icon. */}
          <button
            type="button"
            className="st-chip st-play"
            aria-label={playing ? CONTROLS.pause : CONTROLS.play}
            onClick={() => cmd.toggle()}
          >
            <span className="st-play-ico" data-on={playing || undefined} aria-hidden />
            <span className="st-chip-l">{playing ? CONTROLS.pause : CONTROLS.play}</span>
          </button>
          <button
            type="button"
            className="st-chip st-sound st-sound-m"
            aria-label={sound ? "Sound is on. Turn it off" : "Sound is off. Turn it on"}
            onClick={() => setSound(!film.sound)}
          >
            <SoundIcon on={sound} />
          </button>
        </div>
      </div>

      {/* The scroll the film runs on. */}
      <div className="st-track" aria-hidden style={{ "--len": FILM_LEN } as CSSProperties} />

      {/* THE OFFER: the film ends on paper, and the page carries on from it. */}
      <section className="st-end" aria-labelledby="st-end-h">
        <div className="st-end-in">
          <h2 id="st-end-h" className="st-end-t">
            {ENDING.title}
          </h2>
          <p className="st-end-l">{ENDING.line}</p>
          <p className="st-end-b">{ENDING.body}</p>
          <div className="st-end-ctas">
            <Pill href="#contact">{ENDING.cta}</Pill>
            {phase !== "nofilm" ? (
              <button type="button" className="text-link st-again" onClick={again}>
                {phase === "read" ? ENDING.watch : ENDING.again} <span aria-hidden>{phase === "read" ? "↑" : "↺"}</span>
              </button>
            ) : null}
          </div>
          <p className="st-end-sum" aria-hidden />
        </div>
      </section>
    </>
  );
}
