// SPDX-License-Identifier: GPL-2.0-only
#include <assert.h>
#include <libfdt.h>
#include <stdint.h>
#include <stdio.h>
#define RECOVERY_RAMDISK_SIZE 14843076
#include "reservations.h"
static uint64_t in[262144], out[262144];
static void load(const char *file, void *p)
{
    FILE *f = fopen(file, "rb");
    assert(f);
    size_t n = fread(p, 1, sizeof(in), f);
    assert(!fclose(f) && !fdt_check_full(p, n));
    assert(!fdt_open_into(p, p, sizeof(in)));
}
static int accept(uint64_t start)
{
    return late_ramdisk(in, out, start, start + RECOVERY_RAMDISK_SIZE, 0x84000000);
}
int main(void)
{
    load("work/recovery-entry/fixture.dtb", in);
    load("work/recovery-entry/board.dtb", out);
    assert(!accept(0x85700000));
    assert(!accept(0x9c000000));
    assert(!accept(0x9e400000));
    assert(!accept(0xb0000000));
    assert(!accept(0xfffff000));
    assert(!accept(0xc0000001));
    assert(accept(0xc0000000));
    assert(!fdt_add_mem_rsv(out, 0xc0000000, 4096));
    assert(!accept(0xc0000000));
    assert(!fdt_del_mem_rsv(out, 0));
    assert(!fdt_add_mem_rsv(in, 0xc0001000, 4096));
    assert(!accept(0xc0000000));
    assert(!clear_interval(1, 2, UINT64_MAX, 8));
    puts("PASS r03 board and firmware reservation maps");
}
