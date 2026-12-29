p = "C:/Nerodyn/story-film/player/ten/page.html"
s = open(p, encoding="utf-8").read()
a = '  if (frame.format && frame.format.startsWith("I420P1"))'
b = '''  // by way of a canvas with sixteen bits
  for (const [name, make] of [["canvas float16", () => { const c = new OffscreenCanvas(1920, 1152); const x = c.getContext("2d", { colorType: "float16", colorSpace: "srgb", alpha: false }); out.made = JSON.stringify(x.getContextAttributes()); x.drawImage(frame, 0, 0); return c; }], ["bitmap", () => createImageBitmap(frame, { colorSpaceConversion: "none" })]]) {
    try {
      const t0 = performance.now(); const src = await make();
      const x = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, x); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT, src); const ms = performance.now() - t0; const e = gl.getError();
      gl.drawArrays(gl.TRIANGLES, 0, 3); const a = new Float32Array(1920 * 4); gl.readPixels(0, 0, 1920, 1, gl.RGBA, gl.FLOAT, a);
      const g = new Set(); for (let k = 0; k < 1754; k++) g.add(a[k * 4 + 1].toFixed(5)); out[name] = `${g.size} levels, ${a[1].toFixed(4)} to ${a[1753 * 4 + 1].toFixed(4)}, ${ms.toFixed(1)} ms${e ? ", error " + e : ""}`;
    } catch (q) { out[name] = String(q).slice(0, 120); }
  }
'''
assert s.count(a) == 1
s = s.replace(a, b + a)
open(p, "w", encoding="utf-8").write(s)
