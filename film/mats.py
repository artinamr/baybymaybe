"""
THE FILM'S MATERIALS. Scanned surfaces (Poly Haven, CC0) where the eye knows
the real thing (concrete, planks, leather, plate); procedural ones where it
is the finish that matters (lacquer, brass, porcelain). Edges are rubbed
where a mesh is convex (Cycles' own Pointiness, so it costs nothing), and
dust lies on whatever faces up.
"""
import os
from functools import lru_cache

import lib as L

TEX = os.path.join(L.ASSETS, "tex")
PRINT = os.path.join(L.HERE, "tex")


def scan(m, name, scale, normal=1.0, vec=None, box=True, hue=None):
    """A scanned surface laid on by box projection: colour, roughness, normal."""
    v = m.scaled(vec if vec is not None else m.coord("Object"), scale)
    p = os.path.join(TEX, name)
    c = m.image(os.path.join(p, "diff.jpg"), v, box=box)
    r = m.image(os.path.join(p, "rough.jpg"), v, data=True, box=box)
    n = m.image(os.path.join(p, "nor.jpg"), v, data=True, box=box)
    return c, r, m.normal_map(n, normal)


# --------------------------------------------------------------------------
# the turn: the storm strips a hundred years of soot, and the hall is white
# --------------------------------------------------------------------------
TURN = []          # materials with a night and a day in them
SHED = []          # the tiles' dust: a value in each china
GLAZED = []        # the tiles with their quicker finish for the day


def _turn(m, night, day):
    """Puts a second finish under the first: `day` = dict(color, rough, scan)."""
    if day is None:
        return
    P = m.node("ShaderNodeNewGeometry").outputs["Position"]
    x, y, z = m.xyz(P)
    n = m.noise(0.30, 7, 0.62, vec=P)
    n2 = m.noise(2.2, 4, 0.6, vec=P)
    X, Z = m.math("DIVIDE", x, 58.0), m.math("DIVIDE", m.sub(z, 1.0), 30.0)
    f = m.math("SQRT", m.add(m.mul(X, X), m.mul(Z, Z)))
    f = m.add(f, m.add(m.mul(m.sub(n, 0.5), 0.42), m.mul(m.sub(n2, 0.5), 0.05)))
    v = m.node("ShaderNodeValue")
    v.outputs[0].default_value = -1.0
    k = m.ramp(m.sub(v.outputs[0], f), 0, 1, -0.015, 0.015, smooth=True)
    big = m.noise(0.22, 6, 0.6, vec=P)
    col = day.get("color", (0.80, 0.79, 0.765))
    c = m.mix(big, tuple(a * 0.93 for a in col), col)
    if day.get("timber"):
        # (Each blade takes its boards from another part of the tree.)
        i = m.attr("id")
        at = m.node("ShaderNodeVectorMath", operation="ADD")
        ox, oy, oz = m.xyz(m.coord("Object"))
        m.put(at.inputs[0], m.vec(oz, oy, ox) if day.get("upright") else m.vec(oy, ox, oz))      # (the boards run the length of a blade; on the door, up it)
        m.put(at.inputs[1], m.vec(m.mul(i, 1.737), m.mul(i, 0.4413), 0.0))
        sc, r, nn = scan(m, day["timber"], day.get("scale", 0.55), 0.8, vec=at.outputs[0])
        h = m.node("ShaderNodeHueSaturation")
        m.put(h.inputs["Saturation"], L.K("wood.sat", 0.80))
        m.put(h.inputs["Value"], m.mul(L.K("wood.val", 1.0), m.ramp(m.noise(0.9, 3, 0.6, vec=m.scaled(at.outputs[0], (0.22, 3.0, 1.0))), 0.82, 1.16, 0.3, 0.7)))
        m.put(h.inputs["Color"], sc)
        lime, pale, c = day.get("lime", 0.0), (0.800, 0.770, 0.722), h.outputs[0]
        if lime:
            # (Washed with lime: a pale board, and the grain only just there.)
            g = m.node("ShaderNodeHueSaturation")
            m.put(g.inputs["Saturation"], 0.62)
            m.put(g.inputs["Color"], c)
            c = m.mix(lime, g.outputs[0], pale)
        d = m.bsdf(c, m.ramp(r, 0.34 + 0.12 * lime, 0.62 + 0.12 * lime), normal=nn, spec=0.45)
        mean = tuple(L.K("wood.val", 1.0) * q for q in (0.418, 0.183, 0.087))      # (the scan's own average, less strong by a fifth)
        mean = tuple(q * (1 - lime) + p * lime for q, p in zip(mean, pale))
    elif day.get("scan"):
        sc, r, nn = scan(m, day["scan"], day.get("scale", 0.16), 0.5)
        c = m.mix(0.82, sc, c)
        d = m.bsdf(c, m.ramp(r, 0.55, 0.9), normal=nn, spec=0.35)
        mean = tuple(0.18 * q + 0.82 * 0.965 * k_ for q, k_ in zip((0.267, 0.256, 0.245), col))
    else:
        r = day.get("rough", 0.42)
        d = m.bsdf(c, m.ramp(m.noise(1.3, 6, 0.6), r - 0.05, r + 0.10), normal=m.bump(m.noise(70, 3), 0.05, 0.001), spec=0.45)
        mean = tuple(0.965 * q for q in col)
    mx = m.node("ShaderNodeMixShader")
    m.put(mx.inputs[0], k)
    m.nt.links.new(night.outputs[0], mx.inputs[1])
    m.nt.links.new(d.outputs[0], mx.inputs[2])
    m.surface(night.outputs[0])
    TURN.append(dict(m=m, v=v, night=night, day=m.fast(d, mean), mix=mx, now="night"))


