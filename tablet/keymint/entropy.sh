#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
dest=$PWD/work/entropy
ndk=${ANDROID_NDK_ROOT:-/opt/android-ndk}
cc=("$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android35-clang" -Os -Wall -Wextra -Werror -s -DTEE_IMPL_ID_QSEECOM=5)
"${cc[@]}" -DT540_ENTROPY_TEST -shared -fPIC -Wl,-soname,libQSEEComAPI.so tablet/keymint/qsee-api.c -o "$dest/libQSEEComAPI.so"
"${cc[@]}" tablet/keymint/entropy.c -L"$dest" -lQSEEComAPI -ldl -o "$dest/entropy"
python3 tablet/keymint/stage.py
python3 tablet/keymint/load-test.py --entropy
