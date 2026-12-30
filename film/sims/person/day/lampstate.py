from base import *
import person as PE, byday as D
for T in np.arange(1.0, 4.4, 0.1):
    B = PE._lamp_state(float(T))
    W = D._to_card(); S, n = W.state(float(T)); x, y, a = W.at(W.before(float(T)))
    print("T %.2f  lamp pelvis %7.3f %7.3f %6.3f yaw %6.1f   less the end %6.3f %6.3f   way still %.3f  way %6.3f %6.3f %6.1f   fl %s fr %s" % (T, *B["p"][:4], B["p"][0] - 0.390, B["p"][1] + 2.325, W.before(float(T)), x, y, a, np.round(B["fl"][:2], 2), np.round(B["fr"][:2], 2)))
