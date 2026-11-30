import os
import signal
from pathlib import Path
import subprocess
import time

root = Path(__file__).resolve().parent
statefile = Path("/run/lazycast-tablet-state")
unit = "lazycast-wireless.service"


def physical_devices():
    devices = {}
    for port in Path("/sys/bus/usb/devices").glob("*-*"):
        if ":" in port.name:
            continue
        try:
            devices[port.name] = (port/"serial").read_text().strip()
        except OSError:
            if (port/"idVendor").is_file():
                devices[port.name] = ""
    return devices


def run():
    adb_user = os.environ.get("LAZYCAST_ADB_USER", "chromecast")
    current = None
    wireless = False
    session = None
    serial = None
    failed = None
    dismissed = None
    retry_at = 0
    detected_at = None
    last_ports = {}
    def show(value):
        nonlocal current
        if value != current:
            tmp = statefile.with_suffix(".tmp")
            tmp.write_text(value)
            tmp.replace(statefile)
            print("USB state:", value, flush=True)
            current = value

    def menu(on):
        nonlocal wireless
        if on != wireless:
            subprocess.run(["systemctl", "start" if on else "stop", unit], check=True)
            wireless = on

    show("adb")
    menu(True)
    while True:
        ports = physical_devices()
        if ports != last_ports:
            detected_at = time.monotonic()
            if ports and not session:
                show("connecting")
            last_ports = ports
        try:
            listing = subprocess.check_output(["runuser", "-u", adb_user, "--", "adb", "devices", "-l"],
                                              text=True, timeout=6)
        except (subprocess.SubprocessError, OSError):
            if not session:
                show("adb")
            time.sleep(.5)
            continue
        states = {}
        for line in listing.splitlines():
            fields = line.split()
            if len(fields) >= 2 and (fields[0] in ports.values() or any(f.startswith("usb:") for f in fields[2:])):
                states[fields[0]] = fields[1]
        ready = sorted(s for s,v in states.items() if v == "device")
        if session and session.poll() is not None:
            print("Video session ended:", session.returncode, flush=True)
            if session.returncode == 0:
                dismissed = serial
            else:
                failed = serial
                retry_at = time.monotonic() + 8
            session = None
        if session and serial not in ready:
            try:
                os.killpg(session.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            session.wait(timeout=5)
            session = None
        if dismissed not in states and dismissed not in ports.values():
            dismissed = None
        if failed not in ready:
            failed = None
        if not session:
            menu(True)
            if ready:
                serial = ready[0]
                if dismissed == serial:
                    show("closed")
                elif failed == serial and time.monotonic() < retry_at:
                    show("error")
                else:
                    show("starting")
                    menu(False)
                    session = subprocess.Popen(["python3", str(root/"mirror.py"), serial], start_new_session=True)
            elif "unauthorized" in states.values():
                show("authorize")
            elif ports:
                show("connecting" if time.monotonic()-(detected_at or 0) < 5 else "debug")
            else:
                show("idle")
        time.sleep(.35)


if __name__ == "__main__":
    run()
