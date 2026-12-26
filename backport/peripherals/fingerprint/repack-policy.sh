#!/bin/bash
# Recompile only the audited system34c policy delta, keeping system and product unchanged.
set -euo pipefail
d=$(realpath "$(dirname "$0")/../../..")
cd "$d/../../.."
prod=out/target/product/gtactivexlwifi
meta=$prod/obj/PACKAGING/vendor_intermediates
base=$d/work/los-system49/system34c
stage=${1:-system34d}
[[ $stage == system34d || $stage == system34e ]]
out=$d/work/los-system49/$stage
mkdir -p "$out"
test ! -e "$out/flash.log"
(cd "$base";sha256sum --status -c SHA256SUMS)
(cd "$prod";sha256sum --status -c "$base/pre-prop.sha256")
cp --reflink=auto "$base"/{system.img,product.img,boot.img,BOOT.sha256,pre-prop.sha256} "$out/"
tmp=$(mktemp -d "$out/selinux.XXXXXX")
cp -a --reflink=auto "$prod/vendor" "$tmp/vendor"
sed -i '/^ro.hardware.gatekeeper=mdfpp$/a ro.hardware.keystore=mdfpp' "$tmp/vendor/build.prop"
export PATH="$PWD/out/host/linux-x86/bin:$PATH"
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
cat >>"$se/vendor_sepolicy.cil" <<'CIL'
(allow tee_202604 self (capability (setgid setuid)))
(allow tee_202604 sysfs_wake_lock_202604 (file (ioctl read write getattr lock append map open watch watch_reads)))
(allow tee_202604 self (capability2 (block_suspend)))
(allow tee_202604 self (cap2_userns (block_suspend)))
CIL
if [[ $stage == system34e ]]; then
    # Match vndbinder_use(tee) in the full build, using the current platform mapping.
    grep -Fxq 'vndbinder_use(tee)' "$d/backport/peripherals/fingerprint/sepolicy/fingerprint.te"
    cat >>"$se/vendor_sepolicy.cil" <<'CIL'
(allow tee_202604 vndbinder_device_202604 (chr_file (ioctl read write getattr lock append map open watch watch_reads)))
(allow tee_202604 vndservicemanager_202604 (binder (call transfer)))
CIL
fi
compile_policy "$se/precompiled_sepolicy"
build_image --input-directory-filter-file "$meta/file_list.txt" "$tmp/vendor" "$meta/vendor_image_info.txt" "$out/vendor.img" "$prod/system"
(cd "$out";sha256sum system.img product.img vendor.img >built.sha256)
