"""Run Android's ARM64 linker in a lab VM with separate HAL and system paths."""
from pathlib import Path
import os
import subprocess as sp
import tempfile
import re
import sys

entropy = sys.argv[1:] == ["--entropy"]
kmcheck = sys.argv[1:] == ["--kmcheck"]
halcheck = kmcheck or sys.argv[1:] == ["--halcheck"]
probe = halcheck or entropy or sys.argv[1:] == ["--probe"]

root = Path(__file__).resolve().parents[2]
os.chdir(root)
work = root / "work/keymint"
lab = Path(os.environ.get("T540_LINUX", "../../../../sm-t540-linux")).resolve()
out = root.parents[2] / "out/target/product/gtactivexlwifi"
runtime = out/"apex/com.android.runtime"
ndk = Path(os.environ.get("ANDROID_NDK_ROOT", "/opt/android-ndk"))
sp.run([ndk/"toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android35-clang",
        "-Os", "-Werror", "-Wall", "tablet/keymint/load.c", "-ldl", "-o", work/"load"], check=True)
files = {"/init":root/"tablet/keymint/init", "/bin/busybox":lab/"work/minimal/busybox",
         "/system/bin/linker64":runtime/"bin/linker64",
         "/system/bin/load":work/"load", "/vendor/bin/load":work/"load"}
llndk = (out/"system/etc/llndk.libraries.txt").read_text().splitlines()
if kmcheck:
    llndk.append("libt540_km_check.so")
config = work/("kmcheck.ld.config.txt" if kmcheck else "ld.config.txt")
config.write_text("""dir.vendor = /vendor/bin
dir.system = /system/bin
[vendor]
additional.namespaces = system
namespace.default.isolated = true
namespace.default.search.paths = /vendor/lib64
namespace.default.links = system
namespace.default.link.system.shared_libs = """ + ":".join(llndk) + """
namespace.system.isolated = true
namespace.system.search.paths = /system/lib64:/apex/com.android.runtime/lib64/bionic
[system]
namespace.default.isolated = true
namespace.default.search.paths = /system/lib64:/apex/com.android.runtime/lib64/bionic
""")
files["/linkerconfig/ld.config.txt"] = config
pending = []
if probe:
    dest = root/("work/kmcheck" if kmcheck else "work/halcheck" if halcheck else "work/entropy" if entropy else "work/kmprobe")
    files = {path: host for path,host in files.items() if path in
             ("/system/bin/linker64", "/linkerconfig/ld.config.txt")}
    files["/vendor/lib64/libQSEEComAPI.so"] = dest/"libQSEEComAPI.so"
    if entropy:
        files["/vendor/lib64/libkeymaster_helper.so"] = work/"staged/libkeymaster_helper.so"
        files["/vendor/bin/entropy"] = dest/"entropy"
    else:
        files["/vendor/lib64/libskeymaster4device.so"] = work/"staged/libskeymaster4device.so"
        if halcheck:
            for name in ("system/build.prop", "vendor/build.prop", "system/etc/selinux/plat_property_contexts",
                         "system/system_ext/etc/selinux/system_ext_property_contexts",
                         "product/etc/selinux/product_property_contexts", "vendor/etc/selinux/vendor_property_contexts",
                         "system/bin/t540-build-properties", "vendor/bin/t540-keymaster-check"):
                files["/"+name] = out/name
            if kmcheck:
                files["/vendor/bin/load"] = work/"load"
                test = out/"system/lib64/libt540_km_check.so"
                files["/system/lib64/libt540_km_check.so"] = test
                pending.append((test, False))
            props = (out/"system/build.prop").read_text().splitlines() + (out/"vendor/build.prop").read_text().splitlines()
            if "ro.product.system.name=lineage_gtactivexlwifi" not in props or "ro.build.type=userdebug" not in props:
                raise SystemExit("Expected the Android tablet userdebug build")
            avb = sp.check_output(["avbtool","info_image","--image",root/"work/android/vbmeta.img"], text=True)
            for name,prop in [("system.os_version","ro.build.version.release"),
                              ("system.security_patch","ro.build.version.security_patch"),
                              ("vendor.security_patch","ro.vendor.build.security_patch")]:
                value, = [v.split("=",1)[1] for v in props if v.startswith(prop+"=")]
                if f"Prop: com.android.build.{name} -> '{value}'" not in avb:
                    raise SystemExit("Property mismatch: " + prop)
        else:
            files["/vendor/bin/probe"] = dest/"probe"
    pending.extend((binary, True) for path,binary in files.items() if path.startswith("/vendor/") and binary.name != "build.prop" and not path.endswith("_contexts"))
