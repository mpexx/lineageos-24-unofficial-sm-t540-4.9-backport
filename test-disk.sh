#!/bin/bash
# Attach only a temporary virtual disk with copies of this build's partitions.
set -euo pipefail
cd "$(dirname "$0")"
repo=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
entry=../entry
kernel=(-kernel ../entry/android-disk.bin)
bus=virtio-blk-device
signed=0
chain=0
if [[ ${1:-} == signed-chain ]]; then chain=1; set -- signed-dev; fi
ui=${T540_VM_UI:-0}
[[ $ui == 0 || ( $ui == 1 && ${1:-} == signed-dev ) ]] || exit 2
case ${1:-tablet} in
    signed-dev|signed-trace)
        signed=1
        if [[ $1 == signed-trace ]]; then cd work/avb-vm-trace; else cd work/avb-vm; fi
        kernel=(-kernel verified/kernel -initrd verified/ramdisk)
        bus=virtio-blk-pci
        set -- dev
        ;;
    gki|dev)
        ref=$(realpath ../../../kernel/prebuilts/6.18/arm64)
        bash tablet/gki/vm-initrd.sh "$1"
        if [[ $1 == dev ]]; then cd work/gki-dev; else cd work/gki-android; fi
        entry=../gki-entry
        kernel=(-kernel "$ref/kernel-6.18" -initrd virt.gz)
        bus=virtio-blk-pci
        ;;
    tablet) cd work/android ;;
    storage) cd work/storage-test ;;
    *) exit 2 ;;
esac
# Hold the lock in QEMU as well so an interrupted shell cannot leave a second writer.
exec 9>.disk-test.lock
flock -n 9 || { echo "A disk test is already running" >&2; exit 1; }
if ((!signed)); then cmp initrd.gz "$entry/initrd.gz"; fi
sha256sum -c SHA256SUMS
python3 ../../tablet/keymint/verify-vendor.py "work/${PWD##*/}"
if ((signed)); then
    # Consume only size and digest from the strict host verification.
    if ((chain)); then
        exec 8>../lineage-recovery/.lock
        flock -n 8
        python3 -B ../../tablet/avb/test-chain.py --vm
        read -r bytes digest < ../recovery-vm-layout/chain-vm.txt
    else
        read -r bytes digest < <(python3 ../../tablet/avb/verify.py "${PWD##*/}")
    fi
    [[ $bytes =~ ^[0-9]+$ && $digest =~ ^[a-f0-9]{64}$ ]]
else
    avbtool verify_image --image vbmeta.img --key ../avb.pem
fi
tmp=$(mktemp -d ./vm.XXXXXXXX)
trap 'rm -f "$tmp"/{gpt,raw,disk,firmware}; rmdir "$tmp"' EXIT
disk=$tmp/disk
export TMPDIR="$(realpath "$tmp")"
echo 'label: gpt' >"$tmp/gpt"
for spec in system:9633792 vendor:1835008 product:1228800 vbmeta:256 boot:131072 cache:819200 userdata:12582912 apnhlos:196608; do
    echo "size=${spec#*:}, name=${spec%:*}" >>"$tmp/gpt"
done
extra=()
if ((chain)); then
    echo 'size=142080, name=recovery' >>"$tmp/gpt"
    extra=(recovery)
fi
truncate -s 14G "$disk"
sfdisk --no-reread --no-tell-kernel "$disk" <"$tmp/gpt"
for name in system vendor product vbmeta boot apnhlos "${extra[@]}"; do
    read -r start size < <(sfdisk --json "$disk" | python3 -c 'import json,sys; p,=[p for p in json.load(sys.stdin)["partitiontable"]["partitions"] if p["name"]==sys.argv[1]]; print(p["start"],p["size"])' "$name")
    case "$name" in
      system|vendor|product) simg2img "$name.img" "$tmp/raw" ;;
      recovery) cp ../recovery-vm-layout/recovery.img "$tmp/raw" ;;
      vbmeta)
          if ((chain)); then cp ../recovery-vm-layout/chain-vm.img "$tmp/raw"
          else cp vbmeta.img "$tmp/raw"; fi ;;
      apnhlos)
          python3 ../../tablet/qsee/firmware.py "$repo/work/stock" "$tmp/firmware"
          test "$(stat -c %s "$tmp/firmware")" -le "$((size*512))"
          mv "$tmp/firmware" "$tmp/raw"
          truncate -s "$((size*512))" "$tmp/raw" ;;
      *) cp "$name.img" "$tmp/raw" ;;
    esac
    test "$(stat -c %s "$tmp/raw")" = "$((size*512))"
    dd if="$tmp/raw" of="$disk" bs=1M seek="$((start*512))" oflag=seek_bytes conv=notrunc,sparse status=none
done
# Only initialize filesystems inside the newly created disk. Never use a host block device.
test -f "$disk" && test ! -L "$disk"
for name in cache userdata; do
    read -r start size < <(sfdisk --json "$disk" | python3 -c 'import json,sys; p,=[p for p in json.load(sys.stdin)["partitiontable"]["partitions"] if p["name"]==sys.argv[1]]; print(p["start"],p["size"])' "$name")
    opts=()
    if [[ $name == userdata ]]; then opts=(-O encrypt,quota,project); fi
    mkfs.ext4 -q -F -b 4096 -L "$name" "${opts[@]}" -E offset=$((start*512)) "$disk" "$((size/8))"
