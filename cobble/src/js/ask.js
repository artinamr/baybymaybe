// The box you ask. It reads what you typed, makes the cut, and says what it did with the
// numbers it measured: "Cut 7 pauses, 8.40 s in total. This page is now 132.83 s, down from
// 141.23 s." When it isn't sure it asks a small question back.
import { APP_STORE, CTA, FAQ, LINKS, PRICE, usd } from "../content/site.mjs";
import { $, $$, still, wake } from "./loop.js";
import { GAP, WORDS_A_SECOND, clipAt, cutTo, page, secs, timeAt, words, main } from "./page.js";
import { canPop, cut, link, onCut, set, trying, without } from "./edits.js";
import { PARTS, say } from "./say.js";
import { CUTTABLE, orderOf, placeOf } from "./tokens.js";
import { mood, where } from "./rider.js";
import { play, reseat } from "./dock.js";
import { theme } from "./theme.js";

const root = document.documentElement;
const form = $("[data-form]"), input = $("#q"), send = $(".send"), panel = $("[data-panel]"), result = $("[data-result]"), chips = $("[data-chips]"), back = $("[data-undo]");
const coarse = matchMedia("(pointer: coarse)");

export const TRY = ["Cut the pauses", "Make the captions bigger", "Make it punchier", "Put the price first", "Cut it to 15 seconds"];
// The edit each of those stands for, so it can show that it is on. Same order.
const APPLIED = [/^no-pauses$/, /^bigge/, /^punchy$/, /^price-first$/, /^15s$/];
const TOKEN = { pauses: APPLIED[0], captions: APPLIED[1], punchier: APPLIED[2], price: APPLIED[3], 15: APPLIED[4] };
const nameOf = (id) => PARTS[id]?.name ?? id, saidOf = (id) => PARTS[id]?.said ?? id;
const has = (t) => cut.list.includes(t);
const seconds = (id) => (page.clips.find((c) => c.id === id)?.seconds ?? 0) / page.speed;
const length = () => page.total / page.speed;
/** The parts this cut shows, in order. "reel" is the intro and the film, one shot. */
const line = (l = cut.list) => orderOf(l).filter((id) => (id === "reel" ? !(l.includes("no-top") && l.includes("no-how")) : !l.includes(`no-${id}`)));
/** What "this" and "it" mean: the part under the playhead, and the one last talked about. */
const here = () => clipAt(timeAt(scrollY))?.id;
let about = "";
const list = (a) => (a.length < 2 ? a.join("") : `${a.slice(0, -1).join(", ")} and ${a.at(-1)}`);

// ---- what it says back --------------------------------------------------------------------
const el = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids.filter(Boolean)); return n; };
const icon = (name) => { const t = el("template"); t.innerHTML = ICONS[name]; return t.content.firstChild; };
const ICONS = Object.fromEntries([["check", "m5.5 12.5 4.2 4.2 8.8-9.2"], ["close", "M6.5 6.5l11 11M17.5 6.5l-11 11"]].map(([k, d]) => [k, `<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg>`]));

let opened = scrollY;
function open() {
  opened = scrollY;
  if (panel.hidden) { panel.hidden = false; panel.dataset.new = ""; }
  wake();
}
export function close() {
  panel.hidden = true;
  delete panel.dataset.new;
  root.removeAttribute("data-panel-get");
  wake();
}
/** Show an answer. done: something changed, so it gets a tick and an Undo. */
function answer({ said, why, done = false, more = [], get = false, href, label, act }) {
  const acts = el("div", { className: "acts" });
  if (why) {
    const p = el("p", { className: "why", textContent: why, hidden: true });
    const b = el("button", { type: "button", textContent: "Why?" });
    b.setAttribute("aria-expanded", "false");
    b.addEventListener("click", () => { p.hidden = !p.hidden; b.setAttribute("aria-expanded", String(!p.hidden)); });
    acts.why = p;
    acts.append(b);
  }
  if (done && cut.past.length) acts.append(button("Undo", () => run("undo")));
  if (done && cut.list.length) acts.append(button("Copy link to this cut", () => run("copy link")));
  if (act) acts.append(button(...act));
  if (href) acts.append(el("a", { href, textContent: label, rel: "noopener" }));
  if (get) acts.prepend(el("a", { className: "btn btn-s", href: APP_STORE, textContent: CTA }));
  const tick = done && el("span", { className: "tick" }, icon("check"));
  const x = el("button", { type: "button", className: "x", ariaLabel: "Close" }, icon("close"));
  x.addEventListener("click", () => { close(); });
  result.replaceChildren(...[tick, el("p", { className: "said", textContent: said }), acts.why, acts.childElementCount ? acts : null, x].filter(Boolean));
  result.toggleAttribute("data-plain", !tick);
  root.toggleAttribute("data-panel-get", get);
  offer(more);
  open();
  reseat();
}
const button = (text, fn) => { const b = el("button", { type: "button", textContent: text }); b.addEventListener("click", fn); return b; };
const offer = (items) => chips.replaceChildren(...items.map((t) => { const b = el("button", { type: "button", textContent: t }); b.dataset.ask = ASKS[t] ?? t; return b; }));
/** What a chip asks for, when its label is shorter than the sentence. */
const ASKS = { "15 seconds": "Cut it to 15 seconds", "30 seconds": "Cut it to 30 seconds", "5 minutes": "Highlight 5 minutes", "your style": "Highlight your style", asking: "Highlight asking", "The pauses": "Cut the pauses", "The intro": "Cut the intro", "Sid and Peter": "Cut Sid and Peter", Bigger: "Make the captions bigger" };
const ideas = () => TRY.filter((_, i) => !cut.list.some((x) => APPLIED[i].test(x)));

