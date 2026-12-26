#!/bin/bash
# Keep QEMU boot payloads independent of the r03 bootloader wrapper.
set -euo pipefail
cd "$(dirname "$0")/.."
out=../../../out/target/product/gtactivexlwifi
dir=work/vm/images
mkdir -p "$dir"
cp --reflink=auto work/obj618/arch/arm64/boot/Image "$dir/Image"
cp "$out/ramdisk.img" "$dir/initrd.gz"
mkbootimg --header_version 4 --kernel "$dir/Image" --ramdisk "$dir/initrd.gz" --output "$dir/boot.img"
avbtool add_hash_footer --partition_name boot --partition_size 67108864 \
    --algorithm SHA256_RSA4096 --key work/avb.pem --image "$dir/boot.img"
T540_VM_BUILD=1 ./images.sh
cd "$dir"
sha256sum Image initrd.gz >>SHA256SUMS
sha256sum -c SHA256SUMS
