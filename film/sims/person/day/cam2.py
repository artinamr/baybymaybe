"""Put the blocks of keys (keysD.txt, keysF.txt) into camera.py (it can be done again and again)."""
p = "C:/Nerodyn/wt/farm-day/film/camera.py"
s = open(p, encoding="utf8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
s = s.replace("\r\n", "\n")
D = open("C:/Nerodyn/story-film/person/dev/day/keysD.txt", encoding="utf8").read()
F = open("C:/Nerodyn/story-film/person/dev/day/keysF.txt", encoding="utf8").read()
a = s.index("# (To the tray's right-hand side") if "# (To the tray's right-hand side" in s else s.index("key(114.9, ")
b = s.index("# --- a year on ---")
s = s[:a] + D + s[b:]
a = s.index("# (Along the tray, where nothing is left") if "# (Along the tray, where nothing is left" in s else s.index("key(143.4, ")
b = s.index("\n\ndef _tan(T, V):")
s = s[:a] + F + s[b:]
open(p, "w", encoding="utf8", newline="").write(s.replace("\n", nl))
