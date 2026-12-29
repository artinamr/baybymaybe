// What you typed, turned into things this page can do. Plain rules, no model: it only has
// to understand one page. When it isn't sure it asks a small question instead of guessing,
// the way the app does, and when it doesn't know it says so.
//
// say("cut the pauses and make the captions bigger")
//   → [{ do: "add", token: "no-pauses" }, { do: "add", token: "bigger" }]

import { MOVABLE } from "./tokens.js";

/** The parts of the page: their titles, how they go in a sentence, and the words people use. */
export const PARTS = {
  top: { name: "Intro", said: "the intro", re: /\b(intro(?:duction)?|hero|opening screen|top bit|first bit|start screen)\b/ },
  how: { name: "How it works", said: "how it works", re: /\b(how it works|how (?:does )?it work|(?:the|this) film|process|steps|demo)\b/ },
  style: { name: "Your style", said: "your style", re: /\b(your style|my style|style(?: card| part| section| bit)?)\b/ },
  ask: { name: "Just ask", said: "just ask", re: /\b(ask(?:ing)? (?:part|section|bit)|chat)\b/ },
  kinds: { name: "What it makes", said: "what it makes", re: /\b(what it makes|(?:the )?(?:three )?kinds(?: of videos?)?|(?:kinds?|talk|montages?|voice ?overs?) (?:part|section|bit))\b/ },
  editor: { name: "The editor", said: "the editor", re: /\b((?:the |full )?editor(?: part| section| bit)?|editing (?:part|section|bit))\b/ },
  price: { name: "Price", said: "the price", re: /\b(prices?|pricing|costs?|plans?|money|subscription)\b/ },
  privacy: { name: "Privacy", said: "the privacy part", re: /\b((?:the )?privacy(?: part| section| bit)?)\b/ },
  people: { name: "Sid and Peter", said: "Sid and Peter", re: /\b(sid|peter|founders?|team|people|makers?|about(?: us)?)\b/ },
  questions: { name: "Questions", said: "the questions", re: /\b(questions?|faqs?|q ?(?:&|and) ?a|answers?)\b/ },
  end: { name: "The end", said: "the end", re: /\b(ending|outro|the end|end card|last bit|last part)\b/ },
};

const NUMBERS = { five: 5, ten: 10, fifteen: 15, twenty: 20, "twenty five": 25, thirty: 30, "thirty five": 35, forty: 40, "forty five": 45, fifty: 50, sixty: 60, ninety: 90 };
const MINUTES = { a: 1, one: 1, two: 2, three: 3, "one and a half": 1.5, "a minute and a half": 1.5 };

// Words the rules know, for putting small typing mistakes right.
const KNOWN = "pauses pause silence silences captions caption bigger smaller larger punchier punchy shorter longer seconds second minute price pricing first last dark light mode highlight capitals uppercase lowercase words word undo download questions question founders style intro remove delete faster slower android iphone privacy footage everything except headline headlines section opening switch theme share start video videos claude cobble change page make translate music works stock generated replace monthly yearly watermark animations motion mascot button before after behind twice montage montages editor voiceover".split(" ");
const near = (a, b) => {
  if (Math.abs(a.length - b.length) > 1) return false;
  if (a.length === b.length) {
    const d = [...a].flatMap((c, i) => (c === b[i] ? [] : [i]));
    return d.length === 1 || (d.length === 2 && d[1] === d[0] + 1 && a[d[0]] === b[d[1]] && a[d[1]] === b[d[0]]);
  }
  const [s, l] = a.length < b.length ? [a, b] : [b, a];
  let i = 0;
  while (i < s.length && s[i] === l[i]) i++;
  return s.slice(i) === l.slice(i + 1);
};
const REAL = new Set("phone phones lights things thing what when then than there these those three light night might right fight sight tight last cast past fast lost most cost post list first thirst burst sound round found bound word sword ward work world cork fork make lake take cake male mare mate shake start stare smart state chart page cage pace rage wage age mode more move node code mood style still stole place plane plate share shore shape spare scare dark bark park mark dart price prize pride prince works world words watch watching change charge chance theme them they stock stick stack videos video pause cause paused pausing slow slower lower slowed faster fasten master larger longer shorten shorter short shot shots large long smaller small tall big bigger bugger sharp sharper second seconds minutes minute people please played player plays play playing cutting cut cuts caps cap captioned capital caption questions question style styles styled intro removed removes delete deleted headline downloads downloaded accept expect notion emotion motions button buttons mutton".split(" "));
const fix = (w) => {
  if (w.length < 5 || KNOWN.includes(w) || REAL.has(w)) return w;
  return KNOWN.find((k) => k.length >= 5 && near(w, k)) ?? w;
};

