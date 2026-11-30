import mmap
import os
import re
import secrets
import signal
import socket
import struct
import subprocess
import sys
import time
from contextlib import ExitStack
from pathlib import Path

root = Path(__file__).resolve().parent
adb_user = os.environ.get("LAZYCAST_ADB_USER", "chromecast")
adb = ["runuser", "-u", adb_user, "--", "adb", "-s", sys.argv[1]]
scid = f"{secrets.randbelow(0x7fffffff):08x}"
jar = "/data/local/tmp/lazycast-scrcpy.jar"


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def monitor_capture_limit():
    framebuffer = Path("/sys/class/graphics/fb0/virtual_size")
    monitor_short, monitor_long = sorted(map(int, framebuffer.read_text().split(",")))
    limit = monitor_long
    try:
        dimensions = subprocess.check_output(adb + ["shell", "wm", "size"], text=True, timeout=4)
    except (OSError, subprocess.SubprocessError):
        dimensions = ""
    sizes = re.findall(r"(?:Physical|Override) size:\s*(\d+)x(\d+)", dimensions)
    if sizes:
        tablet_short, tablet_long = sorted(map(int, sizes[-1]))
        if tablet_short:
            limit = min(monitor_long, monitor_short * tablet_long // tablet_short)
    # Align the limit for the capture encoder while preserving the tablet's ratio.
    return max(8, limit // 8 * 8)


def clear_background():
    fb = Path("/sys/class/graphics/fb0")
    height = int((fb / "virtual_size").read_text().split(",")[1])
    size = int((fb / "stride").read_text()) * height
    with open("/dev/fb0", "r+b", buffering=0) as device:
        with mmap.mmap(device.fileno(), size) as screen:
            black = bytes(min(65536, size))
            while screen.tell() < size:
                screen.write(black[:size - screen.tell()])


def play_packets(stream):
    config_flag = 1 << 63
    codec_config = None
    player = None
    try:
        with stream.makefile("rb") as packets:
            while header := packets.read(12):
                if len(header) != 12:
                    raise RuntimeError("Incomplete scrcpy packet header")
                flags, size = struct.unpack(">QI", header)
                if not 0 < size <= 16 * 1024 * 1024:
                    raise RuntimeError(f"Unexpected scrcpy packet size: {size}")
                data = packets.read(size)
                if len(data) != size:
                    raise RuntimeError("Incomplete scrcpy video packet")
                if flags & config_flag:
                    if player is not None and codec_config != data:
                        stop(player)
                        player.stdin.close()
                        player = None
                        print("Video format changed; restarting HDMI decoder.", flush=True)
                    codec_config = data
                    continue
                if player is None:
                    player = subprocess.Popen(
                        [str(root / "tablet-player"), "/dev/stdin"],
                        stdin=subprocess.PIPE,
                    )
                    if codec_config:
                        player.stdin.write(codec_config)
                    print("Tablet H.264 stream received; HDMI decoder started.", flush=True)
                player.stdin.write(data)
                player.stdin.flush()
    finally:
        if player is not None:
            stop(player)
            try:
                player.stdin.close()
            except BrokenPipeError:
                pass


def interrupt(signum, frame):
    raise SystemExit(0)


def main():
    signal.signal(signal.SIGTERM, interrupt)
    clear_background()
    capture_limit = monitor_capture_limit()
    subprocess.run(adb + ["push", str(root / "scrcpy-server-3.3.4.jar"), jar], check=True, timeout=10)
    with ExitStack() as stack:
        port = subprocess.check_output(adb + ["forward", "tcp:0", "localabstract:scrcpy_" + scid],
                                       text=True, timeout=5).strip()
        stack.callback(subprocess.run, adb + ["forward", "--remove", "tcp:" + port], timeout=5)
        server = subprocess.Popen(adb + ["shell", "CLASSPATH=" + jar, "app_process", "/",
            "com.genymobile.scrcpy.Server", "3.3.4", "scid=" + scid, "tunnel_forward=true",
            "audio=false", "control=false", "send_frame_meta=true", "send_device_meta=false",
            "send_codec_meta=false", "send_dummy_byte=false", f"max_size={capture_limit}", "max_fps=30"])
        stack.callback(stop, server)
        deadline = time.monotonic() + 12
        while server.poll() is None and time.monotonic() < deadline:
            with socket.create_connection(("127.0.0.1", int(port)), timeout=3) as stream:
                stream.settimeout(max(.5, deadline - time.monotonic()))
                if stream.recv(1, socket.MSG_PEEK):
                    stream.settimeout(None)
                    play_packets(stream)
                    return 0
            time.sleep(.08)
        raise RuntimeError("No video stream received from tablet")


if __name__ == "__main__":
    raise SystemExit(main())