def turn(k):
    """0 night, 1 day, between: the edge of it runs out over the hall from the person."""
    for e in TURN:
        want = "night" if k <= 0 else "day" if k >= 1 else "mix"
        if want != e["now"]:
            e["m"].surface(e[want].outputs[0])
            e["now"] = want
        e["v"].outputs[0].default_value = -0.30 + 1.75 * k


def shed(k):
    """0..1: the dust comes off the tiles, and the clay under it is white."""
    for v in SHED:
        v.outputs[0].default_value = float(k)
    for e in GLAZED:
        want = "day" if k >= 1 else "night"
        if want != e["now"]:
            e["m"].surface(e[want].outputs[0])
            e["now"] = want


WHITE = dict(color=(0.79, 0.785, 0.765), rough=0.40)
TIMBER = dict(timber="japanese_cedar_planks")
LIMED = dict(TIMBER, upright=True, lime=L.K("door.lime", 0.82))


@lru_cache(None)
def bed():
    """What the new tiles are set in: white, dry."""
    m = L.Mat("bed")
    n = m.noise(1.1, 5)
    k = L.K("bed.k", 0.84)
    m.bsdf(m.mix(n, tuple(k * v for v in (0.72, 0.715, 0.70)), tuple(k * v for v in (0.80, 0.795, 0.78))), 0.75, spec=0.2)
    return m.done()


def up(m, lo=0.55, hi=0.95):
    """1 where a surface faces the sky."""
    g = m.node("ShaderNodeNewGeometry")
    z = m.xyz(g.outputs["Normal"])[2]
    return m.ramp(z, 0, 1, lo, hi)


def edges(m, amount=0.5, scale=7.0):
    """1 where an edge has been rubbed bare: in long runs that come and go softly (short ones read as dashes from afar)."""
    g = m.node("ShaderNodeNewGeometry")
    p = m.ramp(g.outputs["Pointiness"], 0, 1, 0.505, 0.56)
    n = m.noise(scale * 0.4, 5, 0.55)
    return m.math("MULTIPLY", m.ramp(m.add(p, m.mul(m.sub(n, 0.5), 1.3)), 0, 1, 1.05 - amount * 0.7, 1.35 - amount * 0.7), m.ramp(p, 0, 1, 0.0, 0.2))


