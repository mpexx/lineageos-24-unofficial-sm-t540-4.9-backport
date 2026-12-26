#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
dest=$PWD/work/kmprobe
ndk=${ANDROID_NDK_ROOT:-/opt/android-ndk}
cc=("$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android35-clang" -Os -Wall -Wextra -Werror -s -DTEE_IMPL_ID_QSEECOM=5)
"${cc[@]}" -shared -fPIC -Wl,-soname,libQSEEComAPI.so tablet/keymint/probe-api.c -ldl -o "$dest/libQSEEComAPI.so"
"${cc[@]}" tablet/keymint/probe.c -L"$dest" -lQSEEComAPI -ldl -o "$dest/probe"
python3 tablet/keymint/stage.py
python3 tablet/keymint/load-test.py --probe
