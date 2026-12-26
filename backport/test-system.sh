#!/bin/bash
# Userspace smoke test ONLY. The 4.9 hardware kernel requires a real SM-T540.
set -euo pipefail
cd "$(dirname "$0")/.."
qemu=$(realpath ../../../../sm-t540-linux/work/usr/bin/qemu-system-aarch64)
ref=$(realpath ../../../kernel/prebuilts/6.18/arm64/kernel-6.18)
cd work/los-system49
case "${1:-}" in
    '') variant=. ;;
    --system05) variant=system05 ;;
    --system08) variant=system08 ;;
    --system09) variant=system09 ;;
    --system11) variant=system11 ;;
    --system12) variant=system12 ;;
    *) exit 2 ;;
esac
check=$(realpath ../../tablet/check-log.py)
exec 8>.vm.lock
flock -n 8
sha256sum -c SHA256SUMS
if [[ $variant != . ]]; then
    (cd "$variant" && sha256sum -c SHA256SUMS)
fi
base=$PWD
cd "$variant"
tmp=$(mktemp -d ./vm.XXXXXXXX)
trap 'rm -f "$tmp"/{gpt,disk,raw,display.dtb}; rmdir "$tmp"' EXIT
disk=$tmp/disk
export TMPDIR="$(realpath "$tmp")"
echo 'label: gpt' >"$tmp/gpt"
for spec in system:9633792 vendor:1835008 product:1228800 cache:819200 userdata:12582912; do
    echo "size=${spec#*:}, name=${spec%:*}" >>"$tmp/gpt"
done
truncate -s 14G "$disk"
sfdisk --no-reread --no-tell-kernel "$disk" <"$tmp/gpt"
for name in system vendor product cache userdata; do
    read -r start size < <(sfdisk --json "$disk" | python3 -c 'import json,sys; p,=[p for p in json.load(sys.stdin)["partitiontable"]["partitions"] if p["name"]==sys.argv[1]]; print(p["start"],p["size"])' "$name")
    case "$name" in
      system|product) simg2img "$base/$name.img" "$tmp/raw" ;;
      vendor) simg2img vendor.img "$tmp/raw" ;;
      cache|userdata)
        truncate -s 0 "$tmp/raw"
        truncate -s "$((size*512))" "$tmp/raw"
        features=^orphan_file,^metadata_csum_seed
        if [[ $name == userdata ]]; then features+=,encrypt,quota,project; fi
        mkfs.ext4 -q -F -b 4096 -L "$name" -O "$features" "$tmp/raw" ;;
    esac
    test "$(stat -c %s "$tmp/raw")" = "$((size*512))"
    dumpe2fs -h "$tmp/raw" 2>/dev/null | grep 'Filesystem features'
    dd if="$tmp/raw" of="$disk" bs=1M seek="$((start*512))" oflag=seek_bytes conv=notrunc,sparse status=none
done
bash "$base/../../tablet/dev/virt-display.sh" "$tmp/display.dtb" "$qemu"
args='printk.devkmsg=on loglevel=8 console=ttyAMA0 rdinit=/init enforcing=1 androidboot.hardware=qcom androidboot.boot_devices=any androidboot.vm_console=1 panic=1'
: >disk.log
: >display.raw
monitor() {
    for ((i=0;i<120;i++)); do
        sleep 5
        if grep -Fq 'processing action (sys.boot_completed=1' disk.log; then
            for ((j=0;j<12;j++)); do
                echo "sendkey shift"
                sleep 10
                echo "pmemsave 0x9c000000 0x8ca000 display.raw"
                sleep 2
                if python3 -c 'from pathlib import Path; f=Path("display.raw").read_bytes(); exit(len(f)!=9216000 or len(set(f[1::4]))<4)'; then
                    break
                fi
            done
            break
        fi
    done
    echo quit
}
timeout -k 5 765 "$qemu" -machine virt -cpu cortex-a72 -smp 8 -m 3072 -nodefaults -nic none -display none -serial file:disk.log -no-reboot \
    -kernel "$ref" -initrd virt.gz -dtb "$tmp/display.dtb" -monitor stdio -device qemu-xhci -device usb-kbd -device usb-tablet -append "$args" \
    -drive "if=none,file=$disk,format=raw,id=disk0,snapshot=on" -device virtio-blk-pci,drive=disk0 < <(monitor) >monitor.log 2>&1
grep -F 'processing action (sys.boot_completed=1' disk.log
python3 "$check" disk.log dev
