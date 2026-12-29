// Where a picture or a video is. On its own so the one-file copy of the page (tools/single.mjs)
// can answer from inside the file.
export const picture = (name) => `${__BASE__}img/${name}.webp?${__MARK__}`;
export const film = (name) => `${__BASE__}video/${name}.mp4?${__MARK__}`;
