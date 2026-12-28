import sys, numpy as np
for f in sys.argv[1:]:
    z = np.load(f)
    print(f)
    for k in z.files:
        print("   ", k, z[k].shape, z[k].dtype)
