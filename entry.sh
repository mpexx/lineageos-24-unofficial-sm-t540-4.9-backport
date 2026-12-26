#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
repo=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
src=$PWD/work/tablet618
entry=$repo/postmarketos/linux7/entry
lib=$src/scripts/dtc/libfdt
target=$PWD/work/entry
obj=$PWD/work/tablet-obj
probe=0
gki=0
recovery=0
if [[ ${1:-} == --gki-recovery ]]; then
    gki=1
    recovery=1
    target=$PWD/work/recovery-entry
    obj=$PWD/work/reference-obj
    shift
    test "$#" = 1
    test "${T540_DEV:-0}" = 1
elif [[ ${1:-} == --gki-product ]]; then
    gki=1
    target=$PWD/work/gki-entry
    if [[ ${T540_AVB_STAGE:-0} == 1 ]]; then target=$PWD/work/avb-entry; fi
    if [[ ${T540_CHAIN_STAGE:-0} == 1 ]]; then target=$PWD/work/chain-entry; fi
    obj=$PWD/work/reference-obj
    shift
    test "$#" = 1
elif [[ ${1:-} == --gki-ram ]]; then
    gki=1
    probe=3
    target=$PWD/work/gki-ram
    obj=$PWD/work/reference-obj
    shift
    test "$#" = 0
