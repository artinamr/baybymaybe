"""Which scripts of this folder a script needs (its imports, all the way down): closure.py a.py b.py ..."""
import ast, os, sys
here = {f[:-3] for f in os.listdir(".") if f.endswith(".py")}
def needs(f):
    t = ast.parse(open(f, encoding="utf-8").read())
    out = set()
    for n in ast.walk(t):
        if isinstance(n, ast.Import):
            out |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            out.add(n.module.split(".")[0])
    return {m for m in out if m in here}
seen, todo = {}, [a[:-3] if a.endswith(".py") else a for a in sys.argv[1:]]
while todo:
    m = todo.pop()
    if m in seen:
        continue
    seen[m] = needs(m + ".py")
    todo += seen[m]
for m in sorted(seen):
    print("%-14s %s" % (m, " ".join(sorted(seen[m]))))
