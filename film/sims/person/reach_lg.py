"""How far the arms are stretched while the hands leave the handles (1 = straight), and how far each wrist is from where its handle wants it (mm)."""
from common import *
import timeline as TM
TH = float(TM.wheel(TM.LET_GO))
r = np.radians
for T in np.arange(0, 0.62, 0.04):
    S = P._letting(TH, T)[0]
    line = []
    for s in "rl":
        f = P.Fig(); f.pelvis(S["p"][:3], *S["p"][3:]); f.spine(*S["sp"])
        c = P.wave("helm", (np.degrees(TH) % 180) / 180)
        a, back, lift = P._leaving(s, np.degrees(TH) % 180, T)
        i, k = "rl".index(s), (1 if s == "r" else -1)
        away, tan = np.array([np.sin(r(a)), 0, np.cos(r(a))]), np.array([np.cos(r(a)), 0, -np.sin(r(a))])
        palm = np.cos(r(P.ROUND[s])) * np.array([0, 1.0, 0]) - k * np.sin(r(P.ROUND[s])) * tan
        W, R = P.on_bar(s, P.HUB + away * P.HAND_R - np.array([0, back, 0]) - palm * lift, away, palm)
        f.arm(s, W, R, elbow=np.array([k * c[11 + i], -c[13 + i], -0.7]), up=c[15 + i] + 13 * i * P.smooth(T, 0.0, 0.42), fwd=c[17 + i] + 11 * i * P.smooth(T, 0.0, 0.42))
        line.append("%s at %.1f reach %.3f off by %.1f mm  blade %s" % (s, a % 360, f.reach[s], 1000 * np.linalg.norm(f.pos("hand_" + s) - W), np.round(f.girdle[s], 1)))
    print("%.2f" % T, " | ".join(line))
