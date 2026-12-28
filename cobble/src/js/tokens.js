// The edits a cut of this page can hold, by name. A cut is a list of these, in the order they
// were asked for, and the address bar carries it: #no-pauses,bigger,price-first
// (No page in here, so the tests can check that everything say.js can ask for is a real edit.)
const FIXED = new Set(["15s", "no-pauses", "punchy", "small", "bigger", "biggest", "one-word", "three-words", "caps", "lower", "faster", "fastest", "slower", "dark", "light", "still", "big-logo"]);
export const MOVABLE = ["style", "ask", "wont", "price", "people", "questions"];
export const CUTTABLE = ["top", "how", ...MOVABLE];

const PART = new RegExp(`^no-(${CUTTABLE.join("|")})$`), PLACE = new RegExp(`^(${MOVABLE.join("|")})-(first|last)$`);
export const isEdit = (t) => FIXED.has(t) || PART.test(t) || PLACE.test(t) || /^gap-[1-9]$/.test(t) || /^pop:[\p{L}\p{N}' ]{1,40}$/u.test(t);

/** What a new edit replaces: you can't be bigger and smaller, or have the price first and last. */
const clashes = (t) => {
  if (/^(small|bigger|biggest)$/.test(t)) return /^(small|bigger|biggest)$/;
  if (/^(one|three)-words?$/.test(t)) return /^(one|three)-words?$/;
  if (/^(caps|lower)$/.test(t)) return /^(caps|lower)$/;
  if (/^(faster|fastest|slower)$/.test(t)) return /^(faster|fastest|slower)$/;
  if (/^(dark|light)$/.test(t)) return /^(dark|light)$/;
  if (t.startsWith("pop:")) return /^pop:/;
  if (t === "no-pauses") return /^(no-pauses|gap-\d)$/;
  const m = t.match(PLACE);
  return m ? new RegExp(`^${m[1]}-(first|last)$`) : new RegExp(`^${t}$`);
};
export const without = (list, t) => { const c = clashes(t); return list.filter((x) => !c.test(x)); };
