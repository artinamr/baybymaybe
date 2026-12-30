import sys
sys.argv = ["iron.py", "x", "1", "100", "side=-0.7,0.0", "core=0.014"] + sys.argv[1:]
exec(open("C:/Nerodyn/story-film/person/dev/day/iron.py", encoding="utf8").read().split('if __name__ == "__main__":')[0])
last = {}
for i in range(int(81.0 * 60), int(83.0 * 60) + 1):
    t = i / 60
    c = P.act(t).cloth
    row = []
    for n, f in (("before", old), ("after", ironed)):
        v = f(c, V)[idx]
        if n in last:
            d = np.linalg.norm(v - last[n], axis=1) * 1000
            row.append(f"{n}: 99% {np.quantile(d, .99):5.1f} most {d.max():5.1f}")
        last[n] = v
    if i % 4 == 0: print(f"{t:.3f}", "  ".join(row), " changed by at most %.1f mm" % (np.linalg.norm(last["after"] - last["before"], axis=1).max() * 1000))
