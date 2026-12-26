#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
d=$PWD/work/gki-ram
if [[ ${T540_ONCE:-0} == 1 ]]; then
    bash tablet/gki/trace.sh
    python3 tablet/gki/stage.py --trace
else
    python3 tablet/gki/stage.py
fi
ndk=${ANDROID_NDK_ROOT:-/opt/android-ndk}
# Standalone RAM init has no Android property service or Android runtime.
sysroot=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}/work/net/musl")
lib=$sysroot/usr/lib
echo "e2db1e33d809aa720c4f269704f4f36c350105955f038000107d92871e147abd  $lib/libc.a" | sha256sum -c -
flags=()
if [[ ${T540_ONCE:-0} == 1 ]]; then
    flags=(-D_GNU_SOURCE -DT540_ONCE)
    source tablet/gki/payload.sh
    echo "file /once $PWD/tablet/gki/once 0500 0 0" >>"$d/manifest"
fi
clang "${flags[@]}" --target=aarch64-linux-musl --sysroot="$sysroot" -fuse-ld=lld \
    -static -nostdlib -Os -Wall -Wextra -Werror -s -idirafter /usr/include \
    "$lib"/{crt1,crti}.o tablet/qsee/usb-control.c "$lib/libc.a" \
    "$ndk"/toolchains/llvm/prebuilt/linux-x86_64/lib/clang/*/lib/linux/libclang_rt.builtins-aarch64-android.a \
    "$lib/crtn.o" -o "$d/usb-control"
cat >>"$d/manifest" <<LIST
file /usb-control $d/usb-control 0500 0 0
file /modules.load $d/modules.load 0400 0 0
LIST
while read -r ko; do
    echo "file /$ko $d/$ko 0400 0 0" >>"$d/manifest"
done <"$d/modules.load"
bash tablet/gki/screen.sh
echo "file /screen.ko $PWD/work/gki-screen/screen.ko 0400 0 0" >>"$d/manifest"
if [[ ${T540_SAVE:-0} == 1 ]]; then
    test "${T540_ONCE:-0}" = 0
    echo "file /backup $PWD/tablet/dev/backup 0400 0 0" >>"$d/manifest"
fi