@lru_cache(None)
def lacquer(name="lacquer", color=(0.0055, 0.0058, 0.0072), wear=0.22, dust=0.22, rubbed=True, day=None):
    """Black stove enamel: deep, glossy, a little orange-peel, rubbed to brass-brown primer and steel at the edges."""
    m = L.Mat(name)
    n = m.noise(2.4, 7, 0.6)
    fine = m.noise(38, 3, 0.55)
    e = edges(m, wear) if rubbed else 0.0
    d = m.mul(up(m, 0.6, 0.98), m.ramp(m.noise(3.1, 9, 0.62), 0, dust, 0.35, 0.75))
    base = m.mix(n, color, tuple(c * 1.9 + 0.002 for c in color))
    c = m.mix(e, base, (0.150, 0.130, 0.110))
    c = m.mix(d, c, (0.075, 0.072, 0.068))
    r = m.ramp(n, 0.13, 0.27, 0.3, 0.75)
    r = m.mixf(e, r, 0.42)
    r = m.mixf(d, r, 0.72)
    b = m.bsdf(c, r, m.mul(e, 0.85), normal=m.bump(fine, 0.035, 0.004), spec=0.5, coat=m.sub(0.7, m.mul(m.math("MAXIMUM", d, e), 0.7)), coat_rough=0.07)
    _turn(m, b, (dict(color=day, rough=0.36) if isinstance(day, tuple) else TIMBER if day == "timber" else dict(TIMBER, upright=True) if day == "upright" else LIMED if day == "limed" else WHITE) if day else None)
    return m.done()


@lru_cache(None)
def iron(name="iron", tone=1.0):
    """Sand-cast iron, blacked and oiled."""
    m = L.Mat(name)
    n = m.noise(3.0, 8, 0.6)
    grain = m.noise(75, 4, 0.7)
    e = edges(m, 0.6, 9)
    d = m.mul(up(m, 0.6, 0.98), m.ramp(m.noise(2.3, 9, 0.6), 0, 0.6, 0.35, 0.75))
    c = m.mix(n, (0.018 * tone, 0.018 * tone, 0.02 * tone), (0.05 * tone, 0.046 * tone, 0.043 * tone))
    c = m.mix(e, c, (0.170, 0.160, 0.150))
    c = m.mix(d, c, (0.075, 0.071, 0.066))
    r = m.mixf(e, m.ramp(n, 0.36, 0.62, 0.3, 0.75), 0.3)
    m.bsdf(c, m.mixf(d, r, 0.8), m.mixf(d, 0.85, 0.1), normal=m.bump(m.add(m.mul(grain, 0.6), m.mul(n, 0.6)), 0.16, 0.006))
    return m.done()


@lru_cache(None)
def brass(name="brass", polish=0.6):
    """Brass that is polished where hands and cloths go and brown where they do not."""
    m = L.Mat(name)
    n = m.noise(5.0, 8, 0.62)
    e = edges(m, 0.85, 6)
    k = m.math("MAXIMUM", e, m.ramp(n, 0, 1, 0.62 - polish * 0.35, 0.9 - polish * 0.35))
    c = m.mix(k, (0.165, 0.092, 0.038), (0.83, 0.56, 0.235))
    r = m.mixf(k, 0.46, m.ramp(m.noise(22, 4), 0.14, 0.26, 0.3, 0.7))
    m.bsdf(c, r, 1.0, normal=m.bump(m.noise(48, 3), 0.03, 0.003))
    return m.done()


@lru_cache(None)
def steel(name="steel", color=(0.56, 0.55, 0.54), rough=0.24):
    """Turned, oiled steel."""
    m = L.Mat(name)
    n = m.noise(4, 6)
    s = m.noise(3, 3, 0.6, vec=m.scaled(m.coord(), (160, 160, 2.5)))
    m.bsdf(m.mix(n, tuple(c * 0.55 for c in color), color), m.add(m.ramp(n, rough * 0.7, rough * 1.6, 0.3, 0.75), m.mul(m.sub(s, 0.5), 0.12)), 1.0)
    return m.done()


@lru_cache(None)
def leather(name="leather"):
    m = L.Mat(name)
    c, r, n = scan(m, "brown_leather", 0.9, 0.7)
    c = m.mix(0.72, c, (0.030, 0.0185, 0.0115))
    m.bsdf(c, m.ramp(r, 0.32, 0.6), normal=n, spec=0.4)
    return m.done()


@lru_cache(None)
def planks(name="planks", scale=0.42, dark=0.62):
    m = L.Mat(name)
    c, r, n = scan(m, "dark_wooden_planks", scale, 1.0)
    m.bsdf(m.mix(dark, c, (0.016, 0.0145, 0.0135)), m.ramp(r, 0.25, 0.8), normal=n)
    return m.done()


