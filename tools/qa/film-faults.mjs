// WHEN THINGS GO WRONG on the story film's way from the server to the screen: a file that isn't there, a line that falls
// silent, a decoder that dies, a card that is reset, a browser that has none of it. The film goes on, or the page does
// without it. It is never a dead end.
//
// usage: node tools/qa/film-faults.mjs                    without a browser, a few seconds: the line, the small pictures, the decoder
//        node tools/qa/film-faults.mjs <base> [part,...]  in Chrome (serve a build of out/ with a film that has its plain video):
//   chunk    the film's own script can't be had: the words and the form are there, and the page scrolls
//   door     behind the door: the plain video, with a card and without one; a decoder that never answers
//   words    no video in the film, or none that can be had: the page carries on in words
//   takes    the plain video takes over in the middle of the film; the card is reset: never an empty picture
//   away     the line goes away under the plain video: it goes on when that is back, and says so if it never is; a browser that
//            loads nothing of a video before it is told to play it (an iPhone)
//   phone    what only a phone has, pretended: a ring switch that is off, a screen that goes dark, a call in the middle of it
//   behind   opened behind another page, and seen a minute later: it gets ready then, and plays (the film, and the plain video)
//   pocket   put away while it loads, and the line with it: whatever was lost meanwhile is asked for again once it is seen
//   silent   the same, but what was on its way is never answered (a connection that died while the machine slept)
//   gap      put away in the middle of the film while a piece of it is missing, and the line with it
//   broke    all of it breaks while nobody sees the page: it is made anew once somebody does, and goes on where it was; what
//            breaks before the reader's eyes is said
//   paused   the same where the reader had paused it, by day: it stands there still, and never goes on by itself
//   read     "Rather read it?" pressed before the film's script is there: the page scrolls, and the film can still be had
//   end      sent to the end from far away, and back up from there: no picture from where the reader was
//   back     off to another page in the middle of the film, and back with the browser's own button: the card is given up
//            meanwhile, and the film is there again as it was (serve with --keep, or the browser keeps no page)
//   links    the way back from where the links on the page have led: the page is never loaded anew for it
//   reader   somebody who reads: a place in the address, before any script has run; a film that fails behind them; the way back
//            to the start by the keys; a screen that may go dark again
//   card     a card that refuses the shaders; a browser that never says what it can play; one without a decoder, whose start
//            screen and film are of one size
// PASS or FAIL for each; exits 1 on a FAIL. env: STORY=<folder> (without a browser: the modules of another state of the project)
const [, , base, want = "chunk,door,words,takes,away,phone,behind,pocket,silent,gap,broke,paused,read,end,back,links,reader,card"] = process.argv;
let fails = 0;
const ok = (c, m) => {
  if (!c) fails++;
  console.log(c ? "PASS" : "FAIL", m);
};

if (!base) await alone();
else await inChrome();
process.exit(fails ? 1 : 0);

async function alone() {
  const { load, pass, time } = await import("./film-page.mjs");
  const film = (m) => load(`components/story/film/${m}.ts`);
  const { Line } = await film("line");
  const { Posters } = await film("posters");
  const { Projector } = await film("decode");
  /** So many seconds go by, with everything that is due in them (`till`: or until that is so); how many went by. */
  const live = async (seconds, each, till) => {
    const from = time.now;
    while (time.now - from < seconds * 1000 && !till?.()) {
      pass(1000 / 60);
      await new Promise((r) => setImmediate(r));
      each?.();
    }
    return (time.now - from) / 1000;
  };
  const none = new AbortController().signal;

  /* ---- the line, and a browser that keeps what it was told ---- */
  {
    const kept = new Map();
    let server = () => 200;
    const answer = (code, signal) => ({
      ok: code !== 404,
      status: code,
      body: new ReadableStream({
        start(c) {
          signal.addEventListener("abort", () => c.error(new DOMException("called off", "AbortError")));
          if (code === "silent") return;
          c.enqueue(new Uint8Array(1000));
          c.close();
        },
      }),
    });
    const how = [];
    globalThis.fetch = async (url, { cache, signal }) => {
      how.push(cache);
      if (cache === "force-cache" && kept.has(url)) return answer(kept.get(url), signal);
      const code = server(url);
      if (code !== "silent") kept.set(url, code);
      return answer(code, signal);
    };
    const line = new Line();
    const get = (file, signal = none) => {
      const r = { size: null, error: null };
      line.whole(file, signal).then(
        (b) => (r.size = b.size),
        (e) => (r.error = e)
      );
      return r;
    };
    const till = (r) => () => r.size !== null || r.error;

    server = () => 404;
    let r = get("a.bin");
    await live(1, null, till(r));
    server = () => 200;
    r = get("a.bin");
    await live(1, null, till(r));
    ok(r.size === 1000, `a file that wasn't there when it was first asked for is had the next time (${r.size ? `${r.size} bytes` : r.error?.message})`);
    r = get("a.bin");
    await live(1, null, till(r));
    ok(r.size === 1000 && how.at(-1) === "force-cache", "...and from then on the browser's own copy will do");

    // (An answer without a body yet: the request itself is what hangs.)
    server = () => "silent";
    r = get("b.bin");
    const s = await live(40, null, till(r));
    ok(r.error && s > 8 && s < 16, r.error ? `a file of which nothing comes is given up after ${s.toFixed(1)} s` : "a file of which nothing comes is waited for for ever");
    server = () => 200;
    r = get("b.bin");
    await live(1, null, till(r));
    ok(r.size === 1000, "...and can be had later");
    // (Called off by ourselves: nothing is wrong with it.)
    const off = new AbortController();
    server = () => "silent";
    r = get("c.bin", off.signal);
    await live(0.2);
    off.abort();
    await live(1, null, till(r));
    server = () => 200;
    r = get("c.bin");
    await live(1, null, till(r));
    ok(r.size === 1000 && how.at(-1) === "force-cache", "a file that was only called off is asked for as before");

    // The small pictures, with the line down for a while.
    const pic = { sheet: () => ({}), free() {}, stand: [{}, {}], fromSheet() {} };
    globalThis.createImageBitmap = async () => ({ close() {} });
    const doc = { posters: { step: 30, w: 320, h: 180, cols: 8, rows: 5, count: 320, sheets: Array.from({ length: 8 }, (_, i) => `small-${i}.webp`) } };
    const posters = new Posters(pic, doc, line, none);
    server = () => 404;
    await live(6, () => posters.tick(100));
    server = () => 200;
    const back = await live(20, () => posters.tick(100), () => posters.has(100));
    ok(posters.has(100), posters.has(100) ? `the line was down for 6 s: the small pictures come ${back.toFixed(1)} s after it is back` : "the line was down for 6 s: the small pictures never come");
  }

  /* ---- the decoder ---- */
  {
    let mood = "well";
    let all = [];
    globalThis.EncodedVideoChunk = class {
      constructor(o) {
        Object.assign(this, o);
      }
    };
    globalThis.VideoDecoder = class {
      state = "unconfigured";
      inside = [];
      mood = mood;
      constructor(o) {
        this.o = o;
        all.push(this);
      }
      configure() {
        this.state = "configured";
      }
      decode(chunk) {
        if (this.state !== "configured") throw new DOMException("closed", "InvalidStateError");
        this.inside.push(chunk.timestamp);
      }
      flush() {
        return this.mood === "silent" ? new Promise(() => {}) : Promise.resolve();
      }
      close() {
        if (this.state === "closed") throw new DOMException("closed", "InvalidStateError");
        this.state = "closed";
      }
      /** What it does while a frame of the page goes by. */
      tick() {
        if (this.state !== "configured") return;
        if (this.mood === "dead") {
          this.state = "closed";
          this.o.error(new DOMException("no card", "EncodingError"));
        } else if (this.mood === "well") for (const timestamp of this.inside.splice(0, 4)) this.o.output({ timestamp, format: null, close() {} });
      }
    };
    const stream = { name: "h264", codec: "avc1.640028", gop: 24, coded: [1920, 1152], size: [1920, 1080] };
    const shelf = { stream, frames: 9601, halted: false, has: () => true, unit: () => new Uint8Array(8) };
    const make = () => {
      all = [];
      mood = "well";
      const pic = { slots: Array.from({ length: 72 }, () => ({ w: 1920 })), doc: { fps: 60 }, frame() {}, wide: () => 1920 };
      const p = new Projector(pic, shelf, 14);
      p.gone = 0;
      p.onFail = () => p.gone++;
      return p;
    };
    let x = 600;
    const go = (p, seconds, till) =>
      live(
        seconds,
        () => {
          for (const d of [...all]) d.tick();
          p.want((x += 1), 1, 60, 18);
        },
        till
      );
    const set = (m) => {
      mood = m;
      for (const d of all) d.mood = m;
    };
    const well = (p) => !p.gone && p.ready(1, 18) >= 18;

    let p = make();
    await go(p, 2);
    ok(well(p), `(a decoder at work has ${p.ready(1, 60)} pictures ready)`);
    set("dead");
    await go(p, 1.5);
    set("well");
    const woke = await go(p, 8, () => p.gone || well(p));
    ok(well(p), `the machine has slept, and for 1.5 s every decoder fails at once: ${p.gone ? "the stream is given up" : `the film is there again ${woke.toFixed(1)} s later, after ${all.length - 1} tries`}`);

    p = make();
    await go(p, 2);
    all[0].mood = "silent";
    const heard = await go(p, 20, () => all.length > 1 && well(p));
    ok(all.length > 1 && well(p), `a decoder that says nothing any more is ${all.length > 1 ? `replaced, and the film is there again after ${heard.toFixed(1)} s` : "waited for for ever"}`);

    p = make();
    await go(p, 2);
    set("dead");
    const gone = await go(p, 30, () => p.gone);
    await go(p, 3);
    ok(p.gone === 1 && gone > 1 && gone < 10, `one that can't be brought back is given up after ${gone.toFixed(1)} s and ${all.length - 1} tries, and that is said once (${p.gone})`);
  }
}

