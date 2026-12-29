// Everything the stage draws is one kind of thing: a picture (or a colour) in a shape. The
// shape is a cobble, a rounded box, or anything between the two; it can be cut off at two
// upright lines, and kept in or out of the phone. One draw call, no library.
import { RAYS } from "./wall.js";

const VS = `#version 300 es
precision highp float;
layout(location=0) in vec2 q;
layout(location=1) in vec4 a;   // middle, half size of the quad
layout(location=2) in vec4 b;   // cobble, other cobble, how far to the other, how much of a box
layout(location=3) in vec4 c;   // half size of the box, its corner, size of the cobble
layout(location=4) in vec4 d;   // where in the sheet: the cell's corner, then the cell pixel in the middle
layout(location=5) in vec4 e;   // which sheet, cell pixels per pixel, cell size
layout(location=6) in vec4 f;   // cut off left of, right of; the phone: 1 not in it, 2 only in it; strength
layout(location=7) in vec4 g;   // a colour, or how bright the picture is; the gap kept round it
uniform vec3 size;               // across, down, and how far down the canvas starts
out vec2 p, at;
flat out vec4 vb, vc, vd, ve, vf, vg;
void main() {
  p = q * (a.zw + 1.5 + g.w);
  at = a.xy + p;
  vb = b; vc = c; vd = d; ve = e; vf = f; vg = g;
  gl_Position = vec4(at.x / size.x * 2. - 1., 1. - (at.y - size.z) / size.y * 2., 0., 1.);
}`;

/** How many pictures it draws from. Each is a dark pixel until it has been given one. */
const SHEETS = [0, 1, 2, 3, 4];
const sheet = (n) => `textureLod(sheet${n}, t / vec2(textureSize(sheet${n}, 0)), 0.).rgb`;
const FS = `#version 300 es
precision highp float;
precision highp sampler2D;
in vec2 p, at;
flat in vec4 vb, vc, vd, ve, vf, vg;
uniform sampler2D shapes, ${SHEETS.map((n) => `sheet${n}`).join(", ")};
uniform vec4 phone;             // its middle, half its size
uniform vec2 more;              // the phone's corner, pixels per pixel
uniform vec3 paper;             // the page's colour: what a gap shows
out vec4 o;
float box(vec2 p, vec2 h, float r) { vec2 k = abs(p) - h + r; return length(max(k, 0.)) + min(max(k.x, k.y), 0.) - r; }
float ray(float turn, float row) {
  float at = fract(turn) * ${RAYS}.;
  int y = int(row), i = int(at);
  return mix(texelFetch(shapes, ivec2(i, y), 0).r, texelFetch(shapes, ivec2((i + 1) % ${RAYS}, y), 0).r, fract(at));
}
void main() {
  float d = 0.;
  if (vb.w < 1.) {
    float turn = atan(p.y, p.x) / 6.28318531;
    d = length(p) - mix(ray(turn, vb.x), ray(turn, vb.y), vb.z) * vc.w;
  }
  if (vb.w > 0.) d = mix(d, box(p, vc.xy, vc.z), vb.w);
  float edge = max(length(vec2(dFdx(d), dFdy(d))), 1e-4);
  float s = clamp(.5 - d / edge, 0., 1.), on = clamp(.5 - d / edge + vg.w * more.y, 0., 1.);
  float cut = vf.w * clamp((at.x - vf.x) * more.y + .5, 0., 1.) * clamp((vf.y - at.x) * more.y + .5, 0., 1.);
  if (vf.z > 0.) { float h = box(at - phone.xy, phone.zw, more.x) * more.y; cut *= clamp(vf.z > 1.5 ? .5 - h : .5 + h, 0., 1.); }
  if (on * cut <= 0.) discard;
  vec3 col = vg.rgb;
  if (ve.x > -.5) {
    vec2 t = vec2(mod(vd.z + p.x * ve.y, ve.z), vd.w + p.y * ve.y);
    t = vd.xy + clamp(t, vec2(.75), ve.zw - .75);
    col *= ${SHEETS.map((n) => (n < SHEETS.length - 1 ? `ve.x < ${n}.5 ? ` : "") + sheet(n)).join(" : ")};
  }
  o = vec4(col * s + paper * (on - s), on) * cut;
}`;

const PER = 28;                 // numbers for one thing
export const NONE = 1e6;

