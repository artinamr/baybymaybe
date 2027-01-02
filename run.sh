# Nothing here may wait for ever: `within <seconds> <command>`.
within() { perl -e 'alarm shift; exec @ARGV' "$@"; }
say() { echo "[$(date +%T)] $*"; }
mkdir -p out site
cp tint.html site/ 2>/dev/null
node server.mjs site 3100 out/log.txt > out/server.txt 2>&1 &
sleep 2; curl -sI http://localhost:3100/story/ | head -1
sw_vers | tr '\n' ' '; xcodebuild -version | head -1; safaridriver --version; sysctl -n hw.ncpu hw.memsize | tr '\n' ' '; echo
B=http://localhost:3100/story/
# (The machines with macOS 27 wake their iPhone up very slowly, and now and then its service falls over: more patience there.)
SLOW=1; sw_vers -productVersion | grep -q '^27' && SLOW=3
G="at=2.0&grids=2.0,7.0,11.1,16.4,17.2,19.6,27.2&freeze=1&hud=0"
# (Where the film comes to rest: does the sharp still come over it? It must not be frozen for that.)
R="at=1.44&grids=1.44,5.98,7.489,13.9,18.45,20.269,22.821,26.68"
mac() {
  say "== Safari on the Mac"
  sudo -n within 20 safaridriver --enable; say "driver allowed: $?"
  within 150 node mac.mjs > out/mac.txt 2>&1; say "driver run: $?"; tail -5 out/mac.txt
  pkill -x safaridriver
  # And without a driver: opened as a person would, with a picture of the screen
  for c in "" $(node -e 'const d = JSON.parse(require("fs").readFileSync("site/story/film.json", "utf8")); console.log([...d.streams.map((s) => s.name).filter((n) => !/^av1|1440/.test(n)), ...(d.tape ? ["tape"] : [])].map((n) => "&codec=" + n).join(" "))'); do within 20 open -a Safari "$B?$G&tag=safari$c"; sleep 50; within 20 screencapture -x -t jpg "out/screen${c/&codec=/-}.jpg"; done
  within 20 open -a Safari "$B?$G&hand=1&tag=safari-hand"; sleep 60; within 20 screencapture -x -t jpg out/screen-hand.jpg
  within 20 open -a Safari "$B?$R&tag=safari-rests"; sleep 75; within 20 screencapture -x -t jpg out/screen-rests.jpg
  within 20 open -a Safari "$B?go=1&tag=safari-go"; sleep 20; within 20 screencapture -x -t jpg out/screen-go.jpg; sleep 20
  within 20 osascript -e 'quit app "Safari"'
}
look() {  # look <name in the list> <tag> <short|long>
  U=$(grep -E "$1 \(" out/devices.txt | tail -1 | grep -oE "[0-9A-F]{8}-[0-9A-F-]{27}"); [ -z "$U" ] && { say "no $1"; return; }
  say "== $1 $U"; within 60 xcrun simctl boot "$U"; within 420 xcrun simctl bootstatus "$U" -b > out/boot-$2.txt 2>&1; say "booted: $?"; sleep 15
  up() { say "up again"; within 120 xcrun simctl shutdown "$U" > /dev/null 2>&1; within 120 xcrun simctl boot "$U"; within 420 xcrun simctl bootstatus "$U" -b > out/boot-again.txt 2>&1; sleep 15; }
  shot() { for k in 1 2; do within $((40 * SLOW)) xcrun simctl io "$U" screenshot --type=jpeg "out/$1.jpg" > /dev/null 2>&1 && return; sleep 4; done; say "no picture $1"; }
  go() { within $((60 * SLOW)) xcrun simctl openurl "$U" "$1" && return; up; within $((60 * SLOW)) xcrun simctl openurl "$U" "$1" || say "not opened $1"; }
  away() { within 40 xcrun simctl launch "$U" com.apple.Preferences > /dev/null; say "gone"; sleep "$1"; within 40 xcrun simctl launch "$U" com.apple.mobilesafari > /dev/null; say "back"; }
  if [ "$3" = tint ]; then
    # What the strips behind the browser's own bars are coloured by (a small page built like ours; the first one is only to wake the machine up, and waited for).
    T=http://localhost:3100/tint.html
    go "$T?what=none"; for i in $(seq 1 30); do grep -q '"tint"' out/log.txt 2>/dev/null && break; sleep 5; done; sleep 20; shot tip
    for w in none swap swaphit swapfaint one fresh back day; do
      n=$(echo "$w" | tr -c "a-z0-9\n" "-"); go "$T?what=$w"; sleep 7; shot "$n-a"; sleep 5; shot "$n-b"
    done
    within 60 xcrun simctl shutdown "$U"; return
  fi
  # (The first page is only to wake the machine up, and waited for.)
  ready() { for i in $(seq 1 $((${2:-36} * SLOW))); do grep -q "\"tag\":\"$1\",\"k\":\"ready\"" out/log.txt 2>/dev/null && return; sleep 2; done; say "$1 was never ready"; }
  if [ "$3" = places ]; then
    go "$B?tag=$2-door"; ready $2-door 90; sleep 20; shot $2-door
    for p in 2.0 7.0 16.4 18.45 22.5 27.2 29.6; do go "$B?at=$p&tag=$2-$p"; ready $2-$p; sleep 8; shot "$2-${p/./_}"; done
    within 60 xcrun simctl shutdown "$U"; return
  fi
  if [ "$3" = titles ]; then
    go "$B?tag=$2-door"; ready $2-door 90; sleep 3
    for p in 2.0 2.43 4.36 18.45 25.5; do go "$B?at=$p&tag=$2-$p"; ready $2-$p; sleep 7; shot "$2-${p/./_}"; done
    within 60 xcrun simctl shutdown "$U"; return
  fi
  if [ "$3" = rests ]; then
    go "$B?tag=$2-warm"; ready $2-warm 90; sleep 5
    go "$B?$G&tag=$2"; ready $2; sleep 70; go "$B?$R&tag=$2-rests"; ready $2-rests; sleep 80; shot $2-rests
    within 60 xcrun simctl shutdown "$U"; return
  fi
  if [ "$3" = turn ]; then
    # Out of the night into the day by itself: do the browser's own bars go with it? And into the evening. Then the plain video, for browsers that can do no better.
    go "$B?tag=$2-warm"; ready $2-warm 90; sleep 5
    for w in 16.3 27.0; do
      # (the first picture of a page can take the simulator forty seconds: so one is taken before anything moves)
      go "$B?at=$w&play=50000&tag=$2-turn$w"; ready $2-turn$w; sleep 6; shot "$2-turn${w/./_}-00"; for i in $(seq 1 60); do grep -q "\"tag\":\"$2-turn$w\",\"k\":\"played\"" out/log.txt && break; sleep 1; done
      for n in 01 02 03 04 05 06 07 08 09 10; do shot "$2-turn${w/./_}-$n"; sleep 1; done
    done
    for w in 7.0 18.45; do go "$B?at=$w&codec=tape&play=1&tag=$2-tape$w"; ready $2-tape$w; sleep 22; shot "$2-tape${w/./_}"; done
    within 60 xcrun simctl shutdown "$U"; return
  fi
  if [ "$3" = go ]; then
    # In by the start screen, then a fast scroll through the first chapters; twice, for the first time the machine is still waking up.
    for n in 1 2; do go "$B?go=1&tag=$2-go$n"; sleep 30; shot $2-go$n-in; sleep 30; shot $2-go$n-end; done
    within 60 xcrun simctl shutdown "$U"; return
  fi
  if [ "$3" = away ]; then
    # Opened, and left at once; seen again most of a minute later. In the middle of the film. And while it plays by itself.
    go "$B?tag=$2-away"; sleep 2; away 50; sleep 25; shot $2-away
    go "$B?at=16.4&tag=$2-gone"; sleep 20; away 40; sleep 15; shot $2-gone
    go "$B?go=1&tag=$2-left"; sleep 34; shot $2-left0; away 30; sleep 15; shot $2-left
    within 60 xcrun simctl shutdown "$U"; return
  fi
  go "$B?tag=$2-door"; sleep 45; shot $2-door
  for p in 2.0 7.0 16.4 19.6 22.5 27.2 29.6; do go "$B?at=$p&tag=$2-$p"; sleep 14; shot "$2-${p/./_}"; [ "$3" = short ] && [ $p = 7.0 ] && break; done
  [ "$3" = short ] || { go "$B?$G&tag=$2"; sleep 60; go "$B?$R&tag=$2-rests"; sleep 75; shot $2-rests; go "$B?go=1&tag=$2-go"; sleep 26; shot $2-go1; sleep 20; shot $2-go2; 
    # Opened, and left at once; seen again most of a minute later. Then the same in the middle of the film.
    go "$B?tag=$2-away"; sleep 2; away 50; sleep 22; shot $2-away
    go "$B?at=16.4&tag=$2-gone"; sleep 16; away 40; sleep 10; shot $2-gone; }
  within 60 xcrun simctl shutdown "$U"
}
diag() {  # what of the page is not painted, and why: one picture of the screen for each
  cp diag/*.html site/
  see() { within 20 open -F -a Safari "$1"; sleep "$3"; within 20 screencapture -x -t jpg "out/d-$2.jpg"; pkill -x Safari; sleep 2; }
  for k in text red gl gl-alpha two; do see "http://localhost:3100/$k.html" "$k" 7; done
  see "$B?tag=d-door" door 14
  see "$B?at=7.0&tag=d-7" film 14
  for k in canvas stage will mask back anim theme will,mask,back,anim; do see "$B?at=7.0&kill=$k&tag=d-$k" "no-${k//,/-}" 12; done
  within 20 system_profiler SPDisplaysDataType | head -30
  see "https://get.webgl.org/webgl2/" "webgl-org" 9
  see "https://threejs.org/examples/webgl_animation_keyframes.html" "three" 16
}
[ "$1" = mac ] && mac
[ "$1" = diag ] && diag
if [ "$1" = titles ]; then
  # Do the titles over the film break where they should, in one iPhone system after another?
  within 120 xcrun simctl list devices available > out/all.txt; grep -E "^-- iOS" out/all.txt | tr '\n' ' '; echo
  for v in 18.5 26.0 26.1; do
    awk -v v="iOS $v" '/^--/ { on = index($0, v) > 0 } on' out/all.txt > out/devices.txt
    P=$(grep -oE "iPhone 1[5-9]( Pro)?" out/devices.txt | sort -V | uniq | tail -1); look "$P" "i${v/./}" titles
  done
fi
if [ "$1" = old ]; then
  # An iPhone that is years old: its system is not on the machine, but Apple has it (about seven gigabytes).
  df -h / | tail -1; mkdir -p rt; say "fetching iOS $IOS"
  # (The simulators' service takes its time to wake the first time, and nothing is fetched without it.)
  within 180 xcrun simctl list devices > /dev/null; sudo -n within 300 xcodebuild -runFirstLaunch 2>&1 | tail -1; sleep 5
  for i in 1 2 3 4; do
    within 1500 xcodebuild -downloadPlatform iOS -exportPath "$PWD/rt" -buildVersion "$IOS" 2>&1 | tr '\r' '\n' | tail -2 | cut -c1-200
    ls rt/*.dmg > /dev/null 2>&1 && break; sleep 20; within 60 xcrun simctl list runtimes > /dev/null
  done
  ls -la rt | tail -2; ls rt/*.dmg > /dev/null 2>&1 || { say "iOS $IOS is not to be had"; mkdir -p out; cp out/devices.txt out/log.txt 2>/dev/null; exit 0; }
  within 900 xcrun simctl runtime add "$(ls rt/*.dmg | head -1)" 2>&1 | tail -2; rm -rf rt
  for i in $(seq 1 60); do xcrun simctl list runtimes | grep "iOS $IOS" | grep -qv unavailable && break; sleep 5; done
  xcrun simctl list runtimes | grep iOS
  R=$(xcrun simctl list runtimes | grep "iOS $IOS" | grep -oE "com.apple.CoreSimulator.SimRuntime.iOS[0-9-]+" | head -1)
  for d in ${PHONES:-iPhone-XR iPhone-14}; do xcrun simctl create "Old iPhone" "com.apple.CoreSimulator.SimDeviceType.$d" "$R" && { say "an $d with $R"; break; }; done
  within 120 xcrun simctl list devices available > out/devices.txt
  look "Old iPhone" old places; look "Old iPhone" old go
fi
case "$1" in places|rests|turn|go|away|tint|ipad)
  within 120 xcrun simctl list devices available > out/devices.txt; grep -E "^-- iOS" out/devices.txt | tr '\n' ' '; grep -cE "iPhone|iPad" out/devices.txt
  # (IOS=18: an older one.)
  [ -n "$IOS" ] && { awk -v v="iOS $IOS" '/^--/ { on = index($0, v) > 0 } on' out/devices.txt > out/some.txt; mv out/some.txt out/devices.txt; }
  P=$(grep -oE "iPhone 1[5-9]( Pro)?" out/devices.txt | sort -V | uniq | tail -1); say "newest: $P"
  [ "$1" = ipad ] && look "iPad [^(]*" ipad short || look "$P" iphone "$1" ;;
esac
grep -c . out/log.txt; ls out
exit 0
