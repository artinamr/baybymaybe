cd /c/Nerodyn/story-film/player
FF=/c/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe
T='-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv'
$FF -hide_banner -loglevel error -stats -y -r 60 -i live/live.h264 -filter_complex "[0:v]setpts=N/60/TB,split=2[a][b];[a]crop=1920:1080:0:0[pic];[b]extractplanes=y,split=4[c][d][e][f];[c]crop=480:68:0:1080[s0];[d]crop=480:68:480:1080[s1];[e]crop=480:68:960:1080[s2];[f]crop=480:66:1440:1080[s3];[s0][s1][s2][s3]vstack=4,scale=in_range=tv:out_range=pc,format=gray[dep]" \
 -map "[pic]" -r 60 -c:v libx264 -preset ultrafast -qp 8 -g 24 -bf 0 $T live/picture.mkv -map "[dep]" -r 60 -c:v libx264 -preset ultrafast -qp 4 -g 24 -bf 0 -pix_fmt gray live/depth.mkv