export function renderer(canvas) {
  const gl = canvas.getContext("webgl2");
  if (!gl) return null;
  const made = (type, source) => { const s = gl.createShader(type); gl.shaderSource(s, source); gl.compileShader(s); return s; };
  const program = gl.createProgram(), vs = made(gl.VERTEX_SHADER, VS), fs = made(gl.FRAGMENT_SHADER, FS);
  gl.attachShader(program, vs); gl.attachShader(program, fs);
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getShaderInfoLog(vs) || gl.getShaderInfoLog(fs) || gl.getProgramInfoLog(program) || "no program");
  gl.useProgram(program);
  const u = Object.fromEntries(["size", "phone", "more", "paper", "shapes", ...SHEETS.map((n) => `sheet${n}`)].map((n) => [n, gl.getUniformLocation(program, n)]));

  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  let data = new Float32Array(PER * 512), room = 0, count = 0;
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  for (let i = 1; i <= 7; i++) {
    gl.enableVertexAttribArray(i);
    gl.vertexAttribPointer(i, 4, gl.FLOAT, false, PER * 4, (i - 1) * 16);
    gl.vertexAttribDivisor(i, 1);
  }
  const texture = (unit) => {
    const t = gl.createTexture();
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return t;
  };
  for (const i of SHEETS) {
    texture(i + 1);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([35, 33, 32, 255]));
    gl.uniform1i(u[`sheet${i}`], i + 1);
  }
  texture(0);                   // the outlines: a row for each stone, a column for each angle
  for (const f of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, f, gl.NEAREST);
  gl.uniform1i(u.shapes, 0);
  gl.activeTexture(gl.TEXTURE0);
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  gl.clearColor(0, 0, 0, 0);
  let w = 0, h = 0, top = 0, dpr = 1, corner = 0;

  return {
    /** Give it a picture: one that is loaded once, or a video's present frame. */
    sheet(i, image) {
      gl.activeTexture(gl.TEXTURE1 + i);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
      gl.activeTexture(gl.TEXTURE0);
      image.close?.();
    },
    shapes(list) {
      const all = new Float32Array(list.length * RAYS);
      list.forEach((r, i) => all.set(r, i * RAYS));
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.R32F, RAYS, list.length, 0, gl.RED, gl.FLOAT, all);
    },
    /** Places are measured from the stage's corner; the canvas starts `from` below that. */
    size(width, height, ratio, from = 0) {
      w = width; h = height - from; top = from; dpr = ratio;
      const W = Math.round(w * dpr), H = Math.round(h * dpr);
      if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
    },
    /** The page's colour, for the gaps. */
    paper(r, g, b) { gl.uniform3f(u.paper, r / 255, g / 255, b / 255); },
    phone(x, y, halfW, halfH, r) { corner = r; gl.uniform4f(u.phone, x, y, halfW, halfH); },
    begin() { count = 0; },
    /** Add a thing. What you leave out makes a plain box in a plain colour. */
    add({ x, y, w: hw, h: hh, shape = 0, other = shape, to = 0, box = 1, boxW = hw, boxH = hh, corner: r = 0, scale = 1, sheet = -1, cx = 0, cy = 0, mx = 0, my = 0, zoom = 1, cw = 1, ch = 1, from = -NONE, until = NONE, inside = 0, alpha = 1, red = 1, green = 1, blue = 1, gap = 0 }) {
      if (x + hw < 0 || x - hw > w || y + hh < top || y - hh > top + h || alpha <= 0 || until <= from || x + hw < from || x - hw > until) return;
      if ((count + 1) * PER > data.length) { const more = new Float32Array(data.length * 2); more.set(data); data = more; }
      const o = count++ * PER;
      data[o] = x; data[o + 1] = y; data[o + 2] = hw; data[o + 3] = hh;
      data[o + 4] = shape; data[o + 5] = other; data[o + 6] = to; data[o + 7] = box;
      data[o + 8] = boxW; data[o + 9] = boxH; data[o + 10] = Math.min(r, boxW, boxH); data[o + 11] = scale;
      data[o + 12] = cx; data[o + 13] = cy; data[o + 14] = mx; data[o + 15] = my;
      data[o + 16] = sheet; data[o + 17] = zoom; data[o + 18] = cw; data[o + 19] = ch;
      data[o + 20] = from; data[o + 21] = until; data[o + 22] = inside; data[o + 23] = alpha;
      data[o + 24] = red; data[o + 25] = green; data[o + 26] = blue; data[o + 27] = gap;
    },
    draw() {
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.clear(gl.COLOR_BUFFER_BIT);
      if (!count) return;
      gl.uniform3f(u.size, w, h, top);
      gl.uniform2f(u.more, corner, dpr);
      if (data.length > room) { room = data.length; gl.bufferData(gl.ARRAY_BUFFER, data, gl.DYNAMIC_DRAW); }
      else gl.bufferSubData(gl.ARRAY_BUFFER, 0, data, 0, count * PER);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, count);
    },
    get count() { return count; },
  };
}
