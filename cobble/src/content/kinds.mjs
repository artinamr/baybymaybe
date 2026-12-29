// The three kinds of video: a few seconds of each, cut the way that kind is cut. The clips are
// counted in frames, 30 a second. tools/cut.py cuts the same ones out of the launch reel Sid
// and Peter made and Peter's reel, and tools/cast.py takes a still of each for the row under it.
// Shared by the page and the script.
export const FPS = 30;

export const KINDS = {
  talk: {
    clips: [30, 56, 63],
    // What they say in it, word for word, and the frame it comes on.
    words: [[0, "We’ve never"], [20, "met (irl)"], [30, "but we’re"], [38, "building"], [54, "a startup"], [74, "together."], [86, "One week ago"], [107, "we both killed"], [128, "our startups."]],
  },
  voice: { clips: [58, 25, 32, 22] },              // its captions are Peter's own, in the picture
  song: { clips: [12, 12, 12, 12, 24, 12, 12, 6, 6, 12] },
};

/** What the picture stands on before it plays and after: a caption, for the one that has them. */
export const REST = { talk: 5 };
/** The first still of each kind in strips.webp. */
export const FIRST = { talk: 0, voice: 3, song: 7 };
