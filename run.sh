mkdir -p out
node server.mjs site 3100 out/log.txt > out/server.txt 2>&1 &
sleep 2; curl -sI http://localhost:3100/story/ | head -3
sw_vers; xcodebuild -version | head -1; safaridriver --version; sysctl -n hw.ncpu hw.memsize
sudo safaridriver --enable || true
echo "== Mac"; node mac.mjs 2>&1 | tee out/mac.txt
xcrun simctl list devices available > out/devices.txt; grep -E "iPhone|iPad" out/devices.txt | head -20
look() {  # look <name in the list> <tag> <places>
  U=$(grep -E "$1 \(" out/devices.txt | tail -1 | grep -oE "[0-9A-F-]{36}"); [ -z "$U" ] && { echo "no $1"; return; }
  echo "== $1 $U"; xcrun simctl boot "$U"; xcrun simctl bootstatus "$U" -b > /dev/null 2>&1; sleep 20
  xcrun simctl openurl "$U" "http://localhost:3100/story/?tag=$2-door"; sleep 40; xcrun simctl io "$U" screenshot "out/$2-door.png" 2>/dev/null
  for p in $3; do xcrun simctl openurl "$U" "http://localhost:3100/story/?at=$p&tag=$2-$p"; sleep 14; xcrun simctl io "$U" screenshot "out/$2-${p/./_}.png" 2>/dev/null; done
  if [ -n "$4" ]; then xcrun simctl openurl "$U" "http://localhost:3100/story/?go=1&tag=$2-go"; sleep 24; xcrun simctl io "$U" screenshot "out/$2-go1.png" 2>/dev/null; sleep 9; xcrun simctl io "$U" screenshot "out/$2-go2.png" 2>/dev/null; sleep 12; fi
  xcrun simctl shutdown "$U"
}
P=$(grep -oE "iPhone 1[5-9]( Pro)?( Max)?" out/devices.txt | sort -V | uniq | grep -vE "Max" | tail -1); echo "newest: $P"; look "$P" iphone "2.0 7.0 16.4 19.6 22.5 27.2 29.6" go
look "iPad [^(]*" ipad "7.0 19.6"
grep -c . out/log.txt; ls out
exit 0