done
if ((!signed)); then
    digest=$(avbtool calculate_vbmeta_digest --image vbmeta.img --hash_algorithm sha256)
    bytes=$(python3 -c 'import struct; print(256+sum(struct.unpack_from(">QQ",open("vbmeta.img","rb").read(32),12)))')
fi
args="androidboot.vbmeta.size=$bytes androidboot.vbmeta.digest=$digest androidboot.vbmeta.hash_alg=sha256"
probe() {
    if [[ ${1:-tablet} == dev ]]; then
        for ((i=0; i<48; i++)); do
            sleep 10
            if grep -Fq 'processing action (sys.boot_completed=1' disk.log; then
                # Give the first launcher or setup activity time to draw in TCG.
                for ((j=0; j<12; j++)); do
                    echo "sendkey shift"
                    sleep 10
                    echo "pmemsave 0x9c000000 0x8ca000 display.raw"
                    sleep 1
                    if python3 -c 'from pathlib import Path; import sys; f=Path("display.raw").read_bytes(); sys.exit(len(f)!=9216000 or len(set(f[1::4]))<4)'; then
                        if ((ui)); then
                            # The QEMU USB tablet does not provide usable taps here.
                            # Advance keyboard focus and confirm the actual Start button.
                            sleep 12
                            echo "pmemsave 0x9c000000 0x8ca000 display.raw"
                            sleep 1
                            for key in shift-tab tab tab tab tab tab; do
                                echo "sendkey $key"
                                sleep 4
                                echo "pmemsave 0x9c000000 0x8ca000 focus.raw"
                                sleep 1
                                if python3 ../../tablet/dev/check-ui.py --focused; then
                                    echo "sendkey ret"
                                    break
                                fi
                            done
                            for ((k=0; k<3; k++)); do
                                sleep 10
                                echo "sendkey shift"
                            done
                            echo "pmemsave 0x9c000000 0x8ca000 after-start.raw"
                            sleep 1
                        fi
                        break
                    fi
                done
                break
            fi
            echo "pmemsave 0x9c000000 0x8ca000 display.raw"
        done
        echo quit
        return
    fi
    [[ ${1:-tablet} == storage ]] || return 0
    sleep 42
    echo
    echo 'echo T540_CHECK $(getenforce) $(getprop init.svc.keystore2)'
    echo 'service check android.system.keystore2.IKeystoreService/default'
    echo 'getprop sys.boot_completed'
}
if [[ ${1:-tablet} == gki || ${1:-tablet} == dev ]]; then
    args="printk.devkmsg=on loglevel=8 console=ttyAMA0 rdinit=/init enforcing=1 androidboot.veritymode=enforcing androidboot.hardware=gtactivexlwifi androidboot.boot_devices=any androidboot.vm_console=1 panic=1 $args"
fi
serial=(-serial stdio)
limit=65
if [[ ${1:-tablet} == dev ]]; then
    bash ../../tablet/dev/virt-display.sh "$tmp/display.dtb" "$repo/work/usr/bin/qemu-system-aarch64"
    if ((chain)); then bash ../../tablet/avb/chain-dt.sh "$tmp/display.dtb"; fi
    kernel+=(-dtb "$tmp/display.dtb" -monitor stdio -device qemu-xhci -device usb-kbd -device usb-tablet)
    serial=(-serial file:disk.log)
    : >display.raw
    if ((ui)); then : >after-start.raw; : >focus.raw; fi
    trap 'rm -f "$tmp"/{gpt,raw,disk,firmware,display.dtb}; rmdir "$tmp"' EXIT
    limit=$((620 + 80*ui))
fi
output=disk.log
if [[ ${1:-tablet} == dev ]]; then output=monitor.log; fi
status=0
timeout -k 5 "$limit" "$repo/work/usr/bin/qemu-system-aarch64" -machine virt -cpu cortex-a72 -smp 8 -m 3072 -nodefaults -nic none -display none "${serial[@]}" -no-reboot \
    "${kernel[@]}" -append "$args" \
    -drive "if=none,file=$disk,format=raw,id=disk0,snapshot=on" -device "$bus,drive=disk0" < <(probe "${1:-tablet}") >"$output" 2>&1 || status=$?
[[ $status == 0 || $status == 124 ]]
grep -E 'init second stage started|__mount.*(/data|/metadata|/vendor/firmware_mnt)|keystore2.*(pid|exited)|cryptfs .*exited' disk.log | tail -16
if ((signed)); then
    meta=vbmeta.img
    if ((chain)); then meta=../recovery-vm-layout/chain-vm.img; fi
    python3 ../../tablet/avb/check-runtime.py "$bytes" "$digest" "$meta"
fi
python3 ../../tablet/check-log.py disk.log "${1:-tablet}"
if ((ui)); then
    [[ $status == 0 ]]
    python3 ../../tablet/dev/check-ui.py
fi
