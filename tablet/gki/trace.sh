#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
A=$(realpath ../../..)
L=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
export ARCH=arm64 LLVM=1 PATH="$A/prebuilts/clang/host/linux-x86/clang-r584948b/bin:$L/work/usr/bin:$PATH"
python3 tablet/gki/trace.py
make -C work/reference-src O="$PWD/work/reference-obj" M="$PWD/work/trace-kmi" -j8 modules
