#!/bin/bash
# Build the SDM670 boot drivers externally against the prepared reference GKI.
set -euo pipefail
cd "$(dirname "$0")/../.."
A=$(realpath ../../..)
L=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
export ARCH=arm64 LLVM=1 PATH="$A/prebuilts/clang/host/linux-x86/clang-r584948b/bin:$L/work/usr/bin:$PATH"
dir=$PWD/work/soc
ref=$PWD/work/reference-src
obj=$PWD/work/reference-obj
test "$(git -C "$ref" rev-parse HEAD)" = b61cd7ae42094609ac6e6f1b8b06842638696906
test -s work/vendor-kmi/Module.symvers
mkdir -p "$dir"
python3 tablet/gki/prepare.py
make -C "$ref" O="$obj" M="$dir" KBUILD_EXTRA_SYMBOLS="$PWD/work/vendor-kmi/Module.symvers" -j16 modules
cmp "$obj/.config" work/vendor-kmi/reference.config
cmp "$obj/include/config/kernel.release" work/vendor-kmi/reference.release
