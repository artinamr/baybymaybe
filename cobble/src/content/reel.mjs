// Peter's reel, "I'm 16 and i just left school to build a startup", 28.97 seconds, edited
// in Cobble from 20 clips in 5 minutes. Everything here is read off the reel and the raw
// clips themselves: cut points, caption times, clip lengths, and what he says on the six
// tries of one line.

export const END = 28.97;
/** Where to stop: the last two frames are black. */
export const STOP = 28.8;

/** The 16 shots: where each one starts, in seconds. */
export const CUTS = [0, 0.97, 2.57, 4.1, 5.03, 7.8, 11.63, 14.5, 16.73, 18.6, 21.73, 23.27, 24.83, 25.9, 26.97, 27.7, 28.97];

/** The captions on it, and when each comes up. */
export const CAPTIONS = [
  [0, "I’m 16."], [0.97, "and I just"], [1.57, "dropped out."], [2.57, "to build a startup."], [4.1, "What am I doing?"],
  [5.03, "Most of my friends"], [5.67, "think this is the"], [6.4, "worst decision"], [7.03, "I’ve ever made,"], [7.8, "which is fair"],
  [8.77, "Because my last startup"], [10, "got 23 users"], [11.13, "and then I"], [11.57, "shut it down"],
  [12.23, "But this time, I’m"], [13.13, "going all in."], [14.17, "Like, I’m literally leaving"], [15.17, "school for my new"], [16, "startup."],
  [16.73, "Well, sort of."], [17.53, "It’s online now."], [18.6, "So,"], [18.87, "if my startup fails…"], [20, "Then all my haters"], [21.07, "are gonna be right."],
  [21.73, "which is the absolute"], [22.73, "last thing I want."], [24, "So I’ll be documenting"], [25, "everything, to see"], [25.97, "who’s right."],
  [26.63, "That was day one."], [27.7, "Follow me, gang."],
];

/** Where the wall round the phone cuts: when the reel does, and in its four long shots once
 *  more, with a line of its captions. */
export const BEATS = [...CUTS, 6.4, 10, 13.13, 20].sort((a, b) => a - b);

/** The raw clips in the order they go through the line. `raw` is the cell in clips.webp,
 *  `t` its length, `out` the shots of the reel that come out, `say` what he says on a try
 *  that broke off (those give nothing). */
export const FEED = [
  { raw: 0, t: "0:28", out: [0] },
  { raw: 1, t: "0:15", out: [1] },
  { raw: 2, t: "0:41", out: [2] },
  { raw: 3, t: "0:02", out: [3] },
  { raw: 14, say: "“worst decision I’ve ev–”", out: [] },
  { raw: 15, say: "“decision I’ve…”", out: [] },
  { raw: 16, say: "“is the worst…”", out: [] },
  { raw: 17, say: "“most of… my friend”", out: [] },
  { raw: 18, say: "“most of m–”", out: [] },
  { raw: 4, t: "1:09", say: "“Most of my friends think this is the worst decision I’ve ever made.”", out: [4], good: true },
  { raw: 5, t: "1:11", out: [5] },
  { raw: 13, t: "0:09", out: [6] },
  { raw: 7, t: "0:04", out: [7] },
  { raw: 8, t: "0:08", out: [8] },
  { raw: 10, t: "0:03", out: [9] },
  { raw: 6, t: "0:54", out: [10] },
  { raw: 12, t: "0:06", out: [11] },
  { raw: 19, out: [12] },
  { raw: 9, t: "0:03", out: [13] },
  { raw: 11, t: "0:12", out: [14, 15] },
];

/** The middle of the interesting part of each shot, across (0 to 1), for when it is trimmed. */
export const FOCUS = [0.44, 0.44, 0.5, 0.42, 0.42, 0.6, 0.45, 0.48, 0.6, 0.5, 0.5, 0.5, 0.42, 0.5, 0.52, 0.55];

/** Everything he says on it, for the style card's preview and for people who can't see it. */
export const SAID =
  "I’m 16 and I just dropped out to build a startup. What am I doing? Most of my friends think this is the worst decision I’ve ever made, which is fair. Because my last startup got 23 users and then I shut it down. But this time, I’m going all in. Like, I’m literally leaving school for my new startup. Well, sort of. It’s online now. So, if my startup fails, then all my haters are gonna be right, which is the absolute last thing I want. So I’ll be documenting everything, to see who’s right. That was day one. Follow me, gang.";
