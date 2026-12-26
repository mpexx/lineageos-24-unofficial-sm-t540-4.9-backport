#!/bin/bash
# Build the isolated diagnostic kernel. No Android product integration.
set -euo pipefail
cd "$(dirname "$0")/../../.."
lab=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
export PATH="$lab/work/usr/bin:$PATH"
export ARCH=arm64 LLVM=1 KBUILD_BUILD_USER=builder KBUILD_BUILD_HOST=gtactivexlwifi
dir=$PWD/work/qsee/transport
python3 tablet/qsee/transport/prepare.py
mkdir -p "$dir/out"
cp ack/tablet_defconfig "$dir/out/.config"
make -C "$dir/linux" O="$dir/out" olddefconfig
cmp work/tablet-obj/.config "$dir/out/.config"
make -C "$dir/linux" O="$dir/out" -j"${JOBS:-22}" Image modules_prepare