// ---- what each edit is called, and why ---------------------------------------------------------
const SAID = {
  "no-pauses": ({ gaps }) => `Cut ${gaps} pause${gaps === 1 ? "" : "s"}, ${secs((gaps * GAP) / page.speed)} in total.`,
  bigger: () => "Made the headlines up to 18% bigger.",
  biggest: () => "Made the headlines bigger again. That’s as big as they go.",
  small: () => "Made the headlines 14% smaller.",
  punchy: ({ words: n }) => `Cut ${n} words.`,
  "one-word": () => (has("no-how") || !root.classList.contains("live") ? "One word a line." : "One word a line. In the film they come one at a time."),
  "three-words": () => "Three words a line.",
  caps: () => "Put the headlines in capitals.",
  lower: () => "Put the headlines in lowercase.",
  faster: () => "Sped it up to 1.5x.",
  fastest: () => "Sped it up to 2x. That’s as fast as it goes.",
  slower: () => "Slowed it down to 0.75x.",
  dark: () => "Switched to dark.",
  light: () => "Switched to light.",
  still: () => "Turned the motion off. The page is all here, it just sits still.",
  "big-logo": () => "Made the logo bigger. Somebody always asks.",
};
const WHY = {
  "no-pauses": "An empty gap between two parts is a pause. I count each one as 1.2 s.",
  bigger: "This page’s headlines are its captions.",
  small: "This page’s headlines are its captions.",
  punchy: "Every line here has a shorter version, written ahead of time. I swapped them in.",
  caps: "This page’s headlines are its captions.",
  lower: "This page’s headlines are its captions.",
  faster: "It’s the speed Play goes at, and the time you see.",
  slower: "It’s the speed Play goes at, and the time you see.",
  first: "You asked for it first, so it plays first. The rest moved along.",
  place: "The page plays in the order you give it.",
  time: "I count the words on screen at 6 a second, and add the time it takes to watch what moves.",
};
WHY.biggest = WHY.bigger; WHY.fastest = WHY.faster;
const sentence = (t, was) => {
  if (SAID[t]) return SAID[t](was);
  if (t.startsWith("pop:")) return `Highlighted “${t.slice(4)}”.`;
  if (/^gap-/.test(t)) return `Cut a pause, ${secs(GAP / page.speed)}.`;
  const p = placeOf(t);
  if (p) return p.next ? `Moved “${nameOf(p.id)}” to just ${p.at} “${nameOf(p.next)}”.` : `Moved ${nameOf(p.id)} to the ${p.at === "first" ? "front" : "end"}.`;
  if (t === "no-top") return `Cut the intro, ${secs(was.of[t])}.`;
  if (/^no-/.test(t)) return `Cut “${nameOf(t.slice(3))}”, ${secs(was.of[t])}.`;
  return "";
};
const why = (t) => WHY[t] ?? (/-first$/.test(t) ? WHY.first : placeOf(t) ? WHY.place : undefined);
const measured = (a, b) => (Math.abs(a - b) < 0.05 ? "" : `This page is now ${secs(b)}, ${b < a ? "down" : "up"} from ${secs(a)}.`);

/** Go and see a part. If it was cut from this version, it goes back in first. */
const visit = (id) => async () => {
  close();
  if (jump(id)) return;
  const part = id === "reel" ? "how" : id;
  await set(cut.list.filter((t) => t !== "15s" && t !== `no-${part}`));
  jump(id);
};

