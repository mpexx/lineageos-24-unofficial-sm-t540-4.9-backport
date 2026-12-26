#!/bin/bash
# Non-GKI tablet target. Always compile ACK and the board drivers from source.
set -euo pipefail
cd "$(dirname "$0")"
lab=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
export PATH="$lab/work/usr/bin:$PATH"
export ARCH=arm64 LLVM=1 KBUILD_BUILD_USER=builder KBUILD_BUILD_HOST=gtactivexlwifi
src=$PWD/work/tablet618
out=$PWD/work/tablet-obj
rev=2f3e382098ef130bec6414b2defdd53252d32848
mkdir -p "$out"
touch work/.find-ignore
if [[ ! -e $src ]]; then
    git init "$src"
    git -C "$src" fetch --depth=1 https://android.googlesource.com/kernel/common "$rev"
    git -C "$src" checkout --detach FETCH_HEAD
fi
test "$(git -C "$src" rev-parse HEAD)" = "$rev"
T540_DRIVER_DIR="$src/drivers" T540_LINK=y bash drivers.sh
patch --batch --fuzz=0 -d "$src/drivers/gtactivexlwifi" -p1 <ack/drivers.patch
cp ack/tablet_defconfig "$out/.config"
make -C "$src" O="$out" olddefconfig
make -C "$src" O="$out" -j"${JOBS:-18}" Image modules_prepare
python3 check.py
