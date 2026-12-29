import { APP_STORE, CTA, LINKS } from "../content/site.mjs";

export const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

// ---- icons: outline, 1.8 at 24, round -------------------------------------------------
const icon = (d, extra = "") => `<svg class="ic" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"${extra}>${d}</svg>`;
export const IC = {
  play: icon('<path d="M8 5.5v13l10.5-6.5z"/>'),
  pause: icon('<path d="M9 6v12M15 6v12"/>'),
  send: icon('<path d="M12 19V5M6 11l6-6 6 6"/>'),
  snip: icon('<circle cx="6.5" cy="6.5" r="2.6"/><circle cx="6.5" cy="17.5" r="2.6"/><path d="M20 5 8.7 15.8M8.7 8.2 20 19"/>'),
  check: icon('<path d="m5.5 12.5 4.2 4.2 8.8-9.2"/>'),
  close: icon('<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>'),
  undo: icon('<path d="M8.5 5 4.5 9l4 4M4.5 9h9a5.5 5.5 0 0 1 0 11H9"/>'),
  again: icon('<path d="M4.5 12a7.5 7.5 0 1 0 2.4-5.5M4.5 4.5v4h4"/>'),
  crack: icon('<path d="m9 5.5 6 6.5-5 6.500"/>'),
};

// ---- the mascot: their own drawings, all moods in one svg (docs/design/assets/mascot) ----
const BODY = "M30 160 C14 160 8 150 8 135 C8 92 18 48 44 26 C64 10 92 7 112 7 C138 7 160 13 173 30 C190 54 194 100 194 135 C194 152 186 160 170 160 Z";
const K = "#2A1206";
const line = (d, w) => `<path d="${d}" stroke="${K}" stroke-width="${w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`;
const dot = (x, y, r, c = K) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${c}"/>`;
const ray = (d) => `<path d="${d}" stroke="#F65A24" stroke-width="5.5" stroke-linecap="round"/>`;
const zed = (d) => `<path d="${d}" stroke="#A39E98" stroke-width="3.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`;
const face = (w) => ({
  neutral: dot(78, 108, 10) + dot(81, 104, 3.2, "#fff") + dot(128, 108, 10) + dot(131, 104, 3.2, "#fff") + line("M92 124 Q103 134 114 124", w),
  happy: line("M66 112 Q73 102 80 112", w) + line("M120 112 Q127 102 134 112", w) + `<path d="M93 119 Q103 132 113 119 Z" fill="${K}" stroke="${K}" stroke-width="3" stroke-linejoin="round"/>`,
  focused: dot(80, 115, 9) + dot(82.5, 117.5, 2.6, "#fff") + dot(128, 115, 9) + dot(130.5, 117.5, 2.6, "#fff") + line("M98 132 Q104 134 110 132", w),
  wow:
    `<g fill="none" stroke="${K}" stroke-width="4.5"><circle cx="78" cy="106" r="10"/><circle cx="126" cy="106" r="10"/></g>` +
    dot(78, 106, 5) + dot(126, 106, 5) + `<ellipse cx="102" cy="131" rx="5.5" ry="7" fill="${K}"/>` +
    ray("M18 22 L30 34") + ray("M6 50 L22 52") + ray("M186 20 L174 32") + ray("M198 48 L182 51"),
  interested: line("M70 97 L88 99", w) + dot(81, 111, 6.5) + line("M114 92 Q125 83 137 90", w) + dot(125, 107, 9) + dot(128, 103.5, 2.8, "#fff") + line("M97 130 Q104 126 111 130", w),
  sleepy: line("M66 110 Q73 117 80 110", w) + line("M120 110 Q127 117 134 110", w) + dot(102, 128, 3.5) + zed("M164 0 h13 l-13 15 h13") + zed("M184 -16 h9 l-9 10 h9"),
});
/** The small file's drawing (96px and below), every mood; CSS shows the one in data-mood. */
export const rider = () => {
  const f = face(5.5);
  return (
    `<svg class="cob" viewBox="-6 -26 214 198" aria-hidden="true" overflow="visible"><path class="cob-body" d="${BODY}" fill="#EAE0CC" stroke-linejoin="round"/>` +
    line("M139 20 L152 35 L141 50", 5.5) +
    Object.entries(f).map(([m, g]) => `<g data-face="${m}">${g}</g>`).join("") +
    `</svg>`
  );
};
/** The large file's drawing (120px and up), one mood. */
export const bigCob = (mood, id = "m") =>
  `<svg class="cob cob-big" viewBox="-6 -26 214 198" aria-hidden="true" overflow="visible"><defs><pattern id="${id}p" width="7" height="7" patternUnits="userSpaceOnUse"><circle cx="3.5" cy="3.5" r="1.35" fill="#B9AA8E"/></pattern><linearGradient id="${id}g" x1="0" y1="0" x2="0.35" y2="1"><stop offset="0.55" stop-color="#000"/><stop offset="1" stop-color="#fff"/></linearGradient><mask id="${id}k"><rect width="202" height="170" fill="url(#${id}g)"/></mask></defs>` +
  `<path class="cob-body" d="${BODY}" fill="#EAE0CC" stroke-linejoin="round"/><path d="${BODY}" fill="url(#${id}p)" mask="url(#${id}k)"/>` +
  line("M139 20 L152 35 L141 50", 3.8) + face(3.8)[mood] + `</svg>`;

