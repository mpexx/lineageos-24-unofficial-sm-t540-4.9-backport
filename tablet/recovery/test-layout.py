#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recheck both signed fixtures, including kernel, initrd and DTBO failures."""
import hashlib
from pathlib import Path
import shutil
import struct
import subprocess as sp
import sys
import tempfile

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "tablet/avb"))
from verify import key_id, lab, require, vm_floor


def verify(folder):
    with tempfile.TemporaryDirectory(dir=lab) as td:
        td = Path(td)
        img = td / "recovery.img"
        shutil.copyfile(folder / "recovery.img", img)
        for name, pem in (("current", lab / "public.pem"),
                          ("unrelated", root.parents[2] / "external/avb/test/data/testkey_rsa4096_pub.pem")):
            sp.run(["avbtool", "extract_public_key", "--key", pem, "--output", td / name], check=True)
        require(hashlib.sha256((td / "current").read_bytes()).hexdigest() == key_id, "Unknown key")

        def check(result, name="current", minimum=vm_floor):
            p = sp.run([lab / "verify-slot", td / name, str(minimum), "recovery"],
                       text=True, capture_output=True, cwd=td)
            if result == "OK":
                require(p.returncode == 0 and p.stdout.split() == [str(vm_floor)] +
                        (folder / "verified/avb.txt").read_text().split(), p.stderr)
            else:
                require(p.returncode == 1 and not p.stdout and
                        "AVB result: " + result in p.stderr.splitlines(), p.stderr)

        check("OK")
        check("ERROR_PUBLIC_KEY_REJECTED", "unrelated")
        check("ERROR_ROLLBACK_INDEX", minimum=vm_floor + 1)
        with img.open("r+b") as f:
            header = f.read(4096)
            ksize = struct.unpack_from("<I", header, 8)[0]
            overlay = struct.unpack_from("<Q", header, 1636)[0]
            for offset in (4096, 4096 + ((ksize + 4095) & ~4095), overlay):
                f.seek(offset)
                original = f.read(1)
                f.seek(offset)
                f.write(bytes([original[0] ^ 1]))
                f.flush()
                check("ERROR_VERIFICATION")
                f.seek(offset)
                f.write(original)
        check("OK")
        print("PASS", folder.name, "signature, wrong key, rollback and kernel, ramdisk, DTBO integrity")


for name in ("recovery-r03-layout", "recovery-vm-layout"):
    verify(root / "work" / name)
