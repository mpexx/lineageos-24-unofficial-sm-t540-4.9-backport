"""Regression tests on disposable lab copies. Never open a block device."""
from pathlib import Path
import shutil
import subprocess as sp
import tempfile

from verify import lab, require, root, vm_floor

with tempfile.TemporaryDirectory(dir=lab) as directory:
    tmp = Path(directory)
    source = root / "work/avb-vm"
    for filename in ("boot.img", "vbmeta.img"):
        shutil.copyfile(source / filename, tmp / filename)

    for name, pem in (("lab", lab / "public.pem"),
                      ("other", root.parents[2] / "external/avb/test/data/testkey_rsa4096_pub.pem")):
        sp.run(["avbtool", "extract_public_key", "--key", pem, "--output", tmp / name], check=True)

    def test(expected, key="lab", floor=vm_floor):
        r = sp.run([lab / "verify-slot", tmp / key, str(floor)], cwd=tmp,
                   text=True, capture_output=True)
        if expected == "OK":
            require(r.returncode == 0 and r.stdout.split()[0] == str(vm_floor), r.stderr)
        else:
            require(r.returncode == 1 and not r.stdout and
                    f"AVB result: {expected}" in r.stderr.splitlines(), r.stderr)
        print("PASS:", expected)

    test("OK")
    test("ERROR_PUBLIC_KEY_REJECTED", key="other")
    test("ERROR_ROLLBACK_INDEX", floor=vm_floor + 1)
    with (tmp / "boot.img").open("r+b") as f:
        f.seek(4096)
        value = f.read(1)[0]
        f.seek(4096)
        f.write(bytes([value ^ 1]))
    test("ERROR_VERIFICATION")
