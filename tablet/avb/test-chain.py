# SPDX-License-Identifier: Apache-2.0
"""Offline comparison of dedicated and chained recovery using identical signed payloads."""
import hashlib
import shutil
import subprocess as sp
import tempfile
import sys
from pathlib import Path
import zlib
from verify import key_id, lab, require, root, vm_floor

work = root / "work"



def check(profile):
    source = work / profile
    vm = profile == "avb-vm"
    folder = work / ("recovery-vm-layout" if vm else "recovery-r03-layout")
    recovery = folder / "recovery.img"
    sp.run(["python3", "-B", "tablet/avb/verify.py", profile], check=True, cwd=root,
           stdout=sp.DEVNULL)
    with tempfile.TemporaryDirectory(dir=lab) as tmp:
        d = Path(tmp)
        def run(*cmd):
            return sp.check_output(cmd, cwd=d, text=True).strip()

        run("avbtool", "extract_public_key", "--key", lab / "public.pem", "--output", "root.pub")
        require(hashlib.sha256((d / "root.pub").read_bytes()).hexdigest() == key_id, "Unknown key")
        shutil.copyfile(recovery, d / "recovery.img")
        shutil.copyfile(source / "boot.img", d / "boot.img")
        for part in ("system", "vendor", "product"):
            (d / (part + ".img")).symlink_to(source / (part + ".img"))
        run("avbtool", "make_vbmeta_image", "--algorithm", "SHA256_RSA4096",
            "--key", work / "avb.pem", "--rollback_index", str(vm_floor),
            "--include_descriptors_from_image", source / "vbmeta.img",
            "--chain_partition", "recovery:6:root.pub", "--padding_size", "131072",
            "--output", "vbmeta.img")
        run("avbtool", "verify_image", "--key", lab / "public.pem", "--image", "vbmeta.img",
            "--expected_chain_partition", "recovery:6:root.pub", "--follow_chain_partitions")
        expected = run("avbtool", "calculate_vbmeta_digest", "--image", "vbmeta.img",
                       "--hash_algorithm", "sha256")
        cmd = [lab / "verify-slot", "root.pub", str(vm_floor)]
        standalone = run(*cmd, "recovery").split()
        normal = run(*cmd, "chain-boot").split()
        rescue = run(*cmd, "chain-recovery").split()
        require(normal == rescue and normal[2] == expected and normal[2] != standalone[2],
                "Unexpected libavb chain digest")
        print(profile, "PASS dedicated and chained handoffs, sizes", standalone[1], rescue[1])
        with (d / "recovery.img").open("r+b") as f:
            f.seek(4096)
            value = f.read(1)[0]
            f.seek(4096)
            f.write(bytes([value ^ 1]))
        r = sp.run([*cmd, "chain-recovery"], cwd=d, capture_output=True, text=True)
        require(r.returncode == 1 and not r.stdout and "AVB result: ERROR_VERIFICATION" in r.stderr,
                "Unexpected negative test result: " + r.stderr)
        print(profile, "PASS modified recovery rejected")
        if vm:
            # Only a VM-tagged set can be exported to the QEMU runner.
            require("Prop: t540.vm_only -> '1'" in run("avbtool", "info_image", "--image", "vbmeta.img"),
                    "Missing virtual device marker")
            require((folder / "verified/avb.txt").read_text().split() == standalone[1:],
                    "Stale VM recovery archive")
            extracted = d / "signed"
            run("unpack_bootimg", "--boot_img", recovery, "--out", extracted)
            require((extracted / "ramdisk").read_bytes() == (folder / "verified/ramdisk").read_bytes()
                    and zlib.decompress((extracted / "kernel").read_bytes(), 31) ==
                    (folder / "verified/entry.bin").read_bytes(), "VM payload mismatch")
            shutil.copyfile(d / "vbmeta.img", folder / "chain-vm.img")
            (folder / "chain-vm.txt").write_text(" ".join(rescue[1:]) + "\n")


require(sys.argv[1:] in ([], ["--vm"]), "Expected no arguments or --vm")
for name in (("avb-vm",) if sys.argv[1:] else ("avb-r03-dev", "avb-r03-gki")):
    check(name)
