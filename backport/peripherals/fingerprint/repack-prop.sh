#!/bin/bash
# Single property update for a system34c build started before the T540 CWJ1 comparison.
set -euo pipefail
d=$(realpath "$(dirname "$0")/../../..")
cd "$d/../../.."
prod=out/target/product/gtactivexlwifi
meta=$prod/obj/PACKAGING/vendor_intermediates
out=$d/work/los-system49/system34c
test ! -f "$out/flash.log"
(cd "$prod";sha256sum --status -c "$out/built.sha256")
(cd "$out";sha256sum --status -c built.sha256)
grep -qx 'ro.hardware.keystore=mdfpp' "$d/work/los-system49/device_samsung_gts4lv-common/vendor.prop"
if grep -qx 'ro.hardware.keystore=mdfpp' "$prod/vendor/build.prop"; then exit 0; fi
if grep -q '^ro.hardware.keystore=' "$prod/vendor/build.prop"; then exit 1; fi
grep -qx 'ro.hardware.gatekeeper=mdfpp' "$prod/vendor/build.prop"
tmp=$(mktemp -d "$out/prop.XXXXXX")
cp -a --reflink=auto "$prod/vendor" "$tmp/vendor"
sed -i '/^ro.hardware.gatekeeper=mdfpp$/a ro.hardware.keystore=mdfpp' "$tmp/vendor/build.prop"
export PATH="$PWD/out/host/linux-x86/bin:$PATH"
build_image --input-directory-filter-file "$meta/file_list.txt" "$tmp/vendor" "$meta/vendor_image_info.txt" "$tmp/vendor.img" "$prod/system"
cd "$out"
mv vendor.img "$tmp/original.img"
cp built.sha256 pre-prop.sha256
mv "$tmp/vendor.img" vendor.img
sha256sum system.img product.img vendor.img >built.sha256
