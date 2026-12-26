#!/bin/bash
# Compile vendor-side dependencies only. Do not install HALs into a product.
set -eo pipefail
device=$(cd "$(dirname "$0")/../.." && pwd)
cd "$device/../../.."
export GOCACHE="$PWD/out/go-cache"
source build/envsetup.sh
lunch lineage_gtactivexlwifi cp2a userdebug
mkdir -p "$device/work/keymint"
mapfile -t modules < "$device/tablet/keymint/vendor-modules.txt"
metadata=out/soong/Android-lineage_gtactivexlwifi.mk
test -s "$metadata" || m nothing
targets=()
for module in "${modules[@]}"; do
    file=$(awk -v m="$module" '$1=="LOCAL_MODULE" {matchmod=($3==m)}
        matchmod && $1=="LOCAL_PREBUILT_MODULE_FILE" && $3~/\/android_vendor_arm64_/ && $3!~/\.a$/ {print $3; exit}' "$metadata")
    [[ $file == out/soong/.intermediates/* ]] || { echo "Missing ARM64 vendor target: $module"; exit 1; }
    targets+=("$file")
done
m -j"${JOBS:-12}" "${targets[@]}"
cp "${targets[@]}" "$device/work/keymint/"
