/**
 * A SCRIPT THAT WAS LOST. No browser asks again for a script that didn't come, and without one of its own a page is dead:
 * its buttons do nothing. That happens to one that was put away while it loaded (opened behind another; a phone that
 * locks), and the line with it. So once it is seen again, and a request gets through, it is loaded anew: it still stands at
 * its very beginning, so nobody notices. (Never while somebody is waiting for what is on its way. And never again once the
 * film's own script is there, the last to come; nor when the reader reads.)
 *
 * It lies in the page itself, before all else, for it has to work when nothing else does. `lost`: one didn't come. `still`:
 * how many are on their way; `quiet`: seconds, while the page was seen, in which not one of them has come.
 *
 * (And its first two lines say, before the first picture of the page, whether this browser can take the film apart: if not it
 * plays a plain video, which covers the window (story.css, `.st-still`). And whether the address names a place past the door, the
 * form or some of the words: then the page opens as one that is read, and stands there from the start, its bar in ink.)
 */
export const LOST = `(function(d,w){
"VideoDecoder"in w||d.documentElement.setAttribute("data-st-tape","");
var reads=/^#(contact|transcript|st-)/.test(location.hash);
if(reads)["data-st","data-st-paper"].forEach(function(a){d.documentElement.setAttribute(a,"read")});
var away=d.hidden,lost=0,still=0,quiet=0,asks=0,beat=setInterval(look,1000);
function here(){return d.querySelector(".st-film")||!reads&&/read|nofilm/.test(d.documentElement.getAttribute("data-st"))}
function look(){
if(here())return clearInterval(beat);
if(d.hidden){away=true;quiet=0;return}
if(!away||asks)return;
var got={},n=0;
performance.getEntriesByType("resource").forEach(function(e){got[e.name]=1});
d.querySelectorAll("script[src]:not([nomodule])").forEach(function(s){got[s.src]||n++});
quiet=n===still?quiet+1:0;still=n;
if(!lost&&!(n&&quiet>12))return;
asks=1;
var stop=new AbortController(),late=setTimeout(function(){stop.abort()},6000),done=function(r){clearTimeout(late);if(r&&r.ok&&!d.hidden&&!here())location.reload();else asks=0};
fetch(location.href,{cache:"no-store",signal:stop.signal}).then(done,function(){done()})
}
w.addEventListener("error",function(e){var t=e.target;if(t&&(t.tagName==="SCRIPT"||t.rel==="stylesheet"))lost=1},true);
d.addEventListener("visibilitychange",look);
w.addEventListener("pageshow",look)
})(document,window)`;