@lru_cache(None)
def isle():
    """
    The round of the old deck that stays: by day the same boards, sanded back to clean oak. -> material, how far (0 to 1)
    "dry": how far its shine is gone (the evening: with the low sun straight ahead, oiled oak and the floor were one
    gold, and the round was only a ring drawn on it. Bare oak takes the light and stays brown).
    """
    m = L.Mat("isleplanks")
    c, r, n = scan(m, "dark_wooden_planks", 0.42, 1.0)
    old = m.mix(0.62, c, (0.016, 0.0145, 0.0135))
    # The scan's own light and dark, spread out, drive the oak's: the grain and the joints stay where they were.
    x, y, z = m.xyz(c)
    g = m.ramp(m.add(m.mul(x, 0.5), m.mul(y, 0.5)), 0.0, 1.0, 0.030, 0.098)
    k = m.node("ShaderNodeValue")
    k.outputs[0].default_value = 0.0
    new = m.mix(g, (0.37, 0.215, 0.104), (0.74, 0.505, 0.292))
    d = m.node("ShaderNodeValue")
    d.name, d.outputs[0].default_value = "dry", 0.0
    wet = m.sub(1.0, d.outputs[0])
    new = m.mix(d.outputs[0], new, m.mix(g, (0.20, 0.108, 0.048), (0.42, 0.262, 0.136)))
    m.bsdf(m.mix(k.outputs[0], old, new), m.mixf(d.outputs[0], m.mixf(k.outputs[0], m.ramp(r, 0.25, 0.8), m.ramp(r, 0.30, 0.52)), 0.85), normal=n, coat=m.mul(wet, 0.12), coat_rough=0.25, spec=m.mul(wet, 0.5))
    return m.done(), k


@lru_cache(None)
def plate(name="plate", scale=0.3, dark=0.78, day=None):
    """Welded steel plate, worn."""
    m = L.Mat(name)
    c, r, n = scan(m, "metal_plate_02", scale, 0.9)
    e = edges(m, 0.5)
    c = m.mix(dark, c, (0.012, 0.0125, 0.0145))
    b = m.bsdf(m.mix(e, c, (0.150, 0.143, 0.136)), m.ramp(r, 0.30, 0.66), 0.35, normal=n)
    _turn(m, b, dict(TIMBER, upright=True) if day == "upright" else LIMED if day == "limed" else WHITE if day else None)
    return m.done()


@lru_cache(None)
def tread(name="tread"):
    """Chequer plate underfoot."""
    m = L.Mat(name)
    c, r, n = scan(m, "metal_plate", 1.1, 1.0)
    m.bsdf(m.mix(0.5, c, (0.02, 0.02, 0.022)), m.ramp(r, 0.25, 0.62), 0.8, normal=n)
    return m.done()


@lru_cache(None)
def wall(name="wall", dark=0.62, day=True):
    """Board-marked concrete, sooted by a hundred years of lamps."""
    m = L.Mat(name)
    c, r, n = scan(m, "concrete_layers_02", 0.16, 1.2)
    big = m.noise(0.16, 6, 0.6)
    streak = m.noise(0.5, 6, 0.6, vec=m.scaled(m.coord(), (1.6, 1, 0.12)))
    soot = m.ramp(m.add(m.mul(big, 0.6), m.mul(streak, 0.5)), 0.25, 1.0, 0.35, 0.8)
    c = m.mix(m.mul(soot, dark), c, (0.018, 0.017, 0.018))
    b = m.bsdf(c, m.ramp(r, 0.45, 0.85), normal=n)
    _turn(m, b, dict(color=(0.80, 0.785, 0.755), scan="plastered_wall_04", scale=0.16) if day else None)
    return m.done()


@lru_cache(None)
def floor(name="floor"):
    m = L.Mat(name)
    c, r, n = scan(m, "concrete_floor_worn_001", 0.2, 1.0)
    big = m.noise(0.35, 7, 0.62)
    wet = m.ramp(big, 0, 1, 0.52, 0.64, smooth=True)
    c = m.mix(0.45, c, (0.03, 0.029, 0.03))
    m.bsdf(m.mix(m.mul(wet, 0.6), c, (0.012, 0.012, 0.013)), m.mixf(wet, m.ramp(r, 0.35, 0.8), 0.12), normal=n)
    return m.done()


