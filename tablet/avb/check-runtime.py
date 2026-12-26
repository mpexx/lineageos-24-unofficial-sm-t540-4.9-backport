"""Cross-check the guest's first-stage verity tables against signed metadata."""
from pathlib import Path
import re
import subprocess as sp
import sys

size, digest = sys.argv[1:3]
image = sys.argv[3] if len(sys.argv) == 4 else "vbmeta.img"
log = Path("disk.log").read_text(errors="replace")
cmdline, = re.findall(r"Kernel command line: (.*)", log)
for key, value in (("androidboot.vbmeta.size", size), ("androidboot.vbmeta.digest", digest),
                   ("androidboot.vbmeta.hash_alg", "sha256"), ("enforcing", "1"),
                   ("androidboot.veritymode", "enforcing")):
    if [x for x in cmdline.split() if x.startswith(key + "=")] != [f"{key}={value}"]:
        sys.exit(f"Unexpected guest argument: {key}")
info = sp.check_output(["avbtool", "info_image", "--image", image], text=True)
trees = {}
for block in info.split("Hashtree descriptor:")[1:]:
    part = re.search(r"Partition Name: +(\w+)", block).group(1)
    trees[part] = re.search(r"Root Digest: +([a-f0-9]{64})", block).group(1)
for part in ("vendor", "product"):
    roots = re.findall(rf"Built verity table: .*?by-name/{part} .*? sha256 ([a-f0-9]+) ", log)
    if not roots or set(roots) != {trees[part]}:
        sys.exit(f"{part}: guest verity root does not match signed descriptor")
print("PASS: verified VBMETA size and digest reached GKI, VENDOR and PRODUCT roots match")
