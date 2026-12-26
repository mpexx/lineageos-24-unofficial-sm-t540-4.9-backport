#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../../../../../.."
prod=out/target/product/gtactivexlwifi
meta=$prod/obj/PACKAGING/vendor_intermediates
base=$here/../../../work/los-system49
next=$base/system32d
export PATH="$PWD/out/host/linux-x86/bin:$PATH"
mkdir -p "$next"
test ! -e "$next/flash.log"
(cd "$base/system32";sha256sum --status -c SHA256SUMS)
(cd "$prod";sha256sum --status -c "$base/system32/built.sha256")
cp --reflink=auto "$base/system32/"{system.img,product.img} "$base/system33/"{boot.img,BOOT.sha256} "$next/"
tmp=$(mktemp -d "$next/temp.XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
cp -a --reflink=auto "$prod/vendor" "$tmp/vendor"
provider=android.hardware.camera.provider-service_32.samsung
cp "$base/aperture-build/$provider" "$tmp/vendor/bin/hw/$provider"
grep -aFq "Cannot configure SIGPIPE" "$tmp/vendor/bin/hw/$provider"
sed -i 's/arch="64">passthrough/arch="32+64">passthrough/' "$tmp/vendor/etc/vintf/manifest.xml"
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
# Expand the same platform hal_client_domain macro as for the display composer.
grep -Fxq 'hal_client_domain(hal_camera_default, hal_graphics_allocator)' "$here/sepolicy/camera.te"
cat >>"$se/vendor_sepolicy.cil" <<'CIL'
(typeattributeset halclientdomain (hal_camera_default))
(typeattributeset hal_graphics_allocator_client (hal_camera_default))
(allow hal_camera_default hal_graphics_allocator (memfd_file (read write getattr map)))
(allow hal_graphics_allocator hal_camera_default (memfd_file (read write getattr map)))
CIL
compile_policy "$se/precompiled_sepolicy"
sp=out/soong/.intermediates/system/sepolicy
cp "$sp/file_contexts.concat.tmp/android_common/gen/file_contexts.concat.tmp" "$tmp/fc"
for file in "$tmp/fc" "$tmp/vendor/etc/selinux/vendor_file_contexts"; do
    grep '^/vendor/lib/' "$here/sepolicy/file_contexts" >> "$file"
done
"$sp/tools/checkfc/linux_glibc_x86_64/checkfc" "$tmp/vendor/etc/selinux/precompiled_sepolicy" "$tmp/fc"
sefcontext_compile -o "$tmp/fc.bin" "$tmp/fc"
sed "s|^vendor_selinux_fc=.*|vendor_selinux_fc=$tmp/fc.bin|" "$meta/vendor_image_info.txt" >"$tmp/image-info"
build_image --input-directory-filter-file "$meta/file_list.txt" "$tmp/vendor" "$tmp/image-info" "$next/vendor.img" "$prod/system"
(cd "$next";sha256sum system.img product.img vendor.img >built.sha256)
