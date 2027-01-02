/**
 * A phone's browser paints its own bars, above and below the page, in the page's "theme-color". Left alone they would stay as black as
 * the night the film begins in, round a white hall. So they go with it. (By what stands on <html> already, and in the tones
 * the page itself has behind the picture then: app/story/story.css. So the two can't say different things.)
 * An iPhone's Safari has its own way, and gets its own strips: .st-edge, there.
 */
const TONES: [string, string][] = [
  ["data-st-paper", "#f6f5f2"],
  ["data-st-light", "#eceae5"],
  ["data-st-dusk", "#221b1c"],
];
const NIGHT = "#050507"; // (as the page comes: app/story/layout.tsx)

export function bars() {
  const root = document.documentElement;
  const tone = TONES.find(([a]) => root.hasAttribute(a))?.[1] ?? NIGHT;
  document.querySelector("meta[name='theme-color']")?.setAttribute("content", tone);
}
