#!/bin/bash
# Host checks use synthetic buffers only. No Android device is needed.
set -euo pipefail
cd "$(dirname "$0")"
export TMPDIR="$PWD"
tmp=$(mktemp -d .checks.XXXXXX)
cleanup() {
    rm -f -- "$tmp"/{test-wire,test-input,t540-rmtfs,android/log.h,sys/system_properties.h}
    rmdir "$tmp"/{android,sys} "$tmp"
}
trap cleanup EXIT
mkdir -p "$tmp"/{android,sys}
printf "%s\\n" "#define ANDROID_LOG_INFO 4" "int __android_log_write(int, const char*, const char*);" > "$tmp"/android/log.h
printf "%s\\n" "int __system_property_set(const char*, const char*);" > "$tmp"/sys/system_properties.h
base=../../../../../../../sm-t540-linux/work/net
test "$(git -C "$base/qrtr" rev-parse HEAD)" = 29e36ae164389580a0f8ea7a7fdb728140ae978d
test "$(git -C "$base/rmtfs" rev-parse HEAD)" = b30a3eb38f9af283f18dbd3c7755653efc52c094
git -C "$base/qrtr" diff --quiet HEAD -- lib/qmi.c lib/logging.c lib/logging.h include
git -C "$base/rmtfs" diff --quiet HEAD -- qmi_rmtfs.c qmi_rmtfs.h
cc -std=gnu11 -I"$base"/qrtr/include -I"$base"/rmtfs \
    -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all \
    test-wire.c wire.c "$base"/qrtr/lib/{qmi,logging}.c "$base"/rmtfs/qmi_rmtfs.c \
    -o "$tmp"/test-wire
ASAN_OPTIONS=detect_leaks=0 "$tmp"/test-wire
"${ANDROID_NDK_ROOT:-/opt/android-ndk}"/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android30-clang \
    -Wall -Wextra -Werror -fPIE -pie -O2 -D_FORTIFY_SOURCE=2 rmtfs.c wire.c -llog \
    -o "$tmp"/t540-rmtfs
file "$tmp"/t540-rmtfs
cc -std=gnu11 -I"$tmp" -ffunction-sections -Wl,--gc-sections \
    -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all \
    test-input.c -o "$tmp"/test-input
ASAN_OPTIONS=detect_leaks=0 "$tmp"/test-input
