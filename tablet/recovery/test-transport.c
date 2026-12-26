// SPDX-License-Identifier: GPL-2.0-only
#include <assert.h>
#include <libfdt.h>
#include <stdint.h>
#define RECOVERY_RAMDISK_SIZE 14843076
#include "ramdisk.h"
#include "transport.h"

int main(void)
{
    uint64_t in[512], out[512], start = 0x84000000, end = start + RECOVERY_RAMDISK_SIZE;
    assert(!fdt_create_empty_tree(in, sizeof(in)));
    assert(dt_fields(in) == 1 && disk_status(in, out, start) == 1);
    int f = fdt_add_subnode(in, 0, "firmware");
    int a = fdt_add_subnode(in, f, "android");
    int v = fdt_add_subnode(in, a, "vbmeta");
    assert(!fdt_setprop_string(in, v, "parts", "vbmeta,recovery"));
    assert(dt_fields(in) == 2);
    assert(!fdt_setprop_string(in, v, "digest", "test"));
    assert(dt_fields(in) == 6);
    assert(!fdt_setprop_string(in, v, "size", "2112"));
    assert(!fdt_setprop_string(in, v, "hash_alg", "sha256"));
    assert(dt_fields(in) == 9);
    int c = fdt_add_subnode(in, 0, "chosen");
    assert(!fdt_setprop_u64(in, c, "linux,initrd-start", start));
    assert(!fdt_setprop_u32(in, c, "linux,initrd-end", end - 1));
    assert(disk_status(in, out, start) == 2);
    assert(!fdt_setprop_u32(in, c, "linux,initrd-end", end + 32));
    assert(disk_status(in, out, start) == 3);
    assert(!fdt_setprop_u32(in, c, "linux,initrd-end", end));
    assert(disk_status(in, out, start + 4096) == 6);
    assert(disk_status(in, out, start) == 5);
    assert(!fdt_setprop_u64(in, c, "linux,initrd-start", start + 1));
    assert(!fdt_setprop_u32(in, c, "linux,initrd-end", end + 1));
    assert(disk_status(in, out, start) == 4);
    assert(!fdt_setprop_u64(in, c, "linux,initrd-start", start + 0x1000000));
    assert(!fdt_setprop_u32(in, c, "linux,initrd-end", end + 0x1000000));
    assert(disk_status(in, out, start) == 7);
    assert(!fdt_setprop_u64(in, c, "linux,initrd-start", start));
    assert(!fdt_setprop_u32(in, c, "linux,initrd-end", end));
    assert(!fdt_create_empty_tree(out, sizeof(out)));
    assert(recovery_initrd(in, out, fdt_add_subnode(out, 0, "chosen"), start));
}
