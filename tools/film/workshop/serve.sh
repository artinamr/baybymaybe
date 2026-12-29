#!/bin/bash
# serve.sh <port>: one of the servers the player is looked at and checked on (it stays in front; Ctrl+C stops it).
P=C:/Nerodyn/story-film/player
W=C:/Nerodyn/wt/story
cd /c/Nerodyn/wt/story || exit 1
case $1 in
  3140) exec node tools/qa/serve.mjs $P/demo5 3140 --over $W/public ;;            # what the coordinator looks at: the last build that passed its checks, with the film in public/story
  3141) exec node tools/qa/serve.mjs $P/demo5 3141 --over $P/final/site ;;        # the final film as it comes in (final/arrive.sh), in the same build as on 3140
  3144) exec node $P/harness/server.mjs 3144 $P/door/site ;;                      # the player alone, straight from its TypeScript, with the test film that has stills and the lamp
  3145) exec node tools/qa/serve.mjs $P/demo4 3145 --over $P/door/site ;;         # the newest build, with that test film
  3146) exec node tools/qa/serve.mjs $P/demo4 3146 --over $P/standin ;;           # the newest build, with the numbered stand-in film, sixty a second, AV1 and H.264
  3147) exec node tools/qa/serve.mjs $P/demo4 3147 --over $P/p3/site ;;           # the newest build, with the whole preview p3 (thirty a second, with the lamp's light)
  3148) exec node $P/harness/server.mjs 3148 $P/standin ;;                        # the player alone, with the numbered stand-in film
  3149) exec node tools/qa/serve.mjs $P/demo4 3149 --over $P/g1/site ;;           # the newest build, with the newest stretches at 30 a second (g1/link30.py, g1/enc.sh)
  *) echo "serve.sh 3140 | 3141 | 3144 | 3145 | 3146 | 3147 | 3148 | 3149"; exit 1 ;;
esac
