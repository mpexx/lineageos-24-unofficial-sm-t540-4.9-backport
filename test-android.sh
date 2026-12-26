#!/bin/bash
# Test Android first-stage init without attaching disks to the VM.
set -euo pipefail
cd "$(dirname "$0")"
repo=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
ramdisk=../../../out/target/product/gtactivexlwifi/ramdisk.img
cmp "$ramdisk" work/entry/initrd.gz
cd work/entry
entry=$repo/postmarketos/linux7/entry
lib=$PWD/../tablet618/scripts/dtc/libfdt
flags=(--target=aarch64-none-elf -Os -ffreestanding -fno-stack-protector -fno-builtin -mgeneral-regs-only -mstrict-align -fno-pic -ffunction-sections -fdata-sections -I"$entry" -I"$lib")
clang "${flags[@]}" -c "$entry/string.c" "$entry/../handoff.c" "$lib"/{fdt,fdt_ro,fdt_rw,fdt_wip,fdt_addresses}.c
build() {
    local mode=$1
    shift
    clang "${flags[@]}" "$@" -c "entry.S" "prepare.c"
    ld.lld -T layout.ld --gc-sections -o "$mode.elf" entry.o prepare.o string.o handoff.o fdt{,_ro,_rw,_wip,_addresses}.o
    llvm-objcopy -O binary "$mode.elf" "$mode.bin"
}
build android-virt -DVM
build android-disk -DVM -DDISK_TEST
python3 ../../verify.py android-disk.bin
python3 ../../verify.py android-virt.bin
status=0
timeout 30 "$repo/work/usr/bin/qemu-system-aarch64" -machine virt -cpu cortex-a72 -smp 8 -m 1536 -nodefaults -nic none -display none -serial stdio -no-reboot -kernel android-virt.bin >android-virt.log 2>&1 || status=$?
[[ $status == 0 || $status == 124 ]]
grep -m1 'Linux version 6.18.39-gtactivexlwifi' android-virt.log
grep -m1 'init first stage started' android-virt.log
grep -m1 'partition(s) not found after polling timeout: cache, product, system, vbmeta, vendor' android-virt.log
echo "Expected end of diskless test. No Android userspace boot was verified."
