#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
repo=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
export PATH="$repo/work/usr/bin:$PATH"
obj=$PWD/work/tablet-obj
grep -qx 'CONFIG_QCOMTEE=m' "$obj/.config"
make -C work/tablet618 O="$obj" ARCH=arm64 LLVM=1 -j8 drivers/tee/qcomtee/qcomtee.ko
cp "$obj/drivers/tee/qcomtee/qcomtee.ko" work/qsee/qcomtee.ko
"$obj/scripts/sign-file" sha512 "$obj/certs/signing_key.pem" "$obj/certs/signing_key.x509" work/qsee/qcomtee.ko
test -n "$(modinfo -F signer work/qsee/qcomtee.ko)"
test "$(modinfo -F intree work/qsee/qcomtee.ko)" = Y
ndk=${ANDROID_NDK_ROOT:-/opt/android-ndk}
"$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android35-clang" \
    -Wall -Wextra -Werror -Os -static -s tablet/qsee/version.c -o work/qsee/tee-version
probe=$PWD/work/qsee/residency
mkdir -p "$probe"
cp tablet/qsee/residency.c "$probe/"
echo 'obj-m := residency.o' >"$probe/Makefile"
make -C work/tablet618 O="$obj" M="$probe" ARCH=arm64 LLVM=1 modules
ko=$probe/residency.ko
imports=$(llvm-nm -u "$ko" | awk '/qcom_scm_/ {print $NF}' | sort)
test "$imports" = $'qcom_scm_is_available\nqcom_scm_qseecom_app_get_id'
"$obj/scripts/sign-file" sha512 "$obj/certs/signing_key.pem" "$obj/certs/signing_key.x509" "$ko"
test -n "$(modinfo -F signer "$ko")"
