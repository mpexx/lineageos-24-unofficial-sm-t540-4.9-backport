"""Audit imported symbols against ACK and the independent platform snapshot."""
from pathlib import Path
import subprocess as sp
import sys

def symbols(paths):
    return {line.split()[0] for path in paths for raw in path.read_text().splitlines()
            if (line := raw.split("#", 1)[0].strip()) and not line.startswith("[")}

reference = sys.argv[1:] == ["reference"]
mods = Path("work/reference-mods" if reference else "work/kmi")
base = Path("work/reference-src" if reference else "work/gki-src") / "gki/aarch64/symbols"
lists = {
    "ACK": symbols(p for p in base.iterdir() if p.is_file()),
    "platform": symbols([Path("../../../kernel/prebuilts/6.18/arm64/abi_symbollist")]),
}
blocked = {"of_node_put", "devm_of_icc_bulk_get", "icc_bulk_set_bw"}
for driver in ("panel-t540", "t540-input"):
    required = {"i2c_get_adapter_by_fwnode", "fwnode_find_reference"}
    if driver == "panel-t540":
        required.update(("devm_of_icc_get", "icc_set_bw"))
    for path in (Path("work/tablet-obj/drivers/gtactivexlwifi") / (driver + ".o"),
                 mods / (driver + ".ko")):
        imports = {line.split()[-1] for line in sp.check_output(
            ["llvm-nm", "-u", str(path)], text=True).splitlines() if line.strip()}
        if path.suffix == ".ko":
            imports.update(line.split()[1] for line in sp.check_output(
                ["modprobe", "--dump-modversions", str(path)], text=True).splitlines())
        if not required <= imports or blocked & imports:
            sys.exit(f"{path}: missing replacements or old APIs: {required-imports}, {blocked & imports}")
        for name, allowed in lists.items():
            missing = imports - allowed
            if missing:
                sys.exit(f"{path}: outside {name} KMI: {sorted(missing)}")
        print(f"{path}: {len(imports)} imports in both lists")
