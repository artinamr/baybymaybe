import { FAQ, LINKS, MINUTES, PLANS, PRICE, PRICE_SMALL, PRICE_SMALL_SHORT, REQUIRES, SUPPORT, TRY, usd } from "../content/site.mjs";
import { CAPTIONS, CUTS, END, FOCUS, SAID } from "../content/reel.mjs";
import { CARD, plan, strip } from "../content/card.mjs";
import { at } from "../content/cast.mjs";
import { FIRST, KINDS, REST } from "../content/kinds.mjs";
import { IC, both, esc, footer, getButton, rider, tied, top, words } from "./parts.mjs";

const h2 = (long, short, id = "") => `<h2 class="h2" data-h${id ? ` id="${id}"` : ""} data-short="${tied(short)}">${words(long)}</h2>`;
/** The empty space between two parts. On the page's timeline it is a pause, and pauses can be cut. */
const pause = `<div class="pause" data-pause aria-hidden="true"></div>`;
/** One picture out of a sheet. */
const pic = (sheet, i, more = "", css = "") => `<i class="s-${sheet}${more}" style="background-position:${at(sheet, i)}${css}"></i>`;
const img = (file, w, h, alt, more = "") => `<img src="{{base}}img/${file}.webp" width="${w}" height="${h}" loading="lazy" decoding="async" alt="${esc(alt)}"${more}>`;

// ---- the app's own editor screen, with the reel running in it --------------------------------
// The still is the app's screen (public/img/editor.webp, 940 x 2036). Its preview, ruler,
// clips and captions are laid back over it at the same places and scale (140.2 px a second)
// so they can run. Shot images come from the reel itself.
const mmss = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
const cell = (i, w, h) => {
  // position of shot i in the 4 x 4 sheet as a background, trimmed around FOCUS
  const c = i % 4, r = Math.floor(i / 4);
  const sheetW = (h * 512 * 4) / 288, frameW = sheetW / 4;
  const room = Math.max(0, frameW - w);
  const left = c * frameW + Math.min(room, Math.max(0, FOCUS[i] * frameW - w / 2));
  return { size: sheetW, x: -left, y: -r * h };
};
const timeline = () => {
  const S = 140.2, H = 147;
  const ruler = Array.from({ length: 30 }, (_, s) => `<i style="--x:${(s * S).toFixed(1)}">${mmss(s)}</i>`).join("");
  const clips = CUTS.slice(0, -1).map((a, i) => {
    const w = (CUTS[i + 1] - a) * S - 3;
    const b = cell(i, w, H);
    return `<b style="--x:${(a * S).toFixed(1)};--w:${w.toFixed(1)};--bw:${b.size.toFixed(1)};--bx:${b.x.toFixed(1)};--by:${b.y.toFixed(1)}"></b>`;
  }).join("");
  const caps = CAPTIONS.map(([t], i) => `<s style="--x:${(t * S).toFixed(1)};--w:${(((CAPTIONS[i + 1]?.[0] ?? END) - t) * S - 5).toFixed(1)}"></s>`).join("");
  return `<div class="tl" data-tl aria-hidden="true"><div class="tl-run">${ruler}${clips}<em style="--y:276">Overlay</em><em style="--y:388">Audio</em>${caps}</div><div class="tl-head"></div></div>`;
};
/** The phone. It is the editor at the top of the page, and the thing the film runs through. */
const phone = () => `<div class="phone" data-phone>
      <div class="screen">
        <img src="{{base}}img/editor.webp" srcset="{{base}}img/editor-640.webp 640w, {{base}}img/editor.webp 940w" sizes="(min-width: 900px) min(24vw, 38svh), 62vw" width="940" height="2036" fetchpriority="high" alt="Cobble’s editor on an iPhone, with Peter’s reel on the timeline and a box that says Ask Cobble to edit." decoding="async">
        <video class="live-reel" muted playsinline preload="none" poster="{{base}}img/reel-small.webp" width="720" height="1280" aria-hidden="true" tabindex="-1" data-src="{{base}}video/reel-small.mp4"></video>
        <button type="button" class="dev-play js-only" data-dev-play aria-label="Play the reel">${IC.play}${IC.pause}</button>
        <button type="button" class="dev-ask js-only" data-dev-ask tabindex="-1" aria-hidden="true"></button>
        ${timeline()}
        <div class="work" data-work aria-hidden="true"><p class="work-n"><span><b data-work-n>20</b> clips to go</span><span>1 clip to go</span><span>Your first cut is ready</span></p><p class="work-t" data-work-t>0:00</p><p class="work-s" data-work-s></p></div>
      </div>
    </div>`;

