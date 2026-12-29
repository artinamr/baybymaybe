"""
Other ways for the figure's surface to look, tried on over the ones it has (close.py ... mat=a+b):
  skin   the head and hands as plaster that was finished by hand: a little uneven, patches a little more matt, a few pinholes
  cloth  a heavier weave that can be seen from two metres
  sheenW:R  sheen of weight W and roughness R on shirt and trousers
  worn   the marks of a day's work: hems, knees, seat, pocket edges and boots a little greyed
"""
import math
import numpy as np
import lib as L


def at(m, name, vec=False):
    return m.node("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name=name).outputs["Vector" if vec else "Fac"]


def skin(k=1.0):
    m = L.Mat("person skin try")
    v = at(m, "rest", True)
    broad, mid = m.noise(13, 2, 0.45, vec=v), m.noise(46, 2, 0.5, vec=v)
    grain = m.noise(420, 2, 0.5, vec=v)
    # strokes of the sanding block, this way and that
    turn = m.scaled(v, (60, 60, 420))
    turn2 = m.scaled(v, (420, 90, 90), (3.0, 1.0, 2.0))
    strokes = m.mixf(m.ramp(m.noise(9, 1, 0.5, vec=v), 0, 1, 0.42, 0.58, smooth=True), m.noise(1.0, 2, 0.5, vec=turn), m.noise(1.0, 2, 0.5, vec=turn2))
    # pinholes where air stayed in the plaster
    d = m.voronoi(62, "F1", vec=v)
    some = m.ramp(m.noise(31, 1, 0.5, vec=v), 0, 1, 0.56, 0.62)
    pit = m.mul(m.ramp(d, 1, 0, 0.030, 0.055, smooth=True), some)
    hgt = m.add(m.mul(broad, 0.0011 * k), m.add(m.mul(mid, 0.00022 * k * k), m.add(m.mul(strokes, 0.000050), m.mul(grain, 0.00005))))
    hgt = m.sub(hgt, m.mul(pit, 0.00030))
    n = m.bump(hgt, 1.0, 1.0)
    patch = m.noise(17, 3, 0.6, vec=v)
    col = m.mix(patch, (0.765, 0.748, 0.714), (0.835, 0.822, 0.796))
    col = m.mix(m.mul(pit, 0.45), col, (0.50, 0.465, 0.42))
    col = m.mix(m.mul(m.ramp(m.ao(0.03, 4, only_local=True), 1, 0, 0.35, 0.95), 0.35), col, (0.56, 0.52, 0.47))
    m.bsdf(col, m.ramp(patch, 0.56, 0.40, 0.3, 0.7), normal=n, spec=0.40, sss=0.10, sss_radius=(1.0, 0.7, 0.5), sss_scale=0.004)
    return m.done()


def cloth(weave=True, worn=False):
    """person.py's cloth, with a heavier weave and / or the marks of work."""
    import person as P
    m = L.Mat("person cloth try")
    A, line = P.Person._at, P.Person._line
    v, s, h, at_seam = A(m, "rest", True), A(m, "seam"), A(m, "hem"), A(m, "sewn")
    uv = m.coord("UV")
    if weave:
        # a basket of heavy linen: threads 1.1 mm apart, of uneven thickness, a slub here and there
        x, y, _ = m.xyz(uv)
        bend = m.mul(m.sub(m.noise(30, 2, 0.5, vec=uv), 0.5), 0.0016)
        f = 2 * math.pi / 0.0023
        a, b = m.math("SINE", m.mul(m.add(x, bend), f)), m.math("SINE", m.mul(m.add(y, bend), f))
        net = m.mul(a, b)
        slub = m.add(m.ramp(m.noise(1.0, 1, 0.5, vec=m.scaled(uv, (520, 26, 1))), 0, 1, 0.60, 0.75), m.ramp(m.noise(1.0, 1, 0.5, vec=m.scaled(uv, (26, 520, 1), (0.3, 0.7, 0))), 0, 1, 0.60, 0.75))
        th = m.add(m.mul(net, 0.00011), m.mul(slub, 0.00016))
        soft_ = m.ramp(slub, 0.70, 0.82, 0, 1)
    warp, weft = m.noise(1.0, 2, 0.5, vec=m.scaled(uv, (850, 42, 1))), m.noise(1.0, 2, 0.5, vec=m.scaled(uv, (42, 850, 1)))
    w0 = m.add(m.mul(warp, 0.5), m.mul(weft, 0.5))
    rough_ = m.noise(34, 3, 0.55, vec=v)
    lap = m.mul(at_seam, m.mul(m.ramp(s, 0, 1, 0.0, 0.0009, smooth=True), m.ramp(s, 1, 0, 0.0076, 0.0088, smooth=True)))
    sew = m.mul(at_seam, m.add(line(m, s, 0.0018, 0.0011), line(m, s, 0.0066, 0.0011)))
    near = m.mul(at_seam, m.ramp(m.math("ABSOLUTE", s), 1, 0, 0.002, 0.022, smooth=True))
    pucker = m.mul(near, m.sub(m.noise(115, 1, 0.4, vec=v), 0.5))
    turn = m.ramp(h, 1, 0, 0.0205, 0.0220, smooth=True)
    hemmed = line(m, h, 0.0190, 0.0012)
    hgt = m.add(m.add(m.mul(lap, 0.00075), m.mul(turn, 0.00065)), m.mul(m.add(sew, hemmed), -0.00050))
    hgt = m.add(hgt, m.add(m.mul(pucker, 0.0016), m.add(th if weave else m.mul(w0, 0.00016), m.mul(rough_, 0.0011))))
    crease = lambda q: m.ramp(m.math("ABSOLUTE", m.sub(q, 0.5)), 1, 0, 0.0, 0.10, smooth=True)
    where = m.ramp(m.noise(8.5, 2, 0.5, vec=v), 0.15, 1, 0.40, 0.62, smooth=True)
    old = m.add(m.mul(crease(m.noise(23, 2, 0.5, vec=v)), 0.6), m.mul(crease(m.noise(41, 1, 0.5, vec=m.scaled(v, 1.0, (3.1, 1.7, 0.4)))), 0.4))
    hgt = m.add(hgt, m.mul(m.mul(old, where), P.CREASE))
    n = m.bump(hgt, 1.0, 1.0)
    deep = m.ramp(m.ao(0.05, 5, only_local=True), 0.0, 1.0, 0.18, 0.80)
    tone = m.mul(deep, m.sub(1.0, m.mul(m.add(sew, hemmed), 0.10)))
    col = m.mix(tone, (0.47, 0.435, 0.385), m.mix(rough_, (0.785, 0.770, 0.738), (0.815, 0.800, 0.772)))
    if worn:
        col = m.mix(marks(m, v), col, (0.50, 0.462, 0.408))
    m.bsdf(col, m.ramp(w0, 0.70, 0.86, 0.3, 0.7), normal=n, spec=0.30, sheen=0.05, sheen_rough=0.5)
    return m.done()


def ball(m, v, at_, r):
    """1 in the middle of a soft ball (its half sizes r), 0 outside."""
    n = m.node("ShaderNodeVectorMath", operation="SUBTRACT")
    m.put(n.inputs[0], v); m.put(n.inputs[1], tuple(at_))
    k = m.node("ShaderNodeVectorMath", operation="DIVIDE")
    m.put(k.inputs[0], n.outputs[0]); m.put(k.inputs[1], tuple(r))
    l = m.node("ShaderNodeVectorMath", operation="LENGTH")
    m.put(l.inputs[0], k.outputs[0])
    return m.ramp(l.outputs["Value"], 1, 0, 0.15, 1.0, smooth=True)


def marks(m, v):
    """Where a day's work shows on the clothes, 0 to about 0.35."""
    x, y, z = m.xyz(v)
    ax = m.math("ABSOLUTE", x)
    u = m.vec(ax, y, z)
    cloud = m.add(m.mul(m.noise(16, 4, 0.62, vec=v), 0.65), m.mul(m.noise(70, 3, 0.6, vec=v), 0.35))
    patchy = m.ramp(cloud, 0, 1, 0.38, 0.66, smooth=True)
    low = m.ramp(z, 1, 0, 0.05, 0.34, smooth=True)
    out = m.mul(low, 0.75)
    for c, r, k in (((0.12, 0.10, 0.50), (0.10, 0.10, 0.13), 0.7), ((0.12, -0.10, 0.86), (0.10, 0.09, 0.13), 0.45), ((0.19, -0.02, 0.84), (0.07, 0.10, 0.12), 0.55), ((0.50, 0.0, 1.22), (0.10, 0.08, 0.10), 0.5)):
        out = m.math("MAXIMUM", out, m.mul(ball(m, u, c, r), k))
    return m.mul(m.mul(out, patchy), 0.42)


def boots():
    m = L.Mat("person boots try")
    v = at(m, "rest", True)
    x, y, z = m.xyz(v)
    soft_ = m.noise(28, 4, 0.55, vec=v)
    n = m.bump(m.add(m.mul(m.noise(480, 3, 0.6, vec=v), 0.00016), m.mul(soft_, 0.0012)), 1.0, 1.0)
    col = m.mix(m.ramp(m.ao(0.03, 5), 0, 1, 0.2, 0.85), (0.43, 0.395, 0.345), (0.775, 0.76, 0.73))
    cloud = m.ramp(m.add(m.mul(m.noise(22, 4, 0.62, vec=v), 0.6), m.mul(m.noise(90, 3, 0.6, vec=v), 0.4)), 0, 1, 0.36, 0.62, smooth=True)
    dust = m.mul(m.ramp(z, 0.85, 0.25, 0.0, 0.14, smooth=True), cloud)
    col = m.mix(m.mul(dust, 0.55), col, (0.46, 0.42, 0.365))
    m.bsdf(col, m.ramp(soft_, 0.50, 0.66), normal=n, spec=0.36)
    return m.done()




def apply(person, what):
    what = what.split("+")
    if "skin" in what or "skin2" in what:
        k = skin(1.35 if "skin2" in what else 1.0)
        for n in ("head", "hands"):
            person.obs[n].data.materials[0] = k
    if "cloth" in what or "worn" in what:
        k = cloth("cloth" in what, "worn" in what)
        for n in ("cloth", "pockets"):
            person.obs[n].data.materials[0] = k
    if "worn" in what:
        person.obs["boots"].data.materials[0] = boots()
    if "norim" in what:
        # without the line of light (person.py's own _rim)
        for ob in person.obs.values():
            nt = ob.data.materials[0].node_tree
            for l in [l for l in nt.links if l.to_socket.name == "Emission Strength"]:
                b = l.to_socket
                nt.links.remove(l)
                b.default_value = 0.0
    for x in what:
        if x.startswith("crease"):
            # crease0.0007:0.10:0.15[:9:30] = the small creases: how deep, how wide, how much of them where the shirt is taut, how many a metre along and across
            import lib as L
            import person as PM
            q = [float(q) for q in x[6:].split(":")]
            PM.CREASE, PM.CREASE_WIDE, PM.CREASE_TAUT = q[:3]
            if len(q) > 3:
                PM.CREASE_LIE = (q[3], q[3], q[4])
            k = person._cloth(L)
            for n in ("cloth", "pockets"):
                person.obs[n].data.materials[0] = k
        if x.startswith("sheen"):
            # sheen0.30:0.35 = shirt and trousers with that weight and roughness
            wt, ro = (float(q) for q in x[5:].split(":"))
            for n in ("cloth", "pockets"):
                for b in person.obs[n].data.materials[0].node_tree.nodes:
                    if b.type == "BSDF_PRINCIPLED":
                        b.inputs["Sheen Weight"].default_value, b.inputs["Sheen Roughness"].default_value = wt, ro
    if "edge" in what:
        # a soft fuzz that takes the light of whatever stands behind them
        for ob in person.obs.values():
            for mt in ob.data.materials:
                for n in mt.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        n.inputs["Sheen Weight"].default_value = 0.16 if ob.name.endswith(("head", "hands")) else 0.40
                        n.inputs["Sheen Roughness"].default_value = 0.38
    print("tried on:", what, flush=True)
