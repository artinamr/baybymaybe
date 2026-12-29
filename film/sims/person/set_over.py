"""Puts numbers for the way to the lamp into lab/person.py: set_over.py NAME '<python tuple>' ..."""
import io, re, sys
f = "C:/Nerodyn/story-film/person/lab/person.py"
s = io.open(f, encoding="utf-8").read()
a = sys.argv[1:]
for n, v in zip(a[::2], a[1::2]):
    s, k = re.subn(r"(?m)^%s = .*?(?=(      #.*)?$)" % n, lambda m: "%s = %s" % (n, v), s, count=1)
    assert k == 1, n
io.open(f, "w", encoding="utf-8", newline="\n").write(s)
import py_compile
py_compile.compile(f, doraise=True)
print("ok")
