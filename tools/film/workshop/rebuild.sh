#!/bin/bash
# rebuild.sh: build the worktree and refresh what 3145 serves (demo4), file by file, without stopping the server.
cd /c/Nerodyn/wt/story || exit 1
npm run build > /c/Nerodyn/story-film/player/build.log 2>&1 || { tail -30 /c/Nerodyn/story-film/player/build.log; exit 1; }
grep -E "copy-guard|error|Error" /c/Nerodyn/story-film/player/build.log | tail -5
# (The film in public/ is copied along: a third of a gigabyte that every server here lays over it anyway.)
rm -rf /c/Nerodyn/wt/story/out/story/film /c/Nerodyn/wt/story/out/story/film.json
D=/c/Nerodyn/story-film/player/demo4
rm -rf "$D.new" && cp -rl out "$D.new" && mv "$D" "$D.old" 2>/dev/null; mv "$D.new" "$D" 2>/dev/null || { mkdir -p "$D"; cp -rfl "$D.new/." "$D/"; rm -rf "$D.new"; }
rm -rf "$D.old"
date +%T
