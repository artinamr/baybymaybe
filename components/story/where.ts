/**
 * WHERE THE FILM LIES: film.json and all that it names. Beside the page, unless the site is built with
 * NEXT_PUBLIC_FILM_BASE, the address of another home for it (one that lets other pages read its files:
 * Access-Control-Allow-Origin). Everything is fetched whole and without any headers of our own, so
 * that home need know nothing but how to hand out files.
 */
const HERE = `${process.env.NEXT_PUBLIC_BASE_PATH ?? ""}/story/`;
export const FILM = (process.env.NEXT_PUBLIC_FILM_BASE || HERE).replace(/\/*$/, "/");

/** Its origin, where that isn't the page's own: a line to it is opened as soon as the page is. */
export const ELSEWHERE = /^https?:\/\//.test(FILM) ? new URL(FILM).origin : null;

/** The hall behind the door, before any script has run: always the site's own. */
export const STILL = `${HERE}door/`;

/** Whose recordings the sound is made of: a list to read. */
export const RECORDINGS = `${HERE}sound/recordings.txt`;
