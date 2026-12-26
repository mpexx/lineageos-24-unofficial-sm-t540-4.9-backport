// SPDX-License-Identifier: GPL-2.0-only
// Presence diagnostics only. Never read an unvalidated external ramdisk.
static unsigned dt_fields(const void *in)
{
    int node = fdt_path_offset(in, "/firmware/android/vbmeta");
    if (node < 0) return 1;
    unsigned mask = 0;
    if (fdt_getprop(in, node, "size", NULL)) mask |= 1;
    if (fdt_getprop(in, node, "hash_alg", NULL)) mask |= 2;
    if (fdt_getprop(in, node, "digest", NULL)) mask |= 4;
    return 2 + mask;
}

static unsigned disk_status(const void *in, const void *out, uintptr_t image_limit)
{
    int node = fdt_path_offset(in, "/chosen");
    uint64_t start, end;
    if (node < 0 || !recovery_address(in, node, "linux,initrd-start", &start) ||
        !recovery_address(in, node, "linux,initrd-end", &end)) return 1;
    if (end <= start || end - start < RECOVERY_RAMDISK_SIZE) return 2;
    if (end - start > RECOVERY_RAMDISK_SIZE) return 3;
    if (recovery_location(in, out, start, end, image_limit)) return 5;
    if (start & 4095) return 4;
    if (start < image_limit) return 6;
    if (end > 0x85700000ULL) return 7;
    return 8;
}
