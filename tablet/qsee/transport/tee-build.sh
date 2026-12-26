#!/bin/bash
# Compile the external TEE API candidate only. No installation or hardware binding.
set -euo pipefail
cd "$(dirname "$0")/../../.."
dir=$PWD/work/qsee/transport
repo=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
export PATH="$repo/work/usr/bin:$PATH"
python3 tablet/qsee/transport/tee.py
make -C "$dir/linux" O="$dir/out" M="$dir/tee" ARCH=arm64 LLVM=1 modules
make -C "$dir/linux" O="$dir/out" M="$dir/sessions" ARCH=arm64 LLVM=1 modules
ndk=${ANDROID_NDK_ROOT:-/opt/android-ndk}
"$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android35-clang" \
    -Wall -Wextra -Werror -Os -static -s -DTEE_IMPL_ID_QSEECOM=5 \
    tablet/qsee/transport/session.c -o "$dir/sessions/session"
ko=$dir/sessions/t540_sessions.ko
"$dir/out/scripts/sign-file" sha512 "$dir/out/certs/signing_key.pem" "$dir/out/certs/signing_key.x509" "$ko"
test -n "$(modinfo -F signer "$ko")"
imports=$(llvm-nm -u "$ko" | awk '/qcom_scm_/ {print $NF}' | sort)
test "$imports" = $'qcom_scm_is_available\nqcom_scm_qseecom_app_get_id\nqcom_scm_qseecom_app_load\nqcom_scm_qseecom_app_shutdown\nqcom_scm_qseecom_listener_unregister'
make -C "$dir/linux" O="$dir/out" M="$dir/entropy" ARCH=arm64 LLVM=1 modules
ko=$dir/entropy/t540_entropy.ko
"$dir/out/scripts/sign-file" sha512 "$dir/out/certs/signing_key.pem" "$dir/out/certs/signing_key.x509" "$ko"
test -n "$(modinfo -F signer "$ko")"
test "$(llvm-nm -u "$ko" | awk '/qcom_scm_/ {print $NF}' | sort)" = "$(printf '%s\n' "$imports" qcom_scm_qseecom_app_send | sort)"
make -C "$dir/linux" O="$dir/out" M="$dir/halcheck" ARCH=arm64 LLVM=1 modules
ko=$dir/halcheck/t540_halcheck.ko
"$dir/out/scripts/sign-file" sha512 "$dir/out/certs/signing_key.pem" "$dir/out/certs/signing_key.x509" "$ko"
test -n "$(modinfo -F signer "$ko")"
test "$(llvm-nm -u "$ko" | awk '/qcom_scm_/ {print $NF}' | sort)" = "$(printf '%s\n' "$imports" qcom_scm_qseecom_app_send | sort)"
make -C "$dir/linux" O="$dir/out" M="$dir/kmcheck" ARCH=arm64 LLVM=1 modules
ko=$dir/kmcheck/t540_kmcheck.ko
"$dir/out/scripts/sign-file" sha512 "$dir/out/certs/signing_key.pem" "$dir/out/certs/signing_key.x509" "$ko"
test -n "$(modinfo -F signer "$ko")"
test "$(llvm-nm -u "$ko" | awk '/qcom_scm_/ {print $NF}' | sort)" = "$(printf '%s\n' "$imports" qcom_scm_qseecom_app_send | sort)"
