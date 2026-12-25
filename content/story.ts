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
  kicker: "A short film by Nerodyn",
  title: STORY_TITLE,
  line: "Every business loses customers in the gaps between its website, inbox and admin. This film shows where, and how to close them.",
  sound: "Start with sound",
  silent: "Start in silence",
  how: "Scroll, drag or use the arrow keys. Or press play.",
  read: "Rather read it?",
  loading: "Getting the film ready",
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
    beat: "This one is Sam’s. A new deck, 20 square metres.",
    scene:
      "A dark factory hall with one long production line. White tiles stand on a green belt, each printed with a first name and a job: a deck, a fence, a gate. Fallen tiles already lie on the floor. On the back wall, thousands of small plates turn over to spell “The quiet leak”. The camera comes down to one tile with an amber edge: Sam, new deck, 20 square metres.",
    machine: "old",
  },
  {
    id: "website",
    name: "Your website",
    kicker: "01 Your website",
    title: "Your website is slow to load.",
    line: "Sam is on a phone, ready to ask for a quote. The page is still loading.",
    fact: { text: "Google’s 2016 global data put likely abandonment at 53% when a mobile page took over three seconds.", source: "google" },
    beat: "Sam waited. 53 of these 100 didn’t.",
    scene:
      "The belt runs up to a phone the height of a house, with a shutter where the button should be. The screen shows a spinner. The tiles queue. After three seconds they start to tip off the belt, one after another, until 53 of the hundred are on the floor and the wall reads 53%. The shutter lifts and Sam’s tile goes through.",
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
      "The belt climbs and drops Sam’s tile into a giant red in-tray marked Inbox. The clock on the wall runs from 7:40pm through the night. Tiles keep landing on top of Sam’s, and eleven slide off the stack to the floor. At 9:13am Sam’s tile comes out of the bottom.",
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
      "Three giant rubber stamps stand in a row: Spreadsheet, Quote, Invoice. Each one prints Sam’s name, job and email on the tile from scratch, a line at a time. A claw carries the tile between them, and other tiles are dropped on the way. The last stamp comes down once more: Paid.",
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
      "After the last stamp the belt carries Sam’s tile up a ramp and simply stops in mid-air. The tile teeters at the end and falls on to a heap of others, each one a finished, paid job.",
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
      "The camera follows the drive belts back to one person, a plain white figure, turning a tall red wheel by hand. Everything on the line moves because of that wheel. The camera pulls back until the whole hall is in view and the wall reads 11:47pm.",
    machine: "old",
  },
  {
    id: "turn",
    name: "The turn",
    title: "Let go of the wheel.",
    beat: "Same evening. Same customers. No gaps in the line.",
    scene:
      "The figure lets go. The wheel runs down, the lamps go out one by one, and there is silence. Then every fallen tile lifts off the floor and hangs in the dark. A wave of light spreads from the figure’s feet: the floor turns over slab by slab, the old machines go under it, the wall flips from black to white, and a new line rises, one white loop with no gaps. The clock runs back to 7:38pm.",
    machine: "none",
  },
  {
    id: "new-website",
    name: "Website",
    kicker: "Website",
    title: "The page opens straight away.",
    line: "One clear button and three questions. Sam’s request is sent by 7:40pm.",
    scene:
      "The same phone, in daylight. The page is already open, with a photo of a deck and one large indigo button, which is the doorway the line runs through. Sam’s tile passes straight through it with the others and comes out marked Sent 7:40pm.",
    machine: "new",
  },
  {
    id: "new-ai",
    name: "AI automation",
    kicker: "AI automation",
    title: "Sam gets a reply in one minute.",
    line: "The assistant offers three times to come and measure. Anything it can’t answer, it hands to you.",
    scene:
      "A large white speech bubble stands over the line. At 7:41pm it answers Sam and offers three times; Sam picks Wednesday at 2pm. The hall goes dark for 3:12am, and only the bubble stays lit: Aroha has asked about council consent, so it says a person will reply by 10am and puts the question on a shelf marked For you.",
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
    line: "A thank-you, a review request, and a reminder a year on. Sam books the oil.",
    scene:
      "The line does not end this time. It bends round and carries on as a loop. At the bend, a second speech bubble asks how the deck is and Sam gives five stars. The wall reads One year on. The bubble says the deck is due for an oil, and Sam books again.",
    machine: "new",
  },
  {
    id: "new-you",
    name: "You",
    kicker: "You",
    title: "You finish at six.",
    line: "New enquiries still get a reply tonight. The ones that need you wait until morning.",
    scene:
      "Where the wheel stood there is a small table with a lamp, a closed laptop and a cup. The figure switches off the lamp and walks out as the wall turns to 6:00pm. Behind them the line keeps moving, every tile still on it.",
    machine: "new",
  },
  {
    id: "end",
    name: "Find your leaks",
    title: "Find your leaks.",
    line: "Free audit in two days.",
    scene:
      "The camera rises until the pale wall fills the frame and becomes the page.",
    machine: "none",
  },
];

export const chapterById = (id: ChapterId) => CHAPTERS.find((c) => c.id === id)!;

/** The offer at the end. */
export const ENDING = {
  title: "Find your leaks.",
  line: "Free audit in two days.",
  body: "Send us your website. Within two days, we’ll reply with the gaps we found and a clear order for fixing them.",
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
  yours: "Yours",
  drop: "Send an enquiry",
  dropShort: "Send one",
};

export type PartId = "phone" | "inbox" | "admin" | "ending" | "owner" | "site" | "reply" | "shelf" | "booking" | "quote" | "invoice" | "followup" | "you";

/** Hover a part of the picture: what it really is in your business. */
export const PARTS: Record<PartId, { name: string; line: string }> = {
  phone: { name: "Your website", line: "The first thing a customer sees. This one is still loading." },
  inbox: { name: "Your inbox", line: "Every enquiry waits here until someone gets to the bottom of the pile." },
  admin: { name: "Your admin", line: "The same details typed into the spreadsheet, the quote and the invoice." },
  ending: { name: "After the job", line: "Nobody asks how it went, or gets in touch a year on." },
  owner: { name: "You", line: "The one person who turns all of it, by hand." },
  site: { name: "Your new website", line: "Fast on a phone, with one clear next step." },
  reply: { name: "AI automation", line: "Sends the first reply at any hour, in your words." },
  shelf: { name: "For you", line: "Questions that need a person wait here, with the details attached." },
  booking: { name: "Online booking", line: "The customer picks a time that suits you both." },
  quote: { name: "Quotes", line: "Filled in from the enquiry. You check the price and send." },
  invoice: { name: "Invoices", line: "Made from the quote and paid online." },
  followup: { name: "Follow-up", line: "A thank-you, a review and a reminder when it’s time again." },
  you: { name: "You", line: "Free to do the work you’re good at." },
};

/** The transcript's opening, and the controls' words. */
export const TRANSCRIPT = {
  title: "The story, in words",
  intro: "A business is shown as one production line, and every tile on it is a job. One belongs to Sam, who wants a deck. We follow it past a slow website, a full inbox and the same details typed three times. Then the owner lets go of the wheel, and the same evening runs again on a line with no gaps.",
  note: "The business, its customers, timings and outcomes are illustrative. The counters describe this film. The cited finding comes from Google’s global research in 2016; it does not measure your website or predict your results.",
  sources: "Sources",
};

export const CONTROLS = {
  play: "Play",
  pause: "Pause",
  soundOn: "Sound on",
  soundOff: "Sound off",
  back: "Back to the site",
  skip: "Skip to the end",
  hint: "Scroll",
};
