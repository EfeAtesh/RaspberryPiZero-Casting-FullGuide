import os
import secrets
import signal
import socket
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


def interrupt(signum, frame):
    raise SystemExit(0)


def main():
    signal.signal(signal.SIGTERM, interrupt)
    subprocess.run(adb + ["push", str(root / "scrcpy-server-3.3.4.jar"), jar], check=True, timeout=10)
    with ExitStack() as stack:
        port = subprocess.check_output(adb + ["forward", "tcp:0", "localabstract:scrcpy_" + scid],
                                       text=True, timeout=5).strip()
        stack.callback(subprocess.run, adb + ["forward", "--remove", "tcp:" + port], timeout=5)
        server = subprocess.Popen(adb + ["shell", "CLASSPATH=" + jar, "app_process", "/",
            "com.genymobile.scrcpy.Server", "3.3.4", "scid=" + scid, "tunnel_forward=true",
            "audio=false", "control=false", "raw_stream=true", "max_size=1024", "max_fps=30", "video_bit_rate=3000000"])
        stack.callback(stop, server)
        deadline = time.monotonic() + 12
        while server.poll() is None and time.monotonic() < deadline:
            with socket.create_connection(("127.0.0.1", int(port)), timeout=3) as stream:
                stream.settimeout(max(.5, deadline - time.monotonic()))
                if stream.recv(1, socket.MSG_PEEK):
                    stream.settimeout(None)
                    player = subprocess.Popen([str(root / "tablet-player"), "-"], stdin=stream)
                    stack.callback(stop, player)
                    print("Tablet H.264 stream received; HDMI decoder started.", flush=True)
                    return player.wait()
            time.sleep(.08)
        raise RuntimeError("No video stream received from tablet")


if __name__ == "__main__":
    raise SystemExit(main())
