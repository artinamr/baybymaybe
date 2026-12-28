// The drawing side of the stage: stones and shots (images in a shape), the dots that fall
// where something is cut, and the dotted floor they become. WebGL2, no library.
const STONE_V = `#version 300 es
layout(location=0) in vec4 aBox;    // middle x, y, half width, half height (css px)
layout(location=1) in vec4 aTurn;   // cos, sin, kind (0 stone, 1 shot), alpha
layout(location=2) in vec4 aUv;     // left, top, right, bottom
layout(location=3) in vec4 aShape;  // n, a0, a1, a2
layout(location=4) in vec4 aPhase;  // p0, p1, p2, breaks up at the line (0 or 1)
layout(location=5) in vec2 aClip;   // keep what is right of, left of
uniform vec2 uRes;
out vec2 vQ, vAt; flat out vec4 vBox, vTurn, vUv, vShape, vPhase; flat out vec2 vClip;
void main(){
  vec2 c = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2. - 1.;
  vQ = c * 1.05;
  vec2 p = vQ * aBox.zw;
  vAt = aBox.xy + vec2(aTurn.x * p.x - aTurn.y * p.y, aTurn.y * p.x + aTurn.x * p.y);
  vBox = aBox; vTurn = aTurn; vUv = aUv; vShape = aShape; vPhase = aPhase; vClip = aClip;
  gl_Position = vec4(vAt / uRes * vec2(2., -2.) + vec2(-1., 1.), 0., 1.);
}`;
const STONE_F = `#version 300 es
precision highp float;
in vec2 vQ, vAt; flat in vec4 vBox, vTurn, vUv, vShape, vPhase; flat in vec2 vClip;
uniform sampler2D uImage;
uniform float uDpr, uLine, uS, uRowY, uFringe, uCell, uRound;
out vec4 o;
// How far inside the outline a point is, in px. The same outline the physics uses.
float inside(vec2 q){
  if (vTurn.z > .5) { vec2 p = abs(q * vBox.zw) - vBox.zw + uRound; return uRound - length(max(p, 0.)) - min(max(p.x, p.y), 0.); }
  float a = atan(q.y, abs(q.x) < 1e-6 ? 1e-6 : q.x), r = length(q), n = vShape.x;
  float R = pow(pow(abs(cos(a)), n) + pow(abs(sin(a)), n), -1. / n) * (.95 + vShape.y * cos(a + vPhase.x) + vShape.z * cos(2. * a + vPhase.y) + vShape.w * cos(3. * a + vPhase.z));
  return (R - r) * length(q * vBox.zw) / max(r, .001);
}
void main(){
  float cover = clamp(inside(vQ) * uDpr + .5, 0., 1.);
  vec3 c = texture(uImage, mix(vUv.xy, vUv.zw, vQ * .5 + .5)).rgb;
  float gap = vAt.x - uLine;
  if (vPhase.w > .5 && gap < uFringe + uCell) {
    // Close to the line a try that isn't kept turns into dots, on a grid that moves with it.
    vec2 g = vec2(gap + uS, vAt.y - uRowY), m = (floor(g / uCell) + .5) * uCell;
    float near = 1. - clamp((m.x - uS) / uFringe, 0., 1.);
    vec2 q = (vec2(m.x - uS + uLine, m.y + uRowY) - vBox.xy) / vBox.zw;
    float r = mix(uCell * .74, uCell * .3, near * near);
    vec3 d = textureLod(uImage, mix(vUv.xy, vUv.zw, q * .5 + .5), 2.).rgb;
    c = mix(c, d, smoothstep(0., .3, near));
    cover = clamp((r - distance(g, m)) * uDpr + .5, 0., 1.) * (near < .4 ? cover : step(0., inside(q)));
  }
  cover *= clamp((vAt.x - vClip.x) * uDpr + .5, 0., 1.) * clamp((vClip.y - vAt.x) * uDpr + .5, 0., 1.) * vTurn.w;
  if (cover < .003) discard;
  o = vec4(c * cover, cover);
}`;
const DOT_V = `#version 300 es
layout(location=0) in vec2 aHome;   // along the strip, from the middle of the row
layout(location=1) in vec4 aColor;  // a = 0: a dot of a pause, there before the line too
layout(location=2) in vec3 aSeed;
uniform vec2 uRes; uniform vec3 uAccent, uMuted;
uniform float uDpr, uLine, uS, uRowY, uGround, uPace, uCell, uShow, uRight;
out vec4 vColor; out float vR;
void main(){
  float s = uS - aHome.x, own = step(.5, aColor.a), r = uCell * .165, show = 1. - own;
  vec2 p = vec2(uLine - s, uRowY + aHome.y);
  vec3 c = uMuted;
  if (s > 0.) {
    float t = s / uPace;
    p.x = uLine - (14. + aSeed.x * 150.) * t;
    p.y += -(20. + aSeed.y * 170.) * t * own + 940. * t * t;
    show = step(p.y, uGround - 1.);
    c = mix(own > .5 ? aColor.rgb : uMuted, uAccent, smoothstep(.02, .26, t));
    r = uCell * mix(mix(.165, .3, own), .16 + .05 * aSeed.z, smoothstep(0., .34, t));
  }
  if (p.x > uRight) show = 0.;
  vR = r * uDpr; vColor = vec4(c, show * uShow);
  gl_PointSize = show > 0. ? 2. * vR + 2. : 1.;
  gl_Position = show > 0. ? vec4(p / uRes * vec2(2., -2.) + vec2(-1., 1.), 0., 1.) : vec4(2., 2., 0., 1.);
}`;
const DOT_F = `#version 300 es
precision highp float; in vec4 vColor; in float vR; out vec4 o;
void main(){ float d = length(gl_PointCoord - .5) * (2. * vR + 2.), a = clamp(vR - d + .5, 0., 1.) * vColor.a; if (a < .01) discard; o = vec4(vColor.rgb * a, a); }`;
const FLOOR_V = `#version 300 es
uniform vec2 uRes; uniform float uGround, uTall; out vec2 vAt;
void main(){ vec2 c = vec2(gl_VertexID & 1, gl_VertexID >> 1); vAt = vec2(c.x * uRes.x, uGround - uTall * c.y); gl_Position = vec4(vAt / uRes * vec2(2., -2.) + vec2(-1., 1.), 0., 1.); }`;
const FLOOR_F = `#version 300 es
precision highp float;
in vec2 vAt; uniform float uGround, uDpr, uNow, uAlpha; uniform float uRight; uniform vec3 uInk; uniform vec4 uHeap, uPhone; uniform vec4 uHit[6]; out vec4 o;
float rnd(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void main(){
  vec2 g = vec2(vAt.x, uGround - vAt.y), m = (floor(g / 9.) + .5) * 9.;
  // uHeap: middle, spread, height, and how much of it is there. uRight: its spread on the right
  float w = (m.x - uHeap.x) / (m.x > uHeap.x ? uRight : uHeap.y), h = uHeap.z * exp(-w * w) * (.8 + .4 * rnd(vec2(m.x, 3.)));
  float v = clamp(1. - m.y / max(h, 1.), 0., 1.) * uHeap.w;
  for (int i = 0; i < 6; i++) {
    float age = uNow - uHit[i].y;
    if (age < 0. || age > .7) continue;
    float d = length(vec2(m.x - uHit[i].x, m.y * 1.3)), ring = (d - age * 420.) / 26.;
    v += uHit[i].z * exp(-ring * ring) * (1. - age / .7) * exp(-m.y / 90.);
  }
  vec2 off = max(abs(vec2(m.x, uGround - m.y) - uPhone.xy) - uPhone.zw + 56., 0.);   // never over the phone
  v = clamp(v, 0., 1.) * step(63., length(off));
  float r = 1.9 * sqrt(v);
  float a = r < .35 ? 0. : clamp((r - distance(g, m)) * uDpr + .5, 0., 1.) * uAlpha;
  if (a < .01) discard;
  o = vec4(uInk * a, a);
}`;

