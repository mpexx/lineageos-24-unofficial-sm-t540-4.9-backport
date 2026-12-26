// SPDX-License-Identifier: GPL-2.0-only
#include <assert.h>
#include <libfdt.h>
#include <stdint.h>
#include <stdio.h>
#define RECOVERY_RAMDISK_SIZE 14843076
#include "ramdisk.h"

int main(void)
{
    uint64_t in[512], out[512];
    assert(!fdt_create_empty_tree(in, sizeof(in)));
    assert(!fdt_create_empty_tree(out, sizeof(out)));
    int a = fdt_add_subnode(in, 0, "chosen");
    int b = fdt_add_subnode(out, 0, "chosen");
    assert(a >= 0 && b >= 0);
    uint64_t start = 0x84000000, end = start + RECOVERY_RAMDISK_SIZE;
    assert(!recovery_initrd(in, out, b, start));
    assert(!fdt_setprop_u32(in, a, "linux,initrd-start", start));
    assert(!recovery_initrd(in, out, b, start));
    assert(!fdt_setprop_u32(in, a, "linux,initrd-end", end));
    assert(recovery_initrd(in, out, b, start));
    assert(!fdt_setprop_u64(in, a, "linux,initrd-start", start));
    assert(!fdt_setprop_u64(in, a, "linux,initrd-end", end));
    assert(recovery_initrd(in, out, b, start));
    uint64_t n;
    assert(recovery_address(out, b, "linux,initrd-start", &n) && n == start);
    assert(recovery_address(out, b, "linux,initrd-end", &n) && n == end);
    assert(!fdt_setprop_string(in, a, "linux,initrd-end", "bad-length"));
    assert(!recovery_initrd(in, out, b, start));
    assert(!recovery_range(start, end - 1, start, 0, 0));
    assert(!recovery_range(start, end, start + 4096, 0, 0));
    assert(!recovery_range(start + 1, end + 1, start, 0, 0));
    assert(!recovery_range(start, end, start, end - 8, 4096));
    assert(!recovery_range(start, end, start, UINT64_MAX - 1, 4096));
    assert(!recovery_range(0x85000000, 0x85000000 + RECOVERY_RAMDISK_SIZE, start, 0, 0));
    puts("PASS recovery external initrd ranges, lengths, overlaps and 32/64-bit cells");
}