# --------------------------------------------------------------------------
# the tile
# --------------------------------------------------------------------------
INK = (0.012, 0.011, 0.012)


def _white(m, v):
    """Which white a tile is by day, by its tone."""
    lo, md, hi = L.K("tile.lo", (0.728, 0.710, 0.676)), L.K("tile.md", (0.776, 0.759, 0.722)), L.K("tile.hi", (0.814, 0.800, 0.768))
    return m.mix(m.ramp(v, 0, 1, 0.36, 0.98), m.mix(m.ramp(v, 0, 1, 0.02, 0.36), lo, md), hi)


def _china(m, fresh=0.0):
    """
    Ivory porcelain: a soft body under a clear glaze that ripples a little.
    Returns colour, roughness and the glaze's own normal.
    """
    tone = m.attr("tone")
    n = m.noise(2.6, 5, 0.55, vec=None)
    w = m.ramp(m.add(m.mul(n, 0.6), m.mul(tone, 0.6)), 0, 1, 0.2, 1.0)
    warm = m.mix(w, (0.70, 0.635, 0.53), (0.86, 0.82, 0.735))
    m.shed = m.node("ShaderNodeValue")
    m.shed.outputs[0].default_value = fresh
    SHED.append(m.shed)
    # By day each is its own white, by a little: what a wall of handmade tiles has, and a painted one has not. (More than a little, and it is a chequerboard.)
    v = m.add(tone, m.mul(m.sub(n, 0.5), 0.35))
    warm = m.mix(m.shed.outputs[0], warm, _white(m, v))
    ripple = m.add(m.noise(5.5, 2, 0.5), m.mul(m.noise(60, 3, 0.6), 0.05))
    glaze = m.bump(ripple, L.K("tile.ripple", 0.10), 0.012)
    # No two of them lie quite the same: the light runs over them in pieces.
    wn = m.node("ShaderNodeTexWhiteNoise", noise_dimensions="3D")
    # (By the number it had in the heap: in the storm some are dealt another name on the way, storm.py.)
    m.put(wn.inputs["Vector"], m.vec(tone, m.sub(m.attr("id"), m.attr("shift")), 0.37))
    off, sc, ad = (m.node("ShaderNodeVectorMath", operation=o) for o in ("SUBTRACT", "SCALE", "ADD"))
    m.put(off.inputs[0], wn.outputs["Color"])
    m.put(off.inputs[1], (0.5, 0.5, 0.5))
    m.put(sc.inputs[0], off.outputs[0])
    m.put(sc.inputs["Scale"], m.mul(m.shed.outputs[0], L.K("tile.tilt", 0.034)))
    m.put(ad.inputs[0], glaze)
    m.put(ad.inputs[1], sc.outputs[0])
    nz = m.node("ShaderNodeVectorMath", operation="NORMALIZE")
    m.put(nz.inputs[0], ad.outputs[0])
    return warm, m.ramp(n, 0.32, 0.46, 0.3, 0.7), nz.outputs[0]


