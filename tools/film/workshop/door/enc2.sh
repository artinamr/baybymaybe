#!/bin/bash
# The rough real film with the real lamp pictures (drafts) and whatever way in there is, into the scratch folder 3144 and 3145 serve.
cd /c/Nerodyn/wt/story
OUT=C:/Nerodyn/story-film/player/door/site/story
WAY=${WAY:-C:/Nerodyn/story-film/door-test/way}
[ "$(ls $WAY 2>/dev/null | wc -l)" -ge 96 ] || WAY=C:/Nerodyn/story-film/player/door/way
echo "way in: $WAY"
time python -B tools/film/encode.py --quick --fps 30 \
  --frames C:/Nerodyn/story-film/m1/c --depth C:/Nerodyn/story-film/m1/z \
  --meta C:/Nerodyn/story-film/player/door/meta-real.json \
  --way "$WAY" --door C:/Nerodyn/story-film/door-test \
  --out "$OUT" --work C:/Nerodyn/story-film/player/m1 "$@"
