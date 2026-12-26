#!/bin/bash
# Inspect the local ARM64 module build without opening a device.
set -euo pipefail
device=$(realpath "$(dirname "$0")/../../..")
tree=$(realpath "$device/../../..")
out=$tree/out/target/product/gtactivexlwifi/vendor
audit=$device/work/los-system49/auth-audit
tmp=$(mktemp -d "$audit/check.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
cc -Wall -Wextra -Werror -I"$tree/external/selinux/libsepol/include" \
    "$device/backport/check-graphics49.c" \
    "$tree/out/soong/.intermediates/external/selinux/libsepol/libsepol/linux_glibc_x86_64_static/libsepol.a" \
    -o "$tmp/check"
"$tmp/check" "$out/etc/selinux/precompiled_sepolicy" auth
for f in android.hardware.biometrics.fingerprint-service.samsung \
         android.hardware.keymaster@4.0-service.samsung android.hardware.gatekeeper@1.0-service; do
    LC_ALL=C readelf -h "$out/bin/hw/$f" >"$tmp/header"
    grep -Eq 'Machine: +AArch64' "$tmp/header"
done
readelf -d "$out/bin/hw/android.hardware.keymaster@4.0-service.samsung" >"$tmp/deps"
grep -Fq '[libskeymaster4device.so]' "$tmp/deps"
for f in gatekeeper.mdfpp.so libkeymaster_helper.so libskeymaster4device.so; do
    readelf -d "$out/lib64/t540-audit/$f" >"$tmp/deps"
    grep -Fq '[libcrypto-v33.so]' "$tmp/deps"
    if grep -Fq '[libcrypto.so]' "$tmp/deps"; then exit 1; fi
done
echo 'PASS Samsung ARM64 services and VNDK 33 dependencies'
