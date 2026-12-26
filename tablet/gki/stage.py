"""Check the exact external module set, resolve imports and sign stripped copies."""
from graphlib import TopologicalSorter
from pathlib import Path
import subprocess as sp
import shutil
import sys

root = Path(__file__).resolve().parents[2]
work = root/"work"
obj = work/"reference-obj"
ref = root.parents[2]/"kernel/prebuilts/6.18/arm64"
allowed = {line.partition("#")[0].strip() for line in (ref/"abi_symbollist").read_text().splitlines()}
dest = work/"gki-ram"
dest.mkdir(exist_ok=True)
modules = {}
exports = {}
def output(*args):
    return sp.check_output(args, text=True).strip()
vendor = "trace-kmi" if sys.argv[1:] == ["--trace"] else "vendor-kmi"
for directory in (vendor, "soc", "reference-mods"):
    base = work/directory
    for name in (base/"modules.order").read_text().splitlines():
        p = base/Path(name).with_suffix(".ko")
        key = output("modinfo", "-F", "name", p)
        if not key or key in modules or p.parent.resolve().is_relative_to(base) is False:
            raise ValueError(p)
        modules[key] = p
        for line in output("llvm-nm", "--defined-only", p).splitlines():
            sym = line.split()[-1]
            if sym.startswith("__ksymtab_"):
                sym = sym.removeprefix("__ksymtab_")
                if sym in exports:
                    raise ValueError(sym)
                exports[sym] = key
order = TopologicalSorter()
bad = {}
for key, p in modules.items():
    imports = {x.split()[-1] for x in output("llvm-nm", "-u", p).splitlines()}
    imports.update(x.split()[1] for x in output("modprobe", "--dump-modversions", p).splitlines())
    missing = imports - exports.keys() - allowed
    if missing:
        bad[key] = sorted(missing)
    deps = set(filter(None, output("modinfo", "-F", "depends", p).replace("-", "_").split(",")))
    deps.update(exports[x] for x in imports & exports.keys() if exports[x] != key)
    if deps - modules.keys():
        raise ValueError((key, deps - modules.keys()))
    order.add(key, *sorted(deps))
if bad:
    raise SystemExit(str(bad))
lines = []
for key in order.static_order():
    path = dest/modules[key].name
    shutil.copyfile(modules[key], path)
    sp.run(["llvm-strip", "--strip-debug", path], check=True)
    sp.run([obj/"scripts/sign-file", "sha256", obj/"certs/signing_key.pem",
            obj/"certs/signing_key.x509", path], check=True)
    if not output("modinfo", "-F", "signer", path):
        raise ValueError(path)
    lines.append(path.name)
(dest/"modules.load").write_text("\n".join(lines)+"\n")
print(len(lines), "modules in dependency order, all external imports in GKI KMI")
