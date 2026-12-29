"""sub(path, old, new): one place in a file of the worktree, exactly once; the file is left with plain line ends."""
import io
import sys

ROOT = "C:/Nerodyn/wt/story/"


class File:
    def __init__(self, path):
        self.path = path if ":" in path else ROOT + path
        self.s = io.open(self.path, encoding="utf-8", newline="").read().replace("\r\n", "\n")

    def sub(self, old, new, n=1):
        if self.s.count(old) != n:
            sys.exit(f"{self.path}: {self.s.count(old)} times, not {n}: {old[:90]!r}")
        self.s = self.s.replace(old, new)
        return self

    def between(self, a, b, new):
        """From where `a` begins to where `b` begins (after it)."""
        if self.s.count(a) != 1:
            sys.exit(f"{self.path}: {self.s.count(a)} times: {a[:90]!r}")
        i = self.s.index(a)
        j = self.s.index(b, i + len(a))
        self.s = self.s[:i] + new + self.s[j:]
        return self

    def done(self):
        io.open(self.path, "w", encoding="utf-8", newline="\n").write(self.s)
        print("ok", self.path)
