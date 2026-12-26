#!/bin/bash
# Prepare the Samsung camera provider and fingerprint ABI build test.
# No runtime registration or access to biometric data.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$here/../../work/los-system49
stage=${1:?pass an empty temporary stage or the disposable CAF stage}
test -d "$stage"
test ! -e "$stage/aidl"
test ! -e "$stage/t540-camera"
python3 -B "$here/check-samsung.py" --stage "$stage"
git -C "$work/hardware_samsung" archive 2a94607df4a57460302c54d4310843389430d4b2 aidl/camera aidl/fingerprint | tar -xf - -C "$stage"
test -f "$stage/aidl/camera/provider/Android.bp"
patch --batch --fuzz=0 -d "$stage" -p1 < "$here/camera/provider.patch"
test -f "$stage/aidl/fingerprint/Android.bp"
grep -q 'name: "android.hardware.camera.provider-service_32.samsung"' "$stage/aidl/camera/provider/Android.bp"
grep -q 'name: "android.hardware.biometrics.fingerprint-service.samsung"' "$stage/aidl/fingerprint/Android.bp"
# The Samsung checkout is normally at hardware/samsung. Our CAF workspace
# is one level deeper. Copy the referenced headers and sources from AOSP.
tree=$(realpath "$here/../../../../..")
while IFS= read -r -d '' link; do
    path=$(readlink "$link")
    case "$path" in
        */hardware/interfaces/camera/common/default/*|*/hardware/libhardware/include/hardware/camera.h) ;;
        *) echo "Unexpected camera link: $path" >&2; exit 1 ;;
    esac
    source_path=$tree/hardware/${path#*/hardware/}
    test -e "$source_path"
    unlink "$link"
    cp -RL "$source_path" "$link"
done < <(find "$stage/aidl/camera" -type l -print0)
git -C "$work/device_samsung_gts4lv-common" archive e675b4e83eb351e55f3061e2d154bb196ecd4314 shims/libsensorndkbridge | tar -xf - -C "$stage"
