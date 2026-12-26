#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Separate r03 development fixture. No device I/O.
set -euo pipefail
cd "$(dirname "$0")/../.."
d=work/chain-r03-dev
src=work/avb-r03-dev
out=../../../out/target/product/gtactivexlwifi
mkdir -p "$d"
exec 9>"$d/.lock"
flock -n 9
bash tablet/avb/build-host.sh
python3 -B tablet/recovery/test-layout.py
python3 -B tablet/avb/verify.py avb-r03-dev
cmp "$out/ramdisk.img" "$src/initrd.gz"
grep -Fxq 'ro.product.system.name=lineage_gtactivexlwifi_dev' "$out/system/build.prop"
export T540_CHAIN_STAGE=1 T540_DEV=1
bash entry.sh --gki-product "$out/ramdisk.img"
python3 -B pack.py
cmp work/chain-entry/initrd.gz "$src/initrd.gz"
test "$(fdtget work/chain-entry/board.dtb /firmware/android/vbmeta parts)" = vbmeta,recovery
for p in system vendor product; do
    cmp "$out/$p.img" "$src/$p.img"
    cp --reflink=auto "$src/$p.img" "$d/"
done
cp "$src/initrd.gz" "$d/"
cp work/recovery-r03-layout/recovery.img "$d/"
bash tablet/avb/assemble.sh "$out/vbmeta.img" "$d"
cd "$d"
mv vbmeta.img standalone.img
avbtool extract_public_key --key ../avb-lab/public.pem --output root.pub
index=$(avbtool info_image --image standalone.img | awk '/^Rollback Index:/ {print $NF}')
avbtool make_vbmeta_image --algorithm SHA256_RSA4096 --key ../avb.pem \
    --rollback_index "$index" --include_descriptors_from_image standalone.img \
    --chain_partition recovery:6:root.pub --padding_size 131072 --output vbmeta.img
avbtool verify_image --key ../avb-lab/public.pem --image vbmeta.img \
    --expected_chain_partition recovery:6:root.pub --follow_chain_partitions
avbtool info_image --image vbmeta.img >vbmeta.txt
grep -Eq '^Flags: +0$' vbmeta.txt
boot=$(../avb-lab/verify-slot root.pub "$index" chain-boot)
rescue=$(../avb-lab/verify-slot root.pub "$index" chain-recovery)
test "$boot" = "$rescue"
test "${boot##* }" = "$(avbtool calculate_vbmeta_digest --image vbmeta.img --hash_algorithm sha256)"
sha256sum boot.img recovery.img vbmeta.img system.img vendor.img product.img >SHA256SUMS
echo "PASS signed chained r03 development set, matching libavb handoffs"
