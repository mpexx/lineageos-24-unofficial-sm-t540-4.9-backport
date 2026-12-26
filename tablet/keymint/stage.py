"""Prepare and link-check an isolated vendor set. No init or product installation."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile

device = Path(__file__).resolve().parents[2]
os.chdir(device)
android = device.parents[2]
lab = Path(os.environ.get("T540_LINUX", "../../../../sm-t540-linux"))
image = lab / "work/stock/raw/vendor.img"
work = device / "work/keymint"
out = android / "out/target/product/gtactivexlwifi"
patch = android / "prebuilts/extract-tools/linux-x86/bin/patchelf-0_18"
check = android / "out/host/linux-x86/bin/check_elf_file"
bionic = out / "apex/com.android.runtime/lib64/bionic"

def imports(file):
    return re.findall(r'NEEDED.*?\[(.*?)\]', sp.check_output(["readelf", "-d", file], text=True))

def verify(file, paths):
    args = [check, "--llvm-readobj", shutil.which("llvm-readobj")]
    for lib in imports(file):
        match = next((p / lib for p in paths if (p / lib).is_file()), None)
        if not match:
            raise SystemExit(f"{file.name}: missing {lib}")
        args += ["--shared-lib", match]
    sp.run(args + [file], check=True)

with tempfile.TemporaryDirectory(dir=work) as tmp:
    stage = Path(tmp)
    compat = android/"hardware/lineage/compat/vndk/v33/arm64/libcrypto-v33.so"
    if hashlib.sha256(compat.read_bytes()).hexdigest() != "1e61f1c75fdd40b3054eb18d45500eb204f46ec684598c97df659d06f9c0d4d6":
        raise SystemExit("Unexpected LineageOS BoringSSL compatibility library")
    shutil.copyfile(compat, stage/compat.name)
    for line in Path("tablet/keymint/stock.sha256").read_text().splitlines():
        checksum, name = line.split()
        file = stage / Path(name).name
        sp.run(["debugfs", "-R", f"dump /{name} {file}", image], check=True)
        if hashlib.sha256(file.read_bytes()).hexdigest() != checksum:
            raise SystemExit(f"Unexpected CWJ1 input: {name}")
        if file.name in ("libkeymaster_helper.so", "libskeymaster4device.so", "gatekeeper.mdfpp.so"):
            # CWJ1 expects the older ASN.1 ABI, not just the old sk_delete symbol.
            sp.run([patch, "--replace-needed", "libcrypto.so", compat.name, file], check=True)
    files = sorted(stage.iterdir())
    for module in Path("tablet/keymint/vendor-modules.txt").read_text().splitlines():
        name = module.removesuffix(".vendor")
        files.append(work / (name if name.endswith("-service") else name + ".so"))
    names = {file.name for file in files}
    if len(names) != len(files):
        raise SystemExit("Duplicate stock and vendor outputs")
    for file in files:
        verify(file, [stage, work, out/"vendor/lib64", bionic, out/"system/lib64"])
        print("ELF OK", file.name)
    target = work/"staged"
    target.mkdir(exist_ok=True)
    if {p.name for p in target.iterdir()} - names:
        raise SystemExit("Unexpected files in work/keymint/staged")
    for file in files:
        shutil.copyfile(file, target/file.name)
