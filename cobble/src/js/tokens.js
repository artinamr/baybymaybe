// The edits a cut of this page can hold, by name. A cut is a list of these, in the order they
// were asked for, and the address bar carries it: #no-pauses,bigger,price-first
// (No page in here, so the tests can check that everything say.js can ask for is a real edit.)
const FIXED = new Set(["15s", "no-pauses", "punchy", "small", "bigger", "biggest", "one-word", "three-words", "caps", "lower", "faster", "fastest", "slower", "dark", "light", "still", "big-logo"]);
export const MOVABLE = ["style", "ask", "wont", "price", "people", "questions"];
export const CUTTABLE = ["top", "how", ...MOVABLE];

const PART = new RegExp(`^no-(${CUTTABLE.join("|")})$`);
/** price-first, price-last, price-before-style, price-after-how. The intro and the film are
 *  one shot, so nothing goes between them: "how" stands for both. */
const PLACE = new RegExp(`^(${MOVABLE.join("|")})-(first|last|before|after)(?:-(how|${MOVABLE.join("|")}))?$`);
export const placeOf = (t) => {
  const m = t.match(PLACE);
  return m && /^(before|after)$/.test(m[2]) === Boolean(m[3]) && m[1] !== m[3] ? { id: m[1], at: m[2], next: m[3] } : null;
};
export const isEdit = (t) => FIXED.has(t) || PART.test(t) || Boolean(placeOf(t)) || /^gap-[1-9]$/.test(t) || /^pop:[\p{L}\p{N}' ]{1,40}$/u.test(t);

/** The parts in the order this cut plays them. "reel" is the intro and the film. */
export function orderOf(list) {
  let line = ["reel", ...MOVABLE, "end"];
  for (const p of list.map(placeOf)) {
    if (!p) continue;
    line = line.filter((id) => id !== p.id);
    const next = line.indexOf(p.next === "how" ? "reel" : p.next);
    line.splice(p.at === "first" ? 0 : p.at === "last" ? line.indexOf("end") : p.at === "before" ? next : next + 1, 0, p.id);
  }
  return line;
}

/** What a new edit replaces: you can't be bigger and smaller, or in capitals and lowercase. */
const clashes = (t) => {
  if (/^(small|bigger|biggest)$/.test(t)) return /^(small|bigger|biggest)$/;
  if (/^(one|three)-words?$/.test(t)) return /^(one|three)-words?$/;
  if (/^(caps|lower)$/.test(t)) return /^(caps|lower)$/;
  if (/^(faster|fastest|slower)$/.test(t)) return /^(faster|fastest|slower)$/;
  if (/^(dark|light)$/.test(t)) return /^(dark|light)$/;
  if (t.startsWith("pop:")) return /^pop:/;
  if (t === "no-pauses") return /^(no-pauses|gap-\d)$/;
  return new RegExp(`^${t}$`);
};
export const without = (list, t) => {
  const p = placeOf(t);
  // A part's old place is forgotten, unless something was put next to it since.
  if (p) return list.filter((x, i) => placeOf(x)?.id !== p.id || list.slice(i + 1).some((y) => placeOf(y)?.next === p.id));
  const c = clashes(t);
  return list.filter((x) => !c.test(x));
};
