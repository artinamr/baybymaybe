/** "7:40pm": hours after midnight (any day) as the site writes a time. */
export function clockText(hours: number) {
  const h24 = ((hours % 24) + 24) % 24;
  let h = Math.floor(h24);
  let m = Math.round((h24 - h) * 60);
  if (m === 60) {
    m = 0;
    h = (h + 1) % 24;
  }
  const ampm = h < 12 ? "am" : "pm";
  const h12 = h % 12 === 0 ? 12 : h % 12;
  return m === 0 ? `${h12}${ampm}` : `${h12}:${String(m).padStart(2, "0")}${ampm}`;
}
