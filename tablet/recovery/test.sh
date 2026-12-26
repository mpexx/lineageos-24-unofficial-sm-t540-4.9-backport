#!/bin/bash
# Exercise Lineage Recovery on a disposable disk, with no host USB passthrough.
set -euo pipefail
cd "$(dirname "$0")/../.."
d=$PWD/work/lineage-recovery
q=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}/work/usr/bin/qemu-system-aarch64")
ref=$(realpath ../../../kernel/prebuilts/6.18/arm64/kernel-6.18)
exec 9>"$d/.lock"
flock -n 9
(cd "$d" && sha256sum -c SHA256SUMS && avbtool verify_image --image VM-ONLY/recovery.img --key ../avb.pem)
modules=49
append='console=ttyAMA0 rdinit=/init printk.devkmsg=on enforcing=1 androidboot.selinux=enforcing androidboot.hardware=gtactivexlwifi androidboot.boot_devices=any panic=1'
ramdisk=virt.gz
case ${1:-direct} in
    direct) bash tablet/gki/vm-initrd.sh recovery ;;
    layout|chain)
        if [[ $1 == layout ]]; then
            bash tablet/recovery/loopback.sh
            bash tablet/gki/vm-initrd.sh recovery-loopback
            bash tablet/avb/build-host.sh
            T540_DEV=1 bash entry.sh --gki-recovery "$d/initrd.gz"
            python3 -B tablet/recovery/layout.py
        else
            bash tablet/avb/build-host.sh
            python3 -B tablet/recovery/test-layout.py
            python3 -B tablet/avb/test-chain.py --vm
        fi
        modules=50
        d=$PWD/work/recovery-vm-layout
        ref=$d/verified/entry.bin
        ramdisk=verified/ramdisk
        metadata=$d/verified/avb.txt
        if [[ $1 == chain ]]; then metadata=$d/chain-vm.txt; fi
        read -r bytes digest < "$metadata"
        [[ $bytes =~ ^[0-9]+$ && $digest =~ ^[0-9a-f]{64}$ ]]
        append="androidboot.vbmeta.size=$bytes androidboot.vbmeta.hash_alg=sha256 androidboot.vbmeta.digest=$digest"
        ;;
    *) exit 2 ;;
esac
bash tablet/dev/virt-display.sh "$d/virt.dtb" "$q"
cd "$d"
tmp=$(mktemp -d "$PWD/disk.XXXXXXXX")
trap 'rm -f "$tmp/storage"; rmdir "$tmp"' EXIT
export TMPDIR=$tmp
truncate -s 14G "$tmp/storage"
sfdisk --no-reread --no-tell-kernel "$tmp/storage" <<GPT
label: gpt
size=4096, name=misc
size=256, name=vbmeta
size=131072, name=boot
size=142080, name=recovery
size=9633792, name=system
size=1835008, name=vendor
size=1228800, name=product
size=819200, name=cache
size=12582912, name=userdata
GPT
if [[ ${1:-direct} == chain ]]; then
    for part in vbmeta recovery boot; do
        img=$part.img
        if [[ $part == vbmeta ]]; then img=chain-vm.img; fi
        if [[ $part == boot ]]; then img=../avb-vm/boot.img; fi
        read -r start sectors < <(sfdisk --json "$tmp/storage" | python3 -c '
import json,sys
p, = [p for p in json.load(sys.stdin)["partitiontable"]["partitions"] if p["name"] == sys.argv[1]]
print(p["start"], p["size"])' "$part")
        test "$(stat -c %s "$img")" = "$((sectors * 512))"
        dd if="$img" of="$tmp/storage" bs=512 seek="$start" conv=notrunc status=none
    done
fi
: >display.raw
: >selected.raw
: >recovery.log
if [[ $modules == 50 ]]; then
    : >apply.raw
    : >sideload.raw
fi
monitor() {
    for ((i=0; i<130; i++)); do
        if grep -Fq 'recovery: Clearing BCB' recovery.log; then break; fi
        sleep 1
    done
    sleep 5
    echo 'pmemsave 0x9c000000 0x8ca000 display.raw'
    sleep 1
    echo 'sendkey down'
    sleep 5
    echo 'pmemsave 0x9c000000 0x8ca000 selected.raw'
    if [[ $modules == 50 ]]; then
        sleep 1
        echo 'sendkey ret'
        sleep 6
        echo 'pmemsave 0x9c000000 0x8ca000 apply.raw'
        sleep 1
        echo 'sendkey ret'
        sleep 12
        echo 'pmemsave 0x9c000000 0x8ca000 sideload.raw'
    fi
    sleep 1
    echo quit
}
timeout 185 "$q" -machine virt -cpu cortex-a72 -smp 8 -m 3072 -nodefaults -nic none \
    -display none -serial file:recovery.log -no-reboot -kernel "$ref" -dtb virt.dtb \
    -initrd "$ramdisk" -monitor stdio -device qemu-xhci -device usb-kbd -device usb-tablet \
    -append "$append" \
    -drive "if=none,file=$tmp/storage,format=raw,id=disk0,snapshot=on" -device virtio-blk-pci,drive=disk0 \
    < <(monitor) >monitor.log 2>&1
grep -F "Loaded $modules modules" recovery.log
if [[ $modules == 50 ]]; then
    grep -F 'Kernel command line:' recovery.log | grep -F "androidboot.vbmeta.digest=$digest" | grep -F "androidboot.vbmeta.size=$bytes"
    grep -F 'Loaded kernel module /lib/modules/dummy_hcd.ko' recovery.log
    grep -F 'processing action (sys.usb.config=sideload' recovery.log | grep -F 'sys.usb.configfs=1' | grep -F 'sys.usb.ffs.ready=1'
    grep -F 'using dummy_hcd' recovery.log
    grep -F 'New USB device found, idVendor=18d1, idProduct=d001' recovery.log
    if grep -E 'mount functionfs .*failed|fs-functionfs|mount configfs .*failed' recovery.log; then exit 1; fi
fi
grep -F 'First display update' recovery.log
grep -F "started service 'recovery' has pid" recovery.log
if grep -E "Kernel panic|permissive=1|Service 'recovery' .* (received|exited)" recovery.log; then exit 1; fi
# In the en-US layout, sample the blank right side of the first two rows.
python3 - <<'PY'
from pathlib import Path

def rows(name):
    data = Path(name).read_bytes()
    if len(data) != 1200 * 1920 * 4:
        raise SystemExit("Incomplete framebuffer")
    return [data[i:i+3] for i in (4 * (1200 * y + 900) for y in (360, 430))]

before = rows("display.raw")
if before[0] == before[1] or rows("selected.raw") != before[::-1]:
    raise SystemExit("Menu highlight did not move to Apply update")
print("PASS: navigation from Reboot system now to Apply update")
PY
