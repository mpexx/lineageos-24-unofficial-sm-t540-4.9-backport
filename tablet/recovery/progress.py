# SPDX-License-Identifier: GPL-2.0-only
"""Instrument only the r03 recovery handoff, after splash validation."""
from pathlib import Path

path = Path("prepare.c")
src = path.read_text()
helper = r"""
#ifndef VM
#include "../../tablet/recovery/fields.h"
#include "../../tablet/recovery/transport.h"
static void show_failure(const char *cmd, int len, const void *in)
{
    unsigned count = field_status(cmd, len);
    unsigned dt = dt_fields(in);
    unsigned disk = disk_status(in, output_tree, (uintptr_t)image_end);
    volatile uint32_t *p = (volatile uint32_t *)0x9c000000UL;
    for (unsigned y = 0; y < 48; ++y)
        for (unsigned x = 0; x < 1200; ++x)
            p[y * 1200 + x] = x < count * 100 && x % 100 < 80 ? 0xffffffff : 0xff000000;
    for (unsigned y = 52; y < 96; ++y)
        for (unsigned x = 0; x < 1200; ++x) {
            unsigned col = x < 540 ? x : x - 660;
            unsigned n = x < 540 ? dt : disk;
            p[y * 1200 + x] = col < n * 60 && col % 60 < 44 ? 0xffffffff : 0xff000000;
        }
    __asm__ volatile ("dsb sy" : : : "memory");
}
static void checkpoint(unsigned n)
{
    volatile uint32_t *p = (volatile uint32_t *)0x9c000000UL;
    if (n >= 5) return;
    for (unsigned y = 48; y < 96; ++y)
        for (unsigned x = 0; x < 240; ++x)
            p[y * 1200 + n * 240 + x] = x < 220 ? 0xffffffff : 0xff000000;
    __asm__ volatile ("dsb sy" : : : "memory");
}
#else
#define show_failure(cmd, len, in) ((void)0)
#define checkpoint(n) ((void)0)
#endif
"""
anchor = "void *prepare_tree("
if src.count(anchor) != 1:
    raise SystemExit("Unexpected entry")
src = src.replace(anchor, helper + anchor)
for i, line in enumerate((
        "    if (fdt_open_into(board,",
        "    int chosen = fdt_path_offset(out,",
        "    if (!append_avb(args,",
        '    if (fdt_setprop_string(out, chosen, "bootargs",',
        "    // The aligned Image may reuse")):
    if src.count(line) != 1:
        raise SystemExit("Unexpected handoff " + line)
    src = src.replace(line, f"    checkpoint({i});\n" + line)
failure = "if (!append_avb(args, sizeof(args), cmd, size)) return NULL;"
if src.count(failure) != 1:
    raise SystemExit("Unexpected AVB handoff")
src = src.replace(failure, """if (!append_avb(args, sizeof(args), cmd, size)) {
        show_failure(cmd, size, incoming);
        return NULL;
    }""")
path.write_text(src)
