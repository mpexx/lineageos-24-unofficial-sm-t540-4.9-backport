"""Check the GKI imports after accounting for exports from the vendor modules."""
from pathlib import Path
import subprocess as sp
root = Path(__file__).resolve().parents[3]
mods = root/"work/vendor-kmi"
symvers = (mods/"Module.symvers").read_text().splitlines()
provided = {line.split()[1] for line in symvers}
allowed = {line.split("#",1)[0].strip() for line in
           (root.parents[2]/"kernel/prebuilts/6.18/arm64/abi_symbollist").read_text().splitlines()}
allowed = {x for x in allowed if x and not x.startswith("[")}
failed = False
for path in sorted(mods.glob("*.ko")):
    imports = {line.split()[-1] for line in sp.check_output(["llvm-nm","-u",path],text=True).splitlines()}
    imports.update(line.split()[1] for line in
        sp.check_output(["modprobe", "--dump-modversions", path], text=True).splitlines())
    external = imports - provided
    missing = external - allowed
    print(path.name, len(external), "GKI imports;", len(missing), "outside the reference KMI")
    if missing:
        print("Unsupported:", " ".join(sorted(missing)))
        failed = True
if failed:
    raise SystemExit(1)