// ---- how it works: one shot -----------------------------------------------------------------
const BEATS = [
  ["Put it all in.", "Put it all in.", "Good clips, bad clips, every retake. These are the 20 Peter filmed for one reel.", "Peter put in 20 clips."],
  ["Fluff~a~line? Say~it~again.", "Fluffed~it? Go~again.", "Peter said this one six times. Cobble listens to every try and keeps the best.", "Six tries in, the best one out."],
  ["Dead~air, gone.", "Dead~air, gone.", "The pauses and stumbles drop out. What you meant to say plays in full.", "The pauses go. Your words stay."],
  ["The~captions go~on.", "Captions, on.", "Big or small, high or low, one word or five. The way you like them.", "The way you like them."],
  ["29~seconds. Done.", "29~seconds. Done.", "20 clips in, 5 minutes of editing, one reel out. Now change anything you like.", "20 clips. 5 minutes. One reel."],
];
const how = () => `<div class="how" id="how" data-clip="How it works" data-fixed="13">
    <h2 class="sr">How it works</h2>
    <div class="pin">
      <ol class="beats">
        ${BEATS.map(([a, b, c, d], i) => `<li class="beat" data-beat="${i}"><h3 class="h2" data-h data-short="${tied(b)}">${words(a)}</h3><p class="p" ${both(c, d)}</p></li>`).join("\n        ")}
      </ol>
      <figure class="gate">
        <video class="reel-v" muted playsinline controls preload="none" poster="{{base}}img/reel-small.webp" data-poster="{{base}}img/reel.webp" width="720" height="1280" src="{{base}}video/reel.mp4" aria-label="Peter’s reel, 29 seconds, edited in Cobble. It has captions and no sound."></video>
        <button type="button" class="again" data-again hidden>${IC.play}${IC.pause}${IC.again}<span></span></button>
        <figcaption class="sr">What he says: ${esc(SAID)}</figcaption>
      </figure>
    </div>
  </div>`;

// ---- your style ------------------------------------------------------------------------------
const pick = (key, label) => `<span class="pick" role="button" tabindex="0" data-pick="${key}">${label}</span>`;
const style = () => `<section class="sec" id="style" data-clip="Your style" data-fixed="4" aria-labelledby="style-h">
    <div class="wrap two two-r">
      <div class="col">
        ${h2("Your style, not~a~template.", "Your style.", "style-h")}
        <p class="p lead" ${both("Tell Cobble once how you like your videos, and every first cut follows it. <span class=\"js-only\">Tap the underlined words and watch the cut change.</span>", "Say it once. Every first cut follows it.")}</p>
        <div class="card">
          <p class="card-n">Your style card</p>
          <p class="card-t" data-same>You cut at a ${pick("pace", "steady pace")}, about every <span data-out="pace">three seconds</span>. You keep your captions short, about ${pick("words", "three words")} at a time, ${pick("case", "in capitals")}, ${pick("place", "a little below the middle")}. You cut the dead air but ${pick("air", "leave a little room to breathe")} around your words.</p>
          <button type="button" class="btn btn-2 btn-s js-only" data-style-same>${IC.snip}<span>Cut this page the same way</span></button>
        </div>
      </div>
      <div class="look" data-style-view>
        <div class="look-v" aria-hidden="true">${pic("style", 0, " look-i")}<p class="look-c"><span>THIS IS WHAT</span></p></div>
        <div class="look-tl" aria-hidden="true"><div class="look-run">${strip(plan({ pace: CARD.pace[0][1], words: CARD.words[0][1], air: CARD.air[0][1] }))}</div><i class="look-head"></i></div>
        <button type="button" class="link js-only" data-style-play>${IC.again}<span>Play it again</span></button>
      </div>
    </div>
  </section>`;

