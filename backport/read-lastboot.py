"""Collect and verify one private TWRP last_kmsg copy. No device writes."""
import argparse
from collections import Counter
import hashlib
import os
from pathlib import Path
import re
import subprocess as sp
import time


def transport(listing, port):
    required = {"usb:" + port, "model:SM_T540", "device:gtactivexlwifi"}
    rows = [line.split() for line in listing.splitlines()]
    matches = [row for row in rows if len(row) > 2 and row[1] == "recovery"
               and required.issubset(row[2:])]
    if len(matches) == 1:
        ids = [x.split(":")[1] for x in matches[0] if re.fullmatch(r"transport_id:[0-9]+", x)]
        if len(ids) == 1:
            return ids[0]
    return None


def read_log(port, previous=None):
    listing = sp.check_output(["adb", "devices", "-l"], text=True, timeout=10)
    tid = transport(listing, port)
    if tid is None or tid == previous:
        return None
    adb = ["adb", "-t", tid, "exec-out"]
    data = sp.check_output(adb + ["cat", "/tmp/lastboot"], timeout=12)
    if len(data) != 524288 or not re.search(rb"<[0-9]+>\[\s*\d+\.\d+\]", data):
        return None
    digest = sp.check_output(adb + ["sha256sum", "/tmp/lastboot"], timeout=12)
    if digest.split() != [hashlib.sha256(data).hexdigest().encode(), b"/tmp/lastboot"]:
        return None
    return data


def report_radio(data):
    """Only print fixed driver milestones, service counts and policy types."""
    events = re.findall(
        rb"T540WIFI (icnss probed|qcacld (?:load requested|load failed|loaded)|"
        rb"(?:boot_wlan sysfs|icnss (?:SERVER_ARRIVE|SERVER_EXIT|FW_READY|REGISTER_DRIVER|"
        rb"UNREGISTER_DRIVER|PD_SERVICE_DOWN|FW_EARLY_CRASH_IND)) ret=-?\d{1,6})\b", data)
    if events:
        print("WLAN kernel events:", dict(Counter(e.decode() for e in events)))
    for service in ("irsc_util", "vendor.pd_mapper", "vendor.per_mgr", "vendor.per_proxy",
                    "vendor.rmt_storage", "vendor.tftp_server", "cnss-daemon",
                    "vendor.wifi_hal_legacy", "wificond", "wpa_supplicant"):
        lines = [line for line in data.splitlines() if ("'" + service + "'").encode() in line]
        if lines:
            print("WLAN", service, "starts", sum(b"started service" in line for line in lines),
                  "exits", sum(b"exited with status" in line for line in lines))
    denials = Counter()
    for line in data.splitlines():
        if b"avc: " not in line or b"denied" not in line:
            continue
        edge = re.search(rb"scontext=u:r:(\w{1,64}):[^ ]+ tcontext=u:\w+:(\w{1,64}):[^ ]+ tclass=(\w{1,40})", line)
        if not edge:
            continue
        s, t, kind = (v.decode() for v in edge.groups())
        if s.startswith(("hal_wifi", "vendor_t540_")) or t.startswith("vendor_t540_"):
            denials[s, t, kind] += 1
    for (s, t, kind), count in denials.most_common(24):
        print("WLAN/diag AVC", s, t, kind, count)


def report_usb(data):
    """Distinguish starting adbd from binding a gadget. Never echo descriptors."""
    lines = data.splitlines()
    print("USB adbd starts:", data.count(b"init: starting service 'adbd'"),
          "FFS ready actions:", sum(b"processing action (" in l and
                                     b"sys.usb.ffs.ready=1" in l for l in lines),
          "gadget/FFS setup failures:", sum(b"init: Command " in l and b"failed:" in l and
                                            (b"usb-ffs" in l or b"/usb_gadget/" in l) and
                                            not (b"Command 'rm " in l or b"Command 'rmdir " in l)
                                            for l in lines),
          "adbd socket denials:", sum(b"denied" in l and b"scontext=u:r:adbd:" in l and
                                      b"tclass=socket " in l for l in lines))


