"""Puts the part "By day" into the saved notes about the person (save/person.md), and a copy into the branch (notes/person.md)."""
p = "C:/Nerodyn/story-film/save/person.md"
s = open(p, encoding="utf8", newline="").read().replace("\r\n", "\n")
part = open("C:/Nerodyn/story-film/person/dev/day/byday_part.md", encoding="utf8").read().strip() + "\n\n"
a = "## By day (30 December)"
if a in s:
    i = s.index(a); j = s.index("\n## ", i + 5) + 1
    s = s[:i] + s[j:]
i = s.index("## Next steps, in order")
s = s[:i] + part + s[i:]
import re
s = re.sub(r"^Last written: .*$", "Last written: 30 December 2026: the person by day is in (see \"By day\"). The set of cloth is still the one of 29 December, 18:04:08 (NZDT).", s, count=1, flags=re.M)
s = s.replace("1. Nothing is open. Whatever the coordinator finds in the final frames comes first.", "1. Nothing is open in the cloth or in the figure. The day's scenes: see \"By day\" and `notes/rework-day.md` in `C:/Nerodyn/wt/farm-day`. Whatever the coordinator finds in the final frames comes first.")
for f in (p, "C:/Nerodyn/wt/farm-day/notes/person.md"):
    open(f, "w", encoding="utf8", newline="\n").write(s)
print(len(s), "letters")
