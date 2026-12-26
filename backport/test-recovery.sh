#!/bin/bash
# Userspace test only. Emulated ARM64, no physical USB and no host block devices.
set -euo pipefail
cd "$(dirname "$0")/.."
d=$PWD/work/losrec49
if [[ ${1:-} == system35 ]]; then d=$PWD/work/losrec35; fi
extra=()
if [[ ${1:-} == system@(35[bcdefg]|-release) ]]; then
    d=$PWD/work/losrec${1#system}
    extra=(-drive file=misc.raw,format=raw,if=none,id=misc -device virtio-blk-pci,drive=misc)
fi
if [[ ${1:-} == system@(35[defg]|-release) ]]; then
    extra+=(-drive file=data.raw,format=raw,if=none,id=data -device virtio-blk-pci,drive=data)
fi
if [[ ${1:-} == system@(35[efg]|-release) ]]; then
    extra+=(-drive file=metadata.raw,format=raw,if=none,id=metadata -device virtio-blk-pci,drive=metadata)
fi
q=$(realpath ../../../../sm-t540-linux/work/usr/bin/qemu-system-aarch64)
ref=$(realpath ../../../kernel/prebuilts/6.18/arm64/kernel-6.18)
exec 9>"$d/.vm.lock"
flock -n 9
bash tablet/dev/virt-display.sh "$d/virt.dtb" "$q"
cd "$d"
if [[ $d == */losrec@(35[defg]|-release) ]]; then
    test ! -L data.raw
    truncate -s 0 data.raw
    truncate -s $((107327454*512)) data.raw
    mkfs.ext4 -q -F -L BEFORE data.raw
    debugfs -w -R 'mkdir /old-data' data.raw
fi
if [[ $d == */losrec@(35[efg]|-release) ]]; then
    test ! -L metadata.raw
    truncate -s 0 metadata.raw
    truncate -s 400M metadata.raw
    mkfs.ext4 -q -F -L STOCK metadata.raw
    debugfs -w -R 'mkdir /old-cache' metadata.raw
    debugfs -w -R 'ea_set / security.selinux u:object_r:cache_file:s0' metadata.raw
    sha256sum metadata.raw >before.sha256
fi
python3 - <<'LOOP'
from pathlib import Path
import gzip, hashlib
if Path.cwd().name in ('losrec35b','losrec35c','losrec35d','losrec35e','losrec35f','losrec35g','losrec-release'):
    disk=bytearray(4*1024*1024)
    disk[32:36]=b'TEST'
    disk[2048:4096]=b'V'*2048
    Path('misc.raw').write_bytes(disk)
old = Path('../lineage-recovery/initrd.gz').read_bytes()
virt = Path('../lineage-recovery/virt.gz').read_bytes()
if not virt.startswith(old) or hashlib.sha256(virt).hexdigest() != '97c50432715dede9da7d467528f8b6d4b00cd4670b22cfed20f5113ac05a60a0':
    raise ValueError('Need the verified recovery-loopback VM modules')
extra = virt[len(old):]
if b'dummy_hcd.ko' not in gzip.decompress(extra):
    raise ValueError('USB loopback missing')
Path('vm-loop.gz').write_bytes(Path('vm-only.gz').read_bytes()+extra)
LOOP
: >display.raw
: >selected.raw
: >recovery.log
monitor() {
    for ((i=0;i<75;i++)); do
        if grep -Fq 'First display update' recovery.log; then break; fi
        sleep 1
    done
    sleep 10
    if [[ $d == */losrec@(35[bcdefg]|-release) ]]; then cp misc.raw menu-misc.raw; fi
    if [[ $d == */losrec@(35[defg]|-release) && ${WIPE_TEST:-0} == 1 ]]; then
        for key in down down ret ret down ret; do echo "sendkey $key";sleep 2;done
        sleep 15
        echo 'pmemsave 0x9c000000 0x8ca000 display.raw'
        sleep 1
        echo quit
        return
    fi
    echo 'pmemsave 0x9c000000 0x8ca000 display.raw'
    sleep 1
    echo 'sendkey down'
    sleep 5
    echo 'pmemsave 0x9c000000 0x8ca000 selected.raw'
    sleep 1
    echo 'sendkey ret'
    sleep 6
    echo 'sendkey ret'
    sleep 12
    echo quit
}
timeout 140 "$q" -machine virt -cpu cortex-a72 -smp 8 -m 3072 -nodefaults -nic none \
 -display none -serial file:recovery.log -no-reboot -kernel "$ref" -dtb virt.dtb \
 "${extra[@]}" -initrd vm-loop.gz -monitor stdio -device qemu-xhci -device usb-kbd -device usb-tablet \
 -append 'console=ttyAMA0 rdinit=/init printk.devkmsg=on enforcing=1 androidboot.selinux=enforcing androidboot.hardware=qcom androidboot.boot_devices=any panic=1' \
 < <(monitor) >monitor.log 2>&1
grep -F 'First display update' recovery.log
grep -F "started service 'recovery' has pid" recovery.log
if grep -E "Kernel panic|permissive=1|Service 'recovery' .* (received|exited)" recovery.log; then exit 1; fi
if [[ $d == */losrec@(35[defg]|-release) && ${WIPE_TEST:-0} == 1 ]]; then
    if [[ $d == */losrec@(35[efg]|-release) ]]; then
        e2fsck -fn metadata.raw
        debugfs -R 'stat /old-cache' metadata.raw 2>&1 |grep -F 'File not found'
        debugfs -R 'stat /' metadata.raw >metadata.stat
        grep 'Inode: 2' metadata.stat
        if grep -Fq 'cache_file' metadata.stat; then exit 1; fi
        echo 'PASS stock CACHE reset as metadata'
    fi
    e2fsck -fn data.raw
    dumpe2fs -h data.raw >fs.info
    grep 'Filesystem features' fs.info
    for f in encrypt quota project;do grep 'Filesystem features' fs.info |grep -qw "$f";done
    grep -Eq '^Block count: +13415931$' fs.info
    debugfs -R 'stat /old-data' data.raw 2>&1 |grep -F 'File not found'
    cmp -i 2048 menu-misc.raw misc.raw
    echo 'PASS factory reset, ext4 and adjacent MISC fields'
    exit 0
fi
python3 - <<'PY'
from pathlib import Path
rotated = Path.cwd().name in ('losrec35b','losrec35c','losrec35d','losrec35e','losrec35f','losrec35g','losrec-release')
if rotated:
    menu=Path('menu-misc.raw').read_bytes()
    raw=Path('misc.raw').read_bytes()
    if menu[:2048] != bytes(2048) or menu[2048:4096] != b'V'*2048 or menu[2048:] != raw[2048:]:
        raise SystemExit('BCB or vendor sentinel mismatch')
    if not raw.startswith(b'boot-recovery\0') or b'--reason=update_in_progress' not in raw[:2048]:
        raise SystemExit('Missing update BCB')
    print('PASS: BCB cleared then marked for update, adjacent vendor bytes intact')
def rows(name):
    data = Path(name).read_bytes()
    if len(data) != 1200 * 1920 * 4:
        raise SystemExit('Incomplete display capture')
    if rotated:
        return [data[i:i+3] for i in (len(data)-4*(1200*y+901) for y in (360,430))]
    return [data[i:i+3] for i in (4*(1200*y+900) for y in (360,430))]
before = rows('display.raw')
if before[0] == before[1] or rows('selected.raw') != before[::-1]:
    raise SystemExit('Menu selection did not move')
print('PASS: first two recovery menu entries exchanged highlight')
PY

grep -F 'processing action (sys.usb.config=sideload' recovery.log | grep -F 'sys.usb.configfs=1' | grep -F 'sys.usb.ffs.ready=1'
grep -F 'using dummy_hcd' recovery.log
grep -F 'New USB device found, idVendor=18d1, idProduct=d001' recovery.log
if grep -E 'mount functionfs .*failed|mount configfs .*failed' recovery.log; then exit 1; fi

if [[ $d == */losrec@(35[efg]|-release) ]]; then sha256sum -c before.sha256; fi
