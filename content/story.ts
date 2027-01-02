/**
 * THE STORY'S WORDS (/story/, docs/STORY.md): the film's type, the hover
 * labels, the counters and the transcript under the film all read this one
 * file. Plain New Zealand English, second person, no em dashes, nothing
 * invented about a real business. This is an illustrative story, with its
 * one research finding cited on screen and in the transcript.
 * docs/BLOG-GUIDE.md applies.
 */

export type SourceId = "google" | "hbr";

/** Source records. The transcript lists only sources cited by a chapter. */
export const SOURCES: Record<
  SourceId,
  { short: string; title: string; publisher: string; authors: string; date: string; url: string; checked: string }
> = {
  google: {
    short: "Google, The need for mobile speed, 2016",
    title: "The need for mobile speed",
    publisher: "Google",
    authors: "Alex Shellhammer and Juliette Neel",
    date: "8 September 2016",
    url: "https://blog.google/products/admanager/the-need-for-mobile-speed/",
    checked: "12 October 2026",
  },
  hbr: {
    short: "Harvard Business Review, The Short Life of Online Sales Leads, 2011",
    title: "The Short Life of Online Sales Leads",
    publisher: "Harvard Business Review",
    authors: "James B. Oldroyd, Kristina McElheran and David Elkington",
    date: "March 2011",
    url: "https://hbr.org/2011/03/the-short-life-of-online-sales-leads",
    checked: "12 October 2026",
  },
};

export const STORY_TITLE = "The quiet leak";

/** The door: what the film is, and how to watch it. */
export const DOOR = {
  kicker: "A five-minute film by Nerodyn",
  title: STORY_TITLE,
  line: "Good businesses lose customers in the gaps between their website, inbox and admin. This film shows where, and how to close them.",
  sound: "Start with sound",
  silent: "Start in silence",
  how: "Scroll to move through it, or press Play and sit back.",
  read: "Rather read it?",
  loading: "Getting the film ready",
  sorry: "This browser can’t play the film. The whole story is below, in words.",
};

export type ChapterId =
  | "open"
  | "website"
  | "inbox"
  | "admin"
  | "followup"
  | "you"
  | "turn"
  | "new-website"
  | "new-ai"
  | "new-platform"
  | "new-followup"
  | "new-you"
  | "end";

export type StoryChapter = {
  id: ChapterId;
  /** The progress bar's name for it. */
  name: string;
  /** The small line over the title ("01 Your website"). */
  kicker?: string;
  /** The line that lands. */
  title: string;
  /** One plain line under it. */
  line?: string;
  /** A cited fact, when the chapter has one. */
  fact?: { text: string; source: SourceId };
  /** The closing beat, as the picture makes its point. */
  beat?: string;
  /** What the picture shows, for the transcript (and anyone listening to it). */
  scene: string;
  /** Which way of working is on screen. */
  machine: "old" | "new" | "none";
};

