#!/bin/bash
# Test API serialization only in a QEMU initrd. Never package this as BOOT.
set -euo pipefail
cd "$(dirname "$0")/../.."
repo=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
ndk=${ANDROID_NDK_ROOT:-/opt/android-ndk}
dir=$(mktemp -d "$PWD/work/abi-test.XXXXXXXX")
trap 'rm -rf -- "$dir"' EXIT
"$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android35-clang" \
    -Wall -Wextra -Werror -Wno-unused-function -Os -DTEE_IMPL_ID_QSEECOM=5 \
    -shared -fPIC -Wl,-soname,libQSEEComAPI.so tablet/keymint/abi-test.c -ldl -o "$dir/unit.so"
cat > "$dir/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sys /sys
/bin/busybox grep -aq linux,dummy-virt /sys/firmware/devicetree/base/compatible || exit 1
out=$(/bin/busybox timeout 7 /vendor/bin/probe)
if [ "$?" = 1 ] && [ "$out" = factoryblocked ]; then echo 'CWJ1 ABI UNIT PASS'; fi
/bin/busybox poweroff -f
INIT
awk -v d="$dir" '
  $2=="/init" { $3=d"/init" }
  $2=="/vendor/lib64/libQSEEComAPI.so" { $3=d"/unit.so" }
  $1=="file" && $2 !~ /^\/(init$|bin\/busybox$|vendor\/|system\/|apex\/|linkerconfig\/)/ { next }
  { print }
' work/kmprobe/manifest > "$dir/manifest"
! grep -Eq '/lib/firmware/skeymast\.|\.ko ' "$dir/manifest" || exit 1
work/tablet-obj/usr/gen_init_cpio -t 0 "$dir/manifest" > "$dir/initrd"
log=work/kmprobe/abi.log
timeout 20 "$repo/work/usr/bin/qemu-system-aarch64" -machine virt -cpu cortex-a72 \
    -smp 4 -m 1536 -nodefaults -nic none -display none -serial stdio -no-reboot \
    -kernel work/tablet-obj/arch/arm64/boot/Image -initrd "$dir/initrd" \
    -append 'console=ttyAMA0 rdinit=/init enforcing=1 panic=1' > "$log" 2>&1
grep '^CWJ1 ABI UNIT PASS' "$log"
grep -q 'reboot: Power down' "$log"
