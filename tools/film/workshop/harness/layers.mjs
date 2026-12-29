// layers.mjs <base> <P>: the layers the browser keeps round a place of the film on a first visit: which node each one belongs to, its size, why it is one
import { open, sleep } from "./chrome.mjs";
const [, , base, to] = process.argv;
const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
try {
  const cdp = await p.createCDPSession();
  await cdp.send("DOM.enable");
  await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => document.documentElement.hasAttribute("data-st-lit") && window.__story, { timeout: 60000 });
  await sleep(2500);
  await p.evaluate(() => [...document.querySelectorAll(".st-btn")].pop().click());
  await p.waitForFunction(() => window.__story.way() === null && window.__story.state().t > 0, { timeout: 20000, polling: 100 });
  await p.mouse.move(560, 740);
  const t = Date.now();
  while (Date.now() - t < 60000) { await p.mouse.wheel({ deltaY: 200 }); await sleep(50); if ((await p.evaluate(() => window.__story.state().Ps)) >= +to) break; }
  let last = null;
  cdp.on("LayerTree.layerTreeDidChange", (e) => { if (e.layers) last = e.layers; });
  await cdp.send("LayerTree.enable");
  await sleep(400);
  const P = await p.evaluate(() => window.__story.state().Ps.toFixed(3));
  console.log("P", P, "layers", last?.length);
  for (const l of last ?? []) {
    let who = "";
    if (l.backendNodeId) {
      const n = (await cdp.send("DOM.describeNode", { backendNodeId: l.backendNodeId }).catch(() => null))?.node;
      if (n) who = `${n.nodeName} ${JSON.stringify(n.attributes ?? []).slice(0, 90)}`;
    }
    const r = await cdp.send("LayerTree.compositingReasons", { layerId: l.layerId }).catch(() => null);
    console.log(`  ${l.layerId.padStart(4)} ${l.width}x${l.height} at ${l.offsetX},${l.offsetY} ${l.drawsContent ? "" : "(empty) "}${who}  ${(r?.compositingReasonIds ?? []).join(",")}`);
  }
} finally { await b.close(); }
