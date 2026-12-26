#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare offline image inventories against a pinned official Wi-Fi S5e OTA."""
import gzip
import hashlib
import io
from pathlib import Path
import re
import struct
import subprocess as sp
import sys
import tempfile
import zipfile

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "tablet/avb"))
from verify import lab, require

work = root / "work"
s5e = work / "s5e-audit"
ota = s5e / "lineage-22.2-20261223-nightly-gts4lvwifi-signed.zip"
lineage = "0848ca38cb604887cea216a7f39d7dd62bad20b513cfdeff357ece4e731d6372"
reference_id = "7728e30f50bfa5cea165f473175a08803f6a8346642b5aa10913e9d9e6defef6"


def spki(pem):
    public = sp.check_output(["openssl", "x509", "-noout", "-pubkey"], input=pem)
    der = sp.check_output(["openssl", "pkey", "-pubin", "-outform", "DER"], input=public)
    return hashlib.sha256(der).hexdigest()


def verify_zip(tmp):
    with ota.open("rb") as f:
        require(hashlib.file_digest(f, "sha256").hexdigest() ==
                "60f9322450d5236612759fda0573e6c4ac22310ce883ed17a33e884b2845d1e6", "S5e OTA hash")
        f.seek(-6, 2)
        total, marker, comment = struct.unpack("<HHH", f.read(6))
        require(6 < total <= comment and marker == 0xffff, "Invalid OTA trailer")
        f.seek(-total, 2)
        (tmp / "sig").write_bytes(f.read(total - 6))
    with sp.Popen(["head", "-c", str(ota.stat().st_size - comment - 2), ota], stdout=sp.PIPE) as data:
        # Pin the verified CMS signer below. Web PKI does not apply to OTA certificates.
        sp.run(["openssl", "cms", "-verify", "-binary", "-inform", "DER", "-noverify",
                "-in", tmp / "sig", "-content", "/dev/stdin", "-signer", tmp / "signer",
                "-out", "/dev/null"], stdin=data.stdout, check=True)
        require(data.wait() == 0, "OTA stream failed")
    cert = (tmp / "signer").read_bytes()
    require(cert.count(b"BEGIN CERTIFICATE") == 1 and spki(cert) == lineage, "Unexpected OTA signer")
    with zipfile.ZipFile(ota) as z:
        require(spki(z.read("META-INF/com/android/otacert")) == lineage, "OTA certificate mismatch")
        for name in ("recovery.img", "vbmeta.img"):
            require(z.read(name) == (s5e / name).read_bytes(), "S5e file differs from signed OTA")
    print("PASS S5e signed OTA, pinned signer, matching recovery.img and vbmeta.img")
    key = tmp / "reference.avb"
    sp.run(["avbtool", "extract_public_key", "--key", s5e / "android-ref-public.pem",
            "--output", key], check=True)
    require(hashlib.sha256(key.read_bytes()).hexdigest() == reference_id, "Unknown S5e public key")
    sp.run([lab / "verify-reference", s5e / "vbmeta.img", key], check=True)


def inspect(tag, vbmeta, image, key, tmp):
    info = sp.check_output(["avbtool", "info_image", "--image", vbmeta], text=True)
    ri = sp.check_output(["avbtool", "info_image", "--image", image], text=True)
    for data in (info, ri):
        require(re.findall(r"^Algorithm: +(.*)$", data, re.M) == ["SHA256_RSA4096"], tag)
    sp.run(["avbtool", "verify_image", "--key", key, "--image", image],
           stdout=sp.DEVNULL, check=True)
    parts = re.findall(r"^ +Partition Name: +(.*)$", info, re.M)
    top_index, = re.findall(r"^Rollback Index: +(\d+)$", info, re.M)
    recovery_index, = re.findall(r"^Rollback Index: +(\d+)$", ri, re.M)
    raw = image.read_bytes()
    header = struct.unpack_from("<10I", raw, 8)
    require(raw[:8] == b"ANDROID!" and header[7:9] == (4096, 1), "v1 header")
    overlay = struct.unpack_from("<I", raw, 1632)[0]
    sp.run(["unpack_bootimg", "--boot_img", image, "--out", tmp], stdout=sp.DEVNULL, check=True)
    archive = gzip.decompress((tmp / "ramdisk").read_bytes())

    def file(name):
        return sp.check_output(["cpio", "--quiet", "-i", "--to-stdout", name], input=archive)

    props = dict(line.split("=", 1) for line in file("prop.default").decode().splitlines() if "=" in line)
    with zipfile.ZipFile(io.BytesIO(file("system/etc/security/otacerts.zip"))) as z:
        pins = {spki(z.read(name)) for name in z.namelist()}
    require(lineage in pins, "Missing Lineage public OTA key")
    print(f"{tag}: VBMETA {vbmeta.stat().st_size} bytes, {parts}, RECOVERY {len(raw)} bytes, "
          f"DTBO {overlay} bytes, Android {props['ro.build.version.release']} {props['ro.build.type']}, "
          f"{len(pins)} distinct OTA public keys, VBMETA/RECOVERY indices {top_index}/{recovery_index}")


with tempfile.TemporaryDirectory(dir=lab) as directory:
    tmp = Path(directory)
    verify_zip(tmp)
    inspect("SM-T720", s5e / "vbmeta.img", s5e / "recovery.img", s5e / "android-ref-public.pem", tmp)
    for product in ("avb-r03-dev", "avb-r03-gki"):
        sp.run([sys.executable, "-B", root / "tablet/avb/verify.py", product], check=True)
        inspect(product, work / product / "vbmeta.img", work / "recovery-r03-layout/recovery.img",
                lab / "public.pem", tmp)
