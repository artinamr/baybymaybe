#!/bin/bash
# all the number checks on the set in work (NEW, default person/lab), into work/check/*.txt. About 10 minutes. check_set.sh [only these names]
cd /c/Nerodyn/story-film/person/dev
export NEW=${NEW:-C:/Nerodyn/story-film/person/lab}
O=/c/Nerodyn/story-film/person/work/check
mkdir -p $O
run() { n=$1; shift; if [ -z "$ONLY" ] || [[ " $ONLY " == *" $n "* ]]; then python "$@" < /dev/null > $O/$n.txt 2>&1; echo "$n $? $(date +%H:%M:%S)"; fi; }
ONLY="$*"
run joins joins.py
run grip grip_check.py
run open open_check.py 81 82.5
run feet_go feet_slide.py 80.9 83.6 60
run feet_end feet_slide.py 148.3 154.6 60
run give_go give_all.py 81.5 96.0 0.0333
run give_end give_all.py 146.0 160.3 0.0333
run lamp lamp_check.py
run table table_near.py
run way way_check.py
run fall fall_near.py 81.6 84.4 0.0667
run folds cloth_jumps.py -4:10 72:80 80:96 146:160.3
run still head_still.py 82 160
run through_go through.py 82.2 84.0 0.1
run through_end through.py 148.4 160.2 0.2
run inside_a inside.py 72.4 99 0.2
run inside_b inside.py 146 160 0.2
run px_a px_jolts.py -4 10
run px_b px_jolts.py 72 98
run px_c px_jolts.py 146 160