export const CHAPTERS: StoryChapter[] = [
  {
    id: "open",
    name: "One business",
    title: "Every tile is a job someone wants done.",
    line: "They come in on the left. Watch where they fall off.",
    // (The gap that never breaks keeps the number with what it counts.)
    beat: "This one is Sam’s. A new deck, 20\u00a0square metres.",
    scene:
      "A vast dark hall with one long iron production line under warm lamps. Ivory tiles ride along it, each printed with a first name and a job: a deck, a fence, a gate. Thousands of tiles that fell off before lie in drifts around it. On the back wall, small plates turn over to spell “The quiet leak”. The camera comes down to one tile with an amber edge: Sam, new deck, 20 square metres.",
    machine: "old",
  },
  {
    id: "website",
    name: "Your website",
    kicker: "01 Your website",
    title: "Your website is slow to load.",
    line: "Sam is on a phone, ready to ask for a quote.",
    fact: { text: "53% of mobile visits are likely to be abandoned if a page takes longer than three seconds to load.", source: "google" },
    beat: "Sam waited. 53 of these 100 didn’t.",
    scene:
      "The belt opens on to a wide deck in front of a phone the height of a house, with a steel shutter where the button should be. The screen says “Still loading”, and a spinner on it counts the seconds. A hundred tiles queue up in rows. After three seconds they start to tip off the edge of the deck, one after another, until 53 of the hundred are down among the drifts. The shutter lifts and Sam’s tile goes through.",
    machine: "old",
  },
  {
    id: "inbox",
    name: "Your inbox",
    kicker: "02 Your inbox",
    title: "Sam’s message waits all night.",
    line: "It arrived at 7:40pm. By morning it’s at the bottom of the pile.",
    beat: "You reply at 9:13am. Eleven others have gone.",
    scene:
      "The belt climbs and drops Sam’s tile into a tall brass rack marked Inbox. The clock on the wall runs from 7:40pm through the night. Email after email falls out of the dark on top of Sam’s, until a red badge reads 128. Eleven tiles slide off the stack. At 9:13am Sam’s tile comes out of the bottom.",
    machine: "old",
  },
  {
    id: "admin",
    name: "Your admin",
    kicker: "03 Your admin",
    title: "You type the same details three times.",
    line: "Once in the spreadsheet. Again in the quote. Again in the invoice.",
    beat: "The deck is built, and Sam has paid.",
    scene:
      "Three black iron presses stand in a row along the belt, numbered 1, 2 and 3. Their brass plates say Spreadsheet, Quote and Invoice. Sam’s tile stops under each one, and each one prints the same name, job and email on it. It is the same typing every time, and it costs an evening. The last press comes down once more and stamps it Paid.",
    machine: "old",
  },
  {
    id: "followup",
    name: "Your follow-up",
    kicker: "04 Your follow-up",
    title: "Then nobody gets in touch again.",
    line: "No thank-you. No review request. No reminder when the deck needs oiling.",
    beat: "A year on, Sam needs you and can’t remember your name.",
    scene:
      "After the last press the belt carries Sam’s tile up a ramp and stops in mid-air. The tile teeters at the end and falls on to a heap of others, each one a finished, paid job.",
    machine: "old",
  },
  {
    id: "you",
    name: "You",
    kicker: "05 You",
    title: "And you turn the wheel by hand.",
    line: "Every enquiry, quote and invoice needs you at the desk, after hours.",
    beat: "It only runs while you do.",
    scene:
      "The camera goes back along the line to one person, a plain white figure, turning a brass wheel by hand. It drives an iron wheel more than twice their height, and that one moves everything on the line. The camera pulls back until the whole hall is in view and the wall reads 11:47pm.",
    machine: "old",
  },
  {
    id: "turn",
    name: "The turn",
    title: "Let go of the wheel.",
    beat: "Same evening. Same customers. No gaps in the line.",
    scene:
      "The figure lets go. The wheel runs down, the lamps go out, and there is silence. Then every fallen tile in the hall lifts at once and turns around the figure in one storm. Seen from high above, the tiles lie down side by side, outwards from the figure’s feet, and become the new floor. The old machines are gone. The hall is white, and low evening sun falls through its cedar roof in long bands. Where the old line stood there is a new one: a white loop with no gaps. At its far end stands a big jacaranda, full of violet flowers. The wall reads 7:38pm again.",
    machine: "none",
  },
  {
    id: "new-website",
    name: "Website",
    kicker: "Website",
    title: "The page opens straight away.",
    line: "One clear button and three questions. Sam’s request is sent by 7:40pm.",
    scene:
      "A new phone, in daylight. The page is already open, with a photo of a deck and one large indigo button, “Get a quote”, which is the doorway the line runs through. Sam’s tile passes straight through it with the others and comes out marked Sent 7:40pm.",
    machine: "new",
  },
  {
    id: "new-ai",
    name: "AI automation",
    kicker: "AI automation",
    title: "Sam gets a reply in one minute.",
    line: "An AI assistant offers Sam three visit times to choose from.",
    beat: "What it can’t answer, it hands to you.",
    scene:
      "A large white speech bubble stands over the line. At 7:41pm it answers Sam and offers three times; Sam picks Wednesday at 2pm. Then the hall goes dark: it is 3:12am. Aroha’s tile asks, “Do I need council consent?” That one needs a person, so her tile goes on the lit glass shelf marked For you.",
    machine: "new",
  },
  {
    id: "new-platform",
    name: "Platform",
    kicker: "Platform",
    title: "The details are entered once.",
    line: "Sam’s answers fill in the booking, the quote and the invoice. You check the price and send.",
    scene:
      "Three tall sheets stand behind the line: Booking, Quote, Invoice. As Sam’s tile passes, each fills itself in with the same name, job and email. Sam accepts the quote and pays the invoice online.",
    machine: "new",
  },
  {
    id: "new-followup",
    name: "Follow-up",
    kicker: "Follow-up",
    title: "Sam hears from you again.",
    line: "A thank-you and a review request.",
    beat: "A year on, your reminder arrives. Sam books again.",
    scene:
      "The line does not end this time. It bends round the big jacaranda and carries on as a loop. Beside the tree a second speech bubble says, “Thanks, Sam. How’s the new deck?”, and Sam gives it five stars, which turn from white to gold. Then a year goes by in the tree while the bubble counts it off, March, June, September, December: the flowers fall, the leaves come, turn gold and drop, and it flowers again. The bubble says, “Your deck is due for an oil. Same day as last time?”, and Sam books again.",
    machine: "new",
  },
  {
    id: "new-you",
    name: "Your evening",
    kicker: "Your evening",
    title: "You finish at six.",
    line: "New enquiries still get a reply tonight. The ones that need you wait until morning.",
    scene:
      "Where the wheel stood there is a small round table with a lamp, a closed laptop and a cup. The wall turns to 6:00pm, and the figure switches off the lamp. The great door at the back of the hall rolls open on the sea, a low island and the evening sun.",
    machine: "new",
  },
  {
    id: "end",
    name: "Find your leaks",
    title: "Find your leaks.",
    line: "Free audit in two days.",
    scene:
      "They walk out towards the sun, under the line, which keeps moving behind them with every tile still on it. The evening light fills the frame and becomes the page.",
    machine: "none",
  },
];

