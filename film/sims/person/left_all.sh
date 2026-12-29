#!/bin/bash
# The left hand's way off the wheel (person.py: BACK["l"], GONE["l"]) once more, and nothing else: its fall, its sleeve, both put into the set in FOLDER so that all the rest stays as it is in OLD, to the last bit.
#   left_all.sh FOLDER OLD       (both with person.py and data/person; FOLDER's own person.py holds the new numbers)
. /c/Nerodyn/story-film/person/dev/env.sh
F=$1; O=$2
export NEW=$F NEWP=$F
cp $O/data/person/{rig,moves,figure,folds}.npz $F/data/person/
python fall.py save < /dev/null | tail -1 || exit 1
python one_arm.py $O < /dev/null || exit 1
python chain.py L < /dev/null | tail -2 || exit 1
python left_patch.py $O 40 < /dev/null | tail -4 || exit 1
echo "left_all done $(date +%H:%M:%S)"
