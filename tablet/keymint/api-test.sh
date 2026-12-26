#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p work/keymint-api
clang -Wall -Wextra -Werror -Wno-unused-function -DTEE_IMPL_ID_QSEECOM=5 \
    -fsanitize=address,undefined -g tablet/keymint/api-test.c -pthread -o work/keymint-api/unit
ASAN_OPTIONS=detect_leaks=0 work/keymint-api/unit
ndk=${ANDROID_NDK_ROOT:-/opt/android-ndk}
"$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android35-clang" \
    -Wall -Wextra -Werror -Os -DTEE_IMPL_ID_QSEECOM=5 -shared -fPIC \
    -Wl,-soname,libQSEEComAPI.so tablet/keymint/qsee-api.c -o work/keymint-api/libQSEEComAPI.so
