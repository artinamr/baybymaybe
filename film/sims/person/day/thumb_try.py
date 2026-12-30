from base import *
from flat import *
row = lambda th, ly: row_of((-22, -23, -18, -20), (6, 8, 8, 7), (3, 4, 4, 3), th, ly, 0.75)
for th in ((-10, 8, 8, 8), (-10, 8, 8, -8), (-10, 8, 8, -20), (-20, 6, 8, -20), (-25, 4, 6, -30), (0, 10, 14, -6)):
    for ly in (0, 15, 30):
        x = skin_of(row(th, ly))
        print(th, ly, "thumb's tip: ahead %4.0f, out of the palm at most %4.0f, to its side %4.0f" % tuple(1000 * v for v in (x[TIP[1], 0].max(), x[TIP[1], 1].max(), x[TIP[1], 2].mean())), "  palm out at most %.0f" % (1000 * x[PALM, 1].max()), " first finger's root side %.0f" % (1000 * x[FG[2], 2].max()))