// ---- just ask ---------------------------------------------------------------------------------------
const ask = () => `<section class="sec" id="ask" data-clip="Just ask" data-fixed="4" aria-labelledby="ask-h">
    <div class="wrap two two-l">
      <div class="col">
        ${h2("Want it different? Just ask.", "Just ask.", "ask-h")}
        <p class="p lead" ${both("Type it or say it, in your own words. Cobble makes the change and can tell you why. Don’t like it? Undo that one and keep the rest.", "Say it in your own words. Undo what you don’t like.")}</p>
        <div class="on-page js-only">
          <p class="p" ${both("Try it here. This page is cut like a video, so you can ask it for changes too:", "Try it on this page:")}</p>
          <ul class="tryit" data-same>
            ${TRY.map(([t, id]) => `<li><button type="button" data-ask="${esc(t)}" data-try="${id}"><span>${esc(t)}</span><i>${IC.send}</i></button></li>`).join("\n            ")}
          </ul>
        </div>
      </div>
      <figure class="shot">
        <div class="shot-f">${img("app-ask", 940, 2042, "The app. You ask: Make the opening punchier. Cobble answers: Cut the slow lead-in so it opens on your first line, and added a quick zoom on it.")}</div>
      </figure>
    </div>
  </section>`;

// ---- what it makes -----------------------------------------------------------------------------------------
// Three kinds of video, and the way each one is cut: the row of clips, and what they are cut to.
const strips = (id) => {
  const { clips } = KINDS[id], all = clips.reduce((a, b) => a + b);
  return `<div class="k-row">${clips.map((n, i) => `<b style="flex:${n}">${pic("strips", FIRST[id] + i).repeat(Math.ceil((n / all) * 9))}</b>`).join("")}</div>`;
};
const caps = (words, all) => `<div class="k-row k-caps">${words.map(([from], i) => `<s style="flex:${(words[i + 1]?.[0] ?? all) - from}"></s>`).join("")}</div>`;
const wave = (n) => `<div class="k-wave">${Array.from({ length: n }, (_, i) => `<s style="height:${Math.round(24 + 76 * Math.abs(Math.sin(i * 1.7) * Math.cos(i * 0.63 + 1)))}%"></s>`).join("")}</div>`;
const THREE = [
  { id: "talk", name: "Talk", text: "You and the camera. It keeps your best try of each line, cuts the pauses and adds captions.", short: "Best tries, no pauses, captions on.", under: caps(KINDS.talk.words, 149) },
  { id: "voice", name: "Voiceover", text: "Record your voice or bring a recording. Your clips go over it where they fit the words.", short: "Your voice, with your clips over it.", under: wave(56) },
  { id: "song", name: "Montage", text: "Trips, training, days out. Pick the song and it cuts your clips on the beat.", short: "Your clips, cut on the beat.", under: `<div class="k-beats">${"<s></s>".repeat(20)}</div>` },
];
const kinds = () => `<section class="sec" id="kinds" data-clip="What it makes" data-fixed="6" aria-labelledby="kinds-h">
    <div class="wrap">
      ${h2("Talk, voiceover or montage.", "Three kinds of video.", "kinds-h")}
      <p class="p lead lead-w" ${both("Cobble works out which one you filmed and cuts it that way. Each kind has its own style card.", "It works out which one you filmed.")}</p>
      <div class="kinds" role="group" aria-labelledby="kinds-h">
        ${THREE.map((k) => `<article class="kind" data-kind="${k.id}">
          <div class="kind-v plays" aria-hidden="true">${img(k.id, 528, 296, "")}<video muted playsinline preload="none" width="528" height="296" tabindex="-1" data-src="{{base}}video/${k.id}.mp4"></video>${k.id in REST ? `<p class="kind-c"><span>${KINDS[k.id].words[REST[k.id]][1]}</span></p>` : ""}</div>
          <div class="kind-t" aria-hidden="true">${strips(k.id)}${k.under}<i class="kind-h"></i></div>
          <h3 class="h3">${k.name}</h3>
          <p class="p" ${both(k.text, k.short)}</p>
        </article>`).join("\n        ")}
      </div>
    </div>
  </section>`;