// ---- the answers to questions ----------------------------------------------------------------------
const faq = (id) => FAQ.find((f) => f.id === id).a;
const TELL = {
  support: () => ({ said: "That one’s for a person. The support page covers restoring a purchase, cancelling and offer codes, and how to reach Peter.", href: `${__BASE__}support`, label: "Open support" }),
  unknown: () => ({ said: "I don’t know that one. The support page says how to reach Peter. These I do know:", href: `${__BASE__}support`, label: "Open support", more: ["Is it free?", "Which phones does it work on?", "Where does my footage go?"] }),
  account: () => ({ said: "The app gives each install a random number to count its AI videos. It isn’t linked to your name or an account. Pro is bought through the App Store.", href: `${__BASE__}privacy`, label: "Read the privacy page" }),
  catch: () => ({ said: `Free stops at ${PRICE.freeVideos} AI videos a month and leaves a small Cobble mark on what you export. It needs an iPhone on iOS 26. That’s the lot.`, act: ["See the price", visit("price")] }),
  reviews: () => ({ said: "It’s new: out since December 2026. The App Store has the reviews.", href: APP_STORE, label: "See it on the App Store" }),
  good: () => ({ said: "Judge it by a reel. Peter cut the one on this page with it: 20 clips in, 5 minutes of editing.", act: ["Watch the reel", visit("reel")] }),
  formats: () => ({ said: "It’s made for short-form video, and you export in the size you need. Free exports in HD, Pro up to 4K." }),
  kinds: () => ({ said: "Talking to camera, a voiceover or a montage. Cobble works out which it is and cuts it that way." }),
  listens: () => ({ said: "It listens to your clips on your phone, keeps the best go at each line, and cuts the pauses and the stumbles. Your style card sets the rest.", act: ["See the style card", visit("style")] }),
  editor: () => ({ said: "In the app, yes. The first cut opens in a full editor, where you can trim, reorder, change the captions, and add b-roll, music and text.", act: ["See how it works", visit("how")] }),
  why: () => ({ said: "In the app, tap “Why?” on any edit to see why it was made, and undo just that one." }),
  online: () => ({ said: "The AI needs a connection: it sends the spoken words and some still frames to the model. Your videos stay on your phone, and with the AI off you edit by hand." }),
  cancel: () => ({ said: "Yes. Pro renews by itself, and you cancel it in your App Store account settings, at least 24 hours before it renews.", href: `${__BASE__}support`, label: "Open support" }),
  styles: () => ({ said: "It cuts in your style, not somebody else’s. Your style card says how you like your videos. Here, I can make it punchier.", more: ["Make it punchier", "Cut the pauses"] }),
  mascot: () => ({ said: "That’s Cobble, a chill little cobblestone who does the boring part of your edit." }),
  stays: () => ({ said: "The cobblestone stays. Somebody has to do the boring part." }),
  script: () => ({ said: "There’s nobody in here to instruct. This box is a small script that only knows this page.", more: ideas() }),
  page: () => ({ said: "This is Cobble’s website, cut like a video. The timeline down here is the page, and each part of it is a clip you can cut, move or restyle.", more: ideas().slice(0, 3) }),
  ums: () => ({ said: "Those went first. The headline had an “um,” and a “like,” in it when it came in.", act: ["See what got cut", visit("floor")] }),
  captions: () => ({ said: "On this page the headlines are the captions, and they’re on. In the app, every cut gets captions in your style.", more: ["Bigger", "All caps", "One word at a time"] }),
  nocaptions: () => ({ said: "Then there’d be nothing left to read. I can make them smaller, or take whole parts out.", more: ["Make the captions smaller", "Cut it to 15 seconds"] }),
  place: () => ({ said: "The headlines stay where they are. On your style card, you say where captions go.", act: ["See the style card", visit("style")] }),
  bold: () => ({ said: "That’s as bold as this font gets. I can make them bigger, though.", more: ["Bigger", "All caps"] }),
  effects: () => ({ said: "This page only knows cuts, captions and pace. No effects.", more: ideas() }),
  button: () => ({ said: "The button stays as it is. Everything around it can change.", more: ideas() }),
  keep: () => ({ said: "That stays in. These can go:", more: ["The pauses", "The intro", "Sid and Peter"] }),
  close: () => ({ said: "I’ll wait down here. The cross closes this." }),
  yearly: () => ({ said: `There is one, in the app. The App Store shows what it costs where you are. Monthly is ${usd(PRICE.pro)}.`, href: APP_STORE, label: "See it on the App Store" }),
  nerodyn: () => ({ said: "Nerodyn built this page, with Sid and Peter’s own footage.", href: LINKS.nerodyn, label: "nerodyn.com" }),
  maker: () => ({ said: "Nerodyn built this page, so that’s one for them.", href: LINKS.nerodyn, label: "nerodyn.com" }),
  training: () => ({ said: "Not with the iPhone app. Your videos never leave your phone. With the AI on, what you ask, the spoken words and a few still frames go to Anthropic, which doesn’t use them to train its models.", href: `${__BASE__}privacy`, label: "Read the privacy page" }),
  noai: () => ({ said: "In the app, you can turn the AI off in Settings. The editor keeps working without it, and editing by hand has no limit." }),
  plans: () => ({ said: `Free is ${PRICE.freeVideos} AI videos a month, in HD with a small Cobble mark. Pro is ${PRICE.proVideos}, no watermark and up to 4K, for ${usd(PRICE.pro)} a month. Editing by hand has no limit on either.`, act: ["See the price", visit("price")] }),
  quality: () => ({ said: "Free exports in HD with a small Cobble mark. Pro has no watermark and goes up to 4K.", act: ["See the price", visit("price")] }),
  local: () => ({ said: `Pro is ${usd(PRICE.pro)} a month in US dollars. The App Store shows the price where you are.`, href: APP_STORE, label: "See it on the App Store" }),
  wont: () => ({ said: "It won’t add stock footage, make things up, post without you or take your videos.", act: ["See that part", visit("wont")] }),
  deletion: () => ({ said: "There’s a page for that. It says what there is to delete, and how.", href: `${__BASE__}delete-data`, label: "Delete my data" }),
  terms: () => ({ said: "The small print has its own page.", href: `${__BASE__}terms`, label: "Read the terms" }),
  policy: () => ({ said: "Your videos never leave your phone. The rest is on the privacy page.", href: `${__BASE__}privacy`, label: "Read the privacy page" }),
  social: () => ({ said: `Cobble is @${LINKS.instagram.split("/")[3]} on Instagram and @${LINKS.x.split("/")[3]} on X.`, href: LINKS.instagram, label: "Open Instagram" }),
  spot: () => { const t = timeAt(scrollY), c = clipAt(t); return { said: `This is ${!PARTS[c.id] ? "the 15 second cut" : CUTTABLE.includes(c.id) && c.id !== "top" ? `“${nameOf(c.id)}”` : saidOf(c.id)}, ${secs(t / page.speed)} into ${secs(length())}.`, more: CUTTABLE.includes(c.id) ? [`Cut ${saidOf(c.id)}`, "Next part"] : ["Play it again"] }; },
  film: () => { const l = line(), ahead = l.slice(0, l.indexOf("reel")); return { said: "The intro and the film are one shot, so they stay where they are. Everything else can go around them.", more: ahead.length ? ahead.map((id) => `Put ${saidOf(id)} after how it works`) : ["Price first", "Questions first", "Sid and Peter first"] }; },
  last: () => ({ said: "The end stays at the end. It has the download button." }),
  words: () => { const n = words(main); return { said: `${n} words on this page. At ${WORDS_A_SECOND} a second that’s ${secs(n / WORDS_A_SECOND)} of reading.`, more: has("punchy") ? [] : ["Make it punchier"] }; },
  loud: () => ({ said: "On this page the headlines are the captions, and captions have to be big. I can take them down a size.", more: ["Make the captions smaller"] }),
  cookies: () => ({ said: "No cookies and no trackers on this page. It remembers one thing, light or dark, if you pick it yourself.", href: `${__BASE__}privacy`, label: "Read the privacy page" }),
  line: () => ({ said: "The orange line is the playhead: wherever it goes, something gets cut. The dots are what it cut.", act: ["See it work", visit("how")] }),
  stones: () => ({ said: "Each stone is a clip. There are 20, and Peter’s reel was cut from them.", act: ["See it happen", visit("how")] }),
  easy: () => ({ said: "You pick your clips and say what you want, in plain words. If Cobble is unsure, it asks instead of guessing.", act: ["See how it works", visit("how")] }),
  write: () => ({ said: "I can cut, move and restyle what’s here. I can’t write new words.", more: ideas() }),
  pet: () => (root.classList.contains("live") && !has("no-top") && !has("15s") ? { said: `He’s in the pile at the top. ${coarse.matches ? "Give him a tap." : "You can pick him up."}`, act: ["Find him", visit("top")] } : { said: "He’s working. Somebody has to do the boring part." }),
  model: () => ({ said: "This box is a small script that only knows this page. In the app, the AI is Anthropic’s Claude." }),
  broll: () => ({ said: "That needs your clips, so the app does it. This page only has Peter’s.", get: true }),
  sound: () => ({ said: "This page has no sound. In the app, you can add music to a cut.", more: ideas() }),
  language: () => ({ said: "This page only speaks English. The App Store lists the app’s languages.", href: APP_STORE, label: "See it on the App Store" }),
  length: () => ({ said: `This page is ${secs(length())} if you press Play. Peter’s reel is 29 seconds.`, why: WHY.time, more: ideas() }),
  size: () => ({ said: "Only the words change size here. The reel is at its biggest at the end of the film.", act: ["Watch the reel", visit("reel")] }),
  who: () => ({ said: "A small script that only knows this page. Sid and Peter make the app.", act: ["Meet Sid and Peter", visit("people")] }),
  where: () => ({ said: "Two places at once. Sid and Peter are 11,000 km apart.", act: ["Meet Sid and Peter", visit("people")] }),
  launch: () => ({ said: "It came out in December 2026, for iPhone on iOS 26 or later.", href: APP_STORE, label: "See it on the App Store" }),
  posting: () => ({ said: "No. It doesn’t publish without you. You export the video and post it yourself." }),
  pro: () => ({ said: `Pro is in the app: ${usd(PRICE.pro)} a month for ${PRICE.proVideos} AI videos, no watermark, up to 4K. The app is free to start with.`, get: true }),
  age: () => ({ said: "The App Store shows its age rating.", href: APP_STORE, label: "See it on the App Store" }),
  built: () => ({ said: "Plain HTML, CSS and JavaScript. No framework, no cookies, no trackers. Nerodyn built it, with Sid and Peter’s own footage.", href: LINKS.nerodyn, label: "nerodyn.com" }),
  viral: () => ({ said: "Nobody can promise that. I can make it shorter, though.", more: ["Make it punchier", "15 seconds"] }),
  app: () => ({ said: "That’s what the app is for. Here I only edit this page.", get: true }),
  stock: () => ({ said: "No stock footage. Nothing generated. It only uses clips you filmed." }),
  others: () => ({ said: "I only know Cobble. It cuts the clips you filmed, in your style, and you change anything by asking.", act: ["See how it works", visit("how")] }),
  colour: () => ({ said: "There are two looks, light and dark.", more: [theme() === "dark" ? "Light mode" : "Dark mode", "Make it pop"] }),
  font: () => ({ said: "The font stays. I can change the size, the case, or how many words go on a line.", more: ["Bigger", "All caps", "One word at a time"] }),
  end: () => ({ said: "The end stays in. It has the download button." }),
  thanks: () => ({ said: "Any time.", more: ideas() }),
};
const WONDER = {
  short: () => ({ said: "How short?", more: ["15 seconds", "30 seconds", "Cut the pauses"] }),
  better: () => ({ said: "Better how?", more: ["Make it punchier", "Make the captions bigger", "Cut it to 15 seconds"] }),
  hello: () => ({ said: "Hi. Ask for a change to this page. These work:", more: ideas() }),
  what: () => ({ said: "I can cut, move and restyle this page, and answer questions about Cobble. Try one:", more: [...ideas().slice(0, 4), "Surprise me"] }),
  word: () => ({ said: "Which word?", more: ["5 minutes", "your style", "asking"] }),
  move: () => ({ said: "What goes first?", more: ["Price first", "Questions first", "Sid and Peter first"] }),
  cut: () => {
    if (has("15s")) return { said: "This is as short as it goes.", more: ["Undo everything"] };
    const left = CUTTABLE.filter((id) => !has(`no-${id}`)), some = [...new Set([here(), "top", "people", "questions"])].filter((id) => left.includes(id)).slice(0, 3).map((id) => `Cut ${saidOf(id)}`);
    return { said: "Cut what?", more: [some[0], !has("no-pauses") && "The pauses", ...some.slice(1)].filter(Boolean) };
  },
  none: () => ({ said: "I only know this page, and I don’t have that one. These work:", more: ideas() }),
};

