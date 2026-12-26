#!/bin/bash
set -euo pipefail
ver=${1:-35}
[[ $ver == 35 || $ver == 36 || $ver == 36e || $ver == 37 ]]
cd "$(dirname "$0")"
a=$(realpath ../../../../..)
w=$(realpath ../../work/los-system49/ota$ver)
ndk=${ANDROID_NDK_ROOT:-/opt/android-ndk}
z=$a/external/zlib/contrib/minizip
m=$a/external/mbedtls
for name in system vendor product boot;do
    if [[ $ver == 37 && $name == product ]]; then continue; fi
    echo "#define HASH_$name \"$(cut -d' ' -f1 "$w/$name.sha256")\""
done > "$w/digests.h"
args=(-O2 -Wall -I"$w" -I"$z" -I"$m/include" -I"$m/library" -DNOCRYPT install.c "$z"/{unzip,ioapi}.c "$m"/library/{sha256,platform_util}.c -lz)
cc -DHOST_TEST "${args[@]}" -o "$w/host-test"
"$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android35-clang" -static "${args[@]}" -o "$w/update-binary"
"$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-strip" "$w/update-binary"
