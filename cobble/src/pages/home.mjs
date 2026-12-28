import { FAQ, LINKS, PLANS, PRICE_SMALL, PRICE_SMALL_SHORT, REQUIRES } from "../content/site.mjs";
import { CAPTIONS, CUTS, END, FEED, FOCUS, SAID } from "../content/reel.mjs";
import { CARD, plan, strip } from "../content/card.mjs";
import { IC, both, esc, footer, getButton, rider, top, words } from "./parts.mjs";

const h2 = (long, short, id = "") => `<h2 class="h2" data-h${id ? ` id="${id}"` : ""} data-short="${esc(short)}">${words(long)}</h2>`;
const pause = `<div class="pause" data-pause><button type="button" class="snip" data-snip><span class="snip-ic">${IC.snip}</span><span class="snip-t">1.2 s of nothing</span></button></div>`;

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
const phone = () => {
  const S = 140.2, H = 147;
  const ruler = Array.from({ length: 30 }, (_, s) => `<i style="--x:${(s * S).toFixed(1)}">${mmss(s)}</i>`).join("");
  const clips = CUTS.slice(0, -1).map((a, i) => {
    const w = (CUTS[i + 1] - a) * S - 3;
    const b = cell(i, w, H);
    return `<b style="--x:${(a * S).toFixed(1)};--w:${w.toFixed(1)};--bw:${b.size.toFixed(1)};--bx:${b.x.toFixed(1)};--by:${b.y.toFixed(1)}"></b>`;
  }).join("");
  const caps = CAPTIONS.map(([t], i) => `<s style="--x:${(t * S).toFixed(1)};--w:${(((CAPTIONS[i + 1]?.[0] ?? END) - t) * S - 5).toFixed(1)}"></s>`).join("");
  return `<div class="device" data-device>
      <div class="screen">
        <img src="{{base}}img/editor.webp" srcset="{{base}}img/editor-640.webp 640w, {{base}}img/editor.webp 940w" sizes="(min-width: 900px) min(23.5vw, 40svh, 460px), min(74vw, 340px)" width="940" height="2036" fetchpriority="high" alt="Cobble’s editor on an iPhone, with Peter’s reel on the timeline and a box that says Ask Cobble to edit." decoding="async">
        <video class="live-reel" muted playsinline preload="none" poster="{{base}}img/reel.webp" width="720" height="1280" aria-hidden="true" tabindex="-1" data-src="{{base}}video/reel-small.mp4"></video>
        <button type="button" class="dev-play js-only" data-dev-play aria-label="Play the reel">${IC.play}${IC.pause}</button>
        <button type="button" class="dev-ask js-only" data-dev-ask tabindex="-1" aria-hidden="true"></button>
        <div class="tl" data-tl aria-hidden="true"><div class="tl-run">${ruler}${clips}<em style="--y:276">Overlay</em><em style="--y:388">Audio</em>${caps}</div><div class="tl-head"></div></div>
      </div>
    </div>`;
};

