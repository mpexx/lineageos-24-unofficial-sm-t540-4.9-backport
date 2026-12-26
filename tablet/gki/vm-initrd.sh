#!/bin/bash
# Add Google virtio PCI storage drivers to a disposable VM ramdisk only.
set -euo pipefail
cd "$(dirname "$0")/../.."
ref=$(realpath ../../../kernel/prebuilts/6.18/arm64)
d=$PWD/work/gki-android
if [[ ${1:-} == recovery || ${1:-} == recovery-loopback ]]; then d=$PWD/work/lineage-recovery; fi
if [[ ${1:-} == dev ]]; then d=$PWD/work/gki-dev; fi
case ${1:-} in
    signed-dev|avb-vm) d=$PWD/work/avb-vm ;;
    avb-vm-trace) d=$PWD/work/avb-vm-trace ;;
esac
tmp=$(mktemp -d "$d/virt.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
mkdir -p lib/modules
load=modules.load
if [[ ${1:-} == recovery || ${1:-} == recovery-loopback ]]; then load=modules.load.recovery; fi
for list in modules.dep "$load"; do
    gzip -dc "$d/initrd.gz" | cpio --quiet -i --to-stdout "lib/modules/$list" >"lib/modules/$list"
    test -s "lib/modules/$list"
done
for ko in virtio_pci_modern_dev virtio_pci_legacy_dev virtio_pci virtio_blk; do
    cp "$ref/$ko.ko" lib/modules/
    echo "$ko.ko" >>"lib/modules/$load"
    {
        printf '/lib/modules/%s.ko:' "$ko"
        for dep in $(modinfo -F depends "$ref/$ko.ko" | tr , ' '); do
            test -s "lib/modules/$dep.ko"
            printf ' /lib/modules/%s.ko' "$dep"
        done
        echo
    } >>lib/modules/modules.dep
done
if [[ ${1:-} == recovery-loopback ]]; then
    cp "$d/../avb-lab/usb-loop/dummy_hcd.ko" lib/modules/
    echo dummy_hcd.ko >>"lib/modules/$load"
    echo '/lib/modules/dummy_hcd.ko:' >>lib/modules/modules.dep
fi
# Each gzip member is a separate newc archive. Keep device init and fstab intact.
cp "$d/initrd.gz" "$d/virt.gz"
find lib/modules -type f | LC_ALL=C sort | cpio --quiet -o -H newc --owner=0:0 | gzip -n >>"$d/virt.gz"
