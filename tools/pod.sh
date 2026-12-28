#!/usr/bin/env bash
# THE FILM ON A RENTED GRAPHICS CARD. Paste one line into the machine's terminal and it does the rest:
#
#   curl -fsSL https://raw.githubusercontent.com/artinamr/baybymaybe/farm/film/tools/pod.sh | bash
#
# It fetches Blender, the film and its materials, then draws whatever farm/pod.json on the farm/film
# branch asks for, several pictures at a time, and offers what is done (and its log) on port 8888.
# A new "id" in that file starts a new job. tools/pod.py, at home, reads them back.
set -u
D=${POD_DIR:-/workspace/film}
REPO=${POD_REPO:-https://github.com/artinamr/baybymaybe}
BRANCH=farm/film
BV=5.3.1
mkdir -p "$D" && cd "$D" || exit 1
if [ "${1:-}" != "run" ]; then
  # Carry on by itself when the terminal is closed.
  curl -fsSL "https://raw.githubusercontent.com/artinamr/baybymaybe/$BRANCH/tools/pod.sh" -o pod.sh || cp "$0" pod.sh
  pkill -f "pod.sh run" 2>/dev/null
  nohup bash pod.sh run > log.txt 2>&1 < /dev/null &
  sleep 1
  echo
  echo "Working. You can close this window."
  echo "Give this address to Claude:  https://${RUNPOD_POD_ID:-<this machine>}-8888.proxy.runpod.net"
  exit 0
fi

say() { echo "$(date -u +%H:%M:%S) $*"; }
say "start"; nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader 2>/dev/null; nproc; free -g | sed -n 2p; df -h "$D" | tail -1

# What is done can be fetched from outside.
mkdir -p out
cat > serve.py <<'PY'
import http.server, json, os, re, socketserver
ROOT = os.getcwd()
class H(http.server.SimpleHTTPRequestHandler):
    def do_GET(s):
        if s.path.split("?")[0] == "/list.json":
            o = {}
            for d, _, fs in os.walk("out"):
                for f in fs:
                    if re.search(r"\.(jxl|jpg|z\.png|npz|txt|json)$", f) and ".tmp" not in f:
                        p = os.path.join(d, f)
                        o[p.replace(os.sep, "/")] = os.path.getsize(p)
            b = json.dumps(o).encode()
            s.send_response(200); s.send_header("Content-Type", "application/json"); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
        elif re.match(r"^/(out/|log\.txt|job\.log)", s.path):
            super().do_GET()
        else:
            s.send_error(404)
    def log_message(s, *a): pass
socketserver.ThreadingTCPServer.allow_reuse_address = True
socketserver.ThreadingTCPServer(("0.0.0.0", 8888), H).serve_forever()
PY
pkill -f jupyter 2>/dev/null; sleep 1
pkill -f serve.py 2>/dev/null
nohup python3 serve.py > serve.log 2>&1 &

export DEBIAN_FRONTEND=noninteractive
(apt-get update -qq && apt-get install -y -qq git curl xz-utils libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libegl1 libxkbcommon0 libsm6 libice6 > /dev/null) 2>&1 | tail -2

# The card's ray tracing library is often left out of rented containers: take it from the same driver's own package.
if command -v nvidia-smi > /dev/null && ! ldconfig -p | grep -q libnvoptix; then
  V=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -1)
  say "fetching the ray tracing library of driver $V"
  for u in "https://us.download.nvidia.com/XFree86/Linux-x86_64/$V/NVIDIA-Linux-x86_64-$V.run" "https://us.download.nvidia.com/tesla/$V/NVIDIA-Linux-x86_64-$V.run"; do
    curl -fsSL "$u" -o nv.run && break
  done
  if [ -s nv.run ]; then
    sh nv.run -x --target nv > /dev/null 2>&1
    L=/usr/lib/x86_64-linux-gnu
    for f in libnvoptix libnvidia-rtcore libnvidia-ptxjitcompiler libnvidia-gpucomp; do
      [ -e "nv/$f.so.$V" ] && [ ! -e "$L/$f.so.$V" ] && cp "nv/$f.so.$V" "$L/" && ln -sf "$f.so.$V" "$L/$f.so.1"
    done
    [ -e nv/nvoptix.bin ] && mkdir -p /usr/share/nvidia && cp nv/nvoptix.bin /usr/share/nvidia/
    ldconfig; rm -rf nv nv.run
  fi
