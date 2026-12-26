#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
d=$PWD/work/gki-screen
A=$(realpath ../../..)
L=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
export ARCH=arm64 LLVM=1 PATH="$A/prebuilts/clang/host/linux-x86/clang-r584948b/bin:$L/work/usr/bin:$PATH"
mkdir -p "$d"
cp tablet/gki/screen.c "$d/"
echo 'obj-m := screen.o' > "$d/Kbuild"
{
    echo '// SPDX-License-Identifier: GPL-2.0'
    echo 'static const u8 glyphs[4096] = {'
    grep -E '^[[:space:]]*0x[0-9a-fA-F]{2},' work/reference-src/lib/fonts/font_8x16.c
    echo '};'
} >"$d/glyphs.h"
test "$(wc -l <"$d/glyphs.h")" = 4099
obj=$PWD/work/reference-obj
make -C work/reference-src O="$obj" M="$d" modules
"$obj/scripts/sign-file" sha256 "$obj/certs/signing_key.pem" "$obj/certs/signing_key.x509" "$d/screen.ko"
export LC_ALL=C
comm -23 <({ llvm-nm -u "$d/screen.ko"; modprobe --dump-modversions "$d/screen.ko"; } | awk '{print $NF}' | LC_ALL=C sort -u) <(awk '{print $1}' "$A/kernel/prebuilts/6.18/arm64/abi_symbollist" | LC_ALL=C sort -u) >"$d/unsupported"
test ! -s "$d/unsupported" || { cat "$d/unsupported"; exit 1; }
