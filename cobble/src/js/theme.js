// Light or dark. The choice is the only thing this site keeps in the browser, under the
// same key as before (the privacy policy says so). Pick what your phone already uses and
// even that is forgotten again. A cut of the page can be dark too, but that belongs to its
// link: opening a friend's doesn't change what you picked.
const root = document.documentElement;
const dark = matchMedia("(prefers-color-scheme: dark)");
export const theme = () => root.dataset.theme || (dark.matches ? "dark" : "light");
const heard = new Set();
export const onTheme = (fn) => { heard.add(fn); return () => heard.delete(fn); };

export function setTheme(t) {
  if (t === (dark.matches ? "dark" : "light")) delete root.dataset.theme;
  else root.dataset.theme = t;
  told();
}
/** The switch in the footer. This one is remembered. */
export function pickTheme(t) {
  setTheme(t);
  try {
    if (root.dataset.theme) localStorage.setItem("v-theme", t);
    else localStorage.removeItem("v-theme");
  } catch { /* private mode: it lasts for this visit */ }
}
const told = () => {
  const t = theme();
  for (const b of document.querySelectorAll("[data-theme-pick]")) b.setAttribute("aria-pressed", String(b.dataset.themePick === t));
  for (const m of document.querySelectorAll('meta[name="theme-color"]')) m.content = t === "dark" ? "#121110" : "#F5F4F1";
  heard.forEach((fn) => fn(t));
};
export function themes(pick = pickTheme) {
  for (const b of document.querySelectorAll("[data-theme-pick]")) b.addEventListener("click", () => pick(b.dataset.themePick));
  for (const f of document.querySelectorAll(".themes")) f.hidden = false;
  dark.addEventListener("change", told);
  told();
}