// ---- the editor --------------------------------------------------------------------------------------------
const SCREENS = [
  { img: "app-ready", y: 53, name: "Open your first cut", text: "It tells you what it did: how long it was, how long it is now, and what it took out.", alt: "The app: Your first cut is ready. 0:44 to 0:37. 4 stumbles cut, captions on." },
  { img: "app-edit", y: 96.5, name: "Move things around", text: "Trim, reorder and add your own b-roll, music and text on a real timeline.", alt: "The app’s editor: the video, a timeline with clips and captions, and tools for media, audio, text, overlays and size." },
  { img: "app-captions", y: 96.5, name: "Fix the captions", text: "They come from what you said. Change a word, the size or the place.", alt: "The app’s caption tools: Add text, Auto captions, Transcript and Captions." },
  { img: "app-export", y: 89, name: "Export it", text: "Up to 4K at 60 frames a second, straight to your Photos. Then post it wherever you like.", alt: "The app’s export screen: 4K, 30 frames a second, about 222.1 MB, saved to Photos when it is done." },
];
const editor = () => `<section class="sec sec-dark" id="editor" data-clip="The editor" data-fixed="5" aria-labelledby="editor-h">
    <div class="slab"><div class="wrap two two-r ed">
      <div class="col">
        ${h2("Take over any time.", "Take over any time.", "editor-h")}
        <p class="p lead" ${both("Under the AI there’s a full editor. Change anything by hand, as much as you want, on Free too.", "There’s a full editor in there. Free too.")}</p>
      </div>
      <figure class="shot shot-r" data-screens>
        <div class="shot-f">${SCREENS.map((s, i) => img(s.img, 940, 2042, s.alt, `${i ? "" : " data-on"} style="--y:${s.y}%"`)).join("")}</div>
      </figure>
      <ul class="tabs" data-tabs>
        ${SCREENS.map((s, i) => `<li><button type="button" data-tab="${i}"${i ? "" : ' aria-current="true"'}><b>${s.name}</b><span data-same>${s.text}</span></button></li>`).join("\n        ")}
      </ul>
    </div></div>
  </section>`;