export function renderer(canvas) {
  const gl = canvas.getContext("webgl2");   // made in main.js
  if (!gl) throw new Error("no WebGL2");
  const program = (v, f) => {
    const p = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); gl.attachShader(p, s); }
    gl.linkProgram(p);
    return p;
  };
  // Start all three, then ask: the browser can compile them side by side.
  const made = [[STONE_V, STONE_F], [DOT_V, DOT_F], [FLOOR_V, FLOOR_F]].map(([v, f]) => program(v, f));
  const [stone, dot, floor] = made.map((p) => {
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p) || gl.getShaderInfoLog(gl.getAttachedShaders(p)[1]) || "shader");
    const at = {};
    for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const n = gl.getActiveUniform(p, i).name.replace("[0]", ""); at[n] = gl.getUniformLocation(p, n); }
    return { p, at };
  });

  const buffer = (layout, stride, divisor) => {
    const vao = gl.createVertexArray(), b = gl.createBuffer();
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, b);
    let off = 0;
    layout.forEach((n, i) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, stride * 4, off * 4); if (divisor) gl.vertexAttribDivisor(i, 1); off += n; });
    gl.bindVertexArray(null);
    return { vao, b };
  };
  const STRIDE = 22;
  const stones = buffer([4, 4, 4, 4, 4, 2], STRIDE, true), shots = buffer([4, 4, 4, 4, 4, 2], STRIDE, true), dots = buffer([2, 4, 3], 9, false), empty = gl.createVertexArray();
  let count = 0, dpr = 1, w = 1, h = 1;
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  gl.disable(gl.DEPTH_TEST);

  return {
    gl, STRIDE,
    size(cw, ch, ratio) { dpr = ratio; w = cw; h = ch; const bw = Math.round(cw * dpr), bh = Math.round(ch * dpr); if (canvas.width !== bw || canvas.height !== bh) { canvas.width = bw; canvas.height = bh; } gl.viewport(0, 0, bw, bh); },
    image(bitmap) {
      const t = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, bitmap);
      gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      return t;
    },
    dots(data) { count = data.length / 9; gl.bindBuffer(gl.ARRAY_BUFFER, dots.b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); },
    clear() { gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); },
    floor(u) {
      const { p, at } = floor;
      gl.useProgram(p); gl.bindVertexArray(empty);
      gl.uniform2f(at.uRes, w, h); gl.uniform1f(at.uDpr, dpr); gl.uniform1f(at.uGround, u.ground); gl.uniform1f(at.uTall, 270); gl.uniform1f(at.uNow, u.now); gl.uniform1f(at.uAlpha, u.alpha);
      gl.uniform3fv(at.uInk, u.ink); gl.uniform4fv(at.uHeap, u.heap); gl.uniform1f(at.uRight, u.right); gl.uniform4fv(at.uHit, u.hits); gl.uniform4fv(at.uPhone, u.phone);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    },
    draw(which, texture, data, n, u) {
      if (!n) return;
      const { p, at } = stone, set = which === "shots" ? shots : stones;
      gl.useProgram(p); gl.bindVertexArray(set.vao);
      gl.bindBuffer(gl.ARRAY_BUFFER, set.b);
      gl.bufferData(gl.ARRAY_BUFFER, data.subarray(0, n * STRIDE), gl.DYNAMIC_DRAW);
      gl.bindTexture(gl.TEXTURE_2D, texture);
      gl.uniform2f(at.uRes, w, h); gl.uniform1f(at.uDpr, dpr); gl.uniform1f(at.uLine, u.line); gl.uniform1f(at.uS, u.s); gl.uniform1f(at.uRowY, u.rowY); gl.uniform1f(at.uFringe, u.fringe); gl.uniform1f(at.uCell, u.cell); gl.uniform1f(at.uRound, u.round);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n);
    },
    fall(u) {
      if (!count) return;
      const { p, at } = dot;
      gl.useProgram(p); gl.bindVertexArray(dots.vao);
      gl.uniform2f(at.uRes, w, h); gl.uniform1f(at.uDpr, dpr); gl.uniform1f(at.uLine, u.line); gl.uniform1f(at.uS, u.s); gl.uniform1f(at.uRowY, u.rowY); gl.uniform1f(at.uGround, u.ground); gl.uniform1f(at.uPace, u.pace); gl.uniform1f(at.uCell, u.cell); gl.uniform1f(at.uShow, u.show); gl.uniform1f(at.uRight, u.right);
      gl.uniform3fv(at.uAccent, u.accent); gl.uniform3fv(at.uMuted, u.muted);
      gl.drawArrays(gl.POINTS, 0, count);
    },
  };
}