@lru_cache(None)
def china(name="china", cols=8, rows=8, old=0.28):
    """
    A job. Its number ("id") picks the print; "tone" varies the clay; "glow"
    lights it from within (the turn). `old` is how long it has lain there.
    (A number and a bit, up to 0.45, is a tile not yet printed: its ink runs in from the left.)
    """
    m = L.Mat(name)
    c, r, gl = _china(m)
    uv = m.coord("UV")
    u, v, _ = m.xyz(uv)
    i = m.math("FLOOR", m.add(m.attr("id"), 0.5))
    col = m.math("MODULO", i, cols)
    row = m.math("FLOOR", m.math("DIVIDE", i, cols))
    # (Kept a hair inside its own cell, so a neighbour's ink never bleeds in.)
    uu = m.math("DIVIDE", m.add(col, m.ramp(u, 0.004, 0.996)), cols)
    vv = m.sub(1.0, m.math("DIVIDE", m.add(row, m.ramp(v, 0.996, 0.004)), rows))
    ink = m.sub(1.0, m.image(os.path.join(PRINT, "jobs.png"), m.vec(uu, vv, 0), data=True, interp="Linear", ext="EXTEND"))
    # Only the front of a tile is printed.
    g = m.node("ShaderNodeTexCoord")
    front = m.ramp(m.xyz(g.outputs["Normal"])[1], 1, 0, -0.9, -0.6)
    ink = m.mul(ink, front)
    if old == 0:
        bare = m.math("DIVIDE", m.sub(m.attr("id"), i), 0.45)
        ink = m.mul(ink, m.ramp(m.sub(m.mul(m.sub(1.0, bare), 1.12), u), 0, 1, 0.0, 0.10))
    geo = m.node("ShaderNodeNewGeometry")
    P = geo.outputs["Position"]
    chip = m.mul(edges(m, 0.30, 11), 0.8)
    grime = m.mul(m.ramp(m.noise(1.1, 7, 0.62, vec=P), 0, old, 0.42, 0.78), m.ramp(m.noise(9, 5, vec=P), 0.55, 1.0))
    grime = m.mul(grime, m.sub(1.0, m.shed.outputs[0]))
    c = m.mix(m.mul(ink, 0.93), c, INK)
    c = m.mix(m.mul(chip, 0.7), c, (0.62, 0.52, 0.41))
    c = m.mix(m.mul(grime, 0.6), c, (0.30, 0.265, 0.22))
    d = m.shed.outputs[0]
    b = m.bsdf(c, m.mixf(grime, r, 0.7), spec=0.5, coat=m.mixf(grime, m.mixf(d, 0.55, L.K("tile.coat", 0.50)), 0.05), coat_rough=m.mixf(d, 0.09, L.K("tile.crough", 0.12)), coat_normal=gl, coat_ior=m.mixf(d, 1.5, L.K("tile.cior", 1.5)),
           normal=m.bump(m.sub(1.0, ink), 0.25, 0.002), emit=(1.0, 0.86, 0.66), emit_strength=m.attr("glow"))
    GLAZED.append(dict(m=m, night=b, day=m.fast(b, _white(m, m.attr("tone")), (1.0, 0.86, 0.66), m.attr("glow")), now="night"))
    m.surface(b.outputs[0])
    return m.done()


@lru_cache(None)
def bedclay(name="bedclay"):
    """The jobs at the bottom of a drift, seen only through the gaps between the others: dusty clay."""
    m = L.Mat(name)
    P = m.node("ShaderNodeNewGeometry").outputs["Position"]
    m.bsdf(m.mix(m.noise(1.3, 4, 0.6, vec=P), (0.44, 0.40, 0.335), (0.60, 0.56, 0.485)), 0.7, spec=0.2)
    return m.done()


def sam_face(print_name="sam-job.png", name="sam"):
    """Sam's tile: the same clay, newer, its own print."""
    m = L.Mat(name)
    c, r, gl = _china(m)
    c = m.mix(0.55, c, (0.86, 0.80, 0.69))
    ink = m.sub(1.0, m.image(os.path.join(PRINT, print_name), m.coord("UV"), data=True, interp="Cubic", ext="EXTEND"))
    g = m.node("ShaderNodeTexCoord")
    ink = m.mul(ink, m.ramp(m.xyz(g.outputs["Normal"])[1], 1, 0, -0.9, -0.6))
    m.bsdf(m.mix(m.mul(ink, 0.95), c, INK), r, coat=0.6, coat_rough=0.07, coat_normal=gl, normal=m.bump(m.sub(1.0, ink), 0.25, 0.002))
    return m.done()


@lru_cache(None)
def amber(name="amber", strength=1.6):
    """The edge that marks the one to follow: amber glass with its own small light in it."""
    m = L.Mat(name)
    n = m.noise(7, 4)
    m.bsdf(m.mix(n, (0.86, 0.23, 0.015), (1.0, 0.40, 0.04)), 0.12, coat=1.0, coat_rough=0.03, emit=(1.0, 0.27, 0.025), emit_strength=strength, spec=0.6)
    return m.done()


@lru_cache(None)
def white_enamel(name="white_enamel"):
    m = L.Mat(name)
    n = m.noise(4, 6)
    m.bsdf(m.mix(n, (0.72, 0.68, 0.60), (0.86, 0.83, 0.76)), 0.22, coat=0.5, coat_rough=0.06)
    return m.done()


def bulb(name="bulb", k=2650, strength=60.0):
    return L.glow(name, L.kelvin(k), strength)
