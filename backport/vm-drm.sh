#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
d=$PWD/work/los-system49/vm-drm-linear
A=$(realpath ../../..)
L=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
export ARCH=arm64 LLVM=1 PATH="$A/prebuilts/clang/host/linux-x86/clang-r584948b/bin:$L/work/usr/bin:$PATH"
mkdir -p "$d"
# The shmem fixture has no MSM GEM ioctls. Use minigbm's linear VKMS path.
sed 's/.name = "t540drm", .desc/.name = "vkms", .desc/' tablet/dev/t540_drm.c >"$d/t540_drm.c"
grep -Fq '.name = "vkms", .desc' "$d/t540_drm.c"
echo "obj-m := t540_drm.o" >"$d/Kbuild"
obj=$PWD/work/reference-obj
make -C work/reference-src O="$obj" M="$d" modules
"$obj/scripts/sign-file" sha256 "$obj/certs/signing_key.pem" "$obj/certs/signing_key.x509" "$d/t540_drm.ko"
export LC_ALL=C
comm -23 <({ llvm-nm -u "$d/t540_drm.ko"; modprobe --dump-modversions "$d/t540_drm.ko"; } | awk '{print $NF}' | LC_ALL=C sort -u) <(awk '{print $1}' "$A/kernel/prebuilts/6.18/arm64/abi_symbollist" | LC_ALL=C sort -u) >"$d/unsupported"
test ! -s "$d/unsupported" || { cat "$d/unsupported"; exit 1; }
