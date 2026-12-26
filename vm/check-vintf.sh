#!/bin/bash
# Follow build/make/tools/releasetools/check_target_files_vintf.py.
set -euo pipefail
cd "$(dirname "$0")/.."
host=$(realpath ../../../out/host/linux-x86)
out=$(realpath ../../../out/target/product/gtactivexlwifi)
case ${1:-vm} in
    vm) target=lineage_gtactivexlwifi_vm; obj=work/obj618 ;;
    tablet) target=lineage_gtactivexlwifi; obj=work/tablet-obj ;;
    gki) target=lineage_gtactivexlwifi_gki; obj=work/reference-obj ;;
    dev) target=lineage_gtactivexlwifi_dev; obj=work/reference-obj ;;
    stock-hal-test|stock-hal-fcm7-test|stock-hal-fcm7-gki-test|t540-hal-test|t540-hal-fcm7-test|t540-hal-fcm7-gki-test) target=lineage_gtactivexlwifi; obj=work/tablet-obj ;;
    storage) target=lineage_gtactivexlwifi_storage; obj=work/tablet-obj ;;
    *) exit 2 ;;
esac
grep -Fxq "ro.product.system.name=$target" "$out/system/build.prop"
if [[ $target == lineage_gtactivexlwifi || $target == lineage_gtactivexlwifi_gki ]]; then
    test ! -e "$out/vendor/etc/init/t540-storage.rc"
    test ! -e "$out/vendor/bin/hw/android.hardware.security.keymint-service"
    test ! -e "$out/vendor/apex/com.android.hardware.gatekeeper.nonsecure.apex"
fi
tmp=$(mktemp -d "$PWD/work/apex.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
mounts=()
maps=(--dirmap "/apex:$tmp")
for part in system system_ext product vendor odm; do
    path=$out/$part
    if [[ $part == system_ext && -d $out/system/system_ext ]]; then path=$out/system/system_ext; fi
    if [[ -d $path ]]; then mounts+=("--${part}_path" "$path"); fi
    if [[ ${1:-vm} == *-hal* && $part == vendor ]]; then
        path=$tmp/vendor-test
        cp -a --reflink=auto "$out/vendor" "$path"
        mkdir -p "$path/etc/vintf/manifest"
        if [[ $1 == t540-hal-* ]]; then
            cp work/keymint-api/vintf/keymaster.xml "$path/etc/vintf/manifest/"
            cp tablet/keymint/t540-keymaster-service.rc "$path/etc/init/"
        else
            python3 tablet/qsee/stock-vintf.py "$path/etc/vintf/manifest/stock-security.xml"
        fi
        if [[ $1 == *-hal-fcm7-* ]]; then
            sed -i 's/target-level="202604"/target-level="7"/' "$path/etc/vintf/manifest.xml"
        fi
    fi
    maps+=(--dirmap "/$part:$path")
done
"$host/bin/apexd_host" --tool_path "$host" --apex_path "$tmp" "${mounts[@]}"
test -s "$tmp/apex-info-list.xml"
release=$(cat "$obj/include/config/kernel.release")
if [[ ${1:-vm} == *-hal-fcm7-gki-test || ${1:-vm} == gki || ${1:-vm} == dev ]]; then
    # Compare against a real matching kernel and config, never override the tablet level.
    gki=../../../kernel/prebuilts/6.18/arm64/kernel-6.18
    obj=$tmp/gki
    mkdir "$obj"
    work/tablet618/scripts/extract-ikconfig "$gki" >"$obj/.config"
    release=$(LC_ALL=C strings "$gki" | awk '/^Linux version / {print $3}')
    [[ $release == 6.18.*-android17-* ]]
    echo "Reference GKI only: $release"
fi
"$host/bin/checkvintf" --check-compat "${maps[@]}" --kernel "$release:$obj/.config" --property ro.product.first_api_level=28
