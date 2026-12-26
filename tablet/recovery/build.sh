#!/bin/bash
set -eo pipefail
device=$(cd "$(dirname "$0")/../.." && pwd)
cd "$device"
python3 tablet/gki/stage.py
bash tablet/dev/drm.sh
cd "$device/../../.."
export GOCACHE="$PWD/out/go-cache"
source build/envsetup.sh
lunch lineage_gtactivexlwifi_recovery cp2a user
m -j16 out/target/product/gtactivexlwifi/ramdisk-recovery.img
cd "$device"
bash tablet/recovery/pack.sh
bash tablet/recovery/check-ota.sh
