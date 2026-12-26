"""Link and run the real HAL startup against no manifest in QEMU, without SCM."""
from pathlib import Path
import os
import subprocess as sp
import tempfile
import re

root = Path(__file__).resolve().parents[2]
os.chdir(root)
out = root.parents[2]/"out/target/product/gtactivexlwifi"
lab = Path(os.environ.get("T540_LINUX", "../../../../sm-t540-linux")).resolve()
service = out/"vendor/bin/hw/t540-keymaster-service"
files = {}
for line in Path("work/keymint/manifest").read_text().splitlines():
    fields = line.split()
    if fields[0] == "file":
        files[fields[1]] = Path(fields[2])
files["/vendor/bin/hw/t540-keymaster-service"] = service
todo = [service]
while todo:
    binary = todo.pop()
    for name in re.findall(r'NEEDED.*?\[(.*?)\]', sp.check_output(["readelf","-d",binary],text=True)):
        if any(Path(p).name == name for p in files):
            continue
        path = "/vendor/lib64/" + name
        file = out/path[1:]
        if not file.is_file():
            raise SystemExit("Missing vendor dependency: "+name)
        files[path] = file
        todo.append(file)

with tempfile.TemporaryDirectory(dir="work") as tmp:
    folder = Path(tmp).resolve()
    init = folder/"init"
    init.write_text("""#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sys /sys
/bin/busybox mount -t selinuxfs selinuxfs /sys/fs/selinux
test "$(/bin/busybox cat /sys/fs/selinux/enforce)" = 1 || exit 1
/system/bin/linker64 --list /vendor/bin/hw/t540-keymaster-service || exit 1
/bin/busybox timeout 8 /vendor/bin/hw/t540-keymaster-service
test "$?" = 2 && echo 'CWJ1 HAL UNDECLARED PASS'
/bin/busybox poweroff -f
""")
    files["/init"] = init
    dirs = {str(p) for f in files for p in Path(f).parents if str(p) != "/"}
    dirs.update(["/proc","/sys","/dev"])
    manifest = folder/"manifest"
    manifest.write_text("\n".join(
        [f"dir {p} 0755 0 0" for p in sorted(dirs)] +
        ["nod /dev/console 0600 0 0 c 5 1", "nod /dev/null 0666 0 0 c 1 3"] +
        [f"file {p} {host.resolve()} 0755 0 0" for p,host in files.items()])+"\n")
    with (folder/"initrd").open("wb") as target:
        sp.run(["work/tablet-obj/usr/gen_init_cpio","-t","0",manifest],stdout=target,check=True)
    with Path("work/keymint-api/service-test.log").open("wb") as log:
        sp.run([lab/"work/usr/bin/qemu-system-aarch64","-machine","virt","-cpu","cortex-a72",
                "-smp","4","-m","1536","-nodefaults","-nic","none","-display","none","-serial",
                "stdio","-no-reboot","-kernel","work/tablet-obj/arch/arm64/boot/Image",
                "-initrd",folder/"initrd","-append","console=ttyAMA0 rdinit=/init enforcing=1 panic=1"],
               stdout=log,stderr=sp.STDOUT,timeout=20,check=True)
text = Path("work/keymint-api/service-test.log").read_text(errors="replace")
if "CWJ1 HAL UNDECLARED PASS" not in text or "reboot: Power down" not in text:
    raise SystemExit("HAL link/startup test failed")
print("CWJ1 HAL UNDECLARED PASS. No manifest, service registration or firmware operation.")
