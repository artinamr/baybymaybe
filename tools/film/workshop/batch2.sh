cd /c/Nerodyn/story-film/player
FF=/c/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe
# A sample of the whole film: 10 stretches of 96 frames, from all over.
$FF -hide_banner -loglevel error -y -r 60 -i live/live.h264 -vf "select='lt(mod(n\,960)\,96)',setpts=N/60/TB" -fps_mode passthrough -c:v libx264 -preset ultrafast -qp 6 -g 48 -bf 0 -f h264 live/sample.h264
S=live/sample.h264
X="-c:v libx264 -profile:v high -sc_threshold 0 -bf 0"
AQ="aq-mode=3:aq-strength=0.9:psy-rd=1.0,0.0"
./enc_test.sh $S s_x264_slower_g24_crf27 $X -preset slower -refs 3 -crf 27 -g 24 -keyint_min 24 -x264-params "$AQ"
./enc_test.sh $S s_x264_slower_g16_crf27 $X -preset slower -refs 3 -crf 27 -g 16 -keyint_min 16 -x264-params "$AQ"
./enc_test.sh $S s_x264_slower_g32_crf27 $X -preset slower -refs 3 -crf 27 -g 32 -keyint_min 32 -x264-params "$AQ"
for g in 16 24 32; do ./enc_test.sh $S s_av1_p5_g${g}_crf44 -c:v libsvtav1 -preset 5 -crf 44 -g $g -svtav1-params "tune=0:irefresh-type=2:enable-overlays=0:scd=0:film-grain=0:tile-columns=1:lp=6"; done