// ---- how it works -------------------------------------------------------------------------------
// The same four clips twice: as he filmed them, with the pauses in, and as they are in the reel.
const RAW = [[0, 24], [1, 15], [2, 30], [3, 12]].map(([c, w]) => `<b style="flex:${w};background-position:${(c % 5) * 25}% ${(Math.floor(c / 5) * 100) / 3}%"></b>`).join("<i></i>");
const KEPT = [0, 1, 2, 3].map((j) => `<b style="flex:${((CUTS[j + 1] - CUTS[j]) * 10).toFixed(1)};background-position:${((j % 4) * 100) / 3}% ${(Math.floor(j / 4) * 100) / 3}%"></b>`).join("");
const BEATS = [
  ["Pick the clips you filmed.", "Pick your clips.", "20 clips went in for this reel.", "20 went in.", `<img class="well-img" src="{{base}}img/clips.webp" width="1260" height="736" loading="lazy" alt="Stills from the 20 clips Peter filmed for one reel.">`],
  ["It cuts the pauses.", "The pauses go.", "What you said stays. The nothing in between goes.", "The nothing goes.", `<div class="before" role="img" aria-label="Four clips with gaps between them, and the same four with the gaps cut out."><div>${RAW}</div><div>${KEPT}</div></div>`],
  ["It keeps the best try of each line.", "The best try stays.", "He said this one six times. Five are gone.", "Six tries, one kept.", `<ul class="tries">${FEED.filter((f) => f.say).map((f) => `<li${f.good ? ' class="good"' : ""}>${f.good ? esc(f.say) : `<s>${esc(f.say)}</s>`}</li>`).join("")}</ul>`],
  ["It captions them the way you like.", "Your captions.", "How big, where, and how many words at a time.", "Your size, your place.", `<img class="well-img" src="{{base}}img/shots.webp" width="2048" height="1152" loading="lazy" alt="The 16 shots that are left, with their captions.">`],
  ["That’s your first cut.", "First cut, done.", "20 clips in, 5 minutes of editing, 29 seconds out.", "20 clips in. 5 minutes. 29 seconds out.", ""],
];
const how = () => `<div class="how" id="how" data-clip="How it works" data-brief="How" data-fixed="13">
    <h2 class="sr">How it works</h2>
    <div class="pin">
      <ol class="beats">
        ${BEATS.map(([a, b, c, d, media], i) => `<li class="beat${i === BEATS.length - 1 ? " beat-reel" : ""}" data-beat="${i}">
          <div class="beat-t"><h3 class="h2" data-h data-short="${esc(b)}">${words(a)}</h3><p class="p" ${both(c, d)}</p></div>
          ${media ? `<div class="well">${media}</div>` : ""}
        </li>`).join("\n        ")}
      </ol>
      <div class="cut" aria-hidden="true"></div><div class="cut" aria-hidden="true"></div>
      <div class="nums" aria-hidden="true"><b class="n-out">0:00</b><b class="n-in">20 clips</b></div>
      <div class="says" aria-hidden="true">${FEED.map((f, i) => `<span data-say="${i}"${f.good ? ' class="good"' : ""}>${f.say ? esc(f.say) : f.t ? `<time>${f.t}</time>` : ""}</span>`).join("")}</div>
      <figure class="gate">
        <video class="reel-v" muted playsinline controls preload="none" poster="{{base}}img/reel.webp" width="720" height="1280" src="{{base}}video/reel.mp4" aria-label="Peter’s reel, 29 seconds, edited in Cobble. It has captions and no sound."></video>
        <button type="button" class="again" data-again hidden>${IC.play}${IC.pause}${IC.again}<span></span></button>
        <figcaption class="sr">What he says: ${esc(SAID)}</figcaption>
      </figure>
    </div>
  </div>`;

// ---- the style card --------------------------------------------------------------------------------
const pick = (key, label) => `<span class="pick" role="button" tabindex="0" data-pick="${key}">${label}</span>`;
const style = () => `<section class="sec" id="style" data-clip="Your style" data-brief="Style" data-fixed="4" aria-labelledby="style-h">
    <div class="wrap">
      ${h2("It cuts the way you do.", "Your cuts, not ours.", "style-h")}
      <p class="p lead" ${both("Every first cut follows your style card. This is an example of one. <span class=\"js-only\">Tap the underlined words to make it yours.</span>", "Every first cut follows your style card. Tap to change it.")}</p>
      <div class="card">
        <p class="card-t" data-same>You cut at a ${pick("pace", "steady pace")}, about every <span data-out="pace">three seconds</span>. You keep your captions short, about ${pick("words", "three words")} at a time, ${pick("case", "in capitals")}, ${pick("place", "a little below the middle")}. You cut the dead air but ${pick("air", "leave a little room to breathe")} around your words.</p>
        <div class="card-v" data-style-view>
          <div class="sv" aria-hidden="true"><div class="sv-strip"><div class="sv-img"></div></div><p class="sv-cap"><span>MOST OF MY</span></p><div class="sv-tl"><div class="sv-run">${strip(plan({ pace: CARD.pace[0][1], words: CARD.words[0][1], air: CARD.air[0][1] }))}</div><i class="sv-head"></i></div></div>
          <button type="button" class="link js-only" data-style-play>${IC.again}<span>Play it again</span></button>
        </div>
        <button type="button" class="btn btn-2 js-only" data-style-same>${IC.snip}<span>Cut this page the same way</span></button>
      </div>
      <p class="small" data-same>The card starts as the example in the app. The clips are Peter’s. The cut is yours.</p>
    </div>
  </section>`;

// ---- just ask ---------------------------------------------------------------------------------------
export const TRY = [
  ["Cut the pauses", "pauses"],
  ["Make the captions bigger", "captions"],
  ["Make it punchier", "punchier"],
  ["Put the price first", "price"],
  ["Cut it to 15 seconds", "15"],
];
const ask = () => `<section class="sec" id="ask" data-clip="Just ask" data-brief="Ask" data-fixed="4" aria-labelledby="ask-h">
    <div class="wrap">
      ${h2("Then change anything by asking.", "Then just ask.", "ask-h")}
      <p class="p lead" ${both("In the app, that edits your video. <span class=\"js-only\">Here, it edits this page. Go on, it has an undo.</span>", "The app edits your video. This edits this page.")}</p>
      <div class="pair">
        <div class="on-page js-only">
          <ul class="tryit" data-same>
            ${TRY.map(([t, id]) => `<li><button type="button" data-ask="${esc(t)}" data-try="${id}"><span>${esc(t)}</span><i>${IC.send}</i></button></li>`).join("\n            ")}
          </ul>
          <p class="cap">On this page</p>
        </div>
        <figure class="in-app">
          <img src="{{base}}img/ask.webp" width="926" height="486" loading="lazy" decoding="async" alt="In the app. You: Make the opening punchier. Cobble: Cut the slow lead-in so it opens on your first line, and added a quick zoom on it.">
          <figcaption>In the app</figcaption>
        </figure>
      </div>
      <p class="small js-only" data-same>The box below is a small script that only knows this page, and nothing you type leaves it. In the app, the AI is Anthropic’s Claude.</p>
    </div>
  </section>`;