// ---- making a cut --------------------------------------------------------------------------------------
/** The least that can go, in the order it goes, until the page fits. */
const SPARE = ["no-pauses", "punchy", "no-wont", "no-people", "no-questions", "no-ask", "no-style", "no-how"];
const SHORT = ["top", "how", "price", "end"];                     // what the 15 second cut has in it
function fit(target, keep) {
  return target <= 20 && keep.every((id) => SHORT.includes(id)) ? ["15s"] : trying((long) => search(target, long, keep));
}
const base = (keep) => cut.list.filter((t) => t !== "15s" && !(t.startsWith("no-") && keep.includes(t.slice(3))));
function search(target, long, keep) {
  const kept = base(keep), saves = new Map();
  let plan = [], before = long(kept);
  const length = () => long(plan.reduce((l, t) => [...without(l, t), t], kept));
  for (const t of SPARE) {
    if (before <= target) break;
    if (kept.includes(t) || keep.includes(t.slice(3))) continue;
    plan.push(t);
    const now = length();
    saves.set(t, before - now);
    before = now;
  }
  // The last one may have been enough without an earlier one: then that one stays in.
  for (const t of [...plan]) {
    if (before + saves.get(t) * 0.9 > target) continue;
    const all = plan;
    plan = plan.filter((x) => x !== t);
    const now = length();
    if (now <= target) before = now; else plan = all;
  }
  return plan;
}
const fly = (text) => {
  // The letters you typed fly to him, and he makes the cut.
  if (still.matches || !text || !input.isConnected) return Promise.resolve();
  const box = input.getBoundingClientRect(), css = getComputedStyle(input);
  const g = document.createElement("canvas").getContext("2d");
  g.font = `${css.fontWeight} ${css.fontSize} ${css.fontFamily}`;
  const to = where(), layer = el("div", { className: "fly", ariaHidden: "true" });
  const letters = [...text].slice(0, 44);
  let x = box.left + parseFloat(css.paddingLeft);
  const runs = letters.map((c, i) => {
    const s = el("span", { textContent: c });
    s.style.left = `${x}px`; s.style.top = `${box.top + box.height / 2}px`;
    x = box.left + parseFloat(css.paddingLeft) + g.measureText(text.slice(0, i + 1)).width;
    layer.append(s);
    return [s, to.x - x, to.y - 24 - box.top - box.height / 2, i];
  });
  document.body.append(layer);
  const all = runs.map(([s, dx, dy, i]) => s.animate(
    [{ transform: "translate(0,-50%)", opacity: 1, offset: 0 }, { transform: `translate(${dx * 0.45}px, calc(-50% + ${dy - 60}px)) rotate(${(i % 2 ? 1 : -1) * 24}deg)`, color: "var(--accent)", opacity: 1, offset: 0.55, easing: "cubic-bezier(.4,0,1,1)" }, { transform: `translate(${dx}px, calc(-50% + ${dy}px)) scale(.3)`, color: "var(--accent)", opacity: 1, offset: 1 }],
    { duration: 300, delay: i * 5, fill: "both", easing: "cubic-bezier(.2,.8,.2,1)" },
  ));
  return Promise.all(all.map((a) => a.finished)).catch(() => {}).then(() => layer.remove());
};

