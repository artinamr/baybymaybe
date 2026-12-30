#!/bin/bash
# The seven faults first (with run.ts as it is without the open hands' change), then the open hands.
cd /c/Nerodyn/wt/story || exit 1
git add app/story/story.css components/story/StoryFilm.tsx components/story/store.ts components/story/timeline.ts components/story/film/{decode,line,picture,player,posters,shelf,tape}.ts tools/qa/README.md tools/qa/film-faults.mjs tools/qa/film-page.mjs tools/qa/film-player.mjs
sed -e 's/import { Clock, SLOWEST } from/import { Clock } from/' -e 's/Math.min(SLOWEST, Math.max/Math.min(0.05, Math.max/' components/story/film/run.ts > /c/Nerodyn/story-film/player/run.a.ts
sha=$(git hash-object -w --path components/story/film/run.ts /c/Nerodyn/story-film/player/run.a.ts)
git update-index --cacheinfo 100644,$sha,components/story/film/run.ts
rm -f /c/Nerodyn/story-film/player/run.a.ts
git diff --cached --stat | tail -20
git diff --stat