// ---- what it won't do ---------------------------------------------------------------------------------
const WONT = [
  ["Add stock footage", "It only uses clips you filmed."],
  ["Make things up", "Nothing in your video is generated."],
  ["Post without you", "You stay in control of the edit. You decide when it’s done."],
  ["Take your videos", "They stay on your phone. When the AI is on, the spoken words and some still frames are sent to the AI model, Anthropic’s Claude. You can turn it off in Settings."],
];
const wont = () => `<section class="sec" id="wont" data-clip="What it won’t do" data-brief="Won’t" data-fixed="2" aria-labelledby="wont-h">
    <div class="wrap">
      ${h2("What it won’t do.", "Not in here.", "wont-h")}
      <ul class="wont" data-wont>
        ${WONT.map(([a, b]) => `<li><strong><span>${esc(a)}</span></strong><p class="p" data-same>${esc(b)}</p></li>`).join("\n        ")}
      </ul>
    </div>
  </section>`;

// ---- price -----------------------------------------------------------------------------------------------
const price = () => `<section class="sec" id="price" data-clip="Price" data-fixed="4" aria-labelledby="price-h">
    <div class="wrap">
      ${h2("Free for 3 videos a month.", "3 a month, free.", "price-h")}
      <div class="slide" data-slide hidden>
        <label for="n">How many videos do you make in a month?</label>
        <div class="slide-row"><input id="n" type="range" min="1" max="60" value="3" step="1"><output for="n" data-n>3</output></div>
        <div class="stones" aria-hidden="true">${"<i></i>".repeat(60)}</div>
        <p class="answer" role="status" data-answer>Free covers that. You pay nothing.</p>
      </div>
      <div class="plans">
        ${PLANS.map((p) => `<article class="plan" data-plan="${p.id}">
          <h3>${p.name}</h3>
          <p class="cost"><b>${p.price}</b> <span>${p.note}</span></p>
          <ul>${p.points.map((x) => `<li>${IC.check}${esc(x)}</li>`).join("")}</ul>
          <p class="this" data-this>This one covers you</p>
        </article>`).join("\n        ")}
      </div>
      <p class="small" ${both(esc(PRICE_SMALL), PRICE_SMALL_SHORT)}</p>
    </div>
  </section>`;

// ---- sid and peter --------------------------------------------------------------------------------------------
const people = () => `<section class="sec" id="people" data-clip="Sid and Peter" data-brief="Us" data-fixed="3" aria-labelledby="people-h">
    <div class="wrap">
      ${h2("We make reels too.", "We make reels too.", "people-h")}
      <div class="far" data-far>
        <figure class="who who-a"><img src="{{base}}img/sid.webp" width="360" height="360" loading="lazy" decoding="async" alt="Sid"><figcaption><a href="${LINKS.sid}" rel="noopener">Sid</a></figcaption></figure>
        <div class="km" aria-hidden="true"><span>11,000 km</span></div>
        <figure class="who who-b"><img src="{{base}}img/peter.webp" width="360" height="360" loading="lazy" decoding="async" alt="Peter, holding a banana like a phone"><figcaption><a href="${LINKS.peter}" rel="noopener">Peter</a></figcaption></figure>
        <div class="story">
          <p class="p" ${both("We’re Sid and Peter. Despite being based 11,000 kilometers away from each other, we’re building Cobble together.", "We’re Sid and Peter, 11,000 kilometers apart, building Cobble together.")}</p>
          <p class="p" ${both("We’ve been making content for a couple of years, and we’re building Cobble so creators don’t have to spend the evening on a timeline.", "It’s so creators don’t have to spend the evening on a timeline.")}</p>
          <p class="p" data-same>Follow along as we build it: <a href="${LINKS.instagram}" rel="noopener">@_trycobble</a> and <a href="${LINKS.x}" rel="noopener">@cobble_vid on X</a>.</p>
        </div>
      </div>
    </div>
  </section>`;