async function change(tokens, drops, raw, instead, vague) {
  const was = { gaps: page.items.filter((i) => i.pause).length, of: {}, words: words(main) };
  let next = [...cut.list];
  const did = [], already = [];
  for (const t of drops) { const n = next.filter((x) => (t === "caps" ? x !== "caps" : x !== t && !(t === "no-pauses" && /^gap-/.test(x)))); if (n.length !== next.length) did.push(`-${t}`); next = n; }
  for (let t of tokens) {
    if (t === "bigger" && (next.includes("bigger") || next.includes("biggest"))) t = "biggest";
    if (t === "bigger" && next.includes("small")) { next = without(next, "small"); did.push("-small"); continue; }
    if (t === "small" && next.some((x) => /^bigge/.test(x))) { next = without(next, "small"); did.push("-bigger"); continue; }
    if (t === "faster" && (next.includes("faster") || next.includes("fastest"))) t = "fastest";
    if (t === "slower" && next.some((x) => /^faste/.test(x))) { next = without(next, "slower"); did.push("-faster"); continue; }
    if (t.startsWith("pop:") && !canPop(t.slice(4))) { already.push(`I can’t find “${t.slice(4)}” in a headline.`); continue; }
    if (t === "still" && still.matches && !next.includes(t)) { already.push("Your device already asks for less motion, so this page keeps still."); continue; }
    const p = placeOf(t);
    if (p ? line([...without(next, t), t]).join() === line(next).join() : next.includes(t) || (t === theme() && !next.some((x) => /^(dark|light)$/.test(x)))) { already.push(DONE[t] ?? (p ? (next.includes(`no-${p.id}`) ? `“${nameOf(p.id)}” is cut from this version.` : `“${nameOf(p.id)}” is already ${p.next ? "there" : p.at}.`) : /^no-/.test(t) ? "That part is already out." : "It already is.")); continue; }
    if (/^no-/.test(t) && t !== "no-pauses") was.of[t] = seconds(t.slice(3) === "top" ? "top" : t.slice(3));
    next = [...without(next, t), t];
    did.push(t);
  }
  if (!did.length) { answer({ said: already.join(" ") || "Nothing changed.", more: /can’t find/.test(already[0] ?? "") ? ["5 minutes", "your style", "asking"] : ideas() }); return; }
  // With everything but the 15 second cut asked for, bring the whole page back first.
  if (next.includes("15s") && did.some((t) => t !== "15s" && !/^(dark|light|bigge|small|-)/.test(t)) && !tokens.includes("15s")) next = next.filter((t) => t !== "15s");
  const top = did.some((t) => /-first$|^15s$|^-15s$/.test(t)), moved = placeOf(did.at(-1));
  mood("focused");
  if (!tokens.includes("still")) await fly(raw);
  const len = await set(next, { top });
  if (moved && !top) jump(moved.id, true);
  about = moved?.id ?? "";
  mood("wow", 1500);
  was.words -= words(main);
  // Three or more parts out at once read better as one sentence.
  const parts = did.filter((t) => /^no-(?!pauses)/.test(t)), many = parts.length > 2 ? `Cut ${parts.length} parts, ${secs(parts.reduce((n, t) => n + was.of[t], 0))} in total.` : "";
  const lines = did.map((t, i) => many && parts.includes(t) ? (did.indexOf(parts[0]) === i ? many : "") : ( (t.startsWith("-") ? PUT[t] ?? (t.startsWith("-no-") ? `Put “${nameOf(t.slice(4))}” back.` : "Put it back.") : sentence(t, was)))).filter(Boolean);
  const reasons = [...new Set(did.map(why).filter(Boolean))];
  const then = vague ? WONDER.short() : null;
  answer({ said: [...(instead ? [instead] : lines), ...already, measured(len.was, len.is), then?.said].filter(Boolean).join(" "), why: reasons.join(" ") || (Math.abs(len.was - len.is) > 0.05 ? WHY.time : undefined), done: true, more: then?.more.filter((t) => !(t === "Cut the pauses" && has("no-pauses"))) ?? [] });
}
const DONE = { "no-pauses": "There are no pauses left to cut.", punchy: "These are the short versions already.", biggest: "That’s as big as they go.", small: "That’s as small as I’d go.", caps: "They’re already in capitals.", lower: "They’re already in lowercase.", fastest: "That’s as fast as it goes.", dark: "It’s already dark.", light: "It’s already light.", still: "It’s already still.", "15s": "It’s already 15 seconds." };
const PUT = { "-no-pauses": "Put the pauses back.", "-caps": "Took the capitals off.", "-lower": "Back to the way they were written.", "-slower": "Back to normal speed.", "-small": "Back to the size they were.", "-bigger": "Back to the size they were.", "-biggest": "Back to the size they were.", "-faster": "Back to normal speed.", "-fastest": "Back to normal speed.", "-one-word": "Back to full lines.", "-three-words": "Back to full lines.", "-punchy": "Put the full words back.", "-still": "Motion is back on.", "-big-logo": "Put the logo back to its size.", "-dark": "Back to light.", "-light": "Back to dark." };

