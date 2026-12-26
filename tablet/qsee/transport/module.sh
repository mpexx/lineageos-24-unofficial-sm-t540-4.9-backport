#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
repo=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
export PATH="$repo/work/usr/bin:$PATH"
dir=$PWD/work/qsee/transport
case "${1:-lifecycle}" in
    sessions|kmprobe|entropy|halcheck|kmcheck) dest=$PWD/work/$1 ;;
    lifecycle) dest=$PWD/work/lifecycle ;;
    *) exit 2 ;;
esac
obj=$dir/out
mod=$dir/module
mkdir -p "$mod" "$dest"
cmp work/tablet-obj/.config "$obj/.config"
test "$(fdtget -tx "$repo/work/stock/r03.dtb" /soc/qseecom@86d00000 qcom,qsee-reentrancy-support)" = 2
fdtget -p "$repo/work/stock/r03.dtb" /soc/qseecom@86d00000 | grep -Fxq qcom,appsbl-qseecom-support
make -C "$dir/linux" O="$obj" ARCH=arm64 LLVM=1 -j8 drivers/tee/qcomtee/qcomtee.ko
cp tablet/qsee/transport/lifecycle.c "$mod/"
echo 'obj-m := lifecycle.o' >"$mod/Makefile"
make -C "$dir/linux" O="$obj" M="$mod" ARCH=arm64 LLVM=1 modules
cp "$mod/lifecycle.ko" "$dest/"
cp "$obj/drivers/tee/qcomtee/qcomtee.ko" "$dest/"
for ko in "$dest"/{lifecycle,qcomtee}.ko; do
    "$obj/scripts/sign-file" sha512 "$obj/certs/signing_key.pem" "$obj/certs/signing_key.x509" "$ko"
    test -n "$(modinfo -F signer "$ko")"
done
test "$(llvm-nm -u "$dest/lifecycle.ko" | awk '/qcom_scm_/ {print $NF}' | sort)" = $'qcom_scm_is_available\nqcom_scm_qseecom_app_get_id\nqcom_scm_qseecom_app_load\nqcom_scm_qseecom_app_shutdown'
ndk=${ANDROID_NDK_ROOT:-/opt/android-ndk}
"$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android35-clang" \
    -Wall -Wextra -Werror -Os -static -s tablet/qsee/version.c -o "$dest/tee-version"
"$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android35-clang" \
    -Wall -Wextra -Werror -Os -static -s tablet/qsee/usb-control.c -o "$dest/usb-control"
echo "file /usb-control $dest/usb-control 0500 0 0" >>"$dest/manifest"
tmp=$(mktemp -d "$dir/fw.XXXXXXXX")
trap 'rm -f "$tmp/nonhlos.img"; rmdir "$tmp"' EXIT
python3 tablet/qsee/firmware.py "$repo/work/stock" "$tmp/nonhlos.img" >"$dest/firmware.sha256"
echo 'dir /lib 0755 0 0' >>"$dest/manifest"
echo 'dir /lib/firmware 0755 0 0' >>"$dest/manifest"
while read -r hash path; do
    name=${path##*/}
    mtype -i "$tmp/nonhlos.img" "::/image/$name" >"$dest/$name"
    echo "$hash  $dest/$name" | sha256sum -c -
    echo "file /lib/firmware/$name $dest/$name 0400 0 0" >>"$dest/manifest"
done <"$dest/firmware.sha256"
if [[ $dest != "$PWD/work/lifecycle" ]]; then
    tablet/qsee/transport/tee-build.sh
    sed 's@/vendor/firmware_mnt/image/@/lib/firmware/@g' "$dest/firmware.sha256" >"$dest/ram.sha256"
    echo "file /ram.sha256 $dest/ram.sha256 0400 0 0" >>"$dest/manifest"
    if [[ $1 == kmcheck ]]; then
        echo "file /sessions.ko $dir/kmcheck/t540_kmcheck.ko 0400 0 0" >>"$dest/manifest"
        bash tablet/keymint/halcheck.sh kmcheck
        exit 0
    fi
    if [[ $1 == halcheck ]]; then
        echo "file /sessions.ko $dir/halcheck/t540_halcheck.ko 0400 0 0" >>"$dest/manifest"
        bash tablet/keymint/halcheck.sh
        exit 0
    fi
    if [[ $1 == entropy ]]; then
        echo "file /sessions.ko $dir/entropy/t540_entropy.ko 0400 0 0" >>"$dest/manifest"
        bash tablet/keymint/entropy.sh
        exit 0
    fi
    echo "file /sessions.ko $dir/sessions/t540_sessions.ko 0400 0 0" >>"$dest/manifest"
    if [[ $1 == kmprobe ]]; then
        bash tablet/keymint/probe.sh
    else
        echo "file /session $dir/sessions/session 0500 0 0" >>"$dest/manifest"
    fi
else
    echo "file /lifecycle.ko $dest/lifecycle.ko 0400 0 0" >>"$dest/manifest"
fi
