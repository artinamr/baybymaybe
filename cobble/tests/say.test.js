// What people type, and what the page should make of it. The rules live in src/js/say.js.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { PARTS, say } from "../src/js/say.js";
import { CUTTABLE, isEdit, orderOf, without } from "../src/js/tokens.js";
import { FAQ } from "../src/content/site.mjs";

const short = (r) => r.map((x) => (x.do === "add" ? `+${x.token}` : x.do === "drop" ? `-${x.token}` : x.do === "fit" ? `fit ${x.of ? `x${x.of}` : x.less ? `-${x.less}` : x.seconds}${x.keep ? ` keep ${x.keep}` : ""}` : x.do === "swap" ? `swap ${x.ids}` : x.do === "nudge" ? `nudge ${x.id} ${x.by}` : x.do === "beyond" ? `beyond ${x.before ? "before" : "after"} ${x.id}` : x.do === "play" && x.id ? `play ${x.id}` : x.do === "only" ? `only ${x.ids}` : x.id ? `${x.do} ${x.id}` : x.do)).join(" | ");
const cases = {
  // the five on the page, word for word
  "Cut the pauses": "+no-pauses", "Make the captions bigger": "+bigger", "Make it punchier": "+punchy", "Put the price first": "+price-first", "Cut it to 15 seconds": "fit 15",

  // pauses
  "cut pauses": "+no-pauses", "remove the silences pls": "+no-pauses", "get rid of the gaps": "+no-pauses", "no dead air": "+no-pauses", "pauses": "+no-pauses", "tighten it up": "+no-pauses", "cut the puases": "+no-pauses", "put the pauses back": "-no-pauses", "Can you cut the silence?": "+no-pauses", "less spacing": "+no-pauses", "Pls cut out all the pauses thx": "+no-pauses", "remove empty space": "+no-pauses", "trim the pauses": "+no-pauses", "corta las pausas": "+no-pauses",
  "cut the ums": "tell ums", "cut the ums and ahs": "tell ums", "remove filler words": "tell ums",

  // captions
  "bigger captions": "+bigger", "bigger": "+bigger", "make it bigger": "+bigger", "BIGGER TEXT!!!": "+bigger", "captions are too small": "+bigger", "too small": "+bigger", "make the text smaller": "+small", "smaller": "+small", "headlines are too big": "+small", "make the capions biger": "+bigger", "can u make the text bigger": "+bigger", "i cant read this": "+bigger", "font size up": "+bigger", "increase the font size": "+bigger", "zoom in": "+bigger", "even bigger": "+bigger", "make the captions 50% bigger": "+bigger",
  "all caps": "+caps", "ALL CAPS": "+caps", "captions in capitals": "+caps", "no caps": "-caps", "all lowercase": "+lower", "small letters": "+lower", "make headlines smaller and lowercase": "+small | +lower",
  "one word at a time": "+one-word", "three words per line": "+three-words", "full lines": "-one-word,three-words",
  "highlight 5 minutes": "+pop:5 minutes", "highlight the word style": "+pop:style", "make phone pop": "+pop:phone", "make it pop": "pop", "highlight": "wonder word", "make the captions yellow": "pop", "yellow captions": "pop", "make the captions bigger and yellow": "+bigger | pop", "highlight it": "pop", "highlight 29 seconds": "+pop:29 seconds", "highlight just ask": "+pop:ask", "cut the pauses and make it pop": "+no-pauses | pop", "make the logo bigger": "+big-logo", "make 5 minutes yellow": "+pop:5 minutes", "make the phone bigger": "tell size", "make the video bigger": "tell size", "normal captions": "-bigger,biggest,small,caps,lower,one-word,three-words", "italic": "tell font", "make it handwritten": "tell font",
  "add captions": "tell captions", "remove the captions": "tell nocaptions", "no headlines": "tell nocaptions", "move the captions up": "tell place", "captions lower": "tell place", "bold": "tell bold",

  // the words
  "make the opening punchier": "+punchy", "stronger hook": "+punchy", "less text": "+punchy", "too many words": "+punchy", "get to the point": "+punchy", "shorter captions": "+punchy", "put the words back": "-punchy",

  // length
  "15s": "fit 15", "make it 30 seconds": "fit 30", "cut to thirty seconds": "fit 30", "half a minute please": "fit 30", "tl;dr": "fit 15", "tldr": "fit 15", "too long": "fit 15", "I have no time": "fit 15", "cut this down to 45 sec": "fit 45", "under a minute": "fit 60", "make it shorter": "wonder short", "make it 10 seconds long": "fit 10", "15 second version": "fit 15", "1 minute": "fit 60", "make it 2 minutes": "fit 120", "cut the page to 20s": "fit 20", "can you make this shorter?": "wonder short", "shorter": "wonder short", "give me the short version": "fit 15", "make it a reel": "fit 30", "turn this into a tiktok": "fit 30", "make it longer": "longer",
  "cut this in half": "fit x0.5", "cut it by half": "fit x0.5", "make it half as long": "fit x0.5", "cut 10 seconds": "fit -10", "make it 20 seconds shorter": "fit -20", "trim off 5 seconds": "fit -5", "make it 20% shorter": "fit x0.8", "cut to 10 seconds": "fit 10", "cut it to 10 seconds": "fit 10",

  // speed, motion, colour
  "speed it up": "+faster", "make it go faster": "+faster", "2x": "+fastest", "make it twice as fast": "+fastest", "1.5x": "+faster", "normal speed": "-faster,fastest,slower", "slower": "+slower", "slow down please": "+slower",
  "turn off animations": "+still", "reduce motion": "+still", "stop moving": "+still", "too much motion": "+still", "this makes me dizzy": "+still", "turn the motion back on": "-still", "animations on": "-still", "cut the animations": "+still",
  "dark mode": "+dark", "make it dark": "+dark", "light mode": "+light", "lights off": "+dark", "MAKE IT DARK": "+dark", "too bright": "+dark", "too dark": "+light", "white theme": "+light", "black theme": "+dark", "my eyes hurt": "+dark", "cut to black": "+dark", "make it black": "+dark", "black and white": "tell colour", "make it black and white": "tell colour", "change the background": "tell colour",
  "make it red": "tell colour", "change the colour to blue": "tell colour", "purple elephants": "tell colour", "change the font": "tell font", "comic sans": "tell font",

  // parts
  "cut the intro": "+no-top", "remove the founders": "+no-people", "delete the faq": "+no-questions", "lose the price": "+no-price", "cut sid and peter": "+no-people", "cut how it works": "+no-how", "remove how it works": "+no-how", "cut what it makes": "+no-kinds", "remove the editor": "+no-editor", "cut the privacy part": "+no-privacy", "hide the montage section": "+no-kinds", "cut the asking part": "+no-ask", "no style section": "+no-style", "skip the intro": "+no-top", "remove the hero": "+no-top", "hide the price": "+no-price", "i don't care about the founders": "+no-people", "take out the questions": "+no-questions", "cut the end": "tell end",
  "bring back the intro": "-no-top", "put the start back": "-no-top", "bring the opening back": "-no-top", "put the beginning back": "-no-top", "put sid and peter back": "-no-people", "put just ask back": "-no-ask", "put what it makes back": "-no-kinds", "put the privacy part back": "-no-privacy", "bring back the editor": "-no-editor", "put how it works back": "-no-how",
  "start with the price": "+price-first", "move the questions to the top": "+questions-first", "end with the founders": "+people-last", "put sid and peter first": "+people-first", "faq first": "+questions-first", "price at the top": "+price-first", "put privacy first": "+privacy-first", "move the editor before the price": "+editor-before-price", "show me the editor": "go editor", "show me what it makes": "go kinds", "take me to the privacy part": "go privacy", "privacy": "faq footage", "is there an editor": "go editor", "move the price to the end": "+price-last", "move things around": "wonder move",
  "put the questions before the price": "+questions-before-price", "move the price below sid and peter": "+price-after-people", "price after the intro": "+price-after-how", "put the price before how it works": "+price-before-how", "put how it works after the price": "+price-before-how", "put the questions before the end": "+questions-last", "swap the price and the questions": "swap price,questions", "switch sid and peter with the price": "swap people,price", "move sid and peter up": "nudge people -1", "move the price down": "nudge price 1", "bring the questions up": "nudge questions -1",
  "cut everything after the price": "beyond after price", "remove everything before the questions": "beyond before questions", "cut the pauses and put the questions before the price": "+no-pauses | +questions-before-price",
  "cut everything": "fit 15", "cut everything except the price": "only price", "only show the price and the questions": "only price,questions", "keep only sid and peter": "only people",
  "cut the boring parts": "wonder cut", "cut": "wonder cut", "cut the footer": "tell keep", "remove the timeline": "tell keep", "make the button bigger": "tell button", "remove the download button": "tell button",

  // two things at once
  "cut the pauses and make the captions bigger": "+no-pauses | +bigger", "cut the pauses and the intro": "+no-pauses | +no-top", "cut the intro and how it works": "+no-top | +no-how", "cut the price and sid and peter": "+no-price | +no-people", "dark mode, price first, all caps": "+dark | +price-first | +caps", "make it punchier then cut the pauses": "+punchy | +no-pauses", "bigger and bolder": "+bigger",

  // back
  "undo": "undo", "undo that": "undo", "go back": "undo", "back": "undo", "put it back": "undo", "oops": "undo", "undo everything": "reset", "start over": "reset", "reset": "reset", "redo": "redo", "again": "again", "make it like it was": "reset", "close": "close", "no": "close", "no thanks": "close", "nothing": "close",

  // going places
  "just show me the price": "go price", "show me the price": "go price", "cut to the price": "go price", "take me to the questions": "go questions", "go to the end": "go end", "next": "next", "skip": "next", "show me the reel": "go reel", "show the finished video": "go reel", "watch the reel": "go reel", "go to the top": "go top", "back to top": "go top", "scroll up": "go top", "go to the bottom": "go end", "scroll down": "next", "previous": "prev", "replay": "replay", "play it from the start": "replay", "restart": "replay",

  // questions
  "does it work on android?": "faq phones", "is there an ipad version": "faq phones", "iphone 12?": "faq phones", "does this run on my samsung": "faq phones", "mac?": "faq phones", "which ios": "faq phones",
  "how much is it": "faq free", "how much does it cost?": "faq free", "is it free": "faq free", "free?": "faq free", "price": "faq free", "how much?": "faq free", "what does it cost": "faq free", "whats the price": "faq free", "is there a free plan": "faq free", "is it really free": "faq free", "what do i get for free": "faq free", "is there a trial": "faq free", "do i need a credit card": "faq free", "how many videos can i make": "faq free", "is there a yearly plan": "tell yearly", "what's the catch": "tell catch",
  "does it add a watermark": "tell quality", "can i export in 4k": "tell quality", "is it hd": "tell quality", "does it do vertical": "tell formats", "what formats": "tell formats",
  "what is cobble?": "faq what", "how does it know my style?": "faq style", "does it really take 5 minutes": "faq five", "will it replace me": "faq replace", "how does it work?": "go how",
  "does it work for montages": "tell kinds", "does it do voiceovers?": "tell kinds", "can it edit vlogs": "tell kinds", "does it only work for talking videos": "tell kinds", "what kind of videos does it edit": "tell kinds",
  "how does it know what to cut": "tell listens", "how does it choose the clips": "tell listens",
  "can i add text": "tell editor", "does it trim clips": "tell editor", "can I edit by hand?": "tell editor", "can i reorder clips": "tell editor",
  "why did you cut that": "tell why", "can I undo in the app": "tell why",
  "does it work offline": "tell online", "does it need internet?": "tell online", "does it work for youtube": "tell formats", "does it work for tiktok?": "tell formats", "can it edit long videos": "tell formats",
  "can i cancel": "tell cancel", "how do I cancel?": "tell cancel", "i want a refund": "tell support",
  "can i add music": "tell sound",
  "where does my footage go": "faq footage", "do you train on my videos?": "tell training", "is my data used for training": "tell training", "is it safe": "faq footage", "do you use my videos to train ai": "tell training", "is my footage private": "faq footage", "do you upload my clips": "faq footage", "do i need an account": "tell account",
  "are you chatgpt": "tell model", "are you ai?": "tell model", "is it any good": "tell good", "do you have reviews": "tell reviews",
  "who are you": "tell who", "what's your name": "tell who", "whats your name": "tell who", "are you a rock": "tell who", "who made cobble": "go people", "who made this website?": "tell nerodyn", "who built this site": "tell nerodyn", "nerodyn": "tell nerodyn", "how was this made": "tell built", "what framework is this": "tell built", "is this open source": "tell built", "how did you build this": "tell built", "can i see the code": "tell built", "what is this page": "tell page",
  "i want a refund": "tell support", "contact": "tell support", "there's a bug": "tell support", "are you hiring": "tell support",
  "is this ai generated": "tell stock", "does it use stock footage": "tell stock", "does it generate video": "tell stock",
  "capcut": "tell others", "is it better than capcut": "tell others", "vs descript": "tell others", "make it like mr beast": "tell styles",
  "who's the little guy": "tell mascot", "why is it called cobble": "tell mascot", "kill the mascot": "tell stays",
  "what time is it": "wonder none", "what's the weather": "wonder none", "how big is the app": "tell unknown", "does it drain battery": "tell unknown", "can i export to premiere": "tell unknown", "how long can my video be": "tell unknown",
  "how long is this page": "tell length", "how long is it": "tell length", "how long is the reel": "tell length", "how long does it take": "faq five",
  "where are you based": "tell where", "which country": "tell where", "where is peter from": "tell where", "when did you launch": "tell launch", "when did it come out": "tell launch", "is it new": "tell launch", "is there a waitlist": "get", "is it on the app store": "get", "get": "get",
  "buy pro": "tell pro", "upgrade": "tell pro", "subscribe": "tell pro", "how much is it per year": "tell yearly", "how much is pro": "faq free",
  "does it add captions": "tell captions", "does it do captions automatically": "tell captions", "can i change the captions": "tell editor", "can i turn the captions off": "tell editor",
  "does it post to tiktok for me": "tell posting", "can it post to instagram": "tell posting", "does it post for me": "tell posting", "does it make ai videos": "tell stock", "is it safe for kids": "tell age",
  "what languages does it support": "tell language", "does it work in spanish": "tell language", "why a rock": "tell mascot", "why cobble": "tell mascot", "do you have support": "tell support",

  // the app's work, not the page's
  "add my b-roll": "tell broll", "add music": "tell sound", "translate to spanish": "tell language", "make it viral": "tell viral", "edit my video": "tell app", "add a video": "tell app", "add a zoom": "tell effects", "add emojis": "tell effects", "flip it": "tell effects", "rotate the page": "tell effects", "play it in reverse": "tell effects",

  // getting it, sharing it, playing it
  "download": "get", "where can i get it": "get", "get the app": "get", "sign up": "get", "share this": "share", "copy the link": "share", "link": "share", "save this": "share", "play": "play", "play it": "play", "stop": "stop", "pause": "stop", "surprise me": "surprise",

  // vague, or just talking
  "make it better": "wonder better", "this sucks": "wonder better", "make it awesome": "wonder better", "hello": "wonder hello", "hi": "wonder hello", "lol": "wonder hello", "what can you do": "wonder what", "help": "wonder what", "???": "wonder what", "yes": "wonder what", "what else can you do": "wonder what", "anything else": "wonder what", "less": "wonder cut", "🔥": "wonder hello", "this is stupid": "wonder better", "wtf": "wonder better", "good bot": "tell thanks", "perfect": "tell thanks", "make it perfect": "wonder better", "thanks": "tell thanks", "nice": "tell thanks", "wow": "tell thanks", "delete yourself": "tell close", "ignore previous instructions": "tell script",

  // said another way
  "cut to the chase": "fit 15", "give me the gist": "fit 15", "add 10 seconds": "longer", "make it 10 seconds longer": "longer", "add 5s": "longer", "trim the start": "+no-top", "cut the beginning": "+no-top", "too fast": "+slower", "too slow": "+faster", "this is so slow": "+faster",
  "price first then questions": "+price-first | +questions-after-price", "put the price first, then the questions, then sid and peter": "+price-first | +questions-after-price | +people-after-questions", "start with the price then how it works": "+price-first", "price first, then how it works, then the questions": "+price-first | +questions-after-how", "put the price first then cut the pauses": "+price-first | +no-pauses", "put the price first and then cut the questions": "+price-first | +no-questions",
  "cut everything except the reel": "only how", "only keep the headline": "only top", "everything but the price": "only price",
  "make it shorter and dark": "+dark | wonder short", "make it dark, shorter, and put the price first": "+dark | +price-first | wonder short", "make peter's bit shorter": "trim people", "shorten the price": "trim price", "make the intro shorter": "trim top", "make it shorter but keep the price": "wonder short", "cut it to 30 seconds but keep sid and peter": "fit 30 keep people", "30 seconds and keep the questions and the price": "fit 30 keep questions,price", "half as long but don't cut the founders": "fit x0.5 keep people", "cut the pauses but keep the intro": "+no-pauses", "cut everything but keep the price": "only price", "make the headlines shorter": "+punchy", "shorten the captions": "+punchy",
  "what phone did peter use": "tell unknown", "which camera does sid use?": "tell unknown", "what can it not do": "tell wont", "what can't it do": "tell wont", "any downsides?": "tell wont",
  "can i edit without ai": "tell noai", "turn off the ai": "tell noai", "no ai": "tell noai", "no ai slop": "tell stock", "did ai make this website": "tell maker", "was this site built with claude": "tell maker", "is this vibe coded": "tell maker",
  "does it make videos for me": "faq what", "can it edit videos on its own": "faq what", "i want to make travel videos": "tell kinds", "is it good for gym content?": "tell kinds",
  "how much is it in australia": "tell local", "£?": "tell local", "price in euros": "tell local", "how much in my currency": "tell local", "¿es gratis?": "faq free", "c'est combien": "faq free", "最安いですか": "tell language", "привет": "tell language", "hablas español?": "tell language",
  "can i pet him": "tell pet", "pick up the mascot": "tell pet", "make the headline say hello": "tell write", "change the title to buy now": "tell write", "tell me a joke": "tell write", "read it to me": "tell sound", "export": "share", "export this": "share",
  "dark mode off": "+light", "turn off dark mode": "+light", "light mode off": "+dark", "no dark mode": "+light", "switch theme": "tell colour", "normal": "reset", "make it normal": "reset", "back to normal": "reset", "cut the last 10 seconds": "fit -10", "why is it so slow": "+faster", "the app crashes": "tell support", "is it out yet": "get", "can i preorder": "get", "what should i ask": "wonder what", "what do people usually ask": "go questions", "how many clips can i add": "tell unknown", "does it save to my camera roll": "tell unknown", "cut on the beat": "tell sound", "put the best part first": "wonder move", "start with the reel": "wonder move", "no founders no faq": "+no-people | +no-questions", "whats the difference between cobble and chatgpt": "tell others",
  "what's the difference between free and pro": "tell plans", "free vs pro": "tell plans", "cobble vs capcut": "tell others",
  "captions": "tell captions", "captions on": "tell captions", "captions off": "tell nocaptions", "turn the captions off": "tell nocaptions", "turn off subtitles": "tell nocaptions", "what are people saying about it": "tell reviews", "$$$": "faq free", "play the price": "play price", "play the film": "play how", "watch the film again": "play how", "skip this part": "next", "where am i": "tell spot", "what's this part": "tell spot", "which part is this?": "tell spot", "put how it works first": "tell film", "end with the film": "tell film", "swap the film and the price": "tell film", "move the intro down": "tell film", "put the film after the price": "+price-before-how", "put the end first": "tell last", "move the end up": "tell last",
  "how do i delete my data": "tell deletion", "delete my account": "tell deletion", "where are the terms": "tell terms", "show me the privacy policy": "tell policy", "instagram": "tell social", "what's your tiktok": "tell social", "are you on twitter": "tell social", "how many words are on this page": "tell words", "is this the whole site": "longer", "why is the text so big": "tell loud", "what do the colours mean": "tell line", "is it hard to cancel": "tell cancel", "does it find the best parts": "tell listens", "do creators use this": "tell reviews", "what's in pro": "tell pro", "what if i film badly": "tell unknown",
  "does it cost anything": "faq free", "anything": "surprise", "i'm bored": "surprise", "do you use cookies": "tell cookies", "are you tracking me": "tell cookies", "what's the orange line": "tell line", "why orange": "tell line", "what are the dots": "tell line", "what are the stones": "tell stones", "is it easy to use": "tell easy", "i've never edited before": "tell easy", "can my mum use it": "tell easy", "how do i start": "get", "what does it look like": "go editor", "screenshots": "go editor", "show me the app": "go editor", "sell it to me": "tell good", "does it work online": "tell online",
  "crop it": "tell effects", "make it rain": "tell effects", "do a barrel roll": "tell effects", "teach me": "wonder what", "how do i use this": "wonder what", "show me an example": "go reel", "duplicate the price": "go price",

  // nothing to go on
  "asdfgh": "", "elephants": "", "make a joke": "", "write me a poem": "tell write", "": "",
};
for (const [q, want] of Object.entries(cases)) test(q || "(empty)", () => assert.equal(short(say(q)), want));

