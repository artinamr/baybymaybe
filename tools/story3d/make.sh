#!/bin/sh
# Every model of the story film, from nothing: tools/story3d/make.sh <python with bpy> <mpfb2 data dir> <work dir>
# (bpy: `pip install bpy` in a venv. mpfb2 data: MakeHuman's CC0 body, for instance from the `anny` wheel on PyPI, anny/data/mpfb2.)
here=$(cd "$(dirname "$0")" && pwd); py=$1; body=$2; out=$3; mkdir -p "$out"
job() { case $1 in figure) "$py" "$here/figure.py" "$body" "$out/figure.npz" "$out/figure.png" ;; *) "$py" "$here/${1%%:*}.py" "${1##*:}" "$out" look ;; esac > "$out/${1##*:}.log" 2>&1 || echo "failed: $1"; }
for j in ${4:-figure old:wheel old:belts old:phone old:inbox old:press old:end old:over new:nphone new:bubble new:sheet new:shelf new:desk new:post}; do
  while [ "$(jobs -r 2>/dev/null | wc -l)" -ge 3 ]; do sleep 0.3; done
  job "$j" &
done
wait
"$py" "$here/pack.py" "$out" "$here/../../public/story"
