#!/bin/bash
# Only stage the new service in a disposable copy. No product overrides.
set -euo pipefail
cd "$(dirname "$0")/../.."
host=$PWD/../../../out/host/linux-x86
out=$PWD/../../../out/target/product/gtactivexlwifi
dir=$PWD/work/keymint-api/vintf
mkdir -p "$dir"
test -x "$out/vendor/bin/hw/t540-keymaster-service"
BOARD_SEPOLICY_VERS=202604 "$host/bin/assemble_vintf" -i tablet/keymint/manifest-keymaster.xml -o "$dir/keymaster.xml"
"$host/bin/host_init_verifier" tablet/keymint/t540-keymaster-service.rc
for profile in tablet t540-hal-test t540-hal-fcm7-test t540-hal-fcm7-gki-test; do
    log=$dir/$profile.log
    if bash vm/check-vintf.sh "$profile" >"$log" 2>&1; then
        echo "$profile COMPATIBLE"
        case $profile in
            tablet|t540-hal-fcm7-gki-test) ;;
            *) echo "Compatibility changed. Review before enabling the service."; exit 1 ;;
        esac
    else
        echo "$profile INCOMPATIBLE"
        case $profile in
            t540-hal-test) grep -q 'android.hardware.keymaster@4.0::IKeymasterDevice/default' "$log" ;;
            t540-hal-fcm7-test) grep -q 'No kernel entry found for kernel version 6.18 at kernel FCM version 7' "$log" ;;
            *) tail -5 "$log"; exit 1 ;;
        esac
        grep -q '^INCOMPATIBLE' "$log"
    fi
done