/** Asked to put something back that never went. */
const NEVER = { "no-pauses": "They’re all still in.", punchy: "Those are the full words.", caps: "They aren’t in capitals.", bigger: "They already are." };
const never = (t) => (t === "still" && still.matches ? "Your device asks for less motion, so this page keeps still." : NEVER[t] ?? (/^no-/.test(t) ? "It’s still in." : "It already is."));

/** Make these edits, and undo those. For the style card. */
export function apply(tokens, drops, already) {
  if (!drops.length && tokens.every(has)) { answer({ said: already, more: ideas() }); return; }
  return change(tokens.filter((t) => !has(t)), drops, "");
}

async function toFit(target, raw, keep = []) {
  const whole = length();
  if (whole <= target + 0.5 && !(target <= 20 && !has("15s"))) { answer({ said: `It’s already ${secs(whole)}.`, more: ideas() }); return; }
  if (has("15s") && target < whole) { answer({ said: `It’s ${secs(whole)} now, and that’s as short as I can make it.`, more: ["Undo", "Undo everything"] }); return; }
  const plan = fit(target, keep);
  const before = words(main), gaps = page.items.filter((i) => i.pause).length;
  let next = base(keep);
  for (const t of plan) next = [...without(next, t), t];
  mood("focused");
  await fly(raw);
  const len = await set(next, { top: true });
  mood("wow", 1500);
  const out = plan.filter((t) => /^no-(?!pauses)/.test(t)).map((t) => nameOf(t.slice(3)));
  const took = [plan.includes("no-pauses") && `${gaps} pauses`, plan.includes("punchy") && `${before - words(main)} words`, ...out.map((n) => `“${n}”`)].filter(Boolean);
  answer({
    said: plan[0] === "15s" ? `Cut it to ${secs(len.is)}, down from ${secs(len.was)}. Kept the headline, the three steps and the price.${target < 14.5 ? " That’s as short as I can make it." : ""}` : `Cut it to ${secs(len.is)}, down from ${secs(len.was)}.${keep.length ? ` Kept ${list(keep.map(saidOf))}.` : ""}${len.is > target + 0.5 ? ` That’s as short as it goes without losing ${keep.length ? "more" : "the point"}.` : ""}`,
    why: plan[0] === "15s" ? WHY.time : `Took out ${list(took)}. ${WHY.time}`, done: true,
  });
}

async function undo(all) {
  if (!cut.list.length && !cut.past.length) { answer({ said: "Nothing to undo yet.", more: ideas() }); return; }
  const step = all ? { list: [] } : cut.past.pop() ?? { list: [] }, next = step.list;
  if (all) { cut.past = []; cut.next = []; }
  cut.next.push({ list: cut.list, y: scrollY });
  const len = await set(next, { back: true, remember: false, top: all, y: step.y });
  mood("happy");
  answer({ said: [all || !next.length ? `Back to the full cut, ${secs(len.is)}.` : "Undone.", next.length ? measured(len.was, len.is) : ""].filter(Boolean).join(" "), more: next.length ? [] : ideas() });
}

async function redo() {
  const step = cut.next.pop();
  if (!step) { answer({ said: "There’s nothing to redo.", more: ideas() }); return; }
  cut.past.push({ list: cut.list, y: scrollY });
  const len = await set(step.list, { remember: false, y: step.y });
  mood("wow", 1500);
  answer({ said: ["Did it again.", measured(len.was, len.is)].filter(Boolean).join(" "), done: true });
}

/** Cut everything but these. The end stays: it has the download button. */
async function only(ids, raw) {
  const keep = ids.filter((id) => id !== "end"), out = CUTTABLE.filter((id) => !keep.includes(id)).map((id) => `no-${id}`);
  const next = [...cut.list.filter((t) => t !== "15s" && !(CUTTABLE.includes(t.slice(3)) && t.startsWith("no-"))), ...out];
  mood("focused");
  await fly(raw);
  const len = await set(next, { top: true });
  mood("wow", 1500);
  answer({ said: [keep.length ? `Kept ${list(keep.map(saidOf))}, and the end, which has the download button.` : "Kept the end, which has the download button.", measured(len.was, len.is)].filter(Boolean).join(" "), why: WHY.time, done: true });
}

