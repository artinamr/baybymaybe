from base import *
for T in (2.28, 2.30, 2.31, 2.32, 2.34):
    L_ = P._lamp_state(T)
    print(T, np.round(L_["fr"], 4), np.round(L_["fl"], 4))
print(P.THERE)
