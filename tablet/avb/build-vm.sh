#!/bin/bash
# Laboratory only. No Samsung bootloader layout, no access to USB or eMMC.
set -euo pipefail
cd "$(dirname "$0")/../.."
source_set=${1:-gki-dev}
target=avb-vm
if [[ $source_set == trace ]]; then target=avb-vm-trace; fi
d=$PWD/work/$target
mkdir -p "$d"
exec 9>"$d/.disk-test.lock"
flock -n 9
bash tablet/avb/build-host.sh
openssl pkey -in work/avb.pem -pubout -out work/avb-lab/public.pem
case "$source_set" in
    gki-dev) (cd work/gki-dev && sha256sum -c ../../reports/SHA256SUMS-development) ;;
    avb-r03-dev) (cd work/avb-r03-dev && sha256sum -c SHA256SUMS) ;;
    trace) ;;
    *) exit 2 ;;
esac
if [[ $source_set == trace ]]; then
    src=$(realpath ../../../out/target/product/gtactivexlwifi)
    python3 tablet/dev/check.py
    cmp tablet/dev/vm-logcat.rc "$src/system/etc/init/t540-vm-logcat.rc"
    avbtool verify_image --key work/avb-lab/public.pem --image "$src/vbmeta.img"
    cp "$src/ramdisk.img" "$d/initrd.gz"
else
    python3 tablet/avb/verify.py "$source_set"
    src=$PWD/work/$source_set
    cp "$src/initrd.gz" "$d/"
fi
cp --reflink=auto "$src"/{system.img,vendor.img,product.img} "$d/"
ref=$(realpath ../../../kernel/prebuilts/6.18/arm64)
(cd "$ref" && sha256sum -c -) <tablet/avb/virtio.sha256
bash tablet/gki/vm-initrd.sh "$target"
cd "$d"
mkbootimg --header_version 1 --pagesize 4096 --os_version 17.0.0 --board T540-VM-ONLY \
    --kernel "$ref/kernel-6.18" --ramdisk virt.gz --output boot.img
sign=(--algorithm SHA256_RSA4096 --key ../avb.pem)
avbtool add_hash_footer "${sign[@]}" --partition_name boot --partition_size 67108864 --image boot.img
# Fixed simulated version counter, not a value read from any device.
avbtool make_vbmeta_image "${sign[@]}" --rollback_index 1796083200 --padding_size 131072 \
    --prop t540.vm_only:1 --include_descriptors_from_image boot.img \
    --include_descriptors_from_image system.img --include_descriptors_from_image vendor.img \
    --include_descriptors_from_image product.img --output vbmeta.img
avbtool info_image --image vbmeta.img >vbmeta.txt
python3 ../../tablet/avb/verify.py "$target"
# Check that the VM only replaced the boot payload and top-level metadata.
for part in system vendor product; do cmp "$src/$part.img" "$part.img"; done
sha256sum "$src/vbmeta.img" >source.sha256
sha256sum boot.img vbmeta.img system.img vendor.img product.img virt.gz >SHA256SUMS