/** Move a part one place up or down. */
function nudge(id, by, raw) {
  const now = line(), i = now.indexOf(id), next = now[i + by];
  if (i < 0) return answer({ said: `“${nameOf(id)}” is cut from this version.`, more: [`Put ${saidOf(id)} back`] });
  if (!next || next === "end") return answer({ said: `“${nameOf(id)}” is already ${by < 0 ? "first" : "last"}.`, more: ideas() });
  return change([`${id}-${by < 0 ? "before" : "after"}-${next === "reel" ? "how" : next}`], [], raw);
}
/** Swap two parts. */
function trade([a, b], raw) {
  const now = line(), [i, j] = [now.indexOf(a), now.indexOf(b)];
  if (i < 0 || j < 0) return answer({ said: `“${nameOf(i < 0 ? a : b)}” is cut from this version.`, more: [`Put ${saidOf(i < 0 ? a : b)} back`] });
  const [one, two] = i < j ? [a, b] : [b, a], prev = now[Math.max(i, j) - 1];
  return change([`${two}-before-${one}`, ...(prev === one ? [] : [`${one}-after-${prev === "reel" ? "how" : prev}`])], [], raw, `Swapped “${nameOf(a)}” and “${nameOf(b)}”.`);
}
/** Cut everything on one side of a part. The end stays: it has the download button. */
function beyond(id, before, raw) {
  const now = line().flatMap((x) => (x === "reel" ? ["top", "how"].filter((y) => !has(`no-${y}`)) : x)), i = now.indexOf(id);
  if (i < 0) return answer({ said: `“${nameOf(id)}” is cut from this version.`, more: [`Put ${saidOf(id)} back`] });
  const out = (before ? now.slice(0, i) : now.slice(i + 1)).filter((x) => x !== "end");
  if (!out.length) return answer({ said: before ? "There’s nothing before it." : "Only the end comes after it, and that stays. It has the download button.", more: ideas() });
  return change(out.map((x) => `no-${x}`), [], raw);
}

/** Go to a part. Its heading gets the focus, unless you are in the middle of typing. */
export function jump(id, typing = false) {
  const node = id === "top" ? $("#top") : id === "reel" ? $(".gate") : id === "floor" ? $("[data-floor]") : document.getElementById(id);
  if (!node) return false;
  if (node.closest("[hidden]")) return false;
  if (id === "reel" && root.classList.contains("live")) { const how = page.items.find((i) => i.id === "how"); cutTo(how.y0 + how.el.offsetHeight - innerHeight * 1.02); return true; }
  if (id === "top") { cutTo(0); return true; }
  if (id === "floor") { cutTo(node.getBoundingClientRect().bottom + scrollY - page.dockTop + 24); return true; }
  const y = node.getBoundingClientRect().top + scrollY;
  cutTo(id === "how" && root.classList.contains("live") ? y + 2 : y - Math.min(88, innerHeight * 0.1));
  if (typing) return true;
  const h = node.matches("[tabindex]") ? node : $("h2,h3", node) ?? node;
  h.setAttribute("tabindex", "-1");
  h.focus({ preventScroll: true });
  return true;
}

async function share() {
  const url = link(), has = cut.list.length;
  if (coarse.matches && navigator.share) { try { await navigator.share({ title: document.title, url }); return; } catch (e) { if (e.name === "AbortError") return; } }
  try {
    await navigator.clipboard.writeText(url);
    answer({ said: has ? "Copied. That link opens this exact cut of the page." : "Copied. Ask for a change first and the link will carry it.", more: has ? [] : ideas() });
  } catch { answer({ said: `Here’s the link: ${url}` }); }
}

/** Do what was asked. */
let asked = "";
export const run = (raw) => make(raw).catch((e) => {
  console.error(e);                                                       // a mistake of ours still gets an answer
  answer({ said: "That one tripped me up. Try it another way.", more: ideas() });
});
async function make(raw) {
  const todo = say(raw, { here: here(), about });
  const first = todo[0];
  about = "";
  if (!first) { mood("interested", 2400); answer(WONDER.none()); return; }
  if (first.do === "again") { if (asked) return run(asked); answer({ said: "Again? You haven’t asked for anything yet.", more: ideas() }); return; }
  if (/^(add|fit|only|surprise|nudge)$/.test(first.do)) asked = raw;
  if (first.do === "close") { close(); input.blur(); return; }
  if (first.do === "swap") return trade(first.ids, raw);
  if (first.do === "nudge") return nudge(first.id, first.by, raw);
  if (first.do === "trim") about = first.id;
  if (first.do === "trim") return answer({ said: `I can’t shorten “${nameOf(first.id)}” on its own. I can use the short words everywhere, or take it out.`, more: ["Make it punchier", `Cut ${saidOf(first.id)}`] });
  if (first.do === "beyond") return beyond(first.id, first.before, raw);
  if (first.do === "undo") return undo(false);
  if (first.do === "redo") return redo();
  if (first.do === "only") return only(first.ids, raw);
  if (first.do === "longer") {
    const back = [has("15s") && "Undo everything", cut.list.some((t) => /^(no-pauses|gap-)/.test(t)) && "Put the pauses back", has("punchy") && "Put the words back", ...cut.list.filter((t) => /^no-(?!pauses)/.test(t)).map((t) => `Put ${saidOf(t.slice(3))} back`)].filter(Boolean).slice(0, 5);
    answer(back.length ? { said: "What goes back in?", more: back } : { said: `This is the full cut, ${secs(length())}. There’s nothing left to put back.`, more: ideas() });
    return;
  }
  if (first.do === "reset") return undo(true);
  const f = todo.find((t) => t.do === "fit");
  if (f) return toFit(Math.max(5, f.of ? length() * f.of : f.less ? length() - f.less : f.seconds), raw, f.keep);
  const adds = todo.filter((t) => t.do === "add").map((t) => t.token), drops = todo.filter((t) => t.do === "drop").flatMap((t) => t.token);
  if (adds.length || drops.length) {
    if (drops.length && !adds.length && !drops.some((d) => has(d) || (d === "no-pauses" && cut.list.some((t) => /^gap-/.test(t))))) { answer({ said: never(drops[0]), more: ideas() }); return; }
    return change(adds, drops, raw, undefined, todo.some((t) => t.do === "wonder" && t.id === "short"));
  }
  if (first.do === "surprise") {
    const pool = ["pop:5 minutes", "caps", "one-word", "price-first", "no-pauses", "punchy", "bigger", theme() === "dark" ? "light" : "dark"].filter((t) => !has(t));
    return change([pool[Math.floor(Math.random() * pool.length)]], [], raw);
  }
  if (first.do === "get") { answer({ said: "It’s on the App Store, and free to start. iPhone, iOS 26 or later.", get: true }); return; }
  if (first.do === "share") return share();
  if (first.do === "play") { close(); if (first.id) jump(first.id, true); play(true); return; }
  if (first.do === "replay") { close(); cutTo(0); play(true); return; }
  if (first.do === "stop") { play(false); answer({ said: "Stopped." }); return; }
  if (first.do === "next") {
    const n = page.clips[page.clips.indexOf(clipAt(timeAt(scrollY))) + 1];
    if (n) jump(n.id);
    answer({ said: n ? `Here’s ${n.id === "end" ? "the end" : `“${n.name}”`}.` : "That was the last part.", more: n ? [] : ["Undo everything"].filter(() => cut.list.length) });
    return;
  }
  if (first.do === "prev") {
    const n = page.clips[page.clips.indexOf(clipAt(timeAt(scrollY))) - 1];
    if (n) jump(n.id);
    answer({ said: n ? `Here’s ${n.id === "top" ? "the start" : `“${n.name}”`}.` : "This is the first part." });
    return;
  }
  if (first.do === "go") {
    const from = scrollY;
    if (CUTTABLE.includes(first.id)) about = first.id;
    if (jump(first.id)) answer({ said: `Here’s ${first.id === "reel" ? "the reel" : first.id === "top" ? "the start" : nameOf(first.id)}.`, act: ["Back to where I was", () => { cutTo(from); close(); }] });
    else { const id = first.id === "reel" ? "how" : first.id; answer({ said: `“${nameOf(id)}” is cut from this version.`, more: has("15s") ? ["Undo everything"] : [`Put ${saidOf(id)} back`] }); }
    return;
  }
  mood("interested", 2400);
  if (first.do === "faq") { answer({ said: faq(first.id), act: ["See all the questions", visit("questions")] }); return; }
  if (first.id === "spot" && CUTTABLE.includes(here())) about = here();
  if (first.do === "tell") { answer(TELL[first.id]()); return; }
  answer((WONDER[first.id] ?? WONDER.none)());
}

