#!/bin/bash
# Build must have completed. Read output files only, no connection to a tablet.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
device=$(realpath "$here/../..")
product=$(realpath "$device/../../../out/target/product/gtactivexlwifi")
target=$(mktemp -d "$device/work/los-system49/system27/test.XXXXXX")
cd "$product"
for file in vendor/bin/hw/android.hardware.audio.service \
            vendor/lib/hw/android.hardware.audio@6.0-impl.gts4lv.so \
            vendor/lib/hw/android.hardware.audio.effect@6.0-impl.so \
            vendor/lib/hw/audio.primary.qcom.so system/bin/bootstrap/linker vendor/bin/t540-audio-probe; do
    header=$(LC_ALL=C readelf -h "$file")
    grep -Eq 'Class: +ELF32$' <<<"$header"
    grep -Eq 'Machine: +ARM$' <<<"$header"
    echo "PASS ARM32 $file"
done
readelf -d vendor/lib/hw/audio.primary.qcom.so | grep -F '(SONAME)' | grep -F '[audio.primary.qcom.so]'
readelf --dyn-syms -W vendor/lib/hw/audio.primary.qcom.so | grep -E 'OBJECT +GLOBAL +DEFAULT +[0-9]+ HMI$'
readelf --dyn-syms -W vendor/lib/hw/android.hardware.audio@6.0-impl.gts4lv.so | grep " HIDL_FETCH_IDevicesFactory$"
readelf --dyn-syms -W vendor/lib/hw/android.hardware.audio.effect@6.0-impl.so | grep " HIDL_FETCH_IEffectsFactory$"
python3 -B "$here/bundle.py" "$product" "$target/libtest"
(cd "$target/libtest"; sha256sum ./*) > "$target/SHA256SUMS"
echo "$target"