/** The offer at the end. */
export const ENDING = {
  title: "Find your leaks.",
  line: "Free audit in two days.",
  body: "Send us your website. We’ll reply with the gaps we found, and which to fix first.",
  cta: "Get your free audit",
  again: "Watch it again",
  watch: "Watch the film",
  back: "Back to the site",
};

/** The counters: the film's own customers, and it says so. */
export const COUNTER = {
  lost: "Customers lost in this film",
  kept: "Customers kept",
  note: "Illustrative film counters",
  leaks: {
    website: "At the website",
    inbox: "In the inbox",
    admin: "In the admin",
    followup: "After the job",
  },
};

export type PartId = "phone" | "inbox" | "admin" | "ending" | "owner" | "site" | "reply" | "shelf" | "booking" | "quote" | "invoice" | "followup" | "you";

/** Hover a part of the picture: what it really is in your business. */
export const PARTS: Record<PartId, { name: string; line: string }> = {
  phone: { name: "Your website", line: "The first thing a customer sees. The shutter is the button that hasn’t loaded." },
  inbox: { name: "Your inbox", line: "Every enquiry waits here until someone gets to the bottom of the pile." },
  admin: { name: "Your admin", line: "Three programs that don’t share details, so you type them into each." },
  ending: { name: "After the job", line: "Every tile down there is a finished, paid job." },
  owner: { name: "You", line: "The one person who turns all of it, by hand." },
  site: { name: "Your new website", line: "Fast on a phone, with one clear next step." },
  reply: { name: "AI automation", line: "Sends the first reply at any hour, in your words." },
  shelf: { name: "For you", line: "Questions that need a person wait here, with the details attached." },
  booking: { name: "Online booking", line: "The customer picks a time that suits you both." },
  quote: { name: "Quotes", line: "Filled in from the enquiry. The customer accepts it online." },
  invoice: { name: "Invoices", line: "Made from the quote and paid online." },
  followup: { name: "Follow-up", line: "Each one goes out on the right day, without you having to remember." },
  you: { name: "You", line: "Free to do the work you’re good at." },
};

/** The transcript's opening, and the controls' words. */
export const TRANSCRIPT = {
  title: "The story, in words",
  intro: "A business is shown as one production line, and every tile on it is a job. One belongs to Sam, who wants a deck. We follow it past a slow website, a full inbox and the same details typed three times. Then the owner, who has been turning all of it by hand, lets go of the wheel, and the same evening runs again on a line with no gaps.",
  note: "The business, its customers, timings and outcomes are illustrative. The counters describe this film. The cited finding comes from Google’s global research in 2016; it does not measure your website or predict your results.",
  sources: "Sources",
  sound: "The sound is made from recordings in the public domain.",
  recordings: "See who made them",
};

export const CONTROLS = {
  play: "Play",
  pause: "Pause",
  soundOn: "Sound on",
  soundOff: "Sound off",
  back: "Back to the site",
  skip: "Skip to the end",
  hint: "Scroll",
  slow: "Waiting for your connection",
};
