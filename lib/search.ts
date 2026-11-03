/**
 * Text a search box matches (the blog's index, the glossary): lower case,
 * straight apostrophes, no punctuation but the dot in ".nz". Its own module,
 * so the search fields don't carry the blog's registry into the browser.
 */
export const searchable = (s: string) =>
  s
    .toLowerCase()
    .replace(/[’‘]/g, "'")
    .replace(/[^a-z0-9'.\s]/g, " ")
    .replace(/\s+/g, " ")
    .trim();

/**
 * The little words of a question ("how do I…", "my site got…"). An owner
 * types a question the way they would ask it; these carry none of its
 * meaning, and requiring them hid the answer ("my site got hacked" found
 * nothing, because no article says "got").
 */
const FILLER = new Set(
  (
    "a about am an and any are as at be been but by can could did do does doing for from get gets getting got had has have " +
    "how i i'm im i've if in into is it it's its just me my need needs of on or our please really should so still than that " +
    "the their them then there these they this those to too us very want wants was we we're were what what's whats when " +
    "where which who why will with would you you're your"
  ).split(" ")
);

/** A query as the words to look for: in search form, without a question's filler (unless filler is all there is). */
export function queryWords(q: string): string[] {
  const all = searchable(q).split(" ").filter(Boolean);
  const kept = all.filter((w) => !FILLER.has(w));
  return kept.length ? kept : all;
}

/** A word, or the word without its plural ending: "quotes" finds "quote" (and still "quotes"), "agencies" finds "agency". */
const forms = (w: string) =>
  w.length > 4 && w.endsWith("ies") ? [w, `${w.slice(0, -3)}y`] : w.length > 4 && w.endsWith("s") && !w.endsWith("ss") ? [w.slice(0, -1)] : [w];

/** Does `w` start a word somewhere in `text`? (A `searchable` text: words split by spaces, dots and apostrophes.) */
function startsWord(text: string, w: string) {
  for (let i = text.indexOf(w); i !== -1; i = text.indexOf(w, i + 1)) {
    if (i === 0 || !/[a-z0-9]/.test(text[i - 1])) return true;
  }
  return false;
}

/**
 * Does a `searchable` text hold every word of the query? A short word (three
 * letters or fewer: "ai", "seo", "own") has to start a word, or "ai" finds
 * "domain" and "email" and "own" finds "town"; a longer one matches anywhere
 * ("site" finds "website", "book" finds "booking"). Words that make one word
 * together count too: "chat bot" finds "chatbot", "back up" finds "backup".
 */
export function matchesAll(text: string, words: string[]) {
  return (
    words.every((w) => forms(w).some((f) => (f.length > 3 || !/^[a-z0-9]/.test(f) ? text.includes(f) : startsWord(text, f)))) ||
    (words.length > 1 && text.includes(words.join("")))
  );
}