else:
    for binary in (work/"staged").iterdir():
        path = "/vendor/lib64/" if binary.suffix == ".so" else "/vendor/bin/hw/"
        if binary.name == "qseecomd": path = "/vendor/bin/"
        files[path+binary.name] = binary
        pending.append((binary, True))
    pending.append((out/"system/lib64/libkm_compat_service.so", False))
    files["/system/lib64/libkm_compat_service.so"] = pending[-1][0]
while pending:
    binary, vendor = pending.pop()
    for name in re.findall(r'NEEDED.*?\[(.*?)\]', sp.check_output(["readelf","-d",binary],text=True)):
        paths = (["/vendor/lib64/"] if vendor else []) + [
            "/apex/com.android.runtime/lib64/bionic/", "/system/lib64/"]
        for directory in paths:
            if vendor and directory != "/vendor/lib64/" and name not in llndk:
                continue
            path = directory + name
            if path in files:
                break
            host = out / path[1:]
            if probe and directory == "/vendor/lib64/" and (work/"staged"/name).is_file():
                host = work/"staged"/name
            if host.is_file():
                files[path] = host
                pending.append((host, directory == "/vendor/lib64/"))
                break
        else:
            raise SystemExit(f"Cannot resolve {name} for {binary.name}")
if probe:
    assert files["/vendor/lib64/libkeymaster_helper.so"] == work/"staged/libkeymaster_helper.so"
    assert files["/vendor/lib64/libQSEEComAPI.so"] == dest/"libQSEEComAPI.so"
    dirs = {str(p) for f in files for p in Path(f).parents if str(p) != "/"}
    with (dest/"manifest").open("a") as manifest:
        for directory in sorted(dirs):
            print(f"dir {directory} 0755 0 0", file=manifest)
        for path,host in sorted(files.items()):
            print(f"file {path} {host.resolve()} 0755 0 0", file=manifest)
    sys.exit(0)
files["/firmware.sha256"] = work / "firmware.sha256"
dirs = {str(p) for f in files for p in Path(f).parents if str(p) != "/"}
dirs.update(["/proc","/sys","/dev","/vendor/firmware_mnt"])
lines = [f"dir {p} 0755 0 0" for p in sorted(dirs)]
lines += ["nod /dev/console 0600 0 0 c 5 1", "nod /dev/null 0666 0 0 c 1 3"]
lines += [f"file {p} {host.resolve()} 0755 0 0" for p,host in files.items()]
(work/"manifest").write_text("\n".join(lines)+"\n")


def run_vm(tmp):
    image = Path(tmp) / "firmware.img"
    with files["/firmware.sha256"].open("wb") as checksums:
        sp.run(["python3", "tablet/qsee/firmware.py", lab/"work/stock", image],
               stdout=checksums, check=True)
    with image.open("r+b") as partition:
        if image.stat().st_size > 196608 * 512:
            raise SystemExit("APNHLOS exceeds PIT size")
        partition.truncate(196608 * 512)
    with (work/"initrd").open("wb") as target:
        sp.run(["work/tablet-obj/usr/gen_init_cpio","-t","0",work/"manifest"],stdout=target,check=True)
    with (work/"load.log").open("wb") as log:
        sp.run([lab/"work/usr/bin/qemu-system-aarch64", "-machine","virt","-cpu","cortex-a72",
                "-smp","4","-m","1536","-nodefaults","-nic","none","-display","none","-serial",
                "stdio","-no-reboot","-kernel","work/tablet-obj/arch/arm64/boot/Image",
                "-drive",f"if=none,file={image},format=raw,id=fw,readonly=on",
                "-device","virtio-blk-device,drive=fw",
                "-initrd",work/"initrd","-append","console=ttyAMA0 rdinit=/init enforcing=1 panic=1"],
               stdout=log,stderr=sp.STDOUT,timeout=50,check=True)


with tempfile.TemporaryDirectory(dir=work) as tmp:
    run_vm(tmp)
text=(work/"load.log").read_text(errors="replace")
if ("T540 FIRMWARE READ PASS" not in text or "T540 ARM64 LINK PASS" not in text
        or "reboot: Power down" not in text or text.count("skeymast.") != 9
        or "WARNING: linker:" in text or "CANNOT LINK EXECUTABLE" in text):
    raise SystemExit("Android linker or firmware check failed, see work/keymint/load.log")
print("T540 ARM64 LINK PASS, T540 FIRMWARE READ PASS")
