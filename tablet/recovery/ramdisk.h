// SPDX-License-Identifier: GPL-2.0-only
// External recovery ramdisk handed off by the loader. Never copy a pointer
// into the board tree unless the entire verified ramdisk fits in RAM.
static int recovery_address(const void *in, int chosen, const char *name,
                            uint64_t *value)
{
    int len;
    const fdt32_t *p = fdt_getprop(in, chosen, name, &len);
    if (!p || (len != 4 && len != 8)) return 0;
    *value = fdt32_to_cpu(p[0]);
    if (len == 8) *value = (*value << 32) | fdt32_to_cpu(p[1]);
    return 1;
}

static int recovery_range(uint64_t start, uint64_t end, uint64_t image_end_addr,
                          uint64_t tree, uint64_t tree_size)
{
#ifdef VM
    // QEMU virt, 3 GiB at 0x40000000. Stop before the reserved display.
    const uint64_t floor = 0x40000000, limit = 0x9c000000;
#else
    // Only the first r03 RAM window before the first firmware reservation.
    const uint64_t floor = 0x80080000, limit = 0x85700000;
#endif
    if (start < floor || start < image_end_addr || (start & 4095) ||
        end <= start || end > limit || end - start != RECOVERY_RAMDISK_SIZE ||
        tree > UINT64_MAX - tree_size) return 0;
    return end <= tree || start >= tree + tree_size;
}

#ifndef VM
#include "reservations.h"
#endif
static int recovery_location(const void *in, const void *out, uint64_t start,
                             uint64_t end, uintptr_t image_limit)
{
#ifndef VM
    if (start >= 0x85700000ULL)
        return late_ramdisk(in, out, start, end, image_limit);
#else
    (void)out;
#endif
    return recovery_range(start, end, image_limit, (uintptr_t)in, fdt_totalsize(in));
}

static int recovery_initrd(const void *in, void *out, int chosen, uint64_t image_end_addr)
{
    int src = fdt_path_offset(in, "/chosen");
    uint64_t start, end;
    if (src < 0 ||
        !recovery_address(in, src, "linux,initrd-start", &start) ||
        !recovery_address(in, src, "linux,initrd-end", &end) ||
        !recovery_location(in, out, start, end, image_end_addr))
        return 0;
    return !fdt_setprop_u64(out, chosen, "linux,initrd-start", start) &&
           !fdt_setprop_u64(out, chosen, "linux,initrd-end", end);
}
