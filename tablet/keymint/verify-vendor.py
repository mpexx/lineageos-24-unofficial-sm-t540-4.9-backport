"""Verify the vendor patch level in both the stock and generated images."""
import hashlib
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile

root = Path(__file__).resolve().parents[2]
os.chdir(root)
stock = Path(os.environ.get("T540_LINUX", "../../../../sm-t540-linux")) / "work/stock"
vendor_level = "2023-10-01"

def read_one(pattern, text):
    hits = re.findall(pattern, text, re.M)
    if hits != [vendor_level]:
        raise SystemExit(f"Unexpected CWJ1 vendor patch level {hits}")

def verify(vbmeta, vendor):
    info = sp.check_output(["avbtool", "info_image", "--image", vbmeta], text=True)
    props = sp.check_output(["debugfs", "-R", "cat /build.prop", vendor], text=True)
    read_one(r"^\s*Prop: com\.android\.build\.vendor\.security_patch -> '([^']*)'$", info)
    read_one(r"^ro\.vendor\.build\.security_patch=(.*)$", props)

if hashlib.sha256((stock/"vbmeta.img").read_bytes()).hexdigest() != "a7ed23dc606b0e4727f0eea6f23161f7d902ba6e0013d6534fc36a6dbfac1d31":
    sys.exit("Unexpected CWJ1 vbmeta")
verify(stock/"vbmeta.img", stock/"raw/vendor.img")
out = Path(sys.argv[1])
with tempfile.TemporaryDirectory(dir=root/"work") as tmp:
    raw = Path(tmp)/"vendor.raw"
    sp.run(["simg2img", out/"vendor.img", raw], check=True)
    verify(out/"vbmeta.img", raw)
print("Stock and Android vendor build.prop and VBMeta agree:", vendor_level)
