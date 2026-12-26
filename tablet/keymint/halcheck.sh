#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
profile=${1:-halcheck}
[[ "$profile" == halcheck || "$profile" == kmcheck ]]
dest=$PWD/work/$profile
ndk=${ANDROID_NDK_ROOT:-/opt/android-ndk}
"$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android35-clang" \
    -Os -Wall -Wextra -Werror -s -DTEE_IMPL_ID_QSEECOM=5 -DT540_HAL_TEST \
    -shared -fPIC -Wl,-soname,libQSEEComAPI.so tablet/keymint/qsee-api.c -o "$dest/libQSEEComAPI.so"
python3 tablet/keymint/stage.py
(cd work/android && sha256sum -c SHA256SUMS && avbtool verify_image --image vbmeta.img --key ../avb.pem)
python3 tablet/keymint/load-test.py "--$profile"
