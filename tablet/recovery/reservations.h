// SPDX-License-Identifier: GPL-2.0-only
// r03 t540_copy_ram validates the entire first 2 GiB bank before this call.
static uint64_t cell_pair(const fdt32_t *p)
{
    return ((uint64_t)fdt32_to_cpu(p[0]) << 32) | fdt32_to_cpu(p[1]);
}

static int clear_interval(uint64_t lo, uint64_t hi, uint64_t base, uint64_t size)
{
    return size && size <= UINT64_MAX - base && (hi <= base || lo >= base + size);
}

static int clear_reservations(const void *tree, uint64_t lo, uint64_t hi)
{
    int len, node, count = fdt_num_mem_rsv(tree);
    if (count < 0 || count > 256 || lo >= hi) return 0;
    for (int i = 0; i < count; ++i) {
        uint64_t base, size;
        if (fdt_get_mem_rsv(tree, i, &base, &size) ||
            !clear_interval(lo, hi, base, size)) return 0;
    }
    int root = fdt_path_offset(tree, "/reserved-memory");
    if (root < 0 || fdt_address_cells(tree, root) != 2 ||
        fdt_size_cells(tree, root) != 2 ||
        !fdt_getprop(tree, root, "ranges", &len) || len) return 0;
    int fixed = 0;
    fdt_for_each_subnode(node, tree, root) {
        const fdt32_t *reg = fdt_getprop(tree, node, "reg", &len);
        if (!reg) {
            // Dynamic reservations have no assigned address until kernel boot.
            if (len != -FDT_ERR_NOTFOUND || !fdt_getprop(tree, node, "size", &len)
                || len != 8) return 0;
            continue;
        }
        if (len <= 0 || len % 16) return 0;
        for (int i = 0; i < len / 4; i += 4) {
            if (!clear_interval(lo, hi, cell_pair(reg+i), cell_pair(reg+i+2))) return 0;
            fixed++;
        }
    }
    return node == -FDT_ERR_NOTFOUND && fixed;
}

static int late_ramdisk(const void *in, const void *out, uint64_t start,
                        uint64_t end, uint64_t image_limit)
{
    int mem = fdt_path_offset(in, "/memory"), len;
    if (mem < 0 || start < 0x85700000ULL || end > 0x100000000ULL ||
        start < image_limit || (start & 4095) || end <= start ||
        end - start != RECOVERY_RAMDISK_SIZE ||
        !clear_interval(start, end, (uintptr_t)in, fdt_totalsize(in))) return 0;
    const fdt32_t *reg = fdt_getprop(in, mem, "reg", &len);
    return reg && len == 32 && cell_pair(reg) == 0x80000000ULL &&
           cell_pair(reg + 2) == 0x80000000ULL &&
           clear_reservations(in, start, end) && clear_reservations(out, start, end);
}
