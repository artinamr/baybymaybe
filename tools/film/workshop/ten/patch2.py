p = "C:/Nerodyn/story-film/player/ten/judge.py"
s = open(p, encoding="utf-8").read()
def sub(a, b):
    global s
    assert s.count(a) == 1, a
    s = s.replace(a, b)
sub('def shown(f):\n', 'def shown(f, card=True):\n')
sub('    return np.interp(a, up, grid).astype(np.float32) * 255\n', '    a = np.round(a * 255) / 255 if card else np.round(a * 1023) / 1023  # what the browser makes of it on its way to the card: eight bits a colour; or the planes, handed over by ourselves\n    return np.interp(a, up, grid).astype(np.float32) * 255\n')
sub('''for f in files:
    a = shown(f); line(f.replace(clip + "-", ""), a, os.path.getsize(D + f) / 1000); crops.append((f, amp(a)))
''', '''for f in files:
    for card in ((True, False) if "-10-" in f else (True,)):
        a = shown(f, card); line(f.replace(clip + "-", "") + ("" if card else ", its planes"), a, os.path.getsize(D + f) / 1000); crops.append((f, amp(a)))
''')
open(p, "w", encoding="utf-8").write(s)
