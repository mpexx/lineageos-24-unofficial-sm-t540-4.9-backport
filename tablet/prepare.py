"""Adapt the pinned Nura handoff without importing its Linux command line."""
from pathlib import Path

path = Path("prepare.c")
src = path.read_text()
begin = src.index("#ifdef VM\n    // An external VM initrd")
end = src.index("    int chosen =", begin)
src = src[:begin] + src[end:]
begin = src.index("#ifdef VM\n    const char *args")
end = src.index("    if (fdt_setprop_string(out, chosen", begin)
args = src[begin:end]
args = args.replace("#ifdef VM", """#ifdef DISK_TEST
    int node = fdt_path_offset(incoming, "/chosen");
    if (node < 0) return NULL;
    cmd = fdt_getprop(incoming, node, "bootargs", &size);
    char args[768] = "printk.devkmsg=on loglevel=8 console=ttyAMA0 rdinit=/init enforcing=1 androidboot.veritymode=enforcing androidboot.hardware=gtactivexlwifi androidboot.boot_devices=any androidboot.vm_console=1 panic=1";
#elif defined(VM)""")
args = args.replace('const char *args = "rdinit=', 'char args[768] = "rdinit=')
args += """#if defined(DISK_TEST) || (!defined(VM) && defined(ANDROID_BOOT))
    // Option B (tolerant): forward the three vbmeta args only when the
    // bootloader supplies them; otherwise continue without them instead of
    // halting. append_avb itself stays strict about what it forwards (complete,
    // valid sets only), so a future bootloader passing valid args is still
    // handled -- the strict path is preserved for it. Samsung ABL never passes
    // these args, which used to make prepare_tree return NULL (white bar).
    (void)append_avb(args, sizeof(args), cmd, size);
#endif
"""
src = src[:begin] + args + src[end:]
initrd = """        fdt_setprop_u64(out, chosen, "linux,initrd-start", (uintptr_t)ramdisk) ||
        fdt_setprop_u64(out, chosen, "linux,initrd-end", (uintptr_t)ramdisk_end) ||"""
if src.count(initrd) != 1:
    raise SystemExit("Unexpected Nura initrd handoff")
src = src.replace(initrd, """#ifdef RECOVERY_RAMDISK_SIZE
        !recovery_initrd(incoming, out, chosen, (uintptr_t)image_end) ||
#else
""" + initrd + """
#endif""")
src = src.replace('#include "boot-mode.h"', '''#include "boot-mode.h"
#ifdef RECOVERY_RAMDISK_SIZE
#include "../../tablet/recovery/ramdisk.h"
#endif''')
path.write_text('#include "../../tablet/avb-args.h"\n' + src)
