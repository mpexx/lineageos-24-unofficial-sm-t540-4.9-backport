"""Validate passive and explicitly requested single-use RAM diagnostics."""
from pathlib import Path
import gzip
import os
import hashlib
import subprocess as sp
import sys
import zlib

d = Path(sys.argv[1]).resolve()
once = sys.argv[2:] == ["1"]
extra = []
marker = "T540 PASSIVE NO CLIENT"
archive = (d/"initrd.gz").read_bytes()
payload = zlib.decompress((d/"boot.img").read_bytes()[4096:], wbits=31)
if payload.count(archive) != 1:
    raise SystemExit("Signed BOOT does not contain the tested initramfs")
cpio = gzip.decompress(archive)
names = sp.check_output(["cpio", "--quiet", "-it"], input=cpio).decode().splitlines()
allowed = {"bin", "dev", "proc", "sys", "dev/console", "dev/null", "init",
           "bin/busybox", "usb-control", "modules.load", "screen.ko", "muic-route"}
if os.environ.get("T540_SAVE") == "1" and not once:
    allowed.add("backup")
    extra.append(("backup", Path(__file__).parents[1]/"dev/backup"))
if once:
    marker = "T540 KM VM-OFFLINE 20"
    extra.append(("once", Path(__file__).with_name("once")))
    allowed.update(("once", "props.ext4"))
    src = (d.parent/"kmcheck/initrd.gz").read_bytes()
    if hashlib.sha256(src).hexdigest() != "f01c020a28fc6c5f0840043c2419f500609bea5777bbc9dc7f61d41c98191858":
        raise SystemExit("Unexpected Android client archive")
    for item in sp.check_output(["cpio","--quiet","-it"],input=gzip.decompress(src)).decode().splitlines():
        if item == "ram.sha256" or item.startswith(("lib/", "system/", "vendor/", "product/", "linkerconfig/", "apex/")):
            allowed.add(item)
            allowed.add(item.split("/")[0])
modules = (d/"modules.load").read_text().splitlines()
if len(modules) != 44 or len(set(modules)) != 44 or any("/" in name or not name.endswith(".ko") for name in modules):
    raise SystemExit("Unexpected vendor module list")
if set(names) != allowed.union(modules) or len(names) != len(set(names)):
    raise SystemExit("Unexpected files in GKI ramdisk")
for name, path in (("init", Path(__file__).with_name("init")), ("modules.load", d/"modules.load"),
                   ("usb-control", d/"usb-control"), *extra):
    if sp.check_output(["cpio", "--quiet", "-i", "--to-stdout", name], input=cpio) != path.read_bytes():
        raise SystemExit(f"Unexpected {name} in BOOT")
for offset in ("80000", "11c000", "10c000"):
    log = (d/f"virt-{offset}.log").read_text()
    if not once and ("T540 CLASSIFIER PASS" not in log or "T540 KM START" in log):
        raise SystemExit(f"Passive test failed at {offset}")
    if once and any(log.count(t) != 1 for t in ("T540 KM START", "T540 STEP 0", marker, "T540 KM DENIED")):
        raise SystemExit(f"One-shot test failed at {offset}")
    if not all(token in log for token in ("T540 USB CONTROL RESTART PASS", marker, "T540 GKI RAM PASS",
                                         "reboot: Power down")) or "Kernel panic" in log:
        raise SystemExit(f"Failed GKI boot at {offset}")
print("Single-use" if once else "Passive", "GKI BOOT verified, 44 modules, three clean VM boots")