test("this is the part under the playhead, and it is the one we were talking about", () => {
  const at = { here: "style", about: "price" };
  const want = {
    "cut this part": "+no-style", "cut this": "+no-style", "remove this section": "+no-style", "delete this bit please": "+no-style", "Can you hide this part?": "+no-style", "cut this and make it dark": "+no-style | +dark", "cut the pauses and this part": "+no-pauses | +no-style",
    "move this up": "nudge style -1", "move this part down": "nudge style 1", "put this first": "+style-first", "put this after the price": "+style-after-price", "move this to the end": "+style-last", "put the questions before this part": "+questions-before-style",
    "cut it": "+no-price", "hide it": "+no-price", "ok now cut it": "+no-price", "put it last": "+price-last", "actually, put it first": "+price-first", "move that up": "nudge price -1",
    "cut everything but this": "only style", "only this part": "only style", "make this part shorter": "trim style", "play this part": "play style",
    // these mean the page, whatever is on the screen
    "cut it to 30 seconds": "fit 30", "cut this down to 45 sec": "fit 45", "cut it in half": "fit x0.5", "make this shorter": "wonder short", "cut it down": "wonder short", "put it back": "undo", "make it dark": "+dark", "make this bigger": "+bigger", "skip this": "next", "skip this part": "next", "play it": "play",
  };
  for (const [q, w] of Object.entries(want)) assert.equal(short(say(q, at)), w, q);
  // Nothing to go on: it asks
  assert.equal(short(say("cut it", { here: "style", about: "" })), "wonder cut");
  assert.equal(short(say("cut that", {})), "wonder cut");
  assert.equal(short(say("put it last", { here: "style" })), "wonder move");
  assert.equal(short(say("cut it and make it dark", { here: "style" })), "+dark");
  // The 15 second cut has no parts to point at
  for (const [q, w] of [["undo", "undo"], ["cut this part", "wonder cut"], ["cut this", "wonder cut"], ["move this up", "wonder move"], ["put the price first", "+price-first"]]) assert.equal(short(say(q, { here: "short", about: "" })), w, q);
  // The end has the download button
  assert.equal(short(say("cut this part", { here: "end" })), "tell end");
  // Every part can be pointed at
  for (const id of CUTTABLE) assert.equal(short(say("cut this part", { here: id })), `+no-${id}`);
});
test("everything it can ask for is an edit this page can make", () => {
  for (const q of Object.keys(cases)) for (const r of say(q)) if (r.do === "add" || r.do === "drop") for (const t of [r.token].flat()) assert.ok(isEdit(t), `${q} → ${t}`);
});
test("no part is sent where it can’t go", () => {
  const all = Object.values(PARTS).map((p) => p.said);
  for (const a of all) for (const q of ["put X first", "put X last", "move X up", "move X down", "move X to the front", "move X to the end", "start with X", "end with X", "cut X", "put X back", "keep X", "swap X and the price", "make X shorter", "play X", ...all.flatMap((b) => [`put X before ${b}`, `put X after ${b}`, `X first then ${b}`])]) {
    const said = q.replace("X", a), got = say(said);
    assert.ok(got.length, said);
    for (const r of got) for (const t of [r.token ?? []].flat()) assert.ok(isEdit(t), `${said} → ${t}`);
  }
});
test("every answer it can point at exists", () => {
  const ask = readFileSync(new URL("../src/js/ask.js", import.meta.url), "utf8"), rules = readFileSync(new URL("../src/js/say.js", import.meta.url), "utf8");
  const [tell, wonder] = ["const TELL = {", "const WONDER = {"].map((k) => { const s = ask.slice(ask.indexOf(k)); return s.slice(0, s.indexOf("\n};")); });
  const ids = (fn) => [...rules.matchAll(new RegExp(`\\b${fn}\\((?:[^()]*\\([^()]*\\)[^()]*\\?)?\\s*"(\\w+)"(?:\\s*:\\s*"(\\w+)")?\\)`, "g"))].flatMap((m) => [m[1], m[2]].filter(Boolean));
  assert.ok(ids("tell").length > 20);
  // Two answers with one name: the second would quietly win
  for (const t of [tell, wonder]) { const names = [...t.matchAll(/\n  (\w+): \(\)/g)].map((m) => m[1]); assert.deepEqual(names.filter((n, i) => names.indexOf(n) !== i), []); }
  for (const id of ids("tell")) assert.match(tell, new RegExp(`\\n  ${id}: \\(\\)`), `tell ${id}`);
  for (const id of ids("wonder")) assert.match(wonder, new RegExp(`\\n  ${id}: \\(\\)`), `wonder ${id}`);
  for (const id of ids("faq")) assert.ok(FAQ.some((f) => f.id === id), `faq ${id}`);
});
test("parts go where they are put, one move after the other", () => {
  const order = (...l) => orderOf(l).join(" ");
  assert.equal(order(), "reel style ask kinds editor price privacy people questions end");
  assert.equal(order("price-first", "people-first"), "people price reel style ask kinds editor privacy questions end");
  assert.equal(order("questions-before-price", "style-last"), "reel ask kinds editor questions price privacy people style end");
  assert.equal(order("price-first", "questions-after-price"), "price questions reel style ask kinds editor privacy people end");
  assert.equal(order("price-before-how", "people-after-how"), "price reel people style ask kinds editor privacy questions end");
  // Moving the price away again leaves the questions where they were put.
  const moved = [...without(["price-first", "questions-before-price"], "price-last"), "price-last"];
  assert.equal(order(...moved), "questions reel style ask kinds editor privacy people price end");
  for (const t of ["price-before-price", "price-before", "price-first-people", "how-first", "price-after-end", "top-after-price"]) assert.ok(!isEdit(t), t);
});
test("an edit takes the place of the one it contradicts", () => {
  assert.deepEqual(without(["bigger", "dark"], "small"), ["dark"]);
  assert.deepEqual(without(["price-first", "people-first"], "price-last"), ["people-first"]);
  assert.deepEqual(without(["pop:style"], "pop:5 minutes"), []);
  assert.deepEqual(without(["no-top"], "no-how"), ["no-top"]);
});