// ---- questions ---------------------------------------------------------------------------------------------------
const questions = () => `<section class="sec" id="questions" data-clip="Questions" data-brief="FAQ" data-fixed="6" aria-labelledby="q-h">
    <div class="wrap">
      ${h2("Questions.", "Questions.", "q-h")}
      <div class="faq" data-same>
        ${FAQ.map((f) => `<details id="q-${f.id}" name="q"><summary><span>${esc(f.q)}</span>${IC.crack}</summary><p class="p">${esc(f.a)}</p></details>`).join("\n        ")}
      </div>
    </div>
  </section>`;

// ---- the end ---------------------------------------------------------------------------------------------------------
const end = () => `<section class="sec end" id="end" data-clip="The end" data-brief="End" data-fixed="3" aria-labelledby="end-h">
    <div class="wrap end-g">
      <div>
        ${h2("Your clips are already on your phone.", "Go get your clips.", "end-h")}
        <p class="p lead" data-same>Free to start. ${REQUIRES}.</p>
        <div class="get">${getButton()}</div>
      </div>
      <figure class="scan" data-scan aria-hidden="true"><div class="scan-c">{{qr}}</div><figcaption>Or point your iPhone at this</figcaption></figure>
    </div>
    <div class="floor" data-floor aria-hidden="true"><p></p><div class="drop"></div></div>
  </section>`;

// ---- the 15 second cut --------------------------------------------------------------------------------------------------
const fifteen = () => `<section class="sec short" id="short" data-clip="15 seconds" data-fixed="6.5" aria-labelledby="short-h" hidden>
    <div class="wrap short-g">
      <div>
        <h2 class="h1" data-h id="short-h" role="heading" aria-level="1">${words("Edit a video in 5 minutes, in your style.")}</h2>
        <ol class="three" data-same>
          <li><b>Pick</b> the clips you filmed.</li>
          <li><b>Cobble cuts</b> them the way you like.</li>
          <li><b>Ask</b> for any change, in plain words.</li>
        </ol>
        <p class="p" data-same>Free for 3 videos a month. Your videos stay on your phone.</p>
        <div class="get">${getButton()}<div class="qr" aria-hidden="true">{{qr}}</div><p class="note">${REQUIRES}</p></div>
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
    <div class="track" data-track role="group" aria-label="This page as a timeline"><div class="clips" data-clips></div><div class="head" data-head aria-hidden="true"></div><p class="tip" data-tip aria-hidden="true" hidden><span></span><time></time></p></div>
    <button type="button" class="round" data-undo aria-label="Undo the last change to this page" hidden>${IC.undo}</button>
    <form class="ask" data-form autocomplete="off">
      <label class="sr" for="q">Ask Cobble to edit this page</label>
      <input id="q" name="q" type="text" placeholder="Ask Cobble to edit this page…" data-small="Ask for an edit" maxlength="120" enterkeyhint="send" autocapitalize="sentences" spellcheck="false">
      <button type="submit" class="send" aria-label="Ask" disabled>${IC.send}</button>
    </form>
    ${getButton("btn btn-s", '<span class="b-long">Download</span><span class="b-short">Get</span><span class="sr"> Cobble on the App Store</span>')}
  </div>
</div>
<div class="rider" data-rider data-mood="happy" aria-hidden="true" hidden>${rider()}</div>
<div class="sweep" data-sweep aria-hidden="true"></div>`;

const credit = `<p class="credit">The reel is Peter’s own, “I’m 16 and i just left school to build a startup”, edited in Cobble. The editor screen is put together from the app’s own screen and that reel. The change you see asked for in the app is from another video.</p>`;

export const homeBody = () => `${top(true)}
<main id="main">
  <div class="reel" id="top">
    <div class="stage" aria-hidden="true"><canvas data-gl></canvas></div>
    <section class="intro" data-clip="Intro" data-fixed="3" aria-labelledby="h1">
      <div class="intro-t">
        <h1 class="h1" id="h1" data-h data-short="5 minutes.|Your style."><span class="ln">Edit a video </span><span class="ln">in <span class="um" data-um="um,">5 minutes, </span></span><span class="ln">in <span class="um um-2" data-um="like,">your style.</span></span></h1>
        <p class="p lede" ${both("Pick the clips you filmed. Cobble cuts them the way you like, and you change anything by asking.", "Pick your clips. Cobble cuts them your way. Ask for changes.")}</p>
        <div class="get">
          ${getButton()}
          <div class="qr" aria-hidden="true">{{qr}}</div>
          <p class="note" data-same>Free to start. <br>${REQUIRES}.</p>
        </div>
      </div>
      ${phone()}
    </section>
    ${how()}
  </div>
  ${[style(), ask(), wont(), price(), people(), questions(), end()].map((s) => pause + "\n  " + s).join("\n  ")}
  ${fifteen()}
</main>
${footer(credit)}
${dock()}`;
