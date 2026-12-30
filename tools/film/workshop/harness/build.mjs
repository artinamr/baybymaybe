// node harness/build.mjs <base> : builds the lamp's shaders and says what the compiler thinks, and how long it takes
import { open } from "./chrome.mjs";
const { b, p } = await open({ w: 640, h: 360 });
p.on("console", (m) => console.log("page:", m.text().slice(0, 600)));
await p.goto(`${process.argv[2]}/?at=0&freeze=1`);
const r = await p.evaluate(async () => {
  const g = await import("/m/components/story/film/glsl.js");
  const gl = document.createElement("canvas").getContext("webgl2");
  gl.getExtension("EXT_color_buffer_float");
  const out = [];
  for (const [k, f] of [["surface", g.SURFACE], ["meet", g.MEET], ["cast", g.CAST], ["ease", g.EASE], ["lit", g.SHOW(true)]]) {
    const t = performance.now();
    const p = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, g.FULL], [gl.FRAGMENT_SHADER, f]]) {
      const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) out.push(k + ": " + gl.getShaderInfoLog(s).slice(0, 800));
      gl.attachShader(p, s);
    }
    gl.linkProgram(p);
    const ok = gl.getProgramParameter(p, gl.LINK_STATUS);
    out.push(`${k}: ${ok} ${Math.round(performance.now() - t)} ms ${ok ? "" : (gl.getProgramInfoLog(p) || "").slice(0, 1200)}`);
  }
  return out;
});
console.log(r.join("\n"));
await b.close();