def report(data):
    times = re.findall(rb"<\d+>\[\s*(\d+\.\d+)\]", data)
    if times:
        print("Kernel window (s):", times[0].decode(), "to", times[-1].decode())
    complete = re.search(rb"\[\s*(\d+\.\d+)\][^\n]*processing action \(sys.boot_completed=1\)", data)
    print("boot_completed:", complete[1].decode() + " s" if complete else "not observed")
    report_radio(data)
    report_usb(data)
    domains = Counter(m.decode() for m in re.findall(
        rb"avc:\s+denied [^\n]*scontext=u:r:(\w+):[^\n]*"
        rb"tcontext=u:object_r:hal_graphics_allocator_default_tmpfs:", data))
    print("Graphics tmpfs denials:", sum(domains.values()), dict(domains))
    # One crash_dump invocation normally produces two init notices. Count exits only.
    print("crash_dump exits:", len(re.findall(rb"name: \(crash_dump(?:32|64)\)[^\n]*exited with status", data)))
    # Never echo unrelated kernel lines, package names, or free-form messages.
    for event in re.findall(rb"T540GFX stage=([a-z0-9_]{1,24})\b", data):
        print("Display event:", event.decode())
    for frame, library, pc in re.findall(
            rb"T540GFX #(\d{2}) (surfaceflinger|[A-Za-z0-9_.+-]{1,64}\.so)\+0x([0-9a-f]{1,8})\b", data):
        print("Graphics", frame.decode(), library.decode(), "0x" + pc.decode())
    for matched, count, status in re.findall(
            rb"T540GFX render=([01]) frames=(\d{1,2}) read=(-?\d+)\b", data):
        print("Graphics crash matched:", int(matched), "frames:", int(count), "read:", int(status))
    print("SurfaceFlinger SIGSEGV:", len(re.findall(rb"Service 'surfaceflinger' [^\n]*received SIGSEGV", data)))
    print("SurfaceFlingerAIDL unavailable:", data.count(b"Since 'SurfaceFlingerAIDL' could not be found"))
    print("DSI first-frame DMS rejected:", data.count(b"DMS is not supposed to be set on first frame"))
    print("DSI prepare failed:", data.count(b"DSI display prepare failed"))
    print("Health reports with battery:", data.count(b"healthd: battery l="),
          "without:", data.count(b"healthd: battery none"))
    print("Health sysfs denials:", len(re.findall(
        rb"avc:\s+denied [^\n]*scontext=u:r:hal_health_default:s0 tcontext=u:object_r:sysfs:", data)))
    print("FTS press/release counts:", data.count(b"[sec_input] [P]"), data.count(b"[sec_input] [R]"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("label", help="unique local test label")
    parser.add_argument("--port", default="8-5.4.2")
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--next-recovery", action="store_true",
                        help="ignore the currently connected TWRP transport until it reconnects")
    parser.add_argument("--verify", action="store_true", help="compare an existing copy without writing")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,60}", args.label) or args.timeout < 1:
        parser.error("invalid test label or timeout")
    os.umask(0o077)
    folder = Path(__file__).resolve().parents[1] / "work/los-system49"
    out = folder / ("lastboot-" + args.label + ".txt")
    if args.verify and not out.is_file():
        raise SystemExit("No local copy to verify")
    if not args.verify and out.exists():
        raise SystemExit("Local log exists, use a new label or --verify")
    previous = None
    if args.next_recovery:
        if args.verify:
            parser.error("--next-recovery cannot verify an old log")
        previous = transport(sp.check_output(["adb", "devices", "-l"], text=True, timeout=10),
                             args.port)
        if previous is None:
            raise SystemExit("--next-recovery requires one connected SM-T540 in TWRP")
    deadline = time.monotonic() + args.timeout
    while time.monotonic() < deadline:
        try:
            data = read_log(args.port, previous)
        except (sp.TimeoutExpired, sp.CalledProcessError):
            data = None  # The ADB transport can disappear during the switch.
        if data is not None:
            if args.verify:
                if data != out.read_bytes():
                    raise SystemExit("Device log differs from local copy")
            else:
                folder.mkdir(parents=True, exist_ok=True)
                with out.open("xb") as f:
                    f.write(data)
            print("Verified private log:", out.name, len(data), "bytes")
            report(data)
            return
        time.sleep(2)
    raise SystemExit("No verified SM-T540 recovery log before timeout")


if __name__ == "__main__":
    main()