fi
ldconfig -p | grep -c libnvoptix

[ -x blender/blender ] || { say "blender"; mkdir -p blender; curl -L --fail --retry 4 -sS "https://download.blender.org/release/Blender5.3/blender-$BV-linux-x64.tar.xz" | tar -xJ -C blender --strip-components=1; }
[ -x ff/bin/ffmpeg ] || { say "ffmpeg"; mkdir -p ff; curl -L --fail --retry 4 -sS "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-n8.1-latest-linux64-gpl-8.1.tar.xz" | tar -xJ -C ff --strip-components=1; }
[ -d film/.git ] || { say "film"; git clone -q --depth 1 -b $BRANCH "$REPO" film; }
[ -d assets ] || { say "materials"; python3 film/film/fetch.py "$D/assets" | tail -1; }
ln -sfn "$D/assets" film/assets
NG=$(nvidia-smi -L 2>/dev/null | wc -l)

# Small on the disk: every finished plate as JPEG XL (checked before the png goes).
cat > keep.sh <<'SH2'
while true; do
  for d in out/*/; do FFMPEG="$PWD/ff/bin/ffmpeg" "$PWD/blender/$(ls blender | grep -E '^[0-9]+\.[0-9]+$')/python/bin/python3.13" film/tools/podkeep.py "$d" 2>&1 | tail -1; done
  sleep 6
done
SH2
last=""
kids=""
while true; do
  (cd film && git fetch -q --depth 1 origin $BRANCH && git reset -q --hard FETCH_HEAD) || true
  id=$(python3 -c "import json;print(json.load(open('film/farm/pod.json'))['id'])" 2>/dev/null)
  if [ -n "$id" ] && [ "$id" != "$last" ]; then
    say "job $id"
    for k in $kids; do kill "$k" 2>/dev/null; done
    pkill -f "film/shot.py" 2>/dev/null; pkill -f keep.sh 2>/dev/null; sleep 2
    last=$id; kids=""
    args=$(python3 -c "import json;print(json.load(open('film/farm/pod.json'))['args'])")
    k=$(python3 -c "import json;print(json.load(open('film/farm/pod.json')).get('each',4))")
    dev=$(python3 -c "import json;print(json.load(open('film/farm/pod.json')).get('device','OPTIX'))")
    # (The job keeps its own copy of the film, so a later push cannot change it half way.)
    rm -rf "job-$id"; cp -r film "job-$id"; ln -sfn "$D/assets" "job-$id/assets"
    mkdir -p "out/$id"
    G=$NG; [ "$G" -lt 1 ] && G=1
    n=$((G * k))
    for i in $(seq 0 $((n - 1))); do
      (
        export FILM_STRICT=1
        [ "$NG" -gt 0 ] && export CUDA_VISIBLE_DEVICES=$((i % G))
        for try in 1 2 3 4 5 6; do
          "$D/blender/blender" -b --factory-startup -noaudio --python-exit-code 1 -P "$D/job-$id/film/shot.py" -- "out=$D/out/$id" "deal=$i/$n" "device=$dev" $args 2>&1 | grep -E "BUILT|FRAME|DONE|GPU|Error|error|Traceback|File" | sed "s/^/[$i] /" >> "$D/out/$id/log$i.txt"
          tail -1 "$D/out/$id/log$i.txt" | grep -q DONE && break
          sleep 5
        done
      ) &
      kids="$kids $!"
      sleep 4
    done
    nohup bash keep.sh > keep.log 2>&1 &
  fi
  sleep 20
  nvidia-smi --query-gpu=utilization.gpu,memory.used,temperature.gpu --format=csv,noheader 2>/dev/null | tr '\n' ' '; echo "$(ls out/$last 2>/dev/null | grep -cE '^n?[0-9]+\.(png|jxl|jpg)$') done $(uptime | sed 's/.*average//')"
done