// ---- price -----------------------------------------------------------------------------------------------
const price = () => `<section class="sec" id="price" data-clip="Price" data-fixed="5" aria-labelledby="price-h">
    <div class="wrap beside">
      <div class="col">
        ${h2(`Free for ${PRICE.freeVideos} videos a month.`, `${PRICE.freeVideos} a month, free.`, "price-h")}
        <p class="p lead" ${both(`Post more than that? Pro makes ${PRICE.proVideos} a month for ${usd(PRICE.pro)}. Work out what it gives you back.`, `Pro makes ${PRICE.proVideos}, for ${usd(PRICE.pro)}.`)}</p>
      </div>
      <div class="price-b">
        <div class="calc" data-calc hidden>
          <div class="field"><label for="n">Videos you make a month</label><output for="n" data-n>8</output><input id="n" type="range" min="1" max="${PRICE.proVideos}" value="8" step="1"></div>
          <div class="field"><label for="m">Time each one takes to edit</label><output for="m" data-m>1 h</output><input id="m" type="range" min="10" max="180" value="60" step="5"></div>
          <p class="back" role="status"><b data-back>7 h 20 min</b> <span>back, every month</span></p>
          <div class="calc-b"><div class="bars" aria-hidden="true"><p><span>By hand</span><i data-bar="now"></i><b data-now-h>8 h</b></p><p><span>Cobble</span><i data-bar="then"></i><b data-then-h>40 min</b></p></div>
          <p class="small" data-same>At ${MINUTES} minutes each, like Peter’s reel.</p></div>
        </div>
        <div class="plans">
          ${PLANS.map((p) => `<article class="plan" data-plan="${p.id}">
            <h3 class="h3">${p.name}</h3>
            <p class="cost"><b>${p.price}</b> <span>${p.note}</span></p>
            <ul>${p.points.map((x) => `<li>${IC.check}${esc(x)}</li>`).join("")}</ul>
            <p class="this" data-this="${p.id}" hidden></p>
          </article>`).join("\n          ")}
        </div>
      </div>
      <p class="small" ${both(esc(PRICE_SMALL), PRICE_SMALL_SHORT)}</p>
    </div>
  </section>`;

// ---- privacy ------------------------------------------------------------------------------------------------
const STAYS = ["Your videos and your camera roll", "Your projects", "The listening: it hears your clips on the phone itself"];
const GOES = ["What you ask for", "The words in your clips, as text", "A few small still frames"];
const privacy = () => `<section class="sec" id="privacy" data-clip="Privacy" data-fixed="3" aria-labelledby="privacy-h">
    <div class="wrap">
      ${h2("Your videos stay on~your~phone.", "Your videos stay yours.", "privacy-h")}
      <p class="p lead lead-w" ${both("The AI only needs the words and a few small stills. Nothing goes to it until you turn it on.", "The AI gets words and a few stills.")}</p>
      <div class="priv">
        <div class="priv-a">
          <h3 class="h3">On your phone</h3>
          <ul class="ticks" data-same>${STAYS.map((x) => `<li>${IC.check}${esc(x)}</li>`).join("")}</ul>
          <div class="priv-w" aria-hidden="true">${[20, 10, 18, 0, 27, 2, 22].map((i) => pic("cast", i)).join("")}</div>
        </div>
        <div class="priv-b">
          <h3 class="h3">To the AI, when it’s on</h3>
          <ul class="ticks" data-same>${GOES.map((x) => `<li>${IC.send}${esc(x)}</li>`).join("")}</ul>
          <div class="priv-s" aria-hidden="true"><p>“Make the opening punchier”</p>${[1, 16, 12].map((i) => pic("cast", i)).join("")}</div>
        </div>
      </div>
      <p class="small priv-n" ${both(`The AI is Anthropic’s Claude. What goes to it isn’t used to train it. Turn it off in Settings and Cobble is still a full editor. <a href="{{base}}privacy">Read the privacy page</a>`, `The AI is Anthropic’s Claude. You can turn it off. <a href="{{base}}privacy">Read the privacy page</a>`)}</p>
    </div>
  </section>`;

