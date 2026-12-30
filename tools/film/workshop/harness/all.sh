#!/bin/bash
# all.sh <base> <log folder> <part> ...: the checks one after another, one browser at a time; each into its own log, one line each into summary.txt.
# A part is "player:<name>", "faults:<name>", "story:<n>", "axe", "words:<from>:<to>".
base=$1; to=$(mkdir -p "$2" && cd "$2" && pwd); shift 2
mkdir -p "$to"; : > "$to/summary.txt"
cd /c/Nerodyn/wt/story
for p in "$@"; do
  f="$to/$(echo "$p" | tr ':,' '--').txt"
  s=$(date +%s)
  case $p in
    player:*) timeout 400 node tools/qa/film-player.mjs "$base" "${p#*:}" > "$f" 2>&1;;
    faults:*) timeout 300 node tools/qa/film-faults.mjs "$base" "${p#*:}" > "$f" 2>&1;;
    story:*) timeout 300 node tools/qa/story.mjs "$base" "${p#*:}" > "$f" 2>&1;;
    axe) MSYS_NO_PATHCONV=1 timeout 200 node tools/qa/axe.mjs "$base" "/story/" 1440 810 > "$f" 2>&1;;
    words:*) IFS=: read -r _ a b <<< "$p"; FROM=$a TO=$b timeout 300 node tools/qa/story-words.mjs "$base" 1/1 0.03 1440 810 > "$f" 2>&1;;
  esac
  c=$?
  echo "$p: exit $c, $(grep -c '^ *PASS' "$f") passed, $(grep -c '^ *FAIL' "$f") failed, $(( $(date +%s) - s )) s" >> "$to/summary.txt"
done
echo "all done $(date +%H:%M:%S)" >> "$to/summary.txt"
