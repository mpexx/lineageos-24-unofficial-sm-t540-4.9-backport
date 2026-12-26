#!/bin/bash
# Test against the checkout's unmodified Android 17 4K GKI (not shipped).
set -euo pipefail
cd "$(dirname "$0")/.."
A=$(realpath ../../..)
L=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
export ARCH=arm64 LLVM=1 PATH="$A/prebuilts/clang/host/linux-x86/clang-r584948b/bin:$L/work/usr/bin:$PATH"
src=$PWD/work/reference-src
out=$PWD/work/reference-obj
mods=$PWD/work/reference-mods
rev=b61cd7ae42094609ac6e6f1b8b06842638696906
ref=$A/kernel/prebuilts/6.18/arm64
grep -q '6.18.16-android17-1-gb61cd7ae4209-ab15097451-4k' "$ref/kernel_version.mk"
if [[ ! -e $src ]]; then
    git init "$src"
    git -C "$src" fetch --depth=1 https://android.googlesource.com/kernel/common "$rev"
    git -C "$src" checkout --detach FETCH_HEAD
fi
test "$(git -C "$src" rev-parse HEAD)" = "$rev"
mkdir -p "$mods"
cp work/tablet618/drivers/gtactivexlwifi/*.{c,h,inc} "$mods/"
echo 'obj-m := panel-t540.o t540-input.o' >"$mods/Makefile"
make -C "$src" O="$out" gki_defconfig
# The reference enables both ABI settings via CONFIG_RUST. Only C modules
# are built here, so require these settings even on hosts without bindgen.
"$src/scripts/config" --file "$out/.config" -e CFI_ICALL_NORMALIZE_INTEGERS -e EXTENDED_MODVERSIONS
make -C "$src" O="$out" olddefconfig
make -C "$src" O="$out" -j"${JOBS:-18}" Image modules
make -C "$src" O="$out" M="$mods" -j4 modules
python3 ack/check-kmi.py reference
./ack/test-modules.sh "$ref/kernel-6.18" "$mods"