// ---- sid and peter --------------------------------------------------------------------------------------------
// Their own teaser: two phones on a desk, one with Sid in it and one with Peter.
const US = "We’ve never met (irl), but we’re building a startup together. One week ago we both killed our startups for this. Mine worked, and his had 23 customers. We shut them down anyway, to build something that we couldn’t stop thinking about.";
const people = () => `<section class="sec" id="people" data-clip="Sid and Peter" data-fixed="8" aria-labelledby="people-h">
    <div class="wrap duo">
      <div class="col">
        ${h2("Made by two people who post.", "Made by two people who post.", "people-h")}
        <div class="far">
          <figure class="who who-a">${img("sid", 360, 360, "Sid")}<figcaption><a href="${LINKS.sid}" rel="noopener">Sid</a></figcaption></figure>
          <p class="km" aria-hidden="true"><span>11,000 km</span></p>
          <figure class="who who-b">${img("peter", 360, 360, "Peter, holding a banana like a phone")}<figcaption><a href="${LINKS.peter}" rel="noopener">Peter</a></figcaption></figure>
        </div>
      </div>
      <figure class="us">
        <div class="us-v plays" data-us>${img("us", 716, 676, "")}<video muted playsinline preload="none" width="716" height="676" tabindex="-1" aria-hidden="true" data-src="{{base}}video/us.mp4"></video><button type="button" class="again js-only" data-is="play">${IC.play}${IC.pause}${IC.again}<span>Play our teaser</span></button></div>
        <figcaption class="small">Our teaser, from before we said what it was.</figcaption>
        <p class="sr">Two phones on a desk, one with Sid in it and one with Peter. The words on them say: ${US}</p>
      </figure>
      <div class="story">
        <p class="p" ${both("We’re Sid and Peter, 11,000 kilometers apart. When we each shut down a startup to build this one, we had never met in person.", "We’re Sid and Peter, 11,000 kilometers apart, building Cobble together.")}</p>
        <p class="p" ${both("We’ve been making videos for a couple of years. We’re building Cobble so that nobody has to spend the evening on a timeline.", "It’s so nobody has to spend the evening on a timeline.")}</p>
        <p class="p" data-same>Follow along: <a href="${LINKS.instagram}" rel="noopener">@_trycobble</a> on Instagram, <a href="${LINKS.x}" rel="noopener">@cobble_vid</a> on X.</p>
      </div>
    </div>
  </section>`;

// ---- questions ---------------------------------------------------------------------------------------------------
const questions = () => `<section class="sec" id="questions" data-clip="Questions" data-fixed="6" aria-labelledby="q-h">
    <div class="wrap qs">
      <div class="col">
        ${h2("Questions.", "Questions.", "q-h")}
        <p class="p lead" data-same>Something else? Email <a href="mailto:${SUPPORT}">${SUPPORT}</a>. It goes to Peter.</p>
        <button type="button" class="link js-only" data-ask-here>${IC.send}<span data-same>Or ask it here</span></button>
      </div>
      <div class="faq" data-same>
        ${FAQ.map((f) => `<details id="q-${f.id}" name="q"><summary><span>${esc(f.q)}</span>${IC.crack}</summary><p class="p">${esc(f.a)}</p></details>`).join("\n        ")}
      </div>
    </div>
  </section>`;

// ---- the end ---------------------------------------------------------------------------------------------------------
const end = () => `<section class="sec end" id="end" data-clip="The end" data-fixed="3" aria-labelledby="end-h">
    <div class="wrap end-g">
      <div class="col">
        ${h2("Your clips are already on your phone.", "Go get your clips.", "end-h")}
        <p class="p lead" data-same>Your next reel is ${MINUTES} minutes away. Free to start, on ${REQUIRES}.</p>
        <div class="get">${getButton()}</div>
      </div>
      <figure class="scan" aria-hidden="true"><div class="scan-c">{{qr}}</div><figcaption>Point your iPhone here</figcaption></figure>
    </div>
  </section>`;

// ---- the 15 second cut --------------------------------------------------------------------------------------------------
const fifteen = () => `<section class="sec short" id="short" data-clip="15 seconds" data-fixed="6.5" aria-labelledby="short-h" hidden>
    <div class="wrap short-g">
      <div>
        <h2 class="h1" data-h id="short-h" role="heading" aria-level="1">${words("Film it. Cobble edits it.")}</h2>
        <ol class="three" data-same>
          <li><b>Pick</b> the clips you filmed.</li>
          <li><b>Cobble cuts</b> them the way you like.</li>
          <li><b>Ask</b> for any change, in plain words.</li>
        </ol>
        <p class="p" data-same>Free for ${PRICE.freeVideos} videos a month. Your videos stay on your phone.</p>
        <div class="get">${getButton()}<p class="note">${REQUIRES}</p></div>
      </div>
      <img class="short-reel" src="{{base}}img/reel.webp" width="720" height="1280" loading="lazy" decoding="async" alt="The finished reel, on a phone.">
    </div>
  </section>`;

