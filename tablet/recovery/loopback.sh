#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# VM only. Emulate both ends of a USB cable inside QEMU for recovery init.
set -euo pipefail
cd "$(dirname "$0")/../.."
android=$(realpath ../../..)
linux=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
export LC_ALL=C ARCH=arm64 LLVM=1 PATH="$android/prebuilts/clang/host/linux-x86/clang-r584948b/bin:$linux/work/usr/bin:$PATH"
d=$PWD/work/avb-lab/usb-loop
mkdir -p "$d"
src=drivers/usb/gadget/udc/dummy_hcd.c
test "$(git -C work/reference-src rev-parse HEAD)" = b61cd7ae42094609ac6e6f1b8b06842638696906
git -C work/reference-src show "HEAD:$src" >"$d/dummy_hcd.c"
echo 'obj-m := dummy_hcd.o' >"$d/Kbuild"
obj=$PWD/work/reference-obj
make -C work/reference-src O="$obj" M="$d" modules
ko=$d/dummy_hcd.ko
llvm-strip --strip-debug "$ko"
"$obj/scripts/sign-file" sha256 "$obj/certs/signing_key.pem" "$obj/certs/signing_key.x509" "$ko"
test -n "$(modinfo -F signer "$ko")"
test -z "$(modinfo -F depends "$ko")"
{ llvm-nm -u "$ko"; modprobe --dump-modversions "$ko"; } | awk '{print $NF}' | sort -u >"$d/imports"
awk '{print $1}' "$android/kernel/prebuilts/6.18/arm64/abi_symbollist" | sort -u >"$d/kmi"
comm -23 "$d/imports" "$d/kmi" >"$d/unsupported"
test -s "$d/imports" && test ! -s "$d/unsupported" || { cat "$d/unsupported"; exit 1; }