export function startAsk() {
  const quiet = () => { send.disabled = !input.value.trim(); };
  input.addEventListener("input", quiet);
  const fresh = () => { result.replaceChildren(); root.removeAttribute("data-panel-get"); offer(ideas()); open(); reseat(); };
  const show = () => { if (panel.hidden) fresh(); };
  // On a phone the suggestions come first and the keyboard only when you want to type.
  input.addEventListener("focus", show);
  if (coarse.matches) {
    // It is a fresh focus that brings the keyboard up, so let go first.
    const type = () => { input.blur(); input.readOnly = false; input.focus(); };
    input.readOnly = true;
    input.addEventListener("click", () => {
      if (!input.readOnly) return;
      if ($("[data-type]", chips)) { type(); return; }
      fresh();                                     // over an answer too: you came to ask the next thing
      const b = el("button", { type: "button", textContent: "Type it" });
      b.dataset.type = "";
      b.addEventListener("click", type);
      chips.append(b);
    });
    input.addEventListener("blur", () => { input.readOnly = true; });
  }
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const raw = input.value;
    if (!raw.trim()) return;
    run(raw);
    input.value = "";
    quiet();
    if (coarse.matches) input.blur();
  });
  back.addEventListener("click", () => run("undo"));
  document.addEventListener("click", (e) => {
    const b = e.target.closest?.("[data-ask]");
    if (b) {
      const t = b.dataset.try && cut.list.find((x) => TOKEN[b.dataset.try].test(x));
      if (t) { change([], [t], ""); return; }
      run(b.dataset.ask);
      return;
    }
    const a = e.target.closest?.('a[href^="#"]');
    if (a && !e.defaultPrevented && !e.metaKey && !e.ctrlKey) { e.preventDefault(); if (!jump(a.hash.slice(1) || "top")) run(`show me ${a.textContent}`); return; }
    if (!panel.hidden && !e.target.closest?.("[data-dock]")) close();
  });
  for (const b of $$("[data-snip]")) b.addEventListener("click", () => {
    const n = $$("[data-pause]:not([hidden])", main).indexOf(b.closest("[data-pause]")) + 1;
    const left = page.items.filter((i) => i.pause).length;
    change([left === 1 ? "no-pauses" : `gap-${n}`], [], "");
  });
  addEventListener("keydown", (e) => {
    const typing = e.target.closest?.("input,textarea,select,[contenteditable]");
    if (e.key === "/" && !typing && !e.metaKey && !e.ctrlKey && !e.altKey) { e.preventDefault(); input.readOnly = false; input.focus(); }
    else if (e.key === "Escape" && !panel.hidden) { close(); input.blur(); }
    else if (e.key.toLowerCase() === "z" && (e.metaKey || e.ctrlKey) && (!typing || !input.value) && (e.shiftKey ? cut.next : cut.past).length) { e.preventDefault(); run(e.shiftKey ? "redo" : "undo"); }
  });
  // It gets out of the way once you move on.
  addEventListener("scroll", () => { if (!panel.hidden && Math.abs(scrollY - opened) > innerHeight * 0.45 && document.activeElement !== input) close(); }, { passive: true });
  onCut(() => {
    opened = scrollY;
    back.hidden = !cut.past.length;
    for (const b of $$("[data-try]")) b.setAttribute("aria-pressed", String(cut.list.some((t) => TOKEN[b.dataset.try].test(t))));
  });
}