// ---- text --------------------------------------------------------------------------------
/** A headline, word by word, so it can be re-cut (one word a line, three words a line).
 *  Words joined with ~ stay on the same line. */
export const words = (s) => s.split(/([ ~])/).map((w) => (w === " " ? w : w === "~" ? "&nbsp;" : `<span class="w">${esc(w)}</span>`)).join("");
/** The same for a headline kept as plain text: ~ is a space that doesn't break. */
export const tied = (s) => esc(s).replace(/~/g, "&nbsp;");
/** Text with a shorter cut kept beside it. */
export const both = (long, short) => `data-short="${esc(short)}">${long}`;

export const getButton = (cls = "btn", label = CTA) => `<a class="${cls}" href="${APP_STORE}" data-get>${label}</a>`;

const NAV = [["how", "How it works"], ["kinds", "What it makes"], ["price", "Price"], ["questions", "Questions"]];
export const top = (home) => `<header class="top" data-top>
  <a class="mark" href="${home ? "#top" : "{{base}}"}" aria-label="Cobble${home ? ", top of the page" : ", home page"}">cobble</a>
  <nav aria-label="Main">
    ${NAV.map(([id, name]) => `<a href="${home ? "" : "{{base}}"}#${id}">${name}</a>`).join("\n    ")}
  </nav>
  <div class="way">
    <a class="btn" href="${APP_STORE}">Get the app</a>
    ${home ? `<div class="way-qr" aria-hidden="true"><div>{{qr}}</div><p>Point your iPhone here</p></div>` : ""}
  </div>
</header>`;

export const footer = (credit = "") => `<footer class="foot">
  <div class="wrap">
    <div class="foot-row">
      <nav aria-label="Footer">
        <a href="{{base}}support">Support</a>
        <a href="{{base}}privacy">Privacy</a>
        <a href="{{base}}terms">Terms</a>
        <a href="{{base}}delete-data">Delete my data</a>
        <a href="${LINKS.instagram}" rel="noopener">Instagram</a>
        <a href="${LINKS.x}" rel="noopener">X</a>
        <a href="${LINKS.youtube}" rel="noopener">YouTube</a>
      </nav>
      <fieldset class="themes" hidden>
        <legend class="sr">Colours</legend>
        <button type="button" data-theme-pick="light">Light</button>
        <button type="button" data-theme-pick="dark">Dark</button>
      </fieldset>
    </div>
    <div class="giant" aria-hidden="true" data-giant><p>cobble</p></div>
    <div class="foot-row foot-by">
      <p class="made">Engineered by <a href="${LINKS.nerodyn}" rel="noopener">Nerodyn</a></p>
      ${credit}
    </div>
  </div>
</footer>`;

// ---- the document ---------------------------------------------------------------------------
// Light or dark is remembered under the same key the old site used, because that is what
// the privacy policy says this site stores. Nothing else is stored.
const BOOT = `(function(){var d=document.documentElement,c=d.classList;c.add("js");try{var t=localStorage.getItem("v-theme");if(t==="light"||t==="dark")d.dataset.theme=t}catch(e){}var still=/[#,]still(,|$)/.test(location.hash);if(still)d.dataset.still="";if(window.WebGL2RenderingContext&&!still&&!matchMedia("(prefers-reduced-motion: reduce)").matches&&!matchMedia("(max-height: 480px) and (min-width: 560px)").matches)c.add("live");var n=performance.getEntriesByType&&performance.getEntriesByType("navigation")[0];if(location.hash||(n&&n.type==="back_forward")||(document.referrer&&document.referrer.indexOf(location.origin)===0))c.add("seen")})()`;

export const doc = ({ title, description, path, css, js = "", preload = "", body, cls = "", ld = "", index = true, url, image }) => `<!doctype html>
<html lang="en"${cls ? ` class="${cls}"` : ""}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>${esc(title)}</title>
<meta name="description" content="${esc(description)}">
${index ? `<link rel="canonical" href="${url}${path}">` : `<meta name="robots" content="noindex">`}
<meta name="theme-color" media="(prefers-color-scheme: light)" content="#F5F4F1">
<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#121110">
<meta name="color-scheme" content="light dark">
<meta name="format-detection" content="telephone=no">
<link rel="icon" href="{{base}}icon.svg" type="image/svg+xml">
<link rel="icon" href="{{base}}favicon.ico" sizes="32x32">
<link rel="apple-touch-icon" href="{{base}}apple-icon.png">
<meta property="og:site_name" content="Cobble">
<meta property="og:type" content="website">
<meta property="og:title" content="${esc(title)}">
<meta property="og:description" content="${esc(description)}">
<meta property="og:url" content="${url}${path}">
<meta property="og:image" content="${url}/${image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Film it. Cobble edits it. A wall of clips around the finished reel.">
<meta name="twitter:card" content="summary_large_image">
<link rel="preload" href="{{base}}fonts/nunito-900.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{{base}}fonts/geist-sans-400.woff2" as="font" type="font/woff2" crossorigin>
${preload}<script>${BOOT}</script>
<style>${css}</style>
${ld}${js}
</head>
<body>
<a class="skip" href="#main">Skip to the page</a>
${body}
</body>
</html>
`;