// ---- the dock -----------------------------------------------------------------------------------------------------------------
const dock = () => `<div class="dock" data-dock role="region" aria-label="Edit this page" hidden>
  <div class="panel" data-panel hidden>
    <div class="result" data-result role="status" aria-live="polite"></div>
    <div class="chips" data-chips></div>
    <p class="honest">A small script on this page. Nothing you type leaves it.</p>
  </div>
  <div class="dock-row">
    <button type="button" class="round" data-play aria-label="Play this page" aria-pressed="false">${IC.play}${IC.pause}</button>
    <p class="tc" aria-hidden="true"><span data-now>0:00</span><i>/</i><span data-total>0:00</span></p>
    <div class="track" data-track role="group" aria-label="This page as a timeline"><div class="clips" data-clips></div><div class="head" data-head aria-hidden="true"><span class="rider" data-rider data-mood="happy">${rider()}</span></div><p class="tip" data-tip aria-hidden="true" hidden><span></span><time></time></p></div>
    <button type="button" class="round" data-undo aria-label="Undo the last change to this page" hidden>${IC.undo}</button>
    <form class="ask" data-form autocomplete="off">
      <label class="sr" for="q">Ask Cobble to edit this page</label>
      <input id="q" name="q" type="text" placeholder="Ask Cobble to edit this page…" data-small="Ask for an edit" maxlength="120" enterkeyhint="send" autocapitalize="sentences" spellcheck="false">
      <button type="submit" class="send" aria-label="Ask" disabled>${IC.send}</button>
    </form>
  </div>
</div>
<div class="sweep" data-sweep aria-hidden="true"></div>`;

const credit = `<p class="credit">Every clip and still here is Sid’s, Peter’s or Cobble’s own. The reel in the phone is Peter’s, edited in Cobble. The style preview and the three kinds are samples, cut for this page.</p>`;

// On a phone the device starts where the words end. Measured before the first picture is drawn.
const FIT = `(function(){var t=document.querySelector(".intro-t");document.documentElement.style.setProperty("--hero-h",t.offsetTop+t.offsetHeight+18+"px")})()`;

export const homeBody = () => `${top(true)}
<main id="main">
  <div class="reel" id="top">
    <div class="stage" data-stage>
      <div class="lane" aria-hidden="true"><div class="ruler"></div></div>
      ${phone()}
      <canvas data-gl aria-hidden="true"></canvas>
      <div class="bezel" data-bezel aria-hidden="true"></div>
    </div>
    <div class="flow">
    <section class="intro" data-clip="Intro" data-fixed="3" aria-labelledby="h1">
      <div class="intro-t">
        <h1 class="h1" id="h1" data-h data-short="Film it.|Cobble|edits it."><span class="ln">Film it. </span><span class="ln">Cobble </span><span class="ln">edits it.</span></h1>
        <p class="p lede" ${both(`Pick your clips. Five minutes later you have a reel, cut in your style. Want a change? Just ask.`, "Pick your clips. Get a reel in 5 minutes. Ask for changes.")}</p>
        <div class="get">
          ${getButton()}
          <p class="note" data-same>Free to start. <br>${REQUIRES}.</p>
        </div>
      </div>
    </section>
    <script>${FIT}</script>
    ${how()}
    </div>
  </div>
  ${[style(), ask(), kinds(), editor(), price(), privacy(), people(), questions(), end()].map((s) => pause + "\n  " + s).join("\n  ")}
  ${fifteen()}
</main>
${footer(credit)}
${dock()}`;
