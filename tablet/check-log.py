"""Reject early boot, service crash loops and incomplete storage bring-up."""
from pathlib import Path
import re
import sys

log = Path(sys.argv[1]).read_text(errors="replace")
mount = "__mount(source=/dev/block/by-name/apnhlos,target=/vendor/firmware_mnt,type=vfat)="
dev = sys.argv[2] == "dev"
if not dev:
    if mount + "0:" not in log or mount + "-1:" in log:
        sys.exit("APNHLOS firmware mount failed")
    if re.search(r"avc:\s+denied.*vendor_t540_firmware_", log):
        sys.exit("SELinux denied access to APNHLOS")
    print("PASS: APNHLOS firmware mount", flush=True)
if sys.argv[2] in ("gki", "dev") and re.search(r"Built verity table: .*by-name/system ", log):
    sys.exit("Unexpected userdebug SYSTEM verity")
# The dev fstab requests no AVB: the device ABL runs with Flags=3 and never
# supplies androidboot.vbmeta.* args, so init must not try to build verity
# tables or an avb_handle there. gki and the remaining modes still exercise it.
if sys.argv[2] == "dev":
    verity_parts = ()
elif sys.argv[2] == "gki":
    verity_parts = ("vendor", "product")
else:
    verity_parts = ("system", "vendor", "product")
for part in verity_parts:
    if not re.search(r"Built verity table: .*by-name/" + part + r" .* sha256 ", log):
        sys.exit(f"Missing SHA-256 verity table for {part}")
for part, target in (("cache", "metadata"), ("userdata", "data")):
    if f"__mount(source=/dev/block/by-name/{part},target=/{target},type=ext4)=0" not in log:
        sys.exit(f"Failed mount for {part}")
if sys.argv[2] != "dev" and "Returning avb_handle with status: Success" not in log:
    sys.exit("AVB initialization failed")
print("PASS: required mounts" + ("" if sys.argv[2] == "dev" else ", AVB and SHA-256 verity"), flush=True)
if sys.argv[2] == "gki":
    if "init second stage started" not in log or "Loaded 48 modules from /lib/modules" not in log:
        sys.exit("GKI module load or second stage missing")
    if re.search(r"Service 'vendor.keymaster-4-0' .*exited with status 8\b", log):
        sys.exit("GKI HAL reached Samsung factory lookup but cannot access TEE endpoints")
    if re.search(r"Service 'vendor.keymaster-4-0' .* (received|exited)", log):
        sys.exit("GKI Keymaster service failed")
if log.count("started service 'keystore2' has pid") != 1 or re.search(
        r"Service 'keystore2' .* (received|exited)|Kernel panic|permissive=1|reboot: Restarting", log):
    sys.exit("Boot failure or keystore2 restart")
for step in ("enablefilecrypto", "init_user0"):
    if not re.search(r"cryptfs " + step + r".*exited with status 0 ", log):
        sys.exit(f"Missing successful {step}")
markers = ["init second stage started", "Encryption policy of /data/misc set to",
           "Found android.system.keystore2.IKeystoreService/default in framework VINTF manifest"]
if sys.argv[2] == "storage":
    markers.extend(["T540_CHECK Enforcing running",
                    "Service android.system.keystore2.IKeystoreService/default: found"])
for marker in markers:
    if marker not in log:
        sys.exit("Missing " + marker)
print("PASS: verity, FBE, user 0 and keystore2 startup")
if sys.argv[2] == "storage":
    print("PASS: SELinux Enforcing and live keystore2 Binder service")
if dev:
    for marker in ("Loaded 49 modules from /lib/modules", "First display update",
                   "processing action (sys.boot_completed=1"):
        if marker not in log:
            sys.exit("Missing " + marker)
    if re.search(r"Service '(?:surfaceflinger|zygote|vendor.graphics.allocator)' .* (received|exited)", log):
        sys.exit("Graphics or framework restart")
    frame = Path("display.raw").read_bytes()
    if len(frame) != 1200*1920*4 or len(set(frame[1::4])) < 4:
        sys.exit("Missing or flat display")
    print("PASS: SM-T540 development VM boot completed with active framebuffer")
