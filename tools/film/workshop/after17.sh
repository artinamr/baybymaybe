# after the quiet half hour: build, keep a copy, serve it with the real film (3143) and the stand-in (3142)
cd /c/Nerodyn/wt/story || exit 1
npm run build > /c/Nerodyn/story-film/player/build.log 2>&1 || { tail -30 /c/Nerodyn/story-film/player/build.log; exit 1; }
tail -4 /c/Nerodyn/story-film/player/build.log
rm -rf /c/Nerodyn/story-film/player/demo3 && cp -rl out /c/Nerodyn/story-film/player/demo3 && date +%T
