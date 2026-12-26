#!/bin/bash
# VENDOR-only correction for an already built system31c.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../../../../.."
prod=out/target/product/gtactivexlwifi
meta=$prod/obj/PACKAGING/vendor_intermediates
base=$here/../../work/los-system49
next=$base/system31d
export PATH="$PWD/out/host/linux-x86/bin:$PATH"
mkdir -p "$next"
test ! -e "$next/flash.log"
(cd "$base/system31c";sha256sum --status -c SHA256SUMS)
(cd "$prod";sha256sum --status -c "$base/system31c/built.sha256")
cp --reflink=auto "$base/system31c/"{system.img,product.img,boot.img,BOOT.sha256} "$next/"
tmp=$(mktemp -d "$next/temp.XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
cp -a --reflink=auto "$prod/vendor" "$tmp/vendor"
compile_policy() (
    cd "$prod"
    secilc -m -M true -G -c 30 system/etc/selinux/{plat_sepolicy_genfs_202604,plat_sepolicy}.cil \
        system/system_ext/etc/selinux/system_ext_sepolicy.cil product/etc/selinux/product_sepolicy.cil \
        "$tmp/vendor/etc/selinux/"{plat_pub_versioned,vendor_sepolicy}.cil \
        {system,system/system_ext,product}/etc/selinux/mapping/202604.cil -o "$1" -f /dev/null
)
se=$tmp/vendor/etc/selinux
compile_policy "$tmp/baseline"
cmp "$tmp/baseline" "$se/precompiled_sepolicy"
# The other parts of set_prop (property socket and init connection) are
# already present for vendor_init. Match the existing t540_rmt_prop expansion.
grep -Fxq 'set_prop(vendor_init, vendor_t540_bt_prop)' "$here/sepolicy/bluetooth.te"
grep -F '(allow vendor_init_202604 vendor_t540_rmt_prop ' "$se/vendor_sepolicy.cil" |sed s/vendor_t540_rmt_prop/vendor_t540_bt_prop/ >"$tmp/add"
test "$(wc -l <"$tmp/add")" = 2
grep -Fxq '(allow vendor_init_202604 vendor_t540_bt_prop (property_service (set)))' "$tmp/add"
grep -Fxq '(allow vendor_init_202604 vendor_t540_bt_prop (file (read getattr map open)))' "$tmp/add"
cat "$tmp/add" >>"$se/vendor_sepolicy.cil"
compile_policy "$se/precompiled_sepolicy"
build_image --input-directory-filter-file "$meta/file_list.txt" "$tmp/vendor" "$meta/vendor_image_info.txt" "$next/vendor.img" "$prod/system"
(cd "$next";sha256sum system.img product.img vendor.img >built.sha256)
