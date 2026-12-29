#!/bin/bash
# The proof of the notes: the set made again in an empty folder, only from what lies in git (film/person.py, film/sims/person). from_nothing.sh FOLDER [last step, bake]
# All of it: about 30 minutes on a quiet machine, 1.5 GB of files. "from_nothing.sh FOLDER B" stops after the first piece of the clothes (5 minutes): it shows that every tool is there and works.
# Then: python same_set.py FOLDER/new   says how far it is from the set in the film (the clothes never fall twice in quite the same folds; everything else must be the same).
set -e
T=${1:?where to}
LAST=${2:-bake}
G=/c/Nerodyn/wt/farm/film
if [ -e "$T" ]; then echo "$T is there already: name an empty place"; exit 1; fi
mkdir -p $T/new/data/person $T/final $T/dev
cp -r $G/sims/person/. $T/dev/
cp $G/person.py $T/new/person.py
cp $G/sims/person/kept/moves.npz $T/new/data/person/moves.npz
cp $G/sims/person/kept/dressed.npz $T/final/dressed.npz
export NEW=$(cygpath -m $T/new) WORKDIR=$(cygpath -m $T/final)/
cd $T/dev
python make.py to=figure < /dev/null
python make.py from=B to=$LAST < /dev/null
ls -la $T/new/data/person $T/final | tail -40
