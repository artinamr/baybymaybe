"""tapeweight.py <crf> <first> ...: what the plain video weighs on a stretch: 1280x720, every second picture, the lift taken back."""
import subprocess, sys
from pathlib import Path
FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"
crf = sys.argv[1]
for first in sys.argv[2:]:
    out = Path(f"tape-{first}.mp4")
    v = "crop=1920:1080:0:0,select='not(mod(n\\,2))',zscale=w=1280:h=720:filter=bicubic:param_a=0.2:param_b=0.4,format=yuv420p"
    subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-r", "60", "-i", f"m-{first}-1920.mkv", "-vf", v, "-r", "30", "-threads", "3", "-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-crf", crf, "-maxrate", "6000k", "-bufsize", "12000k",
                    "-x264-params", "keyint=24:min-keyint=24:scenecut=0:open-gop=0:bframes=0:ref=3:aq-mode=3:aq-strength=1.0", str(out)], creationflags=0x4000)
    n = int(subprocess.run([FF.replace("ffmpeg.exe", "ffprobe.exe"), "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(out)], capture_output=True, text=True).stdout.strip().strip(","))
    print(first, "KiB a drawn picture shown:", round(out.stat().st_size / 1024 / n, 2), "of", n, " MB a second", round(out.stat().st_size / 1e6 / n * 30, 3))
    out.unlink()
