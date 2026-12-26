"""Send one fixed control request to the uniquely identified T540 RAM diagnosis."""
from pathlib import Path
import fcntl
import os
import select
import sys
import termios
import time
import tty

def run():
    if len(sys.argv) != 2 or sys.argv[1] not in ("status", "bootloader", "recovery", "keymint-once"):
        raise SystemExit("Usage: reboot.py status|bootloader|recovery|keymint-once")
    ports = []
    for port in Path("/sys/class/tty").glob("ttyACM*"):
        for parent in (port/"device").resolve().parents:
            try:
                product = (parent/"product").read_text().strip()
                vendor = (parent/"idVendor").read_text().strip()
                device = (parent/"idProduct").read_text().strip()
            except FileNotFoundError:
                continue
            if product.startswith(("T540-ACK618-QSEE-", "T540-GKI618-")) and vendor == "1d6b" and device == "0104":
                if sys.argv[1] == "keymint-once" and product != "T540-GKI618-mod44-none-scmfound-ponbound-once-present-musl":
                    continue
                ports.append(Path("/dev")/port.name)
                break
    if len(ports) != 1:
        raise SystemExit("Expected one T540 diagnostic ACM endpoint")
    fd = os.open(ports[0], os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        tty.setraw(fd)
        termios.tcflush(fd, termios.TCIOFLUSH)
        os.write(fd, b"T540 STATUS\n")
        reply = read_line(fd)
        if reply != b"T540 CONTROL 1 status bootloader recovery":
            raise SystemExit("Control protocol not confirmed, no reboot sent")
        print(reply.decode())
        if sys.argv[1] == "keymint-once":
            os.write(fd, b"T540 KEYMINT ONCE\n")
            if read_line(fd) != b"T540 KM START":
                raise SystemExit("Single-use diagnostic not accepted")
            print("Single-use diagnostic started", flush=True)
            stages = ("monitor", "open", "shared-memory", "firmware", "image-size",
                      "image-pool", "image-allocation", "image-address", "image-read",
                      "app-load", "image-release", "app-register", "app-lookup",
                      "command-pool", "command-allocation", "app-send", "response-copy",
                      "command-release", "extra-args", "extra-address", "smc", "range-error")
            deadline = time.monotonic() + 65
            while True:
                result = read_line(fd, max(0, deadline - time.monotonic()))
                if not result.startswith(b"T540 STEP "):
                    break
                step = int(result.split()[-1])
                if not 0 <= step < 2 * len(stages):
                    raise SystemExit("Unknown milestone")
                print(step, stages[step//2], "return" if step % 2 else "enter", flush=True)
            if result not in (b"T540 KM VERIFIED-NODELETE 21", b"T540 KM VERIFIED 22"):
                raise SystemExit(f"Diagnostic unsuccessful: {result!r}")
            print(result.decode())
        elif sys.argv[1] != "status":
            mode = sys.argv[1]
            os.write(fd, b"T540 REBOOT " + mode.upper().encode() + b"\n")
            reply = read_line(fd)
            if reply != b"T540 RESTART " + mode.encode():
                raise SystemExit("Reboot acknowledgement not received")
            print(reply.decode())
            print("Request acknowledged. Verify the resulting USB mode separately.")
    finally:
        os.close(fd)

def read_line(fd, seconds=6):
    result = bytearray()
    end = time.monotonic() + seconds
    while time.monotonic() < end and len(result) < 128:
        if not select.select([fd], [], [], max(0, end-time.monotonic()))[0]:
            break
        ch = os.read(fd, 1)
        if ch == b"\n":
            return bytes(result)
        if not ch:
            break
        result += ch
    raise SystemExit("Control endpoint did not respond")

if __name__ == "__main__":
    run()
