#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
target=/usr/local/lib/lazycast
directory=$(systemctl show --property=WorkingDirectory --value lazycast.service)
test -r "$directory/splash.png"
command -v adb >/dev/null
python3 -c 'import numpy, PIL'
server=scrcpy-server-3.3.4.jar
build=$(mktemp -d)
trap 'rm -rf -- "$build"' EXIT
if [[ ! -r "$server" ]]; then
    curl -fL --retry 3 -o "$build/$server" https://github.com/Genymobile/scrcpy/releases/download/v3.3.4/scrcpy-server-v3.3.4
    server="$build/$server"
fi
printf '%s  %s\n' '8588238c9a5a00aa542906b6ec7e6d5541d9ffb9b5d0f6e1bc0e365e2303079e' "$server" | sha256sum -c -
python3 -c 'from pathlib import Path; [compile(p.read_bytes(), str(p), "exec") for p in map(Path, ("watcher.py", "standby.py", "mirror.py"))]'
cc -O3 -fPIC -shared -o "$build/blend.so" blend.c
vc=/opt/vc
hello=$vc/src/hello_pi
sed -e '1i #include <unistd.h>' -e '1i #include <string.h>' \
    -e 's/(in = fopen(filename, "rb"))/(in = strcmp(filename, "-") == 0 ? stdin : fopen(filename, "rb"))/'  -e 's/data_len += fread(dest, 1, buf->nAllocLen-data_len, in);/ssize_t n = read(fileno(in), dest, buf->nAllocLen); data_len = n > 0 ? n : 0;/' "$hello/hello_video/video.c" > "$build/player.c"
cc -O2 -DOMX_SKIP64BIT -DOMX -DUSE_VCHIQ_ARM -I"$vc/include" -I"$vc/include/interface/vcos/pthreads" -I"$vc/include/interface/vmcs_host/linux" -I"$hello/libs/ilclient" "$build/player.c" "$hello/libs/ilclient/libilclient.a" -L"$vc/lib" -Wl,-rpath,/opt/vc/lib -lopenmaxil -lbcm_host -lvcos -lvchiq_arm -lpthread -lm -lrt -o "$build/tablet-player"
python3 - "$directory/all.sh" "$build/new-all.sh" <<'PY'
import sys
from pathlib import Path
import re
p=Path(sys.argv[1])
s=p.read_text()
if "/usr/local/lib/lazycast/standby.py" not in s:
    start = s.find("splash=$(standby_splash)")
    if start >= 0:
        end = s.index("\nfi", start) + 3
    else:
        match = re.search(r"(?m)^sudo fbi [^\n]*splash\.png[^\n]*", s)
        if not match:
            raise SystemExit("Bekleme ekranı başlatıcısı tanınmadı.")
        start, end = match.span()
    fallback = s[start:end]
    replacement = (
        '(python3 /usr/local/lib/lazycast/standby.py || {\n'
        + fallback + '\n}) &\nstandby_pid=$!\n'
    )
    tail = re.sub(r'(?m)^([ \t]+)(sudo fbi [^\n]*splash\.png[^\n]*)',
                  r'\1kill -0 "$standby_pid" 2>/dev/null || \2', s[end:])
    s = s[:start] + replacement + tail
Path(sys.argv[2]).write_text(s)
PY
bash -n "$build/new-all.sh"
cp -n "$directory/all.sh" "$directory/all.sh.before-tablet-live"
mkdir -p "$target" /etc/systemd/system/lazycast.service.d
if [[ -e "$target/usb_cast.py" ]]; then
    cp -n "$target/usb_cast.py" "$target/usb_cast.py.before-tablet-live"
fi
install -m644 "$build/blend.so" standby.py mirror.py "$target/"
install -m644 "$server" "$target/scrcpy-server-3.3.4.jar"
install -m755 "$build/tablet-player" "$target/"
install -m644 watcher.py "$target/usb_cast.py"
install -m755 "$build/new-all.sh" "$directory/all.sh"
install -m644 lazycast-wireless.service /etc/systemd/system/lazycast-wireless.service
install -m644 usb-cast.conf /etc/systemd/system/lazycast.service.d/usb-cast.conf
systemd-analyze verify lazycast.service lazycast-wireless.service
systemctl daemon-reload
systemctl restart lazycast.service
systemctl is-active lazycast.service