elif [[ ${1:-} == --qsee ]]; then
    probe=1
    target=$PWD/work/qsee
    shift
    if [[ ${1:-} == --lifecycle || ${1:-} == --sessions || ${1:-} == --kmprobe || ${1:-} == --entropy || ${1:-} == --halcheck || ${1:-} == --kmcheck ]]; then
        probe=2
        obj=$PWD/work/qsee/transport/out
        target=$PWD/work/${1#--}
        shift
    fi
    test "$#" = 0
fi
mkdir -p "$target"
if [[ $# == 0 ]]; then
    cat > "$target/manifest" <<EOF2
dir /bin 0755 0 0
dir /dev 0755 0 0
dir /proc 0555 0 0
dir /sys 0555 0 0
nod /dev/console 0600 0 0 c 5 1
nod /dev/null 0666 0 0 c 1 3
file /init $PWD/test-init 0755 0 0
file /bin/busybox $repo/work/minimal/busybox 0755 0 0
EOF2
    if ((probe)); then
        if ((probe == 3)); then
            bash tablet/gki/ram.sh
        elif ((probe == 2)); then
            bash tablet/qsee/transport/module.sh "${target##*/}"
        else
            bash tablet/qsee/module.sh
            echo "file /residency.ko $target/residency/residency.ko 0400 0 0" >>"$target/manifest"
        fi
        if ((probe != 3)); then
            echo "file /qcomtee.ko $target/qcomtee.ko 0400 0 0" >>"$target/manifest"
            echo "file /tee-version $target/tee-version 0500 0 0" >>"$target/manifest"
        fi
        sed '/insmod /d' "$entry/muic-route" >"$target/muic-route"
        sed -i "s|^file /init .*|file /init $PWD/tablet/qsee/init 0755 0 0|" "$target/manifest"
        if ((probe == 3)); then sed -i 's|tablet/qsee/init|tablet/gki/init|' "$target/manifest"; fi
        echo "file /muic-route $target/muic-route 0755 0 0" >>"$target/manifest"
    fi
    "$obj/usr/gen_init_cpio" -t 0 "$target/manifest" | gzip -n -9 > "$target/initrd.gz"
else
    gzip -t "$1"
    cp "$1" "$target/initrd.gz"
fi
if ((gki)); then
    cp ../../../kernel/prebuilts/6.18/arm64/kernel-6.18 "$target/Image"
else
    cp "$obj/arch/arm64/boot/Image" "$target/"
fi
cd "$target"
python3 ../../pad.py
if ((!probe)); then
    bash ../../ack/board.sh
    if ((gki)); then cp ../entry/board.dtb board.dtb; fi
    if [[ ${target##*/} == chain-entry ]]; then
        bash ../../tablet/avb/chain-dt.sh board.dtb
    fi
    if [[ ${T540_DEV:-0} == 1 ]]; then
        test "$gki" = 1
        fdtput -c board.dtb /display@9c000000
        fdtput -t s board.dtb /display@9c000000 compatible samsung,t540-boot-display
        fdtput -t x board.dtb /display@9c000000 reg 0 9c000000 0 8ca000
    fi
fi
# ACK 6.18 has TEXT_OFFSET=0. Preserve the ABL-facing header.
sed -e "/sub x10, x9, #0x80/d" -e "s/and x10, x10,/and x10, x9,/" -e "/add x10, x10, #0x80/d" "$entry/entry.S" >entry.S
cp "$repo/work/stock/r03.dtb" fixture.dtb
fdtput -t x fixture.dtb / qcom,board-id 8 3
fdtput -t x fixture.dtb /memory reg 0 80000000 0 80000000 1 0 0 7e2c0000
# The VM copies RAM geometry only. Keep the hardware DT intact.
fdtput -r fixture.dtb /soc
fdtput -r fixture.dtb /__symbols__
flags=(--target=aarch64-none-elf -Os -ffreestanding -fno-stack-protector -fno-builtin -mgeneral-regs-only -mstrict-align -fno-pic -ffunction-sections -fdata-sections -I"$entry" -I"$lib")
clang "${flags[@]}" -c "$entry/string.c" "$entry/../handoff.c" "$lib"/{fdt,fdt_ro,fdt_rw,fdt_wip,fdt_addresses}.c
build() {
    local mode=$1
    shift
    clang "${flags[@]}" "$@" -c "entry.S" "prepare.c"
    ld.lld -T layout.ld --gc-sections -o "$mode.elf" entry.o prepare.o string.o handoff.o fdt{,_ro,_rw,_wip,_addresses}.o
    llvm-objcopy -O binary "$mode.elf" "$mode.bin"
}
# Keep the bootloader-facing r03 layout. The Android initramfs must fit
# entirely before the relocation window, enforced by the linker and prepare_tree.
# 16 MiB prefix, reserving 2 MiB for the forward relocation and 1.5 MiB for FDT.
sed 's/0x600000/0x1000000/g; s/ASSERT(. <= 0x1000000/ASSERT(. <= 0xe00000/' "$entry/layout.ld" >layout.ld
sed -e 's/0x400000/0xe00000/g' -e 's|rdinit=/init systemd.firstboot=no systemd.unit=t540.target plymouth.enable=0 systemd.gpt_auto=no|rdinit=/init androidboot.veritymode=enforcing androidboot.hardware=gtactivexlwifi androidboot.boot_devices=soc@0/7c4000.mmc enforcing=1 androidboot.selinux=enforcing|g' \
    -e 's@firmware_class.path=/run/fw@firmware_class.path=/vendor/firmware@' "$entry/prepare.c" >prepare.c
python3 ../../tablet/prepare.py
if ((probe)); then bash ../../tablet/qsee/framebuffer.sh "$repo"; fi
if [[ ${T540_SAVE:-0} == 1 ]]; then
    test "$probe" = 3
    bash ../../ack/board.sh
    cp ../entry/board.dtb board.dtb
    sed -i '/const char \*cmd = old/a\    char check[768] = {0}; if (append_avb(check, sizeof(check), cmd, size)) fdt_setprop_empty(out, chosen, "t540,avb-args-valid");' prepare.c
fi
if ((gki)); then
    sed -i 's/console=tty0 /console=ttynull /' prepare.c
    if ((!probe)); then
        sed -i 's|firmware_class.path=/vendor/firmware"|firmware_class.path=/vendor/firmware_mnt/image"|' prepare.c
    fi
fi
if ((recovery)); then
    # Dedicated recovery has a real v1 ramdisk section. Do not duplicate it
    # inside the kernel prefix. Keep the same strict AVB handoff as BOOT.
    sed -i '/^\.incbin "initrd.gz"$/d' entry.S
    python3 -B ../../tablet/recovery/progress.py
    build r03-recovery -DANDROID_BOOT -DRECOVERY_RAMDISK_SIZE="$(stat -c %s initrd.gz)"
    # The loader relocates this image without applying absolute pointers.
    if llvm-readelf -r prepare.o | grep -E "R_AARCH64_ABS(64|32|16)"; then exit 1; fi
    build virt-recovery -DVM -DDISK_TEST -DRECOVERY_RAMDISK_SIZE="$(stat -c %s ../lineage-recovery/virt.gz)"
    exit 0
fi
if [[ $# == 0 ]]; then build r03-lab; else build r03-lab -DANDROID_BOOT; fi
python3 ../../verify.py r03-lab.bin
python3 "$entry/package.py"
if [[ $# == 0 ]]; then
    marker='T540 ANDROID KERNEL PASS'
    if ((probe)); then marker='T540 QSEE RAM TEST PASS'; fi
    if ((probe == 3)); then marker='T540 GKI RAM PASS'; fi
    build virt -DVM
    for offset in 80000 11c000 10c000; do
        python3 ../../verify.py virt.bin "$offset"
        timeout 60 "$repo/work/usr/bin/qemu-system-aarch64" -machine virt -cpu cortex-a72 -smp 8 -m 1536 -nodefaults -nic none -display none -serial stdio -no-reboot -kernel shifted.bin >"virt-$offset.log" 2>&1
        grep "^$marker" "virt-$offset.log"
        grep -q 'reboot: Power down' "virt-$offset.log"
    done
fi