async function inChrome() {
  const { default: puppeteer } = await import("puppeteer-core");
  const env = process.env;
  const win = process.platform === "win32";
  const CHROME = env.CHROME || (win ? "C:/Program Files/Google/Chrome/Application/chrome.exe" : "/opt/pw-browsers/chromium");
  const GL = win ? ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"] : ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"];
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  // (How light the name in the bar is, 0 to 255.)
  const INK = 'window.ink = () => { const c = getComputedStyle(document.querySelector(".st-brand")).color; return Math.round((c.startsWith("rgb") ? 1 : 255) * Math.max(...c.match(/[\\d.]+/g).slice(0, 3).map(Number))); }; 0';
  let open = null;
  const visit = async (args = GL) => {
    await open?.close();
    const browser = (open = await puppeteer.launch({ executablePath: CHROME, headless: true, protocolTimeout: 120000, args: ["--no-sandbox", ...args, "--window-size=1440,810"], defaultViewport: { width: 1440, height: 810, deviceScaleFactor: 1 } }));
    const page = await browser.newPage();
    const errs = [];
    page.on("pageerror", (e) => errs.push(e.message.slice(0, 160)));
    return { page, errs, st: () => page.evaluate(() => document.documentElement.dataset.st) };
  };
  /**
   * Pages that nobody sees: several in one browser, with another one in front of them. There their frames stand still, and
   * their timers hardly run (as in a reader's own browser: the driver's usual switches would keep them awake).
   */
  const several = async (n) => {
    await open?.close();
    const awake = ["--disable-background-timer-throttling", "--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding"];
    const browser = (open = await puppeteer.launch({ executablePath: CHROME, headless: true, protocolTimeout: 120000, ignoreDefaultArgs: awake, args: ["--no-sandbox", ...GL, "--window-size=1440,810"], defaultViewport: { width: 1440, height: 810, deviceScaleFactor: 1 } }));
    const pages = [];
    for (let i = 0; i < n; i++) {
      const page = await browser.newPage();
      const errs = [];
      page.on("pageerror", (e) => errs.push(e.message.slice(0, 160)));
      pages.push({ page, errs, st: () => page.evaluate(() => document.documentElement.dataset.st), cdp: await page.createCDPSession() });
    }
    return { front: await browser.newPage(), pages };
  };
  /** The line of a page: `lost` says what was on its way on it when it went (that is held, until `cut`); `cut`, and until `back`, nothing gets through. */
  const wire = async (page, lost, dies) => {
    const w = { held: [], how: "well", asked: 0 };
    await instead(page, (r) => {
      if (w.how === "gone") return dies ? new Promise(() => {}) : r.abort("internetdisconnected").then(() => true);
      if (w.how !== "well" || !lost(r)) return false;
      w.asked++;
      return new Promise((done) => w.held.push(() => done(dies ? new Promise(() => {}) : r.abort("internetdisconnected").then(() => true))));
    });
    w.cut = () => ((w.how = "gone"), w.held.splice(0).forEach((f) => f()));
    w.back = () => (w.how = "back");
    return w;
  };
  /** Can it be started, and does it play? (`from`: when the line was there again.) */
  const plays = async ({ page, errs, st }, name, from) => {
    // (The page may have been loaded anew.)
    const till = Date.now() + 40000;
    let s = null;
    while (!s && Date.now() < till && (await st().catch(() => "")) !== "nofilm") {
      s = await state(page).catch(() => null);
      if (!s) await sleep(100);
    }
    const took = (Date.now() - from) / 1000;
    const sorry = (await st()) === "nofilm";
    if (!s) return ok(false, `${name}: ${sorry ? `it says that it can't be played (after ${took.toFixed(1)} s)` : `not ready after ${took.toFixed(1)} s`}`);
    await silently(page);
    // (The way in is four seconds of film, and begins once the lamp hangs straight.)
    await sleep(6000);
    await page.waitForFunction(() => window.__story?.state().Ps > 0.02, { timeout: 9000, polling: 100 }).catch(() => {});
    const e = await state(page);
    ok(e && (await st()) === "film" && e.Ps > 0.02 && Math.abs(e.shown - e.wanted) <= 6, `${name}: ready after ${took.toFixed(1)} s, and it plays (${e?.codec}, ${e?.Ps.toFixed(2)} screens on, ${e ? Math.abs(e.shown - e.wanted).toFixed(1) : "?"} pictures off)`);
    clean(errs.filter((m) => !/chunk/i.test(m)));
  };
  /** What a request gets instead of its answer (nothing: it goes through). */
  const instead = async (page, f) => {
    await page.setRequestInterception(true);
    page.on("request", (r) =>
      Promise.resolve(f(r))
        .then((done) => done || r.continue())
        .catch(() => {})
    );
  };
  const clean = (errs) => ok(!errs.length, `   no errors${errs.length ? `: ${errs[0]}` : ""}`);
  /** The page is one like any other: the wheel goes down it. */
  const scrolls = async (page) => {
    await page.mouse.move(700, 400);
    const at = await page.evaluate(() => scrollY);
    for (let i = 0; i < 12; i++) {
      await page.mouse.wheel({ deltaY: 400 });
      await sleep(40);
    }
    await sleep(900);
    return Math.round((await page.evaluate(() => scrollY)) - at);
  };
  const ready = async (page, most = 60000) => {
    const from = Date.now();
    // (The film says what it is when its first stretch can play.)
    await page.waitForFunction(() => window.__story || document.documentElement.dataset.st === "nofilm", { timeout: most, polling: 60 }).catch(() => {});
    return (Date.now() - from) / 1000;
  };
  const silently = (page) => page.click(".st-door-go .st-btn:not(.st-btn-pri)");
  const state = (page) => page.evaluate(() => window.__story?.state());
  /** Every picture that is drawn from now on: is there anything in it? (A plane that nothing was ever put into is one flat green.) */
  const watch = (page) =>
    page.evaluate(() => {
      const p = window.__story.player;
      Object.assign(window, { __flat: 0, __drawn: 0, __kinds: {} });
      const px = new Uint8Array(4 * 1440);
      p.probe = () => {
        const c = p.context;
        // (Drawn onto a card that is gone, before anybody was told: nobody sees that.)
        if (c.isContextLost()) return;
        const [w, h] = [Math.min(1440, c.canvas.width), c.canvas.height];
        let least = 255, most = 0;
        for (let i = 1; i < 6; i++) {
          c.readPixels(0, Math.round((h * i) / 6), w, 1, c.RGBA, c.UNSIGNED_BYTE, px);
          for (let k = 1; k < 4 * w; k += 28) {
            least = Math.min(least, px[k]);
            most = Math.max(most, px[k]);
          }
        }
        const { kind } = p.state();
        window.__drawn++;
        window.__kinds[kind] = (window.__kinds[kind] ?? 0) + 1;
        if (most - least < 10) window.__flat++;
      };
    });
  const seen = (page) => page.evaluate(() => ({ flat: window.__flat, drawn: window.__drawn, kinds: window.__kinds, ...window.__story.state() }));
  const kinds = (s) => Object.entries(s.kinds).map(([k, n]) => `${n} ${k}`).join(", ");
  /** The film's own script: the one that says what it says when it can't play. */
  const script = async () => {
    const { page } = await visit();
    const found = [];
    page.on("response", (r) => {
      if (r.url().endsWith(".js"))
        found.push(
          r.text().then(
            (t) => (t.includes("The film can't be played here.") ? r.url() : null),
            () => null
          )
        );
    });
    await page.goto(`${base}/story/`, { waitUntil: "load" });
    await sleep(1200);
    const url = (await Promise.all(found)).find(Boolean);
    if (!url) throw new Error("the film's own script wasn't found");
    return url;
  };

  const run = {
    async chunk() {
      const url = await script();
      const { page, errs, st } = await visit();
      await instead(page, (r) => r.url() === url && r.respond({ status: 404, body: "" }).then(() => true));
      await page.goto(`${base}/story/`, { waitUntil: "load" });
      await sleep(1500);
      const r = await page.evaluate(() => ({ words: document.getElementById("transcript")?.offsetHeight ?? 0, form: !!document.querySelector("#contact form"), sorry: !!document.querySelector(".st-door-sorry") }));
      ok((await st()) === "nofilm" && r.words > 400 && r.form && r.sorry, `the film's script isn't there: the page says so (${r.sorry}), and has its words (${r.words} points) and its form (${r.form})`);
      const went = await scrolls(page);
      ok(went > 1500, `   ...and it scrolls (${went} points)`);
      clean(errs.filter((e) => !/chunk/i.test(e)));
    },

    async door() {
      // The plain video, through the card and without one; from the door, as a reader comes.
      for (const [name, args, how] of [
        ["the plain video through the card", GL, "?codec=tape"],
        ["no card at all: the video itself", ["--disable-gpu", "--disable-3d-apis"], ""],
      ]) {
        const { page, errs, st } = await visit(args);
        await page.goto(`${base}/story/${how}`, { waitUntil: "domcontentloaded" });
        const took = await ready(page);
        const s = await state(page);
        ok((await st()) === "door" && !!s, `${name}: ${s ? "ready" : "not ready"} behind the door after ${took.toFixed(1)} s`);
        if (s) {
          await sleep(400);
          const d = await state(page);
          ok(Math.abs(d.shown - d.wanted) <= 3, `   ...with the picture that is wanted there (${d.shown.toFixed(1)} for ${d.wanted.toFixed(1)})`);
          await silently(page);
          await sleep(9000);
          const e = await state(page);
          ok(e.Ps > 0.5 && Math.abs(e.shown - e.wanted) <= 6, `   ...and it plays from there (${e.Ps.toFixed(2)} screens on, ${Math.abs(e.shown - e.wanted).toFixed(1)} pictures off)`);
        }
        clean(errs);
      }
      // A decoder that takes everything and never answers.
      const { page, errs, st } = await visit();
      await page.evaluateOnNewDocument(() => {
        const Was = window.VideoDecoder;
        let first = null;
        window.VideoDecoder = class extends Was {
          configure(o) {
            first ??= o.codec;
            this.mute = o.codec === first;
            if (!this.mute) super.configure(o);
          }
          get state() {
            return this.mute ? "configured" : super.state;
          }
          decode(c) {
            if (!this.mute) super.decode(c);
          }
          flush() {
            return this.mute ? new Promise(() => {}) : super.flush();
          }
        };
      });
      await page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
      const took = await ready(page);
      const s = await state(page);
      ok((await st()) === "door" && !!s, `a decoder that never answers: ${s ? `the film is ready after ${took.toFixed(1)} s, from another stream (${s.codec})` : `after ${took.toFixed(1)} s there is no film`}`);
      clean(errs);
    },

    async words() {
      for (const [name, f, most] of [
        ["a film without a plain video", async (r) => r.url().includes("film.json") && (await r.respond({ status: 200, contentType: "application/json", body: JSON.stringify({ ...(await (await fetch(r.url())).json()), tape: { file: "film/none.mp4" } }) }), true), 15],
        ["one whose files aren't there", (r) => r.url().includes(".mp4") && r.respond({ status: 404, body: "" }).then(() => true), 30],
        ["one of which nothing ever comes", (r) => r.url().includes(".mp4"), 45],
      ]) {
        const { page, errs, st } = await visit();
        await instead(page, f);
        await page.goto(`${base}/story/?codec=tape`, { waitUntil: "domcontentloaded" });
        const from = Date.now();
        while ((await st()) !== "nofilm" && Date.now() - from < 60000) await sleep(200);
        const s = (Date.now() - from) / 1000;
        ok((await st()) === "nofilm" && s < most, `${name}: ${s < 60 ? "the page carries on in words" : "nothing happens"} after ${s.toFixed(1)} s`);
        clean(errs);
      }
    },

    async takes() {
      const { page, errs } = await visit();
      await page.evaluateOnNewDocument(() => {
        const Was = window.VideoDecoder;
        window.__dead = false;
        window.__decs = [];
        window.VideoDecoder = class extends Was {
          constructor(o) {
            super(o);
            window.__decs.push([this, o]);
          }
          configure(o) {
            super.configure(o);
            if (window.__dead) queueMicrotask(() => this.fails());
          }
          fails() {
            const [, o] = window.__decs.find(([d]) => d === this);
            if (this.state !== "closed") this.close();
            o.error(new DOMException("no card", "EncodingError"));
          }
        };
      });
      const start = async (more = "") => {
        await page.goto(`${base}/story/?at=6.4&hud=0${more}`, { waitUntil: "domcontentloaded" });
        await page.waitForFunction(() => window.__story?.frames() > 30 && /film|tape/.test(window.__story.state().kind), { timeout: 60000, polling: 60 });
        await sleep(1500);
        await watch(page);
      };
      await start("&codec=h264&set=full");
      await page.evaluate(() => {
        window.__dead = true;
        window.__decs.at(-1)[0].fails();
        document.querySelector(".st-play").click();
      });
      const from = Date.now();
      await page.waitForFunction(() => window.__story.state().kind === "tape", { timeout: 40000, polling: 40 }).catch(() => {});
      const took = (Date.now() - from) / 1000;
      await sleep(2500);
      let s = await seen(page);
      ok(s.kind === "tape" && Math.abs(s.shown - s.wanted) < 8, `every decoder dies in the middle of the film: ${s.kind === "tape" ? `the plain video has it after ${took.toFixed(1)} s (${Math.abs(s.shown - s.wanted).toFixed(1)} pictures off)` : `the plain video never has it (${s.kind})`}`);
      ok(s.drawn > 100 && !s.flat, `   ${s.drawn} pictures drawn meanwhile (${kinds(s)}), ${s.flat} of them empty`);
      // The card is reset, with the plain video on it...
      const reset = async () => {
        await page.evaluate(async () => {
          const lose = window.__story.player.context.getExtension("WEBGL_lose_context");
          lose.loseContext();
          await new Promise((r) => setTimeout(r, 400));
          lose.restoreContext();
        });
        await page.waitForFunction(() => window.__story.player.context, { timeout: 20000, polling: 40 }).catch(() => {});
        await sleep(3000);
      };
      await page.evaluate(() => document.querySelector('.st-play[aria-label="Pause"]')?.click());
      await sleep(900);
      await watch(page);
      await reset();
      s = await seen(page);
      ok(s.kind === "tape" && s.drawn > 20 && !s.flat, `the card is reset under it, while the film stands: ${s.drawn} pictures drawn (${kinds(s)}), ${s.flat} of them empty`);
      clean(errs);
      // ...and with the film itself.
      errs.length = 0;
      await start();
      await reset();
      s = await seen(page);
      ok(s.kind === "film" && Math.abs(s.shown - s.wanted) < 1 && s.drawn > 20 && !s.flat, `the card is reset under the film: ${s.drawn} pictures drawn (${kinds(s)}), ${s.flat} of them empty`);
      clean(errs);
      // ...and taken away for good.
      errs.length = 0;
      await page.evaluate(() => window.__story.player.context.getExtension("WEBGL_lose_context").loseContext());
      const gone = Date.now();
      await page.waitForFunction(() => window.__story.state().kind === "tape", { timeout: 20000, polling: 40 }).catch(() => {});
      const without = (Date.now() - gone) / 1000;
      await sleep(2500);
      await page.evaluate(() => window.__story.jump(9.2));
      await sleep(2500);
      const v = await page.evaluate(() => {
        const s = window.__story.state();
        const e = [...document.querySelectorAll("video")].find((q) => q.readyState >= 2 && q.checkVisibility({ opacityProperty: true }) && q.getBoundingClientRect().height > innerHeight * 0.9);
        return { video: !!e, off: Math.abs(s.shown - s.wanted), kind: s.kind };
      });
      ok(v.kind === "tape" && v.video && v.off < 8, `the card is taken away for good: the plain video itself is on the page after ${without.toFixed(1)} s, and goes where it is asked to (${v.off.toFixed(1)} pictures off)`);
      clean(errs);
    },

    async away() {
      const { tape, fps } = await (await fetch(`${base}/story/film.json`)).json();
      // The piece that is in hand when the line goes: the third, three seconds before its end. But for the first not one other comes.
      const has = [0, 2].map((i) => tape.pieces[i][0].split("/").at(-1));
      const till = tape.pieces[3][2] / fps;
      for (const [name, back] of [["for 15 s", 15], ["for good", Infinity]]) {
        const { page, errs, st } = await visit();
        let gone = Infinity;
        await instead(page, (r) => r.url().includes(".mp4") && !has.some((f) => r.url().endsWith(f)) && Date.now() - gone < back * 1000 && r.abort("internetdisconnected").then(() => true));
        gone = Date.now() + 1e9;
        await page.goto(`${base}/story/?codec=tape&at=0`, { waitUntil: "domcontentloaded" });
        await page.waitForFunction(() => window.__story, { timeout: 60000, polling: 60 });
        await page.evaluate((n) => {
          // (Where in the page that picture of the film is.)
          const { reel, jump } = window.__story;
          let [a, b] = [0, 29.6];
          for (let i = 0; i < 40; i++) reel.frame(reel.t((a + b) / 2)) < n ? (a = (a + b) / 2) : (b = (a + b) / 2);
          jump(a);
        }, (till - 3) * fps);
        // (There, and not still where it was: on a busy machine the leap takes a moment.)
        const stands = await page.waitForFunction((n) => { const s = window.__story.state(); return s.kind === "tape" && Math.abs(s.wanted - n) < 60 && Math.abs(s.shown - s.wanted) < 3; }, { timeout: 20000, polling: 60 }, (till - 3) * fps).then(() => true, () => false);
        if (!stands) {
          ok(false, `pieces that can't be had yet, and aren't needed yet: the film is given up all the same (${await st()})`);
          continue;
        }
        // (It has gone when the film gets to the end of what it has.)
        gone = Date.now();
        await page.evaluate(() => document.querySelector(".st-play").click());
        const at = await page.waitForFunction((n) => window.__story.state().wanted > n, { timeout: 20000, polling: 40 }, till * fps + 1).then(() => Date.now(), () => 0);
        if (back < Infinity) {
          await sleep(2500);
          const without = await state(page);
          const on = await page.waitForFunction((n) => { const s = window.__story?.state(); return s && s.kind === "tape" && s.shown > n && Math.abs(s.shown - s.wanted) < 8; }, { timeout: 40000, polling: 40 }, till * fps).then(() => Date.now(), () => 0);
          ok(at && without?.kind === "poster" && on && (await st()) === "film", `the line goes away under the plain video, ${name}: past the end of what it has the small pictures carry the film on (${without?.kind}, ${without ? (without.wanted / fps - till).toFixed(1) : "?"} s on), and ${on ? `the video has it again ${((on - gone) / 1000 - back).toFixed(1)} s after the line is back` : `the video never has it again (${await st()})`}`);
        } else {
          while ((await st()) !== "nofilm" && Date.now() - at < 60000) await sleep(100);
          const s = (Date.now() - at) / 1000;
          await sleep(700);
          const sorry = await page.evaluate(() => (({ top, bottom }) => [Math.round(top), Math.round(bottom), innerHeight, Math.round(scrollY)])(document.querySelector(".st-door-sorry")?.getBoundingClientRect() ?? { top: -1, bottom: -1 }));
          ok(at && s > 15 && s < 30, `...${name}: it is given up ${s < 60 ? `${s.toFixed(1)} s after what it has is over` : "never"}`);
          ok(sorry[0] > 0 && sorry[1] < sorry[2], `...and the page says so where the reader is (${sorry.slice(0, 2).join(" to ")} of ${sorry[2]} points, scrolled to ${sorry[3]})`);
          ok((await scrolls(page)) > 1500, "...and it is a page to scroll and read");
        }
        clean(errs);
      }
      // As iOS has it: what a video is to show is only fetched when it is told to play.
      const { page, errs, st } = await visit();
      await page.evaluateOnNewDocument(() => {
        const [all, one] = [HTMLMediaElement.prototype, HTMLVideoElement.prototype];
        const src = Object.getOwnPropertyDescriptor(all, "src");
        const kept = new WeakMap();
        Object.defineProperty(one, "src", { get() { return src.get.call(this); }, set(v) { kept.set(this, v); } });
        one.load = function () { if (!kept.has(this)) all.load.call(this); };
        one.play = function () {
          if (kept.has(this)) src.set.call(this, kept.get(this));
          kept.delete(this);
          return all.play.call(this);
        };
      });
      await page.goto(`${base}/story/?codec=tape`, { waitUntil: "domcontentloaded" });
      const took = await ready(page);
      ok((await st()) === "door" && !!(await state(page)), `a browser that loads nothing of a video before it is to play: ${(await st()) === "door" ? `ready after ${took.toFixed(1)} s` : `no film after ${took.toFixed(1)} s`}`);
      if (await state(page)) {
        await sleep(600);
        const d = await state(page);
        const e = (await sleep(700), await state(page));
        ok(Math.abs(d.shown - d.wanted) <= 3 && Math.abs(e.shown - d.shown) < 0.5, `   ...and it stands at the picture that is wanted (${d.shown.toFixed(1)}, then ${e.shown.toFixed(1)}, for ${d.wanted.toFixed(1)})`);
        await silently(page);
        await sleep(9000);
        const f = await state(page);
        ok(f.Ps > 0.5 && Math.abs(f.shown - f.wanted) <= 6, `   ...and plays from there (${f.Ps.toFixed(2)} screens on, ${Math.abs(f.shown - f.wanted).toFixed(1)} pictures off)`);
      }
      clean(errs);
    },

    async phone() {
      const { page, errs } = await visit([...GL, "--autoplay-policy=no-user-gesture-required"]);
      await page.setViewport({ width: 390, height: 844, deviceScaleFactor: 1, isMobile: true, hasTouch: true });
      await page.evaluateOnNewDocument(() => {
        const the = (window.__phone = { session: "auto", said: [], lights: new Set(), asked: 0, refused: 0, call: false, hidden: false, resumes: 0, ctx: null });
        // Its ring switch is off: nothing is heard but from a page that says it is meant to be.
        Object.defineProperty(navigator, "audioSession", { value: { get type() { return the.session; }, set type(v) { the.said.push((the.session = v)); } } });
        // Its light, as WebKit gives it: the first time only in a click, and never to a page that isn't seen.
        let once = false;
        Object.defineProperty(navigator, "wakeLock", {
          value: {
            async request() {
              the.asked++;
              if (document.hidden || !(once ||= navigator.userActivation.isActive)) throw (the.refused++, new DOMException("not now", "NotAllowedError"));
              const light = new EventTarget();
              light.release = async () => void (the.lights.delete(light) && light.dispatchEvent(new Event("release")));
              the.lights.add(light);
              return light;
            },
          },
        });
        Object.defineProperty(document, "hidden", { get: () => the.hidden });
        // A call, as iOS has it: "interrupted", and no `resume` helps while it lasts.
        const Was = window.AudioContext;
        window.AudioContext = class extends Was {
          constructor(o) {
            super(o);
            the.ctx = this;
          }
          get state() {
            return the.call ? "interrupted" : super.state;
          }
          resume() {
            the.resumes++;
            return the.call ? new Promise(() => {}) : super.resume();
          }
        };
        the.rings = () => ((the.call = true), Was.prototype.suspend.call(the.ctx));
        // (`says`: it tells the page that it is over. It doesn't always.)
        the.over = (says) => ((the.call = false), says && the.ctx.dispatchEvent(new Event("statechange")));
        the.seen = (yes) => ((the.hidden = !yes), document.dispatchEvent(new Event("visibilitychange")));
      });
      const now = () => page.evaluate(() => (({ session, lights, asked, refused, ctx }) => ({ session, light: lights.size, asked, refused, sound: ctx?.state, playing: window.__story?.state().playing, Ps: window.__story?.state().Ps }))(window.__phone));
      const tap = async (sel) => {
        const at = await page.evaluate((sel) => {
          const e = [...document.querySelectorAll(sel)].find((e) => e.checkVisibility({ visibilityProperty: true, opacityProperty: true }));
          return (({ x, y, width, height }) => [x + width / 2, y + height / 2])(e.getBoundingClientRect());
        }, sel);
        await page.touchscreen.tap(...at);
        await sleep(450);
      };
      await page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
      await ready(page);
      await sleep(500);
      const door = await now();
      ok(door.session === "auto" && !door.light && !door.asked, `behind the door the page asks a phone for nothing (sound "${door.session}", ${door.asked} times for the light)`);
      await tap(".st-door .st-btn-pri");
      await sleep(600);
      const go = await now();
      ok(go.session === "playback" && go.sound === "running", `started with sound, it says that it is meant to be heard, whatever the ring switch says ("${go.session}", ${go.sound})`);
      ok(go.light === 1 && !go.refused, `...and the screen stays on while the film opens (${go.light} light, refused ${go.refused} times)`);
      const lit = [];
      await page.waitForFunction(() => window.__story.way() === null, { timeout: 30000, polling: 60 });
      for (let i = 0; i < 60; i++) {
        const s = await now();
        const stands = await page.evaluate(() => { const s = window.__story.state(); return s.rests.some((r) => r > 0.1 && Math.abs(r - s.Ps) < 0.002); });
        if (stands) break;
        lit.push(s.light);
        await sleep(250);
      }
      await sleep(700);
      const rest = await now();
      ok(lit.length > 3 && lit.every((n) => n === 1) && !rest.light, `...until it stands and waits for the reader: then it may go dark (${rest.light} at P ${rest.Ps.toFixed(2)})`);
      await tap(".st-play");
      const on = await now();
      await tap(".st-play");
      const off = await now();
      ok(on.light === 1 && on.playing && !off.light && !off.playing, `Play: ${on.light} light; Pause: ${off.light}`);
      await tap(".st-play");
      await page.evaluate(() => window.__phone.seen(false));
      await sleep(400);
      const away = await now();
      await page.evaluate(() => window.__phone.seen(true));
      await sleep(400);
      const back = await now();
      ok(!away.light && back.light === 1 && back.refused === 0, `another page in front: ${away.light}; seen again: ${back.light}`);

      // Somebody rings.
      const beats = async () => {
        const a = await page.evaluate(() => window.__phone.ctx.currentTime);
        await sleep(500);
        return (await page.evaluate(() => window.__phone.ctx.currentTime)) - a > 0.2;
      };
      await page.evaluate(() => window.__phone.rings());
      await sleep(600);
      const call = await now();
      const quiet = !(await beats());
      await page.evaluate(() => window.__phone.over(true));
      await sleep(400);
      ok(quiet && call.sound === "interrupted" && (await now()).sound === "running" && (await beats()), `a call stops the sound (${call.sound}), and it is there again when that is over (${(await now()).sound})`);
      await page.evaluate(() => window.__phone.rings());
      await sleep(600);
      await page.evaluate(() => (window.__phone.over(false), window.__phone.seen(false), window.__phone.seen(true)));
      await sleep(500);
      ok(await beats(), "...or, if nobody says that it is, as soon as the page is seen again");
      await page.evaluate(() => window.__phone.rings());
      await sleep(600);
      const n = await page.evaluate(() => window.__phone.resumes);
      await tap(".st-sound");
      await tap(".st-sound");
      const tries = await page.evaluate((n) => window.__phone.resumes - n, n);
      await page.evaluate(() => window.__phone.over(false));
      await tap(".st-sound");
      await sleep(1100);
      const still = await now();
      await tap(".st-sound");
      ok(tries > 0 && (await beats()), `...or by the sound's own button (pressed while the call was on, it asked ${tries} times)`);
      const loud = await now();
      ok(still.session === "auto" && loud.session === "playback", `sound off: "${still.session}", so whatever else plays there may; on again: "${loud.session}"`);

      // Off to another page.
      await page.evaluate(() => window.addEventListener("pagehide", () => sessionStorage.setItem("left", JSON.stringify([window.__phone.session, window.__phone.lights.size]))));
      if (!(await now()).playing) await tap(".st-play");
      const last = await now();
      await page.goto(`${base}/faq/`, { waitUntil: "load" });
      const left = await page.evaluate(() => JSON.parse(sessionStorage.getItem("left")));
      ok(last.light === 1 && left[0] === "auto" && left[1] === 0, `left while it plays: the sound's word is "${left[0]}" again, and the light is given back (${last.light}, then ${left[1]})`);
      clean(errs);
    },

    async behind() {
      const { front, pages } = await several(3);
      const names = ["the film", "the plain video", "a place in the film"];
      await front.bringToFront();
      await Promise.all(pages.map(({ page }, i) => page.goto(`${base}/story/${["", "?codec=tape", "?at=2"][i]}`, { waitUntil: "domcontentloaded" })));
      await sleep(30000);
      // (Half the time it is only hidden; then the browser puts it to sleep altogether.)
      for (const { cdp } of pages) await cdp.send("Page.setWebLifecycleState", { state: "frozen" });
      await sleep(30000);
      for (const [i, p] of pages.entries()) {
        const was = await p.page.evaluate(() => [document.hidden, Math.round(performance.now() / 1000), !!window.__story, document.documentElement.dataset.st]);
        await p.cdp.send("Page.setWebLifecycleState", { state: "active" });
        await p.page.bringToFront();
        const from = Date.now();
        const name = `${names[i]}, opened behind another page (hidden: ${was[0]}, for ${was[1]} s)`;
        if (i < 2) await plays(p, name, from);
        else {
          const right = await p.page.waitForFunction(() => { const s = window.__story?.state(); return s && Math.abs(s.Ps - 2) < 0.05 && s.kind === "film" && Math.abs(s.shown - s.wanted) < 1; }, { timeout: 40000, polling: 60 }).then(() => true, () => false);
          ok(right && (await p.st()) === "film", `${name}: ${right ? `there ${((Date.now() - from) / 1000).toFixed(1)} s after it is seen` : `not there (${await p.st()})`}`);
          clean(p.errs);
        }
        await front.bringToFront();
        await p.page.close();
      }
    },

    /** Put away while it loads, and the line with it; three seconds after it is seen again the line is back as well. */
    async pocket(dies = false) {
      const url = await script();
      const cases = [
        ["the page's own scripts", "", (r) => r.resourceType() === "script" && r.url() !== url],
        ["the film's script", "", (r) => r.url() === url],
        ["the film's description", "", (r) => r.url().includes("film.json")],
        ["the first of the film", "", (r) => /film\/(h264|hevc|av1)[^/]*\.bin/.test(r.url())],
        ["the first of the plain video", "?codec=tape", (r) => r.url().includes(".mp4")],
      ];
      const { front, pages } = await several(cases.length);
      for (const [i, p] of pages.entries()) {
        p.wire = await wire(p.page, cases[i][2], dies);
        await p.page.bringToFront();
        void p.page.goto(`${base}/story/${cases[i][1]}`, { waitUntil: "domcontentloaded" }).catch(() => {});
        for (let k = 0; k < 100 && !p.wire.asked; k++) await sleep(100);
        await sleep(300);
      }
      await front.bringToFront();
      await sleep(300);
      pages.forEach((p) => p.wire.cut());
      await sleep(40000);
      for (const [i, p] of pages.entries()) {
        const hidden = await p.page.evaluate(() => document.hidden);
        await p.page.bringToFront();
        await sleep(3000);
        p.wire.back();
        await plays(p, `${cases[i][0]} ${dies ? "never answered" : "lost"} while ${hidden ? "it was away" : "IT WAS SEEN"} (asked for: ${p.wire.asked})`, Date.now());
        await front.bringToFront();
        await p.page.close();
      }
    },
    async silent() {
      await run.pocket(true);
    },

    async gap() {
      const { tape } = await (await fetch(`${base}/story/film.json`)).json();
      const { front, pages } = await several(4);
      const names = ["the film", "the film, its piece never answered", "the plain video", "the plain video, its piece never answered"];
      // (Of the plain video only the first pieces ever come, until the line is back: those it stands in, not those it is sent to.)
      const late = tape.pieces.slice(5).map(([file]) => file.split("/").at(-1));
      for (const [i, p] of pages.entries()) {
        const video = i > 1;
        p.wire = await wire(p.page, (r) => late.some((file) => r.url().endsWith(file)), i % 2 === 1);
        await p.page.bringToFront();
        await p.page.goto(`${base}/story/?at=6.4${video ? "&codec=tape" : ""}`, { waitUntil: "domcontentloaded" });
        const kind = video ? "tape" : "film";
        await p.page.waitForFunction((kind) => { const s = window.__story?.state(); return s && s.kind === kind && Math.abs(s.shown - s.wanted) < 3; }, { timeout: 40000, polling: 60 }, kind);
        // (The small pictures are here by then.)
        await sleep(2500);
        p.was = await state(p.page);
        p.wire.cut();
        // (A place where it stands: from anywhere else it would go on to the next one.)
        p.at = await p.page.evaluate(() => { const at = window.__story.state().rests.find((r) => r > 21.9); window.__story.jump(at); return at; });
        await sleep(1200);
        p.gone = await state(p.page);
      }
      await front.bringToFront();
      await sleep(40000);
      for (const [i, p] of pages.entries()) {
        await p.page.bringToFront();
        await sleep(3000);
        const without = await state(p.page);
        p.wire.back();
        const from = Date.now();
        const right = await p.page.waitForFunction((kind, at) => { const s = window.__story?.state(); return s && s.kind === kind && Math.abs(s.Ps - at) < 0.1 && Math.abs(s.shown - s.wanted) < 3; }, { timeout: 40000, polling: 40 }, i > 1 ? "tape" : "film", p.at).then(() => true, () => false);
        const took = (Date.now() - from) / 1000;
        const s = await state(p.page);
        ok(p.gone.kind !== "film" && right && s?.codec === p.was.codec && (await p.st()) === "film", `${names[i]}, put away for 40 s where it was missing (${p.gone.kind}, ${p.gone.Ps.toFixed(1)}; seen again: ${without?.kind}): ${right ? `there ${took.toFixed(1)} s after the line is back (${s.codec})` : `not there after ${took.toFixed(0)} s (${s?.kind}, ${s?.codec}, ${await p.st()})`}`);
        clean(p.errs);
        await front.bringToFront();
        await p.page.close();
      }
    },

    async broke() {
      const { front, pages } = await several(2);
      const [door, film] = pages;
      const breaks = (p) => p.page.evaluate(() => window.__story.player.fall(new Error("broken on purpose")));
      await door.page.bringToFront();
      await door.page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
      await ready(door.page);
      await film.page.bringToFront();
      await film.page.goto(`${base}/story/?at=9.2`, { waitUntil: "domcontentloaded" });
      const there = () => film.page.waitForFunction(() => { const s = window.__story?.state(); return s && Math.abs(s.Ps - 9.2) < 0.1 && s.kind === "film" && !s.fading && Math.abs(s.shown - s.wanted) < 1; }, { timeout: 30000, polling: 40 }).then(() => true, () => false);
      await there();
      const look = () => film.page.evaluate(() => ({ cards: [...document.querySelectorAll(".st-card[data-on]")].map((e) => e.dataset.card).join(" "), count: document.querySelector(".st-count-n")?.textContent, y: Math.round(scrollY), canvases: document.querySelectorAll(".st-film canvas").length }));
      await sleep(1500);
      const was = await look();
      await front.bringToFront();
      await sleep(500);
      await breaks(door);
      await breaks(film);
      await sleep(4000);
      await door.page.bringToFront();
      await plays(door, "all of it breaks behind the door, while nobody sees it", Date.now());
      // (What stands in the window meanwhile, frame by frame: never nothing.)
      await film.page.evaluate(() => {
        window.__empty = 0;
        const look = () => {
          const seen = [...document.querySelectorAll(".st-film canvas")].filter((c) => c.style.visibility !== "hidden");
          if (!seen.length) window.__empty++;
          const c = seen.find((c) => c.getContext("2d"));
          if (c && window.__light === undefined) {
            const { data } = c.getContext("2d").getImageData(0, 0, c.width, c.height);
            let sum = 0;
            for (let i = 1; i < data.length; i += 64) sum += data[i];
            window.__light = Math.round((sum * 64) / data.length);
          }
          requestAnimationFrame(look);
        };
        requestAnimationFrame(look);
      });
      await film.page.bringToFront();
      const from = Date.now();
      const back = await there();
      const took = (Date.now() - from) / 1000;
      await sleep(1200);
      const is = await look();
      ok(back && (await film.st()) === "film" && JSON.stringify(is) === JSON.stringify(was), `...and in the middle of the film: ${back ? `there again after ${took.toFixed(1)} s, where it was` : `not there (${await film.st()})`} (${JSON.stringify(was)}, then ${JSON.stringify(is)})`);
      const [empty, light] = await film.page.evaluate(() => [window.__empty, window.__light]);
      ok(empty === 0 && light > 4, `...and so long what stood there last stands in the window (${empty} frames with nothing in it; it is as bright as ${light} of 255)`);
      if (back) await breaks(film);
      await sleep(600);
      ok((await film.st()) === "nofilm", `...and once more, before the reader's eyes: that is said (${await film.st()})`);
      clean(film.errs);
    },

    async paused() {
      const { front, pages } = await several(1);
      const [p] = pages;
      await p.page.bringToFront();
      await p.page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
      await ready(p.page);
      await silently(p.page);
      await sleep(900);
      await p.page.evaluate(() => window.__story.jump(18.62));
      await sleep(900);
      // (It is on its way to the next place to stand; Play, and Pause in the middle of it.)
      await p.page.click(".st-play");
      await sleep(500);
      if ((await state(p.page)).playing) await p.page.click(".st-play");
      await sleep(900);
      const was = await state(p.page);
      await front.bringToFront();
      await sleep(500);
      await p.page.evaluate(() => window.__story.player.fall(new Error("broken on purpose")));
      await sleep(1500);
      await p.page.bringToFront();
      const back = await p.page.waitForFunction(() => { const s = window.__story?.state(); return s && s.kind === "film" && !s.fading && Math.abs(s.shown - s.wanted) < 1 && s.Ps > 1; }, { timeout: 30000, polling: 40 }).then(() => true, () => false);
      await sleep(9000);
      const is = await state(p.page);
      const hint = await p.page.evaluate(() => document.documentElement.hasAttribute("data-st-hint"));
      ok(back && !was.playing && !is.playing && Math.abs(is.Ps - was.Ps) < 0.004 && !hint, `paused by day at ${was.Ps.toFixed(3)}, broken while nobody saw it, and made anew: nine seconds later it stands at ${is.Ps.toFixed(3)}${is.playing ? ", AND PLAYS" : ""}${hint ? ", AND SAYS HOW TO MOVE IT" : ""}`);
      clean(p.errs);
    },

    async read() {
      const url = await script();
      const { page, errs, st } = await visit();
      let there = 0;
      await instead(page, async (r) => {
        if (r.url() !== url) return false;
        await sleep(2500);
        there = Date.now();
        return false;
      });
      await page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
      await page.waitForSelector(".st-door-read");
      await sleep(1000);
      ok(!there, "(the film's script is still on its way)");
      await page.click(".st-door-read");
      while (!there) await sleep(50);
      await sleep(3000);
      const words = await page.evaluate(() => Math.abs(document.getElementById("transcript").getBoundingClientRect().top) < 200);
      const went = await scrolls(page);
      ok((await st()) === "read" && words && went > 1500, `asked to read before the film was there: the words are up (${words}), and the page scrolls (${went} points)`);
      await page.evaluate(() => document.querySelector(".st-again").click());
      await sleep(700);
      await ready(page, 30000);
      await silently(page);
      await sleep(9000);
      const s = await state(page);
      ok((await st()) === "film" && s?.Ps > 0.5, `...and the film can still be had from there (${s?.Ps.toFixed(2)} screens on)`);
      clean(errs);
    },

    async back() {
      const { page, errs } = await visit();
      const there = () => page.waitForFunction(() => { const s = window.__story?.state(); return s && /film|still/.test(s.kind) && !s.fading && Math.abs(s.shown - s.wanted) < 1; }, { timeout: 30000, polling: 40 }).then(() => true, () => false);
      await page.goto(`${base}/story/?at=7.49`, { waitUntil: "domcontentloaded" });
      await there();
      await page.evaluate(() => {
        window.addEventListener("pagehide", () => (window.__gone = window.__story.player.context.isContextLost()));
        window.addEventListener("pageshow", (e) => (window.__kept = e.persisted));
        window.__story.jump(9.2);
      });
      await sleep(1500);
      const was = await state(page);
      await page.goto(`${base}/faq/`, { waitUntil: "load" });
      await sleep(1000);
      await page.goBack({ waitUntil: "domcontentloaded" }).catch(() => {});
      const t0 = Date.now();
      const kept = await page.evaluate(() => [window.__kept, window.__gone]);
      if (!kept[0]) return console.log("     (the browser didn't keep the page: serve it with --keep)");
      const again = await there();
      const took = Date.now() - t0;
      const s = await state(page);
      const light = await page.evaluate(() => window.__story.player.read(600, 300, 60, 60).reduce((a, v, i) => a + (i % 4 < 3 ? v : 0), 0) / 10800);
      ok(kept[1] && again && Math.abs(s.Ps - was.Ps) < 0.02 && s.kind === was.kind && light > 2, `left at ${was.Ps.toFixed(2)}, the card given up, and there again ${took} ms after coming back (${s.Ps.toFixed(2)}, ${s.kind})`);
      await page.mouse.move(700, 400);
      for (let i = 0; i < 10; i++) {
        await page.mouse.wheel({ deltaY: 120 });
        await sleep(60);
      }
      await sleep(2500);
      const on = await state(page);
      ok(on.Ps > s.Ps + 0.5 && Math.abs(on.shown - on.wanted) < 1, `...and it scrolls on (${on.Ps.toFixed(2)}, ${on.kind})`);
      clean(errs);
    },

    async links() {
      const { page, errs, st } = await visit();
      const y = () => page.evaluate(() => Math.round(scrollY));
      const back = async () => {
        await page.evaluate(() => history.back());
        await sleep(1200);
      };
      await page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
      await ready(page);
      await page.click(".st-door-read");
      await sleep(600);
      await page.evaluate(() => (window.__mine = 1));
      const from = [await y()];
      // (Three in a row: the first is pressed on the page's own entry, the others on those that such links have made.)
      for (const to of ["#st-chapter-website", "#st-source-1", "#contact"]) {
        await page.evaluate((to) => document.querySelector(`a[href="${to}"]`).click(), to);
        await sleep(700);
        await page.evaluate(() => scrollBy(0, 90));
        await sleep(200);
        from.push(await y());
      }
      const found = [];
      for (let i = 2; i >= 0; i--) {
        await back();
        found.push([await page.evaluate(() => window.__mine === 1), (await y()) - from[i]]);
      }
      ok(found.every(([same, off]) => same && Math.abs(off) <= 2), `three links in a row, and back from each: ${found.map(([same, off]) => (same ? `${off} points off` : "THE PAGE WAS LOADED ANEW")).join(", ")} (${await st()})`);

      // From the film's end to the form; there the page is loaded anew, and is one that is read: a good deal shorter.
      await page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
      await ready(page);
      await silently(page);
      await sleep(900);
      await page.evaluate(() => window.__story.jump(29.6));
      await page.waitForFunction(() => window.__story?.state().Ps > 29.5, { timeout: 30000, polling: 100 });
      await sleep(900);
      await page.evaluate(() => scrollBy(0, 200));
      await sleep(500);
      await page.evaluate(() => document.querySelector('.st-end a[href="#contact"]').click());
      await sleep(900);
      const at = await y();
      await page.reload({ waitUntil: "domcontentloaded" });
      await sleep(1500);
      const reads = await st();
      await back();
      const [top, tall] = await page.evaluate(() => [Math.round(scrollY), document.documentElement.scrollHeight]);
      ok(reads === "read" && top === 0, `from the film's end (${at} points down) to the form, loaded anew there (${reads}), and back: at the top of what is read (${top} of ${tall})`);
      clean(errs);
    },

    async reader() {
      // A slow phone: the page is there, its scripts aren't yet.
      {
        const { page, errs, st } = await visit();
        let late = true;
        await instead(page, async (r) => {
          while (late && r.resourceType() === "script") await sleep(50);
          return false;
        });
        void page.goto(`${base}/story/#contact`).catch(() => {});
        await page.waitForSelector("#contact", { timeout: 20000 });
        await sleep(1500);
        const look = () =>
          page.evaluate(() => {
            const on = (e) => !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== "hidden";
            const mid = document.elementFromPoint(innerWidth / 2, innerHeight / 2);
            return { door: on(document.querySelector(".st-door")), form: !!mid?.closest("#contact, .site-foot"), top: Math.round(document.getElementById("contact").getBoundingClientRect().top), ink: ink() };
          });
        await page.evaluate(INK);
        const a = await look();
        late = false;
        await sleep(4000);
        const b = await look();
        ok(!a.door && a.form, `an address with a place, before any script has run: ${a.door ? "THE START SCREEN" : "the form"} (${a.top} points from the top)`);
        ok(!b.door && b.form && (await st()) === "read", `...and after: ${b.door ? "THE START SCREEN" : "the form"} (${b.top} points from the top, ${await st()})`);
        ok(a.ink < 60 && b.ink < 60, `...the name in the bar in ink on its paper, before and after (${a.ink} and ${b.ink} of 255)`);
        clean(errs);
      }
      // The film fails behind somebody who reads. Nothing they see changes; and they may ask for it again.
      {
        const { page, errs, st } = await visit();
        let gone = true;
        await instead(page, (r) => (gone && /\/story\/(film\.json|film\/)/.test(r.url()) ? r.abort("internetdisconnected").then(() => true) : false));
        await page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
        await page.waitForSelector(".st-door-read");
        await sleep(600);
        await page.click(".st-door-read");
        await sleep(400);
        // (As a browser does that doesn't hold on to what one looks at: Safari.)
        await page.addStyleTag({ content: "*{overflow-anchor:none!important}" });
        await page.evaluate(() => document.getElementById("contact").scrollIntoView());
        await sleep(400);
        const look = () => page.evaluate(() => Math.round(document.getElementById("contact").getBoundingClientRect().top));
        const was = await look();
        await page.evaluate(INK);
        await sleep(300);
        const wasInk = await page.evaluate(() => ink());
        const read = await st();
        const from = Date.now();
        // (Given up after some 20 seconds; a good deal sooner if the line says no at once.)
        await page.evaluate(() => (window.__mine = 1));
        const failed = await page.waitForFunction(() => !document.querySelector(".st-film"), { timeout: 60000, polling: 200 }).then(() => true, () => false);
        await sleep(600);
        ok(failed && read === "read" && (await st()) === "read" && (await look()) === was, `the film is given up ${failed ? `after ${((Date.now() - from) / 1000).toFixed(0)} s` : "NEVER"} behind somebody who reads: the page is the same (${await st()}), and the form ${(await look()) - was} points from where it stood`);
        const isInk = await page.evaluate(() => ink());
        ok(wasInk < 60 && isInk < 60, `...and the name in their bar stays in ink on its paper (${wasInk} and ${isInk} of 255)`);
        gone = false;
        await page.evaluate(() => document.querySelector(".st-again").click());
        await page.waitForFunction(() => !window.__mine, { timeout: 15000, polling: 100 }).catch(() => {});
        await ready(page);
        ok((await state(page).catch(() => null)) && (await st()) === "door", `...and "Watch the film" has another try at it (${await st()})`);
        clean(errs);

        // By the keys: from the words to the start screen, and on to its first button.
        await page.click(".st-door-read");
        await sleep(500);
        await page.focus(".st-again");
        await page.keyboard.press("Enter");
        await sleep(500);
        const on = await page.evaluate(() => document.activeElement?.id);
        await page.keyboard.press("Tab");
        const next = await page.evaluate(() => document.activeElement?.className ?? "");
        ok(on === "st-title" && /st-btn-pri/.test(next), `back to the start by the keys: the focus is on its title (${on || "nothing"}), and next on "Start" (${next || "nothing"})`);
      }
      // Start, before the film is there; then they would rather read: the screen may go dark again.
      {
        const url = await script();
        const { page, errs } = await visit();
        await page.evaluateOnNewDocument(() => {
          window.__light = { asked: 0, back: 0 };
          const request = async () => (window.__light.asked++, { addEventListener() {}, release: async () => void window.__light.back++ });
          Object.defineProperty(navigator, "wakeLock", { value: { request } });
        });
        let hold = true;
        await instead(page, async (r) => {
          while (hold && r.url() === url) await sleep(50);
          return false;
        });
        await page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
        await page.waitForSelector(".st-door-read");
        await sleep(1000);
        await silently(page);
        await sleep(400);
        const asked = await page.evaluate(() => window.__light.asked);
        await page.click(".st-door-read");
        await sleep(400);
        hold = false;
        await sleep(3000);
        const { back, asked: all } = await page.evaluate(() => window.__light);
        ok(asked === 1 && all === 1 && back === 1, `"Start" before the film is there, then "Rather read it?": the screen's light is asked for (${all}) and given back (${back})`);
        clean(errs);
      }
    },

    async card() {
      // A driver that takes the canvas and refuses what is to be drawn on it.
      {
        const { page, errs, st } = await visit();
        await page.evaluateOnNewDocument(() => {
          const P = WebGL2RenderingContext.prototype;
          const was = P.getProgramParameter;
          P.getProgramParameter = function (p, x) {
            return x === this.LINK_STATUS ? false : was.call(this, p, x);
          };
        });
        await page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
        await plays({ page, errs, st }, "a card that refuses the shaders", Date.now());
        const mode = await page.evaluate(() => window.__story?.player.mode);
        ok(mode === "bare", `...as a plain video, without the card (${mode})`);
      }
      // A browser that never says what it can play.
      {
        const { page, errs, st } = await visit();
        await page.evaluateOnNewDocument(() => (VideoDecoder.isConfigSupported = () => new Promise(() => {})));
        await page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
        await plays({ page, errs, st }, "a browser that never says what it can play", Date.now());
      }
      // One size and one place, from the still behind the door to the film, whatever plays it. (Windows wider than the picture, and narrower.)
      for (const [name, take] of [["the film", 0], ["the plain video, in a browser without a decoder", 1], ["the plain video, in one without a card", 2]]) {
        const { page, errs } = await visit();
        await page.setViewport({ width: 1900, height: 800 });
        await page.evaluateOnNewDocument((take) => {
          if (take === 1) delete window.VideoDecoder;
          if (take === 2) {
            const was = HTMLCanvasElement.prototype.getContext;
            HTMLCanvasElement.prototype.getContext = function (kind, ...a) {
              return kind === "webgl2" ? null : was.call(this, kind, ...a);
            };
          }
        }, take);
        await page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
        await ready(page);
        const all = [];
        for (const [width, height] of [[1900, 800], [1440, 900], [1536, 740], [1180, 745]]) {
          await page.setViewport({ width, height });
          await sleep(900);
          all.push(
            await page.evaluate(() => {
              // Where the picture lies in the window, and how wide it is: the still; what plays.
              const img = document.querySelector(".st-still img").getBoundingClientRect();
              const p = window.__story.player;
              const el = document.querySelector(".st-film video");
              let at;
              if (p.mode === "bare") {
                const v = el.getBoundingClientRect();
                const w = Math.max(v.width, (v.height * 16) / 9);
                const [x, y] = getComputedStyle(el).objectPosition.split(" ").map((s) => parseFloat(s) / 100);
                at = [v.left + (v.width - w) * x, v.top + (v.height - (w * 9) / 16) * y, w];
              } else {
                const v = p.pic.view;
                const w = innerWidth / (2 * v.hx);
                at = [-(v.cx - v.hx) * w, -((v.cy - v.hy) * innerHeight) / (2 * v.hy), w];
              }
              return { mode: p.mode, off: Math.max(...[img.left, img.top, img.width].map((a, i) => Math.abs(a - at[i]))) };
            })
          );
        }
        ok(Math.max(...all.map((s) => s.off)) < 1, `one size and one place from the start screen on, ${name}: the still and what plays are at most ${all.map((s) => s.off.toFixed(1)).join(", ")} points apart in four windows (${all[0].mode})`);
        clean(errs);
      }
    },

    async end() {
      const { page, errs } = await visit();
      await page.goto(`${base}/story/?at=5.34`, { waitUntil: "domcontentloaded" });
      await page.waitForFunction(() => window.__story?.frames() > 30 && window.__story.state().kind === "film", { timeout: 60000, polling: 60 });
      await sleep(1200);
      await page.keyboard.press("End");
      await sleep(4500);
      const there = await page.evaluate(() => {
        const p = window.__story.player;
        return { Ps: window.__story.state().Ps, paper: p.paper, px: [...p.read(200, 200, 1, 1).slice(0, 3)] };
      });
      ok(there.Ps > 29.5 && Math.min(...there.px) > 225, `sent to the end from far away: what is left under the page there is ${Math.min(...there.px) > 225 ? "paper" : "not paper"} (${there.px.join(", ")})`);
      await page.evaluate(() => {
        window.__log = [];
        const f = () => {
          requestAnimationFrame(f);
          const s = window.__story.state();
          const p = window.__story.player;
          // (What a reader sees of it: the canvas is only covered by the page's own paper past the film.)
          window.__log.push([s.Ps, p.paper, Math.abs(s.shown - s.wanted), s.kind, s.fading]);
        };
        requestAnimationFrame(f);
      });
      await page.mouse.move(700, 400);
      for (let i = 0; i < 14; i++) {
        await page.mouse.wheel({ deltaY: -160 });
        await sleep(60);
      }
      await sleep(2500);
      const log = (await page.evaluate(() => window.__log)).filter(([Ps]) => Ps < 29.55);
      const off = Math.max(0, ...log.map(([, , d]) => d));
      ok(log.length > 20 && off < 60, `...and on the way back up the film's end shows, never where the reader was (at most ${off.toFixed(1)} pictures off, over ${log.length} frames)`);
      clean(errs);
    },
  };
  for (const p of want.split(",")) {
    console.log(`-- ${p}`);
    try {
      await run[p]();
    } catch (e) {
      ok(false, `${p}: ${e.message}`);
    }
  }
  await open?.close();
}
