from base import *
import time
a = time.time(); n = 0
for t in np.arange(114.6, 151.0, 0.1):
    P.act(float(t)); n += 1
print(n, "poses, every one worked,", round((time.time() - a) / n * 1000), "ms each")