export const tidy = (s) =>
  s.toLowerCase().normalize("NFKC").replace(/[’‘`´]/g, "'").replace(/[“”"]/g, " ").replace(/(\d)\s*["″]/g, "$1 seconds")
    .replace(/[^\p{L}\p{N}'$%&.\s,;+-]/gu, " ").replace(/(\d)[.,](?=\d)/g, "$1·").replace(/\.(?=\s|$)/g, " ; ").replace(/·/g, ".")
    .replace(/\b(what|who|how|where|when|that)s\b/g, "$1's").replace(/\b(do|ca|does|is|wo)nt\b/g, (w) => `${w.slice(0, -1)}'t`).replace(/\bim\b/g, "i'm")
    .replace(/\bblack (?:and|&|n) white\b/g, "monochrome").replace(/\bjust ask\b/g, "asking part").replace(/\b(?:sid (?:and|&) peter|peter (?:and|&) sid)\b/g, "founders")
    .replace(/\b(please|pls|plz|kindly|cobble,|hey cobble|can you|could you|would you|will you|i want you to|i'd like you to|i would like you to|just|really|a bit|a little(?! (?:below|guy|stone|man|dude|rock))|slightly|maybe|now)\b/g, " ")
    .split(/\s+/).map((w) => w.replace(/^[\p{L}']+/u, fix)).join(" ").trim();

const add = (token) => ({ do: "add", token });
const drop = (token) => ({ do: "drop", token });
const go = (id) => ({ do: "go", id });
const faq = (id) => ({ do: "faq", id });
const tell = (id) => ({ do: "tell", id });
const wonder = (id) => ({ do: "wonder", id });
/** Which words to highlight. "Make it pop" names none: then the page picks them. */
const pop = (words) => {
  const w = words.replace(/\basking part\b/g, "ask").replace(/\b(the|words?|in|yellow|with|a|on|this|page)\b/g, " ").replace(/\s+/g, " ").trim();
  return /^(it|headlines?|captions?|everything)$/.test(w) ? { do: "pop" } : w ? add(`pop:${w}`) : wonder("word");
};
/** Put one part next to another. The intro and the film are one shot: "how" is both. */
const FILM = (id) => id === "top" || id === "how";
/** ...so they stay where they are, and the end stays at the end. */
const stays = (id) => (id === "end" ? tell("last") : tell("film"));
function place(a, before, b) {
  if (a === "end") return stays(a);
  if (FILM(a)) return FILM(b) || b === "end" ? stays(a) : place(b, !before, a);
  if (b === "end") return add(`${a}-last`);
  return add(`${a}-${before ? "before" : "after"}-${FILM(b) ? "how" : b}`);
}
const partIn = (t) => Object.keys(PARTS).find((id) => PARTS[id].re.test(t));
/** What someone wants to keep. The reel is in the film, the headline in the intro. */
const keepIn = (t) => partIn(t) ?? (/\b(reel|video|movie)\b/.test(t) ? "how" : /\b(headline|title|top)\b/.test(t) ? "top" : /\b(button|download)\b/.test(t) ? "end" : undefined);
/** Parts one after the other. The film stays put and the others go around it. */
const inOrder = (ids) => ids.flatMap((id, i) => (FILM(id) ? [] : [add(!i ? `${id}-first` : `${id}-after-${FILM(ids[i - 1]) ? "how" : ids[i - 1]}`)]));

const CUT = /\b(cut|remove|delete|trim|lose|no|kill|get rid of|without|drop|skip|hide|take out|close|tighten|strip|chop|snip|ditch|clear|erase|shorten|end|don'?t (?:need|want|care about)|not interested in|do i need)\b/;
const OUT = /^(?:cut|remove|delete|hide|lose|drop|ditch|kill|skip|take out|get rid of|snip|chop|no|without|i don'?t (?:need|want))\b(?! (?:to|it to)\b)/;
const BACK = /\b(put back|bring back|add back|restore|put (?:the |my )?[\w' ]+ back|bring (?:the |my )?[\w' ]+ back)\b/;
const PAUSE = /\b(pauses?|gaps?|silences?|dead air|dead space|white ?space|empty (?:space|bits?|parts?)|nothing|spaces?|spacing|breath(?:s|ing)?)\b/;
const TEXT = /\b(captions?|text|font|type|words?|headlines?|titles?|headings?|letters?|writing|subtitles?|it|this|everything)\b/;
const LINES = /\b(captions?|text|headlines?|titles?|headings?|subtitles?|words?|letters?)\b/;
const ASKS = /^(?:is|are|does|do|did|can|will|would|should|was|were|has|have|what|who|which|where|why|how|when|whose|what's|who's|how's|where's|when's|isn't|doesn't|can't)\b/;

// Words that point. "This" is the part under the playhead, "it" is the one we were just talking
// about. With nothing to go on that's a question to ask, not a guess to make.
const HERE = /\b(?:this|the current) (?:part|section|bit|clip|scene|chapter)\b|\bthe (?:part|section|bit|clip) i'm (?:on|at|in|looking at|reading|watching)\b/g;
const TAKE = /\b((?:cut|remove|delete|hide|lose|drop|trash|chop|ditch|get rid of|take out)(?: out)?) (this|that|it|them)(?: (?:part|section|bit|clip))?(?=$|\s*[;,+&]|\s(?:and|then|also|out|too|entirely|completely)\b)/;
const SHIFT = /\b(move|put|bring|send|shift|stick) (this|that|it|them)(?: (?:part|section|bit|clip))?(?=\s(?:first|last|up|down|before|after|at|to the|on top|above|below|higher|lower|earlier|later|next to)\b)/;
const REST = /^((?:(?:cut|remove|delete|hide) )?(?:everything|all)(?: of it)? (?:but|except(?: for)?|apart from|besides)|only(?: keep| show| leave)?|keep only|show only) (this|that|it)$/;
const WHERE = /\bwhere am i\b|^(?:what|which)(?:'s| is)? (?:this|that) (?:part|section|bit|clip|scene)\b|^(?:what|which) (?:part|section|bit|clip|scene) (?:is (?:this|it)|am i (?:on|in|at))\b/;
function point(t, { here, about }) {
  const said = (id) => tidy(PARTS[id].said);             // in the 15 second cut there are no parts
  if (PARTS[here] && !/^skip\b/.test(t)) t = t.replace(HERE, said(here));
  for (const re of [TAKE, SHIFT, REST]) {
    const m = t.match(re), id = m && (m[2] === "this" ? here : about);
    if (m && !PARTS[id]) return { t, ask: re === SHIFT ? "move" : "cut" };
    if (m) t = t.replace(re, `$1 ${said(id)}`);
  }
  return { t };
}

/** One part of what was typed. Returns what to do, or undefined. */
function one(t, raw) {
  let m;
  const asks = ASKS.test(t) || /\?\s*$/.test(raw);
  if (asks && /\bundo\b/.test(t) && /\b(in|with|on) (?:the app|cobble|it)\b/.test(t)) return tell("why");
  if (/\b(?:what|which)\b.*\b(?:phone|camera|mic|microphone|lens|gear|kit)\b.*\b(?:peter|sid|he|they|founders?)\b/.test(t)) return tell("unknown");
  if (/\b(?:website|site|page|this)\b.*\b(?:made|built|written|designed|coded) (?:by|with|using) (?:an? )?(?:ai|claude|chat ?gpt|gpt)\b|\b(?:ai|claude|chat ?gpt|gpt)\b.*\b(?:made?|makes?|built|build|wrote|write|coded?|designed?)\b.*\b(?:website|site|page)\b|\bvibe ?cod\w*/.test(t)) return tell("maker");
  if (/\bwithout (?:the |any |using (?:the )?)?ai\b|\b(?:turn|switch|shut) (?:(?:the |your )?ai off|off (?:the |your )?ai)\b|\b(?:no|disable|hate|less) (?:the )?ai\b(?! (?:slop|generated|videos?|stuff))|\bai off\b/.test(t)) return tell("noai");
  if (/\bwhat (?:can|does|will|would) (?:it|you|cobble|the app) not\b|\bwhat (?:can't|won't|doesn't) (?:it|you|cobble|the app)\b|\b(?:limitations?|downsides?|drawbacks?|cons)\b/.test(t)) return tell("wont");
  // Pages of their own, and where else to find them
  if (/\b(?:delete|erase|remove|wipe|get rid of)\b.*\b(?:my|all my) (?:data|account|info\w*|details|history)\b|\bdata deletion\b/.test(t)) return tell("deletion");
  if (/\b(?:terms|legal|small print|t&cs?|eula|privacy (?:policy|page|notice))\b/.test(t)) return tell(/\bprivacy\b/.test(t) ? "policy" : "terms");
  if (/^(?:(?:what's|where's|show me|open|follow|find|is there|are (?:you|they)|do (?:you|they) have|got|have you got) )?(?:(?:an?|any|your|their|the|cobble's|cobble|you|them|us|on) )*(?:instagram|insta|ig|twitter|x|tik ?tok|socials?|social media|you ?tube|linked ?in|discord)(?: (?:account|page|handle|link|profile))?$/.test(t)) return tell("social");
  if (/\bhow many words\b/.test(t)) return tell("words");
  if (/^(?:is|are) (?:this|that|it|there) (?:it|all|everything|the (?:whole|full|entire) (?:site|website|page|thing|video|cut))$|^(?:that's|this is) (?:it|all)$/.test(t)) return { do: "longer" };
  if (/\bwhy\b.*\b(?:big|large|huge|massive|loud)\b/.test(t)) return tell("loud");
  if (/\b(?:people|users?|others|everyone|anyone|creators|folks|they)\b.*\b(?:say|says|saying|said|think|thinks)\b/.test(t)) return tell("reviews");
  if (/\b(?:cookies?|track(?:ers?|ing|ed)|analytics|gdpr|consent|spy(?:ing)?)\b/.test(t)) return tell("cookies");
  if (asks && /\b(?:orange|line|dots?|playhead)\b/.test(t) && !LINES.test(t) && !/\b(?:of|in|on)line\b/.test(t)) return tell("line");
  if (asks && /\bcolou?rs?\b.*\b(?:mean|for)\b/.test(t)) return tell("line");
  if (asks && /\b(?:stones|rocks|pebbles)\b/.test(t)) return tell("stones");
  if ((asks && !/\bcancel/.test(t) && /\b(?:easy|hard|difficult|simple|complicated|beginners?|newbie)\b/.test(t)) || /\bnever (?:edited|made|used|done)\b|\b(?:can|could) my (?:mum|mom|mother|dad|father|gran\w*|nan|kids?|son|daughter|brother|sister|friend|boss)\b|\bi (?:can't|don't know how to) edit\b/.test(t)) return tell("easy");
  if (/\bhow (?:do|can|should) i (?:start|begin|get started|try)\b|^(?:get started|start now)$/.test(t)) return { do: "get" };
  if (/\bwhat does (?:it|cobble|the app) look like\b|\bscreenshots?\b|\b(?:show me|see) (?:the )?app\b/.test(t)) return go("editor");
  if (/\b(?:pet|stroke|pat|hug|cuddle|poke|feed|pick up|throw|tickle)\b.*\b(?:him|he|it|mascot|stones?|rocks?|guy|dude|clips?|cobblestone)\b/.test(t)) return tell("pet");
  // The captions' own way back, before "back to normal" means the whole page
  if (/\b(?:normal|default|regular|original|usual) (?:captions?|text|headlines?|size|font)\b|\b(?:captions?|text|headlines?|size)\b.*\b(?:normal|default|regular|original)\b/.test(t)) return drop(["bigger", "biggest", "small", "caps", "lower", "one-word", "three-words"]);
  if (/\b(?:normal|regular|original) speed\b|\b1x\b/.test(t)) return drop(["faster", "fastest", "slower"]);
  // Going back
  if (/\b(undo (?:everything|all|it all|them all)|start over|start again|reset|original|back to normal|from scratch|clear (?:everything|all)|(?:the way|how|as|like) it was|like (?:the start|before|at the start))\b/.test(t)) return { do: "reset" };
  if (/^(?:make (?:it|this|the page) |back to |be )?normal(?: again)?$/.test(t)) return { do: "reset" };
  if (/\bredo\b|\bundo (?:the|that|my) undo\b/.test(t)) return { do: "redo" };
  if (/\b(undo|ctrl z|cmd z|go back|revert|never ?mind|put (?:it|that) back|change (?:it|that) back|oops)\b|^back$/.test(t)) return { do: "undo" };

  if (/^(again|more|even more|do (?:it|that) again|once more|one more time|same again)$/.test(t)) return { do: "again" };

  // Getting it
  if (/\b(without paying|for free|free (?:trial|version|plan|app|tier)|trial|credit card|do i (?:need|have) to pay|need (?:a |my )?(?:credit |bank )?card)\b/.test(t)) return faq("free");
  if (/^(?:(?:i want to |how do i |how can i |where do i |can i )?(?:buy|get|go|upgrade|subscribe)(?: to)?(?: pro)?|pro)$/.test(t) && t !== "get" && t !== "go") return tell("pro");
  if (/\bbuttons?\b/.test(t) && (CUT.test(t) || /\b(bigger|smaller|move|change|colou?r|red|blue|green|pink|purple|different|make)\b/.test(t))) return tell("button");
  if (!/\bget rid\b/.test(t) && /\b(download|install|app ?store|get (?:it|the app|cobble)|try (?:it|cobble|the app)|sign ?up|where (?:do|can) i get|wait ?list|early access|beta|test ?flight)\b|^get$/.test(t)) return { do: "get" };

  if (/\b(?:out|available|released|live) (?:yet|already|today)\b|\bpre-? ?order\b|\bcoming soon\b/.test(t)) return { do: "get" };

  if (/^(pause|stop|wait|hold on|freeze)( (?:it|this|the page|playing))?$/.test(t)) return { do: "stop" };
  if (/^(next|skip|skip (?:this|that|it|ahead)(?: (?:part|section|clip|bit|one))?|scroll down|keep going|next (?:part|section|clip|bit|one))$/.test(t)) return { do: "next" };
  if (/^(previous|prev|(?:the )?(?:previous|last) (?:part|section|clip|bit|one)|go back (?:a|one) (?:part|section|clip|bit))$/.test(t)) return { do: "prev" };
  if (/^(replay|restart|rewind|play (?:it )?again|(?:play (?:it )?)?from the (?:top|start|beginning))$/.test(t)) return { do: "replay" };
  if (/^(?:(?:go|scroll|jump|take me|get me|back) )*(?:up|(?:back )?(?:to )?(?:the )?(?:very )?(?:top|beginning))$/.test(t) || /^(?:go|back|scroll|jump) (?:back )?to the start$/.test(t)) return go("top");
  if (/^(?:(?:go|scroll|jump|take me|get me) )*(?:to )?(?:the )?(?:very )?bottom$/.test(t)) return go("end");
  if (/^(close|exit|quit|esc|escape|no|nope|nah|no thanks?(?: you)?|nothing|i'm (?:done|good)|done|bye|goodbye|close (?:it|this)|leave me alone)$/.test(t)) return { do: "close" };
  if (/^(yes|yep|yeah|yup|y|ok|okay|sure|go on|go ahead|go|do it|do something|continue|(?:what|anything) else(?: can you do| works?)?|what else.*)$/.test(t)) return wonder("what");
  if (/\b(?:cut|fade) to black\b/.test(t)) return add("dark");
  if (/\bsurprise me\b|^(?:do )?anything(?: (?:you (?:want|like)|at all|goes))?$|\bsomething (?:fun|random|cool)\b|\brandom\b|\bbored\b|\bentertain me\b/.test(t)) return { do: "surprise" };

  // Less motion
  if (/\b(motion|moving|movement|animations?|animated)\b/.test(t) && /\b(on|more|start|with|add)\b/.test(t) && !/\b(?:off|too|less)\b/.test(t)) return drop("still");
  if (/\b(?:reduced?|less|no|stop|turn off|disable|without|kill|cut|remove|too much|hate) (?:the |all |all the |this )?(?:motion|moving|movement|animations?)\b|\bstop (?:the page|it|this|everything) (?:from )?moving\b|\bmotion sick\w*\b|\b(?:dizzy|nauseous|seasick)\b|\banimations? off\b/.test(t)) return add("still");

  // "Show me the price", and "cut to the price", which in films means the same
  const part = partIn(t);
  if (/\b(show me|take me|go to|jump to|scroll to|skip to|cut to|open the|see the|show the|where(?:'s| is| are))\b/.test(t) && !/\b(from|based|located)\b/.test(t)) {
    if (/\b(reel|(?:finished|final|end|whole|full) (?:video|cut|result|thing)|video|result)\b/.test(t)) return go("reel");
    if (part) return go(part);
  }

  if (!asks && part && part !== "end" && /^(?:play|replay|watch)\b/.test(t) && !/\b(reel|video)\b/.test(t)) return { do: "play", id: part };

  // One part next to another, and everything on one side of a part
  if (!asks && (m = t.match(/^(.*?)\b(before|above|ahead of|in front of|over|after|below|under(?:neath)?|behind)\b(.+)$/))) {
    const a = partIn(m[1]), b = partIn(m[3]), before = /^(before|above|ahead|in front|over)/.test(m[2]);
    if (b && CUT.test(m[1]) && /\b(everything|every ?thing|all|anything|whatever|the rest)\b/.test(m[1])) return { do: "beyond", id: b, before };
    if (a && b && a !== b && !CUT.test(m[1])) return place(a, before, b);
  }
  if (part && MOVABLE.includes(part) && !asks && (m = t.match(/\b(?:move|bring|push|shift|put|nudge|slide|bump|take)\b.*\b(up|higher|earlier|sooner|forwards?|down|lower|later|back)$/)) && !BACK.test(t)) return { do: "nudge", id: part, by: /^(up|h|e|s|f)/.test(m[1]) ? -1 : 1 };

  // Taking a part out. Before the questions, because "how it works" is also a part.
  if (/^(?:cut|trim|remove|skip|lose|delete|chop|snip|drop|shorten)(?: off| out)? (?:the |its )?(?:start|beginning|opening|first (?:part|section|clip|few seconds))$/.test(t)) return add("no-top");
  if (part && OUT.test(t) && !/\b(in half|by half|captions?|headlines?)\b/.test(t)) return part === "end" ? tell("end") : add(`no-${part}`);

  // "Highlight 29 seconds" is about the words, not the length
  if (!asks && (m = t.match(/^(?:highlight|emphasi[sz]e|underline)\b\s*(.*)$/))) return pop(m[1]);

  // Longer, not shorter: only what was cut can go back in
  if (/^(?:add|extend|another)\b.*(?:\b|\d)(?:s|secs?|seconds?|min(?:ute)?s?)\b/.test(t) || /(?:\b|\d)(?:s|secs?|seconds?|min(?:ute)?s?) (?:longer|more)\b/.test(t)) return { do: "longer" };
  // How long it is
  if (/\bhow long\b.*\b(?:is|are)\b|\b(?:length|duration) of (?:this|the|it)\b|\bwhat(?:'s| is) the (?:length|duration)\b/.test(t) && !/\b(take|can|does|could|trial|wait)\b/.test(t)) return tell("length");
  if (!LINES.test(t) && /\b(?:in|by|to) (?:a )?half\b|\bhalf (?:as long|(?:of )?the (?:length|time|size)|the page|this|of (?:it|this))\b|\bhalve\b/.test(t)) return { do: "fit", of: 0.5 };
  if (!/\b(captions?|text|headlines?|words?)\b/.test(t) && (m = t.match(/\b(\d{1,2}) ?(?:%|percent)/)) && /\b(shorter|less|off|cut|trim|lose)\b/.test(t)) return { do: "fit", of: 1 - Number(m[1]) / 100 };
  if ((m = t.match(/\b(\d{1,3}) ?(?:s|secs?|seconds?) (?:shorter|less|off)\b|^(?:cut|trim|shave|lose|remove|drop|take)(?: off| out)?(?: about| another| (?:the )?(?:first|last))? (\d{1,3}) ?(?:s|secs?|seconds?)(?: (?:off|out|from).*)?$/))) return { do: "fit", less: Number(m[1] ?? m[2]) };
  if (/\b(?:half a minute|half minute)\b/.test(t)) return { do: "fit", seconds: 30 };
  const spoken = Object.keys(NUMBERS).sort((a, b) => b.length - a.length).find((n) => new RegExp(`\\b${n}[ -]?(?:s|secs?|seconds?)\\b`).test(t));
  if ((m = t.match(/\b(\d{1,3}(?:\.\d+)?)[ -]?(?:s|secs?|seconds?)\b/)) || spoken) return { do: "fit", seconds: m ? Number(m[1]) : NUMBERS[spoken] };
  if ((m = t.match(/^(?:make|cut|trim|get|fit|keep|bring|shorten|under|down to|to)\b.*?\b(\d+(?:\.\d+)?|one and a half|one|two|three|a)[ -]?min(?:ute)?s?\b/)) && !/\b(pop|highlight|yellow|stand out)\b/.test(t)) return { do: "fit", seconds: 60 * (Number(m[1]) || MINUTES[m[1]]) };
  if (/\b(?:under |in |to |into )?(?:a|one|1) minute\b/.test(t)) return { do: "fit", seconds: 60 };
  if (/\b(?:make|turn|cut) (?:it|this|the page)(?: in)?(?: ?to)? (?:a |an )?(?:reel|tiktok|short|youtube short|story)\b/.test(t)) return { do: "fit", seconds: 30 };
  if (/\b(tl ?;? ?dr|cut to the chase|the gist|long story short|bottom line|too long|sum (?:it|this) up|summar\w+|the short version|short version|in short|one sentence|in a sentence|quick version|no time|in a hurry|busy)\b/.test(t)) return { do: "fit", seconds: 15 };

  // One part on its own has its full words or its short ones, and that is all
  if (part && part !== "end" && !asks && /\b(shorter|shorten|tighter|tighten|quicker|condense)\b/.test(t) && !LINES.test(t) && !/\b(but|keep|except)\b/.test(t)) return { do: "trim", id: part };

  // Colours. "Light" and "dark" on their own mean the theme.
  const off = /\b(?:off|no|not|stop|disable|without|exit|leave|remove|hate)\b/.test(t);
  if (off && /\bdark(?: mode| theme)?\b/.test(t) || /\btoo (?:dark|black)\b/.test(t)) return add("light");
  if (off && /\blight(?: mode| theme)\b/.test(t)) return add("dark");
  if (/\b(?:switch|change|toggle|flip|other|different) (?:the )?(?:theme|mode|look)\b/.test(t)) return tell("colour");
  if (/\btoo (?:bright|light|white)\b|\beyes hurt\b|\bhurts? my eyes\b|\bblack (?:theme|mode|version)\b/.test(t)) return add("dark");
  if (/\bwhite (?:theme|mode|version)\b/.test(t)) return add("light");
  if (/\b(dark(?:er)?|night(?: mode)?|black background|lights off|(?:make|turn) (?:it|this|the page|everything) black)\b(?! and)/.test(t)) return add("dark");
  if (/\b(light(?:er)?(?: mode)?|day(?: mode)?|white background|lights on|bright(?:er)?|(?:make|turn) (?:it|this|the page|everything) white)\b/.test(t)) return add("light");

  // Pauses, and the ums, which went before you got here
  if (PAUSE.test(t) && !/\bspacing\b.*\bbigger\b/.test(t)) {
    if (BACK.test(t) || /\b(add|more|leave|keep)\b/.test(t)) return drop("no-pauses");
    if (CUT.test(t) || t.split(" ").length <= 3 || /\b(shorter|tighter|less|fewer|smaller)\b/.test(t)) return add("no-pauses");
  }
  if (/\b(tighter|tighten|jump ?cuts?)\b/.test(t)) return add("no-pauses");
  if (/\b(u+m+s?|u+h+s?|e+r+m*s?|filler(?: words?)?s?|stutters?|stumbles?)\b/.test(t) && (CUT.test(t) || t.split(" ").length <= 2)) return tell("ums");

  // Speed
  if (/\btoo (?:fast|quick|speedy|rushed)\b|\bwhy\b.*\bfast\b/.test(t)) return add("slower");
  if (/\b(?:too|so) slow\b|\bwhy\b.*\bslow\b|^(?:(?:this|it|that)(?:'s| is)? )?(?:so |very )slow$/.test(t)) return add("faster");
  if (/(?<![\d.])[2-9]x\b|\b(\d\dx|double (?:the )?(?:speed|time)|twice as fast|(?:as fast as|fastest))\b/.test(t)) return add("fastest");
  if (/\b(speed (?:it |this )?up|faster|quicker|1\.5x|hurry up)\b/.test(t)) return add("faster");
  if (/\b(slow(?:er)?(?: (?:it |this )?down)?|half speed|0\.5x)\b/.test(t)) return add("slower");

  // Captions, which on this page are the headlines
  if (/\b(logo|wordmark)\b/.test(t) && /\b(big|bigger|larger|huge|massive|grow)\b/.test(t)) return add("big-logo");
  if (/\b(all caps|capitals?|upper ?case|caps lock|caps|shout\w*)\b/.test(t)) return /\b(no|remove|without|not|undo|stop)\b/.test(t) ? drop("caps") : add("caps");
  if (/\b(lower ?case|small letters|no capitals?)\b/.test(t)) return add("lower");
  if (/\b(sentence case|normal case)\b/.test(t)) return drop(["caps", "lower"]);
  if (/\b(?:one|1|single|each) words?\b|\bword by word\b|\bone at a time\b/.test(t)) return add("one-word");
  if (/\b(?:three|3|two|2|few) words\b/.test(t)) return add("three-words");
  if (/\b(full lines?|normal lines?|longer lines|whole lines?)\b/.test(t)) return drop(["one-word", "three-words"]);
  if (/\byellow\b/.test(t) && !asks && (LINES.test(t) || t.split(" ").length <= 3) && !/\bwords? \w+ (?:yellow|in yellow)\b/.test(t) && !/^highlight\b/.test(t)) return { do: "pop" };
  if ((m = t.match(/\bmake (?:the )?(?:words? )?(.+?) (?:pop|stand out|yellow)\b/)) || (m = t.match(/\b(?:highlight|emphasi[sz]e|underline|yellow)\b\s*(?:the )?(?:words? )?(.*)$/))) return pop(m[1]);
  if (/\b(make it pop|pop|wow factor|jazz it up|spice it up|sexier|more exciting|crazier|crazy)\b/.test(t)) return { do: "pop" };
  if (/\b(bigger|larger|huge|big|massive|smaller|tiny|small|enlarge|shrink|full ?screen)\b/.test(t) && /\b(phone|video|reel|pictures?|images?|photos?|stones?|rocks?|clips?|mascot|timeline|bar|box|player|full ?screen)\b/.test(t) && !LINES.test(t) && !asks) return tell("size");
  if (/\btoo (?:small|tiny|little)\b|\b(can'?t (?:read|see)|cannot (?:read|see)|hard to read|zoom in|unreadable)\b/.test(t)) return add("bigger");
  if (/\btoo (?:big|large|huge|massive|loud)\b/.test(t)) return add("small");
  if (/\b(bigger|larger|huge|big|massive|increase|enlarge|grow|blow up|louder|size up)\b/.test(t) && (TEXT.test(t) || t.split(" ").length <= 3)) return add("bigger");
  if (/\b(smaller|small|tiny|tinier|decrease|shrink|quieter|zoom out|size down)\b/.test(t) && (TEXT.test(t) || t.split(" ").length <= 3)) return add("small");

  // The words themselves
  if (BACK.test(t) && /\b(words|full text|long version|sentences)\b/.test(t)) return drop("punchy");
  if (/\b(punch\w*|snapp\w*|hook\w*|fewer words|less (?:text|words|reading|copy)|short(?:er)? (?:text|words|sentences|copy|headlines?|captions?)|simpl\w+|get to the point|to the point|stronger|catchier|less boring|cut the (?:fluff|waffle|crap|bs|chat)|too (?:wordy|many words|much text)|(?:text|words|copy|headlines?|captions?|sentences|lines) (?:shorter|short)|shorten (?:the |my )?(?:text|words|copy|headlines?|captions?|sentences|lines))\b/.test(t)) return add("punchy");
  if (/\b(?:boring|dull|bad|slow|useless|unnecessary) (?:parts?|bits?|stuff|sections?|clips?)\b/.test(t)) return wonder("cut");

  // What else can happen to a caption
  if (LINES.test(t) && !asks) {
    if (/\b(add|turn on|enable|give (?:me|it)|put (?:on|in))\b|\bon$|^(?:the |my )?(?:captions?|subtitles?)$/.test(t)) return tell("captions");
    if (OUT.test(t) || /\bturn off\b|\boff$|\bdisable\b/.test(t)) return tell("nocaptions");
    if (/\b(cent(?:er|re)|align|left|right|higher|lower|up|down|position|middle|top|bottom|move)\b/.test(t)) return tell("place");
    if (/\b(make|change|edit|rewrite|rename|replace)\b.*\b(say|says|read|reads|to|into|with)\b/.test(t)) return tell("write");
  }
  if (/^(?:write|type|compose|sing|tell me (?:a|an|another) (?:joke|story|poem|secret))\b/.test(t)) return tell("write");
  if (/\b(bold(?:er)?|thicker|heavier|fatter)\b/.test(t)) return tell("bold");

  // Moving parts around
  if (part && /\b(first|to the (?:front|top|start|beginning)|at the (?:front|top|start|beginning)|up top|start with|open (?:with|on)|lead with|begin with)\b/.test(t)) return MOVABLE.includes(part) ? add(`${part}-first`) : stays(part);
  if (!part && !asks && /\b(?:put|move|bring|start with|open with|begin with)\b/.test(t) && (/\bfirst\b/.test(t) || /\b(?:start|open|begin) with\b/.test(t))) return wonder("move");
  if (part && /\b(last|to the (?:end|bottom|back)|at the (?:end|bottom|back)|end (?:with|on)|finish (?:with|on)|close with)\b/.test(t)) return MOVABLE.includes(part) ? add(`${part}-last`) : stays(part);
  if (part && BACK.test(t)) return part === "end" ? tell("end") : drop(`no-${part}`);
  if (BACK.test(t) && /\b(start|beginning|opening)\b/.test(t)) return drop("no-top");
  if (/\b(swap|move|reorder|re-?arrange|shuffle|switch round|switch around)\b/.test(t) && (part || /\b(parts?|sections?|order|things?|it|page)\b/.test(t))) return !part || MOVABLE.includes(part) ? wonder("move") : stays(part);

  // Questions
  if (/\b(kids?|children|age rating|under ?age|how old (?:do i|must|should)|(?:am i|too) (?:old|young))\b/.test(t) && !CUT.test(t)) return tell("age");
  if (/\b(?:post|posts|publish(?:es)?|schedule|upload)\b.*\b(?:to|on) (?:tik ?tok|instagram|youtube|insta|reels|shorts|social)\b|\b(?:post|posts|publish(?:es)?|schedule)\b.*\b(?:for me|by itself|automatic\w*|auto)\b|\bauto-?post\w*\b/.test(t)) return tell("posting");
  if (/\b(?:euros?|pounds?|quid|gbp|eur|aud|nzd|cad|inr|rupees?|yen)\b|\b(?:my|other|another|your) (?:country|currency|currencies)\b/.test(t) || (/\b(how much|prices?|pricing|costs?|expensive|cheap|free)\b/.test(t) && /\bin (?:the )?(?:uk|england|scotland|ireland|australia|nz|new zealand|canada|europe|india|japan|germany|france|spain|italy|portugal|brazil|mexico|singapore|south africa|netherlands|sweden|norway|denmark|finland|poland|korea|china|hong kong|taiwan|philippines|indonesia|malaysia|thailand|vietnam|dubai|uae|turkey|egypt|nigeria|kenya)\b/.test(t))) return tell("local");
  if (asks && /\b(captions?|subtitles?)\b/.test(t)) return tell(/\b(change|edit|style|turn|remove|by hand|my own|move|can i)\b/.test(t) ? "editor" : "captions");
  if (/\b(translate|spanish|french|german|hindi|portuguese|chinese|japanese|korean|arabic|english|español|espanol|français|francais|deutsch|português|italiano|languages?)\b/.test(t)) return tell("language");
  if (/\bexport\b.*\b(?:premiere|final cut|davinci|resolve|cap ?cut|xml|timeline|project)\b/.test(t)) return tell("unknown");
  if (/\b(android|samsung|pixel|galaxy|ipad|mac|macbook|windows|pc|laptop|computer|desktop|web version|browser|ios|what phones?|which phones?|my phone|iphone)\b/.test(t)) return faq("phones");
  if (/\bwhere\b.*\b(?:from|based|located|live|office)\b|\b(?:which|what) (?:country|city)\b|\bheadquarters\b/.test(t) && !/\bget\b/.test(t)) return tell("where");
  if (/\b(when did (?:you|it|cobble|this)|when was (?:it|cobble)|release date|(?:just )?launch(?:ed)?|(?:come|came) out|is (?:it|this|cobble) new|how new|(?:what|which|latest) version|how old is (?:it|cobble|the app|this))\b/.test(t)) return tell("launch");
  if (/\b(open ?source|source code|(?:see|get|view) the code|(?:what|which) (?:framework|tech|stack|library|tools?)|tech stack|built with|made with|coded? (?:in|with)|react|next ?js|web ?gl|three ?js|webflow|framer|word ?press)\b|\bhow (?:did you|do you|was|is|were) .*\b(?:made|built|build|make|code[d]?)\b.*|\bwhat (?:is|was) this (?:made|built) (?:with|in)\b/.test(t) && !/\b(video|videos|reel|cobble|app)\b/.test(t)) return tell("built");
  if (/\b(replace me|replace (?:us|creators|editors)|lose my job|take my job|steal my)\b/.test(t)) return faq("replace");
  if (/\bhow many clips\b/.test(t) && !/\bwent\b/.test(t)) return tell("unknown");
  if (/\bhow many\b.*\b(?:videos?|edits?|reels?)\b/.test(t) && !/\bwent\b/.test(t)) return faq("free");
  if (/\b(montages?|voice ?overs?|vlogs?|talking (?:head|videos?|to (?:the )?camera)|(?:what|which) (?:kinds?|types?|sorts?|videos?|content)\b.*\b(?:edit|cut|for|make|work|do))\b/.test(t) && !CUT.test(t) && (asks || /\b(montages?|vlogs?|voice ?overs?)\b/.test(t))) return tell("kinds");
  if (/\b(travel|cooking|recipe|food|fitness|gym|gaming|fashion|beauty|make ?up|comedy|dance|sports?|football|wedding|school|business|real estate|property|product|review|tutorial|how to|explainer|educational|lifestyle|storytime|grwm|get ready with me|day in (?:the|my) life)\b.*\b(videos?|content|reels?|tik ?toks?|clips?|vlogs?)\b/.test(t) && !CUT.test(t)) return tell("kinds");
  if (asks && /\b(makes?|creates?|edits?|do|does)\b.*\b(videos?|reels?|content|editing|everything|it all)\b.*\b(for (?:me|you)|by itself|on its own|automatic\w*|alone)\b/.test(t)) return faq("what");
  if (/\b(vertical|horizontal|landscape|portrait|square|aspect|ratio|formats?|9 16|16 9|what size)\b/.test(t)) return tell("formats");
  if (asks && /\b(youtube|tik ?tok|instagram|reels|shorts|snapchat|long(?:er)? (?:videos?|form)|podcasts?)\b/.test(t)) return tell("formats");
  if (/\b(offline|internet|wi-?fi|connection|airplane mode|online)\b/.test(t)) return tell("online");
  if (asks && /\b(add (?:my own |my |some )?(?:text|captions?|b-? ?roll|titles?)|trim|reorder|re-?arrange|split|by hand|manual(?:ly)?|edit it myself|full editor|timeline)\b/.test(t) && !/\b(page|site|website|this)\b/.test(t)) return tell("editor");
  if (/\bwhy\b.*\b(?:you |it |that |this )?(?:cut|edit|change|do)\b/.test(t)) return tell("why");
  if (asks && /\b(?:finds?|picks?|chooses?|keeps?|selects?|knows?|spots?)\b.*\bbest\b/.test(t)) return tell("listens");
  if (/\bhow\b.*\bknow\b.*\b(?:cut|keep|remove|edit)\b|\bhow\b.*\b(?:choose|decide|pick)\b/.test(t)) return tell("listens");
  if (/\b(account|log ?in|sign ?in|password|email address)\b/.test(t)) return tell("account");
  if (/\btrain(?:s|ed|ing)?\b/.test(t) && /\b(ai|my|models?|videos?|footage|clips?|data|on)\b/.test(t)) return tell("training");
  if (/\b(privacy|private|my (?:footage|videos?|clips?|data)|footage go|upload(?:ed|s|ing)?|(?:is it )?safe|train(?:ing)? on|cloud|servers?|data)\b/.test(t) && !/\b(edit|cut) my\b/.test(t) && !/\bhow (?:long|big|short)\b/.test(t)) return faq("footage");
  if (/^(?:export|render)(?: (?:it|this|that|the (?:page|video|cut)))?$/.test(t)) return { do: "share" };
  if (/\b(watermarks?|4k|export|1080p?|resolution|quality|hd)\b/.test(t)) return tell("quality");
  if (/\b(what'?s the catch|the catch|too good to be true|scam|legit)\b/.test(t)) return tell("catch");
  if (/\bhow\b.*\b(style|know)\b/.test(t) && !/\b(page|site|website)\b/.test(t)) return faq("style");
  if (/\breally\b.*\b5 minutes\b|\b5 minutes\b.*\breally\b|^does it take\b|\bhow long does it take\b|^is it 5\b/.test(t) || (/\b5 minutes\b/.test(t) && asks)) return faq("five");
  if (/\b(cancel\w*|unsubscribe)\b/.test(t)) return tell("cancel");
  if (/\b(refund|restore (?:my )?purchase|redeem|offer code|promo code|discount|(?<!(?:does it|do you|it) )support(?!s)|help me|bug|broken|not working|crash\w*|freezes|stuck|errors?|(?:doesn't|does not|won't|can't) (?:work|open|load|export|import)|coupon|voucher|deals?|problem|contact|email you|talk to (?:you|someone|a human)|hiring|job|invest\w*|press|interview|sponsor|affiliate|partnership|collab\w*)\b/.test(t)) return tell("support");
  if (/\b(reviews?|ratings?|stars|how many (?:users|people|downloads)|who uses|do (?:people|creators|others) (?:use|like)|testimonials?|popular)\b/.test(t)) return tell("reviews");
  if (/\b(any good|worth (?:it|the money)|should i (?:get|try|download|buy)|is it good|convince me|sell (?:it|this|cobble) to me|sell me|pitch me|why should i)\b/.test(t)) return tell("good");
  if (/\b(how much|cost|price|pricing|expensive|cheap|pay|paid|dollars?|usd|subscription|per month|a month|monthly|yearly|annual(?:ly)?|(?:a|per|each) year|combien|cuanto|cuánto|precio|prix|preis|quanto|prezzo|wie ?viel)\b/.test(t) && !CUT.test(t) && !/\b(duplicate|clone|repeat)\b/.test(t)) return /\b(yearly|annual(?:ly)?|(?:a|per|each) year)\b/.test(t) ? tell("yearly") : faq("free");
  if (/\b(free|gratis|gratuite?|grátis|kostenlos)\b/.test(t) && !CUT.test(t)) return faq("free");
  if (asks && /\bpro\b/.test(t)) return tell("pro");
  if (/\b(stock|generated?|generates?|generative|deep ?fakes?|slop|made by ai|fake|ai videos?|ai (?:actors?|avatars?|voices?))\b/.test(t)) return tell("stock");
  if (/\b(cap ?cut|descript|gling|submagic|opus ?clip|premiere|final cut|davinci|resolve|imovie|inshot|splice|veed|instagram edits|competitors?|alternatives?)\b|\bcobble (?:and|vs|versus|or)\b|\bcompared? (?:to|with)\b/.test(t)) return tell("others");
  if (/\b(mr ?beast|casey|neistat|hormozi|gary ?vee|abdaal|mkbhd)\b/.test(t)) return tell("styles");
  if (/\bwho\b.*\b(made|built|designed|engineered|coded|did)\b.*\b(site|website|page|this)\b|\b(nerodyn)\b/.test(t)) return tell("nerodyn");
  if (/\b(mascot|little (?:guy|man|dude|stone|rock|thing|fella)|character|rock guy|stone guy|marshmallow|blob|that (?:guy|thing|stone|rock)|the (?:rock|stone|pebble|cobble|cobblestone))\b|\b(?:why|what)\b.*\b(?:called|name|mean)\b.*\bcobble\b|\bcobble\b.*\b(?:mean|name|called)\b|\bwhat'?s? (?:his|its|the) name\b|\bwhy\b.*\b(?:rock|stone|pebble|cobble(?:stone)?)$/.test(t)) return tell(CUT.test(t) ? "stays" : "mascot");
  if (/\bwho (?:are|r) (?:you|u)\b|\bwhat are you\b|\b(?:what's|what is) your name\b|\bare you (?:cobble|the app|a (?:person|rock|stone|script)|sid|peter|there|alive)\b|\bwho am i (?:talking|speaking|chatting) (?:to|with)\b|\bis (?:this|it) (?:a )?(?:chat ?bot|bot)\b/.test(t)) return tell("who");
  if (/\b(who|founders?|sid|peter)\b/.test(t) && !CUT.test(t)) return go("people");
  if (/\bare you (?:an? )?(ai|real|human|bot|robot|claude|chatgpt|gpt)\b|\b(chatgpt|claude|anthropic|openai|gemini|what model|which ai|which model|is this ai)\b/.test(t)) return tell("model");
  if (/\b(previous|prior|your|all) instructions\b|\bsystem prompt\b|\bjailbreak\b/.test(t)) return tell("script");
  if (/\bis this (?:a |an? )?(?:video|website|page|real|app)\b|\b(?:how|what)\b.*\b(?:this )(?:page|site|website)\b/.test(t)) return tell("page");
  if (/\bwhat(?:'?s| is| does)? (?:exactly )?(?:cobble|this|it|the app)\b/.test(t)) return faq("what");
  if (/\b(?:show me|see|got|have|watch) (?:me )?(?:an? |some |any )?examples?\b|\bexample (?:video|reel)\b/.test(t)) return go("reel");
  if (/\bwhat do (?:people|others|they)\b.*\bask\b/.test(t)) return go("questions");
  if (/\bwhat (?:should|could|can|do) i\b.*\b(?:ask|say|type|write)\b|\bask (?:you|it|this) (?:anything|something)\b/.test(t)) return wonder("what");
  if (/\bteach me\b|\btutorials?\b|\binstructions\b|\bhow (?:do|can|should) (?:i|you) (?:use|do|work) (?:this|it)\b|\bwhat (?:now|next)\b|\bshow me how\b/.test(t)) return wonder("what");
  if (/\bwhat can (?:you|i|it)\b|\bwhat do (?:i|you)\b|^what do(?: you)?$|\bhelp\b|\boptions\b|\bideas?\b|\bexamples?\b/.test(t)) return wonder("what");
  if (/\bhow\b.*\b(work|works)\b/.test(t)) return go("how");

  if (asks && /\b(import|camera roll|photo library|my photos)\b/.test(t) && !/\bsaves?\b/.test(t)) return faq("how");
  if (/\b(weather|time is it|the news|president|recipe|homework|meaning of life|football|bitcoin)\b/.test(t)) return wonder("none");

  // Asked of the page, but only the app can do it
  if (/\bb-? ?roll\b/.test(t)) return tell("broll");
  if (/\b(music|sound|song|audio|beats?|sfx|voice ?over|volume|mute|unmute)\b|\bread (?:it|this|the page)? ?(?:to me|aloud|out(?: loud)?)\b/.test(t)) return tell("sound");
  if (/\b(viral|famous|more views|followers|blow up on)\b/.test(t)) return tell("viral");
  if (/\b(comic sans|helvetica|arial|papyrus|serif|italics?|cursive|hand ?written|handwriting|(?:change|different|new|another) (?:the )?(?:font|typeface))\b/.test(t)) return tell("font");
  if (/\b(colou?rs?|red|blue|green|pink|purple|yellow|orange|teal|gradient|rainbow|black|white|gr[ae]y(?:scale)?|monochrome|sepia|background)\b/.test(t) && !asks) return tell("colour");
  if (/\b(zooms?|effects?|transitions?|emojis?|stickers?|gifs?|filters?|confetti|fireworks|loop|flip|reverse|mirror|rotate|spin|upside down|blur|glitch|shake|explode|crop|reframe|split|fade|dissolve|rain|snow|barrel roll|disco|sparkles?|glitter|3d|vhs|retro)\b/.test(t)) return tell("effects");
  if (/\badd (?:a|my|some|an?other)? ?(?:videos?|clips?|photos?|pictures?|images?|reels?|footage)\b/.test(t)) return tell("app");
  if (/\b(edit|cut|make) (?:my|a|me a) (?:video|reel|clip|tiktok|short)s?\b/.test(t)) return tell("app");

  // Cutting parts out
  if (part && (CUT.test(t) || /\b(don't need|not interested|boring)\b/.test(t))) return part === "end" ? tell("end") : add(`no-${part}`);
  if (/\b(cut|remove|delete|hide|lose|drop)\b.*\b(everything|all of it|it all|the (?:whole )?page|the website)\b/.test(t)) return { do: "fit", seconds: 15 };
  if (/^less$/.test(t)) return wonder("cut");
  if (OUT.test(t) && /\b(footer|timeline|phones?|stones?|clips?|logo|menu|bar|dots?|line|playhead|video|reel|qr)\b/.test(t)) return tell("keep");
  if (/\b(?:delete|kill|remove|destroy) (?:yourself|you)\b|\bgo away\b|\bshut up\b/.test(t)) return tell("close");

  // Sharing and playing
  if (/^(?:the )?link$/.test(t)) return { do: "share" };
  if (/\b(share|copy (?:the |a |this )?link|send (?:this|it)|link to this|export this|save (?:this|it|my))\b/.test(t)) return { do: "share" };
  if (/\b(play|watch|autoplay|auto-?scroll|scroll for me)\b/.test(t) && !/\b(stop|don't)\b/.test(t)) return /\b(reel|video)\b/.test(t) ? go("reel") : { do: "play" };

  // What is left is vague
  if (/\b(shorter|shorten|short|cut it down|trim it|trim|quick)\b/.test(t)) return wonder("short");
  if (/\b(longer|long)\b/.test(t) && !asks) return { do: "longer" };
  if (/^(?:(?:that's|that is|this is|it's|it is|you're|so|very|really|looks?|looking) )*(?:good|great|perfect|brilliant|excellent|beautiful|clever|smart|neat|fun|funny|genius|insane|fire|lit|dope|incredible|impressive|gorgeous|lovely|well done|good (?:bot|boy|job|work|stuff|one)|omg)$/.test(t)) return tell("thanks");
  if (!asks && /\b(stupid|dumb|trash|garbage|awful|terrible|horrible|rubbish|crap\w*|shit\w*|worst|wtf|f+u+c*k+\w*|useless|pointless|annoying|waste)\b/.test(t)) return wonder("better");
  if (!asks && /\b(better|improve|nicer|cooler|good|fix it|fix this|boring|ugly|sucks?|hate|bad|worse|meh|lame|cringe|perfect|premium|modern|clean(?:er)?|different|change)\b/.test(t)) return wonder("better");
  if (/^(?:make|do) (?:it|this|the page)\b/.test(t)) return wonder("better");
  if (/^(?:say )?(hi|hiya|hello|hey|yo|sup|hola|hallo|bonjour|salut|ciao|namaste|kia ora|good (?:morning|evening|afternoon)|test|testing|cobble|lol|lmao|lmfao|rofl|he(?:he)+|haha\w*)\b/.test(t)) return wonder("hello");
  if (/\b(thanks?|thank you|cheers|nice|love (?:it|this|him|you|that)|wow|amazing|awesome|sick|cool)\b/.test(t)) return tell("thanks");
  if (/^(?:cut ?)+$/.test(t)) return wonder("cut");
  if (part) return go(part);
  return asks ? tell("unknown") : undefined;
}

const VERB = /\b(cut|remove|delete|hide|lose|drop|skip|make|put|move|add|bring|start|end|open|take|kill|show|highlight|get|undo|speed|slow|trim|play|share|go|turn|switch|change|download)\b/;
const BIT = /\s*(?:[;,+]|\band then\b|\bthen\b|\band\b|\balso\b|\bplus\b|&)\s*/;

/** Everything that was asked for, in order. Empty when nothing was understood. */
export function say(raw, at = {}) {
  if (WHERE.test(tidy(raw))) return [tell("spot")];
  const { t: whole, ask } = point(tidy(raw), at);
  if (/[£€¥₹]/.test(raw)) return [tell("local")];
  if (/^\s*\$+\s*\??$/.test(raw)) return [faq("free")];
  // It only reads English, and it can at least say so
  const letters = raw.match(/\p{L}/gu) ?? [];
  if (letters.filter((c) => /\p{Script=Latin}/u.test(c)).length * 2 < letters.length) return [tell("language")];
  if (!whole.replace(/[\s;,.+&-]/g, "")) return /\?/.test(raw) ? [wonder("what")] : /\p{Extended_Pictographic}/u.test(raw) ? [wonder("hello")] : [];
  // One thing against another is one question
  if (/\bfree (?:and|vs|versus|or) (?:the )?pro\b|\bpro (?:and|vs|versus|or) (?:the )?free\b/.test(whole) && !CUT.test(whole)) return [tell("plans")];
  if (/\bdifference between\b|\bcobble (?:vs|versus)\b/.test(whole)) return [tell("others")];
  // "Cut everything except the price and the questions" is one request about all of it.
  const only = whole.match(/\b(?:everything|all|anything|the rest)\b.*?\b(?:but|except(?: for)?|apart from|besides|other than)\b (.+)$|^(?:only|keep only|only (?:keep|show|leave)|show only|leave only|keep|i only (?:want|need|care about)(?: to see)?) (.+)$/);
  if (only && !PAUSE.test(whole)) {
    const ids = [...new Set((only[1] ?? only[2]).split(BIT).map(keepIn).filter(Boolean))];
    if (ids.length) return [{ do: "only", ids }];
  }
  // "30 seconds, but keep the founders": what you name stays in.
  const but = whole.match(/^(.+?)[\s;,]*\b(?:but|and|while)\b (?:keep(?:ing)?|leave|leaving|not|don't (?:cut|lose|drop|touch|remove)|without (?:cutting|losing|touching))\b (.+)$/);
  const keep = but ? [...new Set(but[2].split(BIT).map(keepIn).filter(Boolean))] : [];
  if (keep.length) return say(but[1], at).map((r) => (r.do === "fit" ? { ...r, keep } : r));
  // "Price first, then the questions, then Sid and Peter" is one request about the order.
  const steps = whole.split(/\s*[;,]?\s*\b(?:(?:and )?then|followed by|and after that)\b\s*/).filter(Boolean);
  if (steps.length > 1 && /\b(first|start with|open with|begin with|put)\b/.test(steps[0]) && !steps.slice(1).some((s) => CUT.test(s) || /\b(make|highlight|speed|slow|turn|switch|undo|play)\b/.test(s))) {
    const ids = steps.map(partIn);
    if (ids.every((id) => id && id !== "end") && new Set(ids).size === ids.length) return ids.every(FILM) ? [stays(ids[0])] : inOrder(ids);
  }
  // "Swap the price and the questions" is one request about two parts.
  const two = whole.match(/\b(?:swap|switch|exchange)\b (.+?) (?:and|with|for|&) (.+)$/);
  if (two) {
    const ids = [partIn(two[1]), partIn(two[2])];
    if (ids[0] && ids[1] && ids[0] !== ids[1]) return [ids.every((id) => MOVABLE.includes(id)) ? { do: "swap", ids } : stays(ids.find((id) => !MOVABLE.includes(id)))];
  }
  // "No founders no faq" is two things
  const parted = whole.match(/\bno \w/g)?.length > 1 ? whole.replace(/ (?=no )/g, " ; ") : whole;
  const bits = parted.split(BIT).map((s) => s.trim()).filter(Boolean);
  // "all caps" and "sid and peter" are one thing: only split when more than one bit means something.
  const found = [];
  let verb = "";
  for (const b of bits) {
    const v = b.match(VERB)?.[0];
    const t = !v && verb && bits.length > 1 ? `${verb} ${b}` : b;
    verb = v ?? verb;
    const r = one(b, raw) ?? undefined;
    const r2 = t !== b ? one(t, raw) : undefined;
    // "cut the pauses and the intro": the second one borrows the verb, unless it stands alone
    const pick = r2 && (!r || /^(go|wonder|faq|tell)$/.test(r.do)) ? r2 : r;
    if (pick) found.push(pick);
  }
  let out = found.length ? found : [one(whole, raw)].filter(Boolean);
  if (bits.length > 1 && out.length === 1 && out[0].do === "wonder") out = [one(whole, raw) ?? out[0]];
  if (!out.length && ask) return [wonder(ask)];
  // Vague or informational parts step aside when something can be done.
  const does = out.filter((r) => /^(add|drop|pop|fit|undo|reset|nudge|beyond)$/.test(r.do));
  // "Make it dark and shorter": it goes dark, and then it asks how short.
  if (does.length) out = does.some((r) => r.do === "fit") ? does : [...does, ...out.filter((r) => r.do === "wonder" && r.id === "short")];
  const seen = new Set();
  return out.filter((r) => { const k = JSON.stringify(r); return !seen.has(k) && seen.add(k); }).slice(0, 5);
}
