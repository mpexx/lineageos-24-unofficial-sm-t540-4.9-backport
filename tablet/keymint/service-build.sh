#!/bin/bash
# Compile the real HIDL provider without including it in PRODUCT_PACKAGES.
set -eo pipefail
device=$(cd "$(dirname "$0")/../.." && pwd)
cd "$device/../../.."
export GOCACHE="$PWD/out/go-cache"
source build/envsetup.sh
lunch lineage_gtactivexlwifi cp2a userdebug
m -j"${JOBS:-12}" t540-keymaster-service t540-keymaster-check t540-build-properties libt540_km_check
