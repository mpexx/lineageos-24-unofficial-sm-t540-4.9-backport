#!/bin/bash
# Keep framework/HAL and real legacy kernel compatibility separate.
set -euo pipefail
cd "$(dirname "$0")/../.."
out=$(realpath ../../../out/target/product/gtactivexlwifi)
host=$(realpath ../../../out/host/linux-x86)
profile=${1:-system13}
stage=$profile
if [[ $stage == system28c || $stage == system31 || $stage == system31[bcd] || $stage == system32 || $stage == system32[bcd] || $stage == system34 || $stage == system34[bcde] || $stage == system3[567] ]]; then profile=system28; fi
[[ $profile =~ ^system(1[3-9]|2[01468])$ ]]
w=$PWD/work/los-system49/$stage
if [[ $stage == system32[bcd] ]]; then
    (cd "$w";sha256sum --status -c SHA256SUMS)
    (cd "$out";sha256sum --status -c "$w/../system32/built.sha256")
    cmp "$w/system.img" "$out/system.img"
    cmp "$w/product.img" "$out/product.img"
elif [[ $stage == system34[cde] && -f $w/pre-prop.sha256 ]]; then
    (cd "$out"; sha256sum --status -c "$w/pre-prop.sha256")
    (cd "$w"; sha256sum --status -c SHA256SUMS)
    cmp "$w/system.img" "$out/system.img"
    cmp "$w/product.img" "$out/product.img"
else
    (cd "$out"; sha256sum --status -c "$w/built.sha256")
fi
grep -Fxq ro.hardware.egl=adreno "$out/vendor/build.prop"
grep -Fxq ro.product.first_api_level=28 "$out/vendor/build.prop"
tmp=$(mktemp -d "$w/apex.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
vendor=$out/vendor
if [[ $stage == system32 || $stage == system32[bcd] || $stage == system34 || $stage == system34[bcde] || $stage == system3[567] ]]; then
    # Module-only builds can leave uninstalled manifests in out/vendor.
    vendor=$tmp/vendor
    mkdir "$vendor"
    simg2img "$w/vendor.img" "$tmp/vendor.raw"
    debugfs -R "rdump / $vendor" "$tmp/vendor.raw" 2>"$tmp/vendor-dump.log"
    test -s "$vendor/etc/vintf/manifest/android.hardware.camera.provider-service.samsung.xml"
fi
if [[ ${2:-} == auth ]]; then
    test "$stage" = system32d
    mkdir -p "$tmp/framework/etc"
    cp -R "$out/system/etc/vintf" "$tmp/framework/etc/"
    python3 -B backport/peripherals/fingerprint/manifest-test.py "$vendor"
    w=$w/../auth-audit
fi
maps=(--dirmap "/apex:$tmp")
mounts=()
for part in system system_ext product vendor odm; do
    path=$out/$part
    if [[ $stage == system37 && $part == product ]]; then path=$out/system/product; fi
    if [[ $part == vendor ]]; then path=$vendor; fi
    if [[ $part == system_ext && -d $out/system/system_ext ]]; then path=$out/system/system_ext; fi
    if [[ $part == odm && -d $vendor/odm ]]; then path=$vendor/odm; fi
    if [[ -d $path ]]; then mounts+=("--${part}_path" "$path"); fi
    if [[ $part == system && ${2:-} == auth ]]; then path=$tmp/framework; fi
    maps+=(--dirmap "/$part:$path")
done
"$host/bin/apexd_host" --tool_path "$host" --apex_path "$tmp" "${mounts[@]}"
test -s "$tmp/apex-info-list.xml"
kernel_profile=$profile
if [[ $profile =~ ^system(1[5-9]|2[01468])$ ]]; then
    kernel_profile=system14
    if [[ $profile == system2[468] ]]; then kernel_profile=system25; fi
    if [[ $stage == system32d || $stage == system34 || $stage == system34[bcde] || $stage == system3[567] ]]; then kernel_profile=system33; fi
    if [[ $stage == system37 ]]; then kernel_profile=system37; fi
    cmp "$PWD/work/los-system49/$stage/boot.img" "$w/../$kernel_profile/boot.img"
fi
kernel_dir="$w/../$kernel_profile/kernel"
release=$(cat "$kernel_dir/include/config/kernel.release")
[[ $release == 4.9.337-t540-los24-"$kernel_profile"* ]]
check=("$host/bin/checkvintf" --check-compat "${maps[@]}" --property ro.product.first_api_level=28)
rc=0
"${check[@]}" >"$w/vintf-hal.log" 2>&1 || rc=1
tail -3 "$w/vintf-hal.log"
"${check[@]}" --kernel "$release:$kernel_dir/.config" >"$w/vintf-kernel.log" 2>&1 || rc=1
tail -5 "$w/vintf-kernel.log"
exit "$rc"
