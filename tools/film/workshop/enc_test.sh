#!/bin/bash
# usage: enc_test.sh <src.h264> <name> <codec args...>
FF=/c/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe
SRC=$1; NAME=$2; shift 2
D=/c/Nerodyn/story-film/player/enc; mkdir -p $D
S=$(date +%s.%N)
$FF -hide_banner -loglevel error -y -r 60 -i "$SRC" -fps_mode passthrough -pix_fmt yuv420p "$@" $D/$NAME.mkv 2>&1 | grep -v "Svt\[" | tail -3
E=$(date +%s.%N)
B=$(stat -c %s $D/$NAME.mkv)
$FF -hide_banner -loglevel info -r 60 -i $D/$NAME.mkv -r 60 -i "$SRC" -lavfi "[0:v]crop=1920:1080:0:0,setpts=N/60/TB[a];[1:v]crop=1920:1080:0:0,setpts=N/60/TB[b];[a][b]libvmaf=n_threads=6:n_subsample=5:feature=name=psnr" -f null - 2>&1 | grep -o "VMAF score: .*" > $D/$NAME.vmaf
N=$($FF -hide_banner -i $D/$NAME.mkv -map 0:v -c copy -f null - 2>&1 | grep -o "frame= *[0-9]*" | tail -1 | grep -o "[0-9]*")
echo "$NAME frames=$N bytes=$B KB/frame=$(echo "scale=1; $B/$N/1024" | bc 2>/dev/null) film160s_MB=$(( B*9600/N/1000000 )) $(cat $D/$NAME.vmaf) enc_s=$(echo "$E $S" | awk '{printf "%.0f", $1-$2}')"
