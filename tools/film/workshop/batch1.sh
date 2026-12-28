cd /c/Nerodyn/story-film/player
S=live/probe2.h264
X="-c:v libx264 -preset slow -profile:v high -sc_threshold 0"
AQ="aq-mode=3:aq-strength=0.9:psy-rd=1.0,0.0"
./enc_test.sh $S x264_g24_crf28 $X -bf 0 -refs 3 -crf 28 -g 24 -keyint_min 24 -x264-params "$AQ"
./enc_test.sh $S x264_g24_crf31 $X -bf 0 -refs 3 -crf 31 -g 24 -keyint_min 24 -x264-params "$AQ"
./enc_test.sh $S x264_g32_crf28 $X -bf 0 -refs 3 -crf 28 -g 32 -keyint_min 32 -x264-params "$AQ"
./enc_test.sh $S x264_g24_crf28_b2 $X -bf 2 -refs 3 -crf 28 -g 24 -keyint_min 24 -x264-params "$AQ:b-pyramid=0:open-gop=0"
./enc_test.sh $S x264_g24_crf28_nomb $X -bf 0 -refs 3 -crf 28 -g 24 -keyint_min 24 -x264-params "$AQ:mbtree=0:ipratio=1.1"
for c in 32 38 44; do ./enc_test.sh $S av1_p6_g32_crf$c -c:v libsvtav1 -preset 6 -crf $c -g 32 -svtav1-params "tune=0:irefresh-type=2:enable-overlays=0:scd=0:film-grain=0:tile-columns=1:lp=8"; done
./enc_test.sh $S av1_p6_g32_crf38_ld -c:v libsvtav1 -preset 6 -crf 38 -g 32 -svtav1-params "tune=0:irefresh-type=2:pred-struct=1:enable-overlays=0:scd=0:film-grain=0:tile-columns=1:lp=8"
