#!/bin/bash
# Isolated Android Common Kernel experiment. Never overwrite the tablet kernel.
set -euo pipefail
cd "$(dirname "$0")/.."
lab=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
export PATH="$lab/work/usr/bin:$PATH"
export ARCH=arm64 LLVM=1 KBUILD_BUILD_USER=builder KBUILD_BUILD_HOST=gtactivexlwifi
src=$PWD/work/ack618
out=$PWD/work/obj618
rev=2f3e382098ef130bec6414b2defdd53252d32848
mkdir -p "$out"
touch work/.find-ignore
if [[ ! -e $src ]]; then
    git init "$src"
    git -C "$src" fetch --depth=1 https://android.googlesource.com/kernel/common "$rev"
    git -C "$src" checkout --detach FETCH_HEAD
fi
test "$(git -C "$src" rev-parse HEAD)" = "$rev"
T540_DRIVER_DIR=work/ack618/drivers T540_LINK=m bash drivers.sh
cp vm/gtactivexlwifi_vm_defconfig "$out/.config"
make -C "$src" O="$out" olddefconfig
make -C "$src" O="$out" -j"${JOBS:-14}" Image modules
for driver in panel-t540 t540-input; do
    test -s "$out/drivers/gtactivexlwifi/$driver.ko"
done
